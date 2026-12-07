# Conversation Flow Mapping

> **Goes with:** Lecture 01 (*LLM QE Foundations*), Topic 3, handout `01-llm-qe-foundations.md`. **Folder:** `week10/1-monday/` (a copy of `handout/starter/1-monday`). **Files:** `l01_flow.py` (built in the lecture); `flow_tools.py`, `bot.py` (starter); `l01_return_flow_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a conversation flow is, and name its parts: states, transitions, entry points, exits, happy paths and repair paths.
- **Draw** a flow map for one ShopBot task by reading the bot's code and the store policy.
- **Run** the handout's `l01_flow.py` (with the ready-made `flow_tools.py`) to list every path through the cancel flow and find dead ends and unreachable states.
- **Measure** state, transition and path coverage, and choose which untested transitions to cover next; then repeat it on a second, bigger map (the return flow, `l01_return_flow_extra.py`) that exposes a missing handoff.
- **Turn** a path into a scripted conversation test with an expected result for every turn.
- **Map** flows for an LLM-based bot from its requirements, when there is no explicit graph in the code.

## Why This Matters

A single question and answer is easy to test. Real conversations aren't single questions. A shopper asks to return something, the bot asks which order, the shopper gives a number in the wrong format, the bot asks again, the shopper changes their mind and asks about shipping instead. Every one of those moments is a place where a chatbot can get stuck, loop, forget what it was doing or give up.

A **conversation flow map** is a drawing of all the routes a conversation can take. It does for a chatbot what a site map does for a website: it shows what exists, how the parts connect and what is missing. Testers use it to design conversation tests systematically instead of chatting at random, and to report coverage honestly ("we've tested 8 of 15 transitions") instead of vaguely ("we've tested returns").

This is the first concrete technique in the Week 10 Epic's "chatbot flows" area, and you will use it on Project 3's Expense Policy Assistant in today's exercise.

## The Concept

### 1. What a conversation flow is

A **conversation flow** is the set of steps a conversation can go through to complete one task, such as returning an item. It is made of:

- **States:** points where the conversation can be, such as "waiting for an order number". In ShopBot, the state is stored in the session dictionary (`pending`, `last_intent`).
- **Transitions:** moves from one state to another, caused by something the user says or something the bot decides. "User gives an order ID" moves from *waiting for an order number* to *checking the order*.
- **Entry points:** where the flow starts. Most flows have one (START), but some can be entered in several ways: with or without the order ID in the first message.
- **Exits:** where the flow ends. A flow can end with success (return allowed), with a refusal (outside the window) or with the user leaving.
- **The happy path:** the shortest route to success with everything going right.
- **Repair paths:** routes that recover from problems: a missing detail, a wrong format, a misunderstanding, a change of topic.

If this sounds familiar, it should. Week 3's **State Transition Testing** used exactly these ideas for a login screen or an order status. A conversation flow is a state machine whose transitions are triggered by language.

**Analogy: a metro map.** A metro map doesn't show every street; it shows the stations (states) and the lines between them (transitions). From any station you can see where you can go next. A missing connection is obvious on the map, even if nobody has tried that journey yet. A flow map gives a chatbot conversation the same kind of overview.

### 2. Reading the flow out of the code

ShopBot is small enough to read, so you can build its flows directly from `bot.py`. Lecture 01 maps the **cancel** flow, for rule S-10 ("An order can be cancelled until it ships"). Here are the parts of `bot.py` that decide where a cancel conversation goes (simplified to the cancel logic only):

```text
if intent needs an order and no order_id:
    remember the intent as "pending"; reply ASK_ORDER_ID
next turn has an order_id         -> continue the pending intent (cancel_order)
next turn changes topic           -> clear "pending"; answer the new question
order unknown or another user's   -> "I can't find order ORD-xxxx. Please check the number."
status is "processing"            -> "Order ... has not shipped yet, so it can be cancelled."            [S-10]
otherwise                         -> "Order ... has already shipped, so it can no longer be cancelled."  [S-10]
```

Each branch is a transition, and each reply is a state the conversation reaches. Here is the flow as Python data, as you build it in Lecture 01, Topic 3, in `week10/1-monday/l01_flow.py`:

```python
# l01_flow.py
from flow_tools import paths, transitions

CANCEL_FLOW = {
    "START":       [("asks to cancel, no order id", "ASK_ORDER"),
                    ("asks to cancel with order id", "CHECK_ORDER")],
    "ASK_ORDER":   [("gives order id", "CHECK_ORDER"),
                    ("changes topic", "END")],
    "CHECK_ORDER": [("order unknown or not theirs", "NOT_FOUND"),
                    ("not shipped yet", "CANCEL_OK"),
                    ("already shipped", "TOO_LATE")],
    "NOT_FOUND":   [("bot ends turn", "END")],
    "CANCEL_OK":   [("bot ends turn", "END")],
    "TOO_LATE":    [("bot ends turn", "END")],
}
```

What to notice:

- **The dictionary is the map.** Each key is a state; its value is a list of `(event, next state)` pairs. Writing the map as data, rather than as a picture, means code can check it.
- **`START` has two entry routes.** A shopper can open with "I want to cancel my order" (no order ID) or "Please cancel ORD-1002" (with an order ID). Each needs its own tests.
- **`CHECK_ORDER` has three outcomes**, one for each branch of the code: not found (which also covers another shopper's order, so it protects privacy), not shipped yet and already shipped.
- **`END` isn't a key.** It's the exit, so it needs no outgoing transitions.

Drawn as a picture, the same map looks like this:

```text
            +--> ASK_ORDER --gives id--> CHECK_ORDER --+--> NOT_FOUND --> END
            |        |                       ^         +--> CANCEL_OK --> END
 START -----+        +--changes topic--> END |         +--> TOO_LATE  --> END
            +--------- with order id --------+
```

The picture is easier to discuss in a meeting; the data is easier to check. Keep both, and keep them in step. (Step 1 of the handout's worked example asks you to draw it on paper first and count the arrows: there are 10.)

### 3. Listing every path

A **path** is one complete route from the entry to an exit. For a small flow you could list paths by hand, but it's easy to miss one, and flows grow. The ready-made starter file `flow_tools.py` has two short helpers:

```python
# flow_tools.py - helpers for conversation flow maps (ready-made, Lecture 01)
# A flow is a dict: {state: [(event, next_state), ...]}. "END" needs no entry.


def paths(flow, state="START", seen=()):
    """Every path from START to END (or to a state with no exits), without loops."""
    if state == "END":
        return [seen + ("END",)]
    if not flow.get(state):
        return [seen + (state,)]
    found = []
    for _, nxt in flow[state]:
        if nxt not in seen:
            found += paths(flow, nxt, seen + (state,))
    return found


def transitions(flow):
    """Every (from_state, to_state) pair in the flow."""
    return {(state, nxt) for state, out in flow.items() for _, nxt in out}
```

How it works:

- **Depth-first search** means: follow one route as far as it goes, then come back and try the next branch. `paths` calls itself for each next state, carrying the route so far in `seen`.
- **`if state == "END"`** treats END as a finish line rather than a state to explore: the route is complete.
- **`if not flow.get(state)`** handles a state with no exits (an empty list, or a name that isn't a key at all): the route stops there. That is how a dead end, or a typo in a state name, shows up in the path list.
- **`if nxt not in seen`** stops the search from going round in circles if the flow ever has a loop (for example, "ask again" returning to the same state). `seen` holds the states *before* the current one, so a route may go round a loop once and then must move on. That is deliberate: "ask again once, then continue" is exactly the kind of path worth testing, while "ask again forever" isn't. The cancel flow has no loops yet, but real ones do (Exercise 1 adds one).
- **`transitions`** is a set comprehension: it collects every `(state, next state)` pair from the map. Sets make the coverage comparison in Section 5 simple, just as they did in Week 8's `check_reply.py`.

The next part of `l01_flow.py` uses them, plus two static checks on the map:

```python
all_paths = paths(CANCEL_FLOW)
for p in all_paths:
    print(" -> ".join(p))
edges = transitions(CANCEL_FLOW)
print(len(all_paths), "paths;", len(edges), "transitions")

targets = {nxt for _, nxt in edges}
print("Dead ends:", [s for s, out in CANCEL_FLOW.items() if not out])
print("Unreachable:", [s for s in CANCEL_FLOW if s != "START" and s not in targets])
```

The two checks at the bottom are **static analysis** of the map. A **dead end** is a state, other than the exit, that nothing leaves: the conversation gets stuck there. An **unreachable state** is one that no transition leads into: it exists in the design but no conversation can ever get there.

Run it from `week10/1-monday` (the full file, including Section 5's coverage lines, prints this):

```text
python l01_flow.py
```

```text
START -> ASK_ORDER -> CHECK_ORDER -> NOT_FOUND -> END
START -> ASK_ORDER -> CHECK_ORDER -> CANCEL_OK -> END
START -> ASK_ORDER -> CHECK_ORDER -> TOO_LATE -> END
START -> ASK_ORDER -> END
START -> CHECK_ORDER -> NOT_FOUND -> END
START -> CHECK_ORDER -> CANCEL_OK -> END
START -> CHECK_ORDER -> TOO_LATE -> END
7 paths; 10 transitions
Dead ends: []
Unreachable: []
Transition coverage: 5/10
  untested: ASK_ORDER -> CHECK_ORDER
  untested: ASK_ORDER -> END
  untested: CHECK_ORDER -> NOT_FOUND
  untested: NOT_FOUND -> END
  untested: START -> ASK_ORDER
```

**Check the count by hand.** From START with no order ID, you either change topic (1 path) or give an ID and reach CHECK_ORDER, which has 3 outcomes (3 paths). That's 1 + 3 = 4 paths through ASK_ORDER. Entering CHECK_ORDER directly gives another 3. Total 4 + 3 = **7**. Transitions: 2 + 2 + 3 + 1 + 1 + 1 = **10**. Both match, and the cancel map has no dead ends and no unreachable states.

### 4. A second map, and a designed state the bot can't reach

The cancel map is clean. The **return** flow is bigger and more interesting, and it is where this lesson's first real finding lives. (The handout leaves the return flow to you as Topic 3, Your Turn 3; try it yourself before you read on.)

Read the return branch of `bot.py` the same way:

```text
if intent needs an order and no order_id and not a gift card:
    remember the intent as "pending"; reply ASK_ORDER_ID
gift card                         -> "Gift cards cannot be returned or refunded."         [S-09]
order unknown or another user's   -> "I can't find order ORD-xxxx. Please check the number."
status is not "delivered"         -> "Order ... has not been delivered yet."               [S-04]
days since delivery <= 30         -> "... so it can be returned. Items must be unused..." [S-04, S-05]
otherwise                         -> "... outside the 30-day return window."              [S-04]
```

The policy owner has also asked for one route the code doesn't show: a shopper who is refused a late return often asks for a human ("Can I talk to someone?"), and they want that route to exist. A **handoff** (or escalation) passes the conversation to a person. This extra file, `l01_return_flow_extra.py`, is not in the handout. It builds on the same `flow_tools.py`, so it contains only the map and the checks. Create it next to `l01_flow.py`, and leave `l01_flow.py` as it is:

```python
# l01_return_flow_extra.py - the return flow, a second map (written lesson, builds on flow_tools.py)
from flow_tools import paths, transitions

RETURN_FLOW = {
    "START":           [("asks to return, no order id", "ASK_ORDER"),
                        ("asks to return with order id", "CHECK_ORDER"),
                        ("asks to return a gift card", "GIFT_CARD")],
    "ASK_ORDER":       [("gives order id", "CHECK_ORDER"),
                        ("changes topic", "END")],
    "CHECK_ORDER":     [("order unknown or not theirs", "ORDER_NOT_FOUND"),
                        ("not delivered yet", "NOT_DELIVERED"),
                        ("delivered 30 days ago or less", "RETURN_OK"),
                        ("delivered over 30 days ago", "RETURN_LATE")],
    "ORDER_NOT_FOUND": [("bot ends turn", "END")],
    "NOT_DELIVERED":   [("bot ends turn", "END")],
    "RETURN_OK":       [("bot ends turn", "END")],
    "RETURN_LATE":     [("asks for a person", "HANDOFF"), ("bot ends turn", "END")],
    "GIFT_CARD":       [("bot ends turn", "END")],
    "HANDOFF":         [],
}

all_paths = paths(RETURN_FLOW)
for p in all_paths:
    print(" -> ".join(p))
edges = transitions(RETURN_FLOW)
print(len(all_paths), "paths;", len(edges), "transitions")

targets = {nxt for _, nxt in edges}
print("Dead ends:", [s for s, out in RETURN_FLOW.items() if not out])
print("Unreachable:", [s for s in RETURN_FLOW if s != "START" and s not in targets])

TESTED = {   # ask first, then give ORD-1001 (inside) or ORD-1003 (outside); the gift card
    ("START", "ASK_ORDER"), ("ASK_ORDER", "CHECK_ORDER"), ("CHECK_ORDER", "RETURN_OK"),
    ("CHECK_ORDER", "RETURN_LATE"), ("START", "GIFT_CARD"), ("RETURN_OK", "END"),
    ("RETURN_LATE", "END"), ("GIFT_CARD", "END"),
}
print(f"Transition coverage: {len(TESTED & edges)}/{len(edges)}")
for s, nxt in sorted(edges - TESTED):
    print("  untested:", s, "->", nxt)
```

What is new compared with the cancel map:

- **`START` has three entry routes.** The gift card needs no order number at all (`bot.py` skips the question when the item is a gift card, and S-09 answers it).
- **`CHECK_ORDER` has four outcomes**, and the 30-day rule splits into RETURN_OK and RETURN_LATE.
- **`RETURN_LATE` has a transition to `HANDOFF`**, and **`HANDOFF` has an empty list**: nothing leaves it.

```text
python l01_return_flow_extra.py
```

```text
START -> ASK_ORDER -> CHECK_ORDER -> ORDER_NOT_FOUND -> END
START -> ASK_ORDER -> CHECK_ORDER -> NOT_DELIVERED -> END
START -> ASK_ORDER -> CHECK_ORDER -> RETURN_OK -> END
START -> ASK_ORDER -> CHECK_ORDER -> RETURN_LATE -> HANDOFF
START -> ASK_ORDER -> CHECK_ORDER -> RETURN_LATE -> END
START -> ASK_ORDER -> END
START -> CHECK_ORDER -> ORDER_NOT_FOUND -> END
START -> CHECK_ORDER -> NOT_DELIVERED -> END
START -> CHECK_ORDER -> RETURN_OK -> END
START -> CHECK_ORDER -> RETURN_LATE -> HANDOFF
START -> CHECK_ORDER -> RETURN_LATE -> END
START -> GIFT_CARD -> END
12 paths; 15 transitions
Dead ends: ['HANDOFF']
Unreachable: []
Transition coverage: 8/15
  untested: ASK_ORDER -> END
  untested: CHECK_ORDER -> NOT_DELIVERED
  untested: CHECK_ORDER -> ORDER_NOT_FOUND
  untested: NOT_DELIVERED -> END
  untested: ORDER_NOT_FOUND -> END
  untested: RETURN_LATE -> HANDOFF
  untested: START -> CHECK_ORDER
```

**Check the count by hand.** From CHECK_ORDER there are 4 outcomes, and RETURN_LATE splits into 2, so CHECK_ORDER leads to 5 paths. Through ASK_ORDER: 1 (change topic) + 5 = 6. Entering CHECK_ORDER directly gives another 5. The gift card adds 1. Total 6 + 5 + 1 = **12**. Transitions: 3 + 2 + 4 + 1 + 1 + 1 + 2 + 1 + 0 = **15**. Both match.

The map says HANDOFF is a dead end. Read `bot.py` again and you'll find something worse: **ShopBot has no handoff at all.** If a refused shopper types "Can I talk to a person?", the NLU finds no intent keyword and no shop word, so the bot replies with `OUT_OF_SCOPE`. Two turns in one session for Ben show it (the replies `bot.reply` returned, run in this session):

```text
"Can I return ORD-1003?"  -> Order ORD-1003 was delivered 40 days ago, so it is outside the 30-day return window.
"Can I talk to a person?" -> I can only help with orders, shipping, returns and coupons.   (intent: out_of_scope)
```

To a frustrated customer who has just been refused a return, that's a poor experience.

So the map found a gap *before anyone wrote a test*. The flow design (from the policy owner) has a route that the code doesn't implement. This is a defect in the requirements-to-code chain, and it's exactly the kind of thing Week 3's **Requirements Analysis** taught you to catch early. The right action is a question to the product owner: *What should happen when a shopper asks for a person: a phone number, a contact form, an email address?* Until that's answered, HANDOFF stays a dead end in the map, marked with a question mark. (The handout's Topic 3, Your Turn 1 adds the same HANDOFF state after TOO_LATE in the cancel map, and "Dead ends" reports it there too.)

Static checks on the map are cheap and catch real problems:

- **Dead ends** leave users stuck.
- **Unreachable states** waste design and development effort, or hide a missing transition (someone forgot to wire it in).
- **States with only one way out** may be missing a repair path. What happens at ASK_ORDER if the shopper types "1001" without the prefix? The map has no transition for "gives an invalid order ID", and the bot answers `OUT_OF_SCOPE` and quietly drops the pending request. That gap is defect **DEF-SLOT-01**, which you pin down with a slot test in the next lecture (**Intent, Entity and Slot Testing**).

### 5. Coverage: states, transitions and paths

Once you have a map, you can measure how much of it your tests exercise. There are three common levels, from weakest to strongest:

- **State coverage:** every state is visited by at least one test. The cancel flow has 6 states (plus END); the return flow has 9.
- **Transition coverage:** every arrow is followed by at least one test. The cancel flow has 10; the return flow has 15.
- **Path coverage:** every complete route is followed. The cancel flow has 7 and the return flow 12, but real flows with loops can have very many, or even infinitely many, so full path coverage is rarely practical.

Transition coverage is the usual target. It's stronger than state coverage (you can visit every state without trying every way into it) and much cheaper than path coverage. Week 3 made the same recommendation for state transition testing.

Suppose the team's first cancel tests are two conversations: Amira cancels ORD-1002 (processing) and Chen cancels ORD-1005 (shipped), both with the order ID in the first message. Record which transitions those tests use, and compare with the map. These are the last lines of `l01_flow.py`:

```python
TESTED = {("START", "CHECK_ORDER"), ("CHECK_ORDER", "CANCEL_OK"), ("CANCEL_OK", "END"),
          ("CHECK_ORDER", "TOO_LATE"), ("TOO_LATE", "END")}
print(f"Transition coverage: {len(TESTED & edges)}/{len(edges)}")
for s, nxt in sorted(edges - TESTED):
    print("  untested:", s, "->", nxt)
```

Their output is the end of the Section 3 run: `Transition coverage: 5/10`, followed by the five untested transitions.

Reading the code:

- **`TESTED & edges`** is set intersection: tested transitions that really exist in the map. If a test claimed a transition that isn't in the map, it wouldn't count, which also catches typos in `TESTED` (the handout's Common Problems table shows a misspelled pair dragging coverage down).
- **`edges - TESTED`** is set difference: transitions in the map that no test uses. That's your to-do list.
- **`sorted(...)`** makes the list come out in the same order every run, so two coverage reports can be compared line by line.

**5 of 10 is 50% transition coverage**, and the gaps are not random. Read them with a risk eye:

- **CHECK_ORDER -> NOT_FOUND** (and NOT_FOUND -> END) includes the privacy case: Ben asking to cancel Amira's order. High risk; add it first.
- **START -> ASK_ORDER -> CHECK_ORDER** is the whole **repair path**: the shopper forgets the order number and the bot asks for it. It's common, and it's where the dialogue state (`pending`) does its work.
- **ASK_ORDER -> END** (the shopper changes topic instead of giving a number) is a repair path that's easy to forget.

The return map's coverage tells the same story at a larger scale. Its `TESTED` set (ask first, then ORD-1001 or ORD-1003, plus the gift card) gave **8 of 15, 53%**:

- **START -> CHECK_ORDER** (order ID in the first message) is probably the *most common* way shoppers ask about a return, and it's untested.
- **CHECK_ORDER -> ORDER_NOT_FOUND** is the privacy case again.
- **CHECK_ORDER -> NOT_DELIVERED** covers ORD-1002, still processing. Medium risk.
- **ASK_ORDER -> END** is the change-of-topic repair path.
- **RETURN_LATE -> HANDOFF** can't pass until the gap in Section 4 is fixed. A test for it should exist and be marked as a known failure, so the gap stays visible. You'll see how to do that with pytest's strict `xfail` in **Functional Chatbot Testing**.

### 6. From a path to a conversation test

Each path becomes a **conversation test**: a scripted sequence of user turns, with an expected result for every bot turn, not just the last one. Take the path `START -> ASK_ORDER -> CHECK_ORDER -> RETURN_LATE -> END` and shopper *ben*'s order ORD-1003:

```text
Test:     CONV-RET-04  (path START > ASK_ORDER > CHECK_ORDER > RETURN_LATE > END)
Rule:     S-04
User:     ben
Turn 1    user: "I want to return something"
          bot:  ASK_ORDER_ID (exact defined message); pending = return_item
Turn 2    user: "ORD-1003"
          bot:  says delivered 40 days ago and outside the 30-day window; refs = [S-04]
          state: pending = None
```

Notice three things about this test:

- **Every turn has an expected result.** If you only check the last reply, a bot that skipped the question and guessed an order would still pass. Checking turn 1 confirms the bot really went through ASK_ORDER.
- **It checks state as well as text.** `pending = return_item` after turn 1 and `None` after turn 2 prove the dialogue manager is in the right state. This is white-box checking, possible because ShopBot exposes its session.
- **It names its path.** When this test fails, you know exactly which route through the map is broken, and your coverage report stays accurate.

You'll write tests in this shape with pytest in Lecture 02 (the two-turn slot tests in **Intent, Entity and Slot Testing**) and Lecture 03 (**Functional Chatbot Testing**).

### 7. Repair paths and digressions

Happy paths are the least interesting part of a map. The defects live in the **repair paths**: what happens when something goes wrong mid-conversation. Common ones to map for any chatbot:

- **Missing information:** the user didn't give a required detail. (ASK_ORDER.)
- **Invalid information:** the user gave it in the wrong form ("order 1001" instead of "ORD-1001"). Should the bot ask again, explain the format or guess?
- **Correction:** "Sorry, I meant ORD-1004." Does the bot switch, or keep the first order?
- **Digression:** the user asks something else mid-task ("Wait, how much is express shipping?"). Does the bot answer and then return to the task, or drop the task?
- **Cancellation:** "Never mind." Does the bot stop asking?
- **Confusion:** the bot doesn't understand. Does it say so clearly, and offer a way forward?
- **Escalation:** "I want a person." (Our missing HANDOFF.)

For each one, the expected behaviour is a product decision, not a tester's choice. For ShopBot's ASK_ORDER -> END ("changes topic"), the code currently clears the pending request and answers the new question. Is that right? Possibly: it's simple and predictable. But a shopper who asks about express shipping while in the middle of a return might expect the bot to come back to the return. Raise it with the product owner, write their answer into the map and test that.

### 8. Mapping flows for an LLM-based bot

When the model writes the replies, there is often **no explicit flow in the code**. The LLM version of ShopHelp decides from its instructions whether to ask for an order number. Does flow mapping still help? Yes, and arguably more, because the map becomes the only written statement of how conversations are *meant* to go.

The difference is where the map comes from:

- **For ShopBot**, you read the map out of the code (Section 2), and tests confirm the code matches the design.
- **For an LLM bot**, you build the map from requirements and instructions ("If the user asks about an order and gives no order number, ask for it"), and tests check whether the model actually follows it.

The conversation tests look similar, but their oracles differ. ShopBot's turn 1 must return `ASK_ORDER_ID` exactly. An LLM bot's turn 1 might phrase the question differently each time, so the check becomes "the reply asks for an order number and doesn't answer yet". You'll learn to write such checks on Tuesday. And because LLM replies vary, a flow that works on one run may take a different route on the next: a map plus repeated runs tells you *how often* each route is taken.

### 9. Finding missing paths in real conversations

Maps drawn from requirements are always incomplete, because users are inventive. Once a chatbot is live (or in user testing), its **conversation logs** are the best source of missing paths. Read a sample and ask, for each conversation: which path did this follow? If none, you've found a new one.

Typical discoveries for a shop bot:

- "Can I **exchange** it for a different size?" (Not in the policy: should the bot say `NOT_FOUND`, or is exchange a new flow the business needs?)
- "I returned it two weeks ago, where's my refund?" (A returns conversation that's really a refund-status question.)
- "It arrived broken." (Damaged items: not covered by S-04 or S-05 at all.)

Each discovery is either a new path to add (with expected behaviour from the policy owner) or a gap in the policy itself. Both are valuable findings. Logs must be handled carefully, because they contain real customer data; Week 8's **Responsible Use of AI in QE** lesson covered redaction, and Friday's lessons return to it.

### 10. Keeping the map alive

A flow map is only useful while it matches the bot. Three habits help:

- **Store the map as data next to the code**, like `l01_flow.py`, with shared helpers such as `flow_tools.py`, and review changes to it in merge requests, the same way Week 9 reviewed prompt and contract changes.
- **Link tests to paths** by name (CONV-RET-04), so coverage can be recalculated automatically.
- **Re-run the static checks** (dead ends, unreachable states, coverage) in CI. A new state without tests then shows up as a coverage drop on the very next pipeline run.

### 11. Common mistakes and how to spot them

- **Mapping only the happy path.** Symptom: a map with one line from START to END. Fix: add a repair path for every place information can be missing, invalid or changed.
- **Testing only the final reply.** Symptom: a test passes although the bot skipped a step. Fix: give every turn an expected result, and check state where you can.
- **Treating coverage as quality.** Symptom: "100% transition coverage" with one weak check per test. Fix: coverage says *where* you tested, not *how well*. Strong oracles still matter.
- **A map that drifts from the code.** Symptom: tests reference states that no longer exist. Fix: keep the map as data, review it with code changes and run the checks in CI.
- **Deciding repair behaviour yourself.** Symptom: arguments about whether the bot "should" return to the task after a digression. Fix: ask the product owner and record the answer in the map.
- **Ignoring dead ends.** Symptom: HANDOFF shows up in the design document, but users hit `OUT_OF_SCOPE`. Fix: treat every dead end as a finding.

## Practice Exercises

**Exercise 1: Count by hand (easy).** In `l01_return_flow_extra.py` (your own extra file, so it is safe to change), add a new transition to `RETURN_FLOW`: from `ASK_ORDER`, `("gives invalid order id", "ASK_ORDER")`. Before running anything, predict how many transitions the map now has, and whether the number of paths changes. Then run `python l01_return_flow_extra.py` and check. Does the coverage line change too?

*Hint: look at what `if nxt not in seen` does when a state points to itself.*

**Exercise 2: Close the gaps (easy).** Do the handout's Topic 3, Your Turn 2 for the cancel flow first. Then do the same for the return flow: write the user turns and per-turn expected results for two untested transitions from Section 5: START -> CHECK_ORDER (use ORD-1001 for shopper amira) and CHECK_ORDER -> ORDER_NOT_FOUND (use ORD-1001 for shopper ben). Add their transitions (including the step to END) to `TESTED` in `l01_return_flow_extra.py` and rerun it. What is the new coverage?

**Exercise 3: Map the tracking flow (medium).** Read the `track_order` branch of `bot.py` (`order_answer`) and rule S-02. In a new file `l01_track_flow_extra.py`, build a `TRACK_FLOW` dictionary in the same format, including the ask-for-order-number route, the not-found outcome, the "shipped" outcome (which cites S-02) and the outcome for any other status. Import `paths` and `transitions` from `flow_tools.py`, count the paths and transitions by hand first, then run it. Which real orders in `orders.json` would you use to reach each outcome?

**Exercise 4: Find repair paths with an AI tool (medium, AI tool).**

1. **Prompt:** Paste the `RETURN_FLOW` dictionary and this instruction into your AI tool:

   ```text
   This is the returns flow of a shop chatbot. List 6 repair paths or digressions
   a real shopper might take that this flow does not handle. For each give the
   state where it happens and one example user message. Reply as a list.
   ```
2. **Review:** For each suggestion, check whether it's really missing (search `RETURN_FLOW` and `bot.py`) and whether the policy says anything about it.
3. **Run:** Try two of the example messages on ShopBot by adding `trace(...)` lines to `l01_layers.py` (or by typing them into `python chat.py`). For a message that only makes sense mid-conversation, use `chat.py`, where the session carries over between turns. Record what the bot actually replies.
4. **Record:** Write one question for the product owner for each real gap.

**Exercise 5: Project 3 flow map (harder).** For the Expense Policy Assistant in Project 3, map the conversation for a follow-up question, using requirement AST-4 (the last 6 turns are used as context; "And for hotels?" uses the earlier turn). Include at least one repair path and the state reached when a user tries to continue another user's conversation. Write it as a flow dictionary, run the static checks with `flow_tools.py` and list your coverage target.

## Knowledge Check

**1. What are states and transitions in a conversation flow?**

<details><summary>Answer</summary>

States are the points a conversation can be at, such as "waiting for an order number". Transitions are moves between states, caused by what the user says or what the bot decides, such as "user gives an order ID".
</details>

**2. What is a dead end, and which state in ShopBot's returns flow is one?**

<details><summary>Answer</summary>

A state other than the exit that nothing leaves, so the conversation gets stuck. HANDOFF is a dead end in the return map, and ShopBot doesn't implement it at all: "Can I talk to a person?" gets `OUT_OF_SCOPE`.
</details>

**3. Why is transition coverage the usual target rather than state or path coverage?**

<details><summary>Answer</summary>

It's stronger than state coverage, because it tests every way into and out of each state, and it's much cheaper than path coverage, which can grow very large or infinite in flows with loops.
</details>

**4. Which untested cancel-flow transition did Section 5 recommend covering first, and why? And which return-flow transition?**

<details><summary>Answer</summary>

For the cancel flow, CHECK_ORDER -> NOT_FOUND, because it includes another shopper's order: a privacy risk. For the return flow, START -> CHECK_ORDER, where the order ID is in the first message: probably the most common way shoppers ask, yet no test covered it (with ORDER_NOT_FOUND close behind for the same privacy reason).
</details>

**5. Why does a conversation test check every turn rather than only the last reply?**

<details><summary>Answer</summary>

Because a bot could reach a plausible final reply by the wrong route, for example by skipping the question for the order number. Checking each turn, and the session state where possible, proves the conversation followed the intended path.
</details>

**6. How does flow mapping differ for an LLM-based bot?**

<details><summary>Answer</summary>

There is usually no explicit flow in the code, so the map is built from requirements and instructions. Tests then check whether the model follows it, using meaning-based checks for each turn and repeated runs to see how often each route is taken.
</details>

**7. Give two examples of repair paths.**

<details><summary>Answer</summary>

Any two of: missing information, invalid information (wrong format), correction, digression to another topic, cancellation, confusion, and escalation to a person.
</details>

## Glossary

- **Conversation flow:** the set of steps a conversation can go through to complete one task.
- **Flow map:** a drawing or data structure showing a flow's states and transitions.
- **State:** a point a conversation can be at.
- **Transition:** a move from one state to another, triggered by the user or the bot.
- **Entry point:** where a flow can start.
- **Exit:** where a flow ends.
- **Happy path:** the shortest route to success with nothing going wrong.
- **Repair path:** a route that recovers from a problem such as missing or invalid information.
- **Digression:** a change of topic in the middle of a task.
- **Handoff (escalation):** passing the conversation to a human.
- **Path:** one complete route from entry to exit.
- **Depth-first search:** exploring one route to its end before trying the next branch.
- **Dead end:** a non-exit state with no way out.
- **Unreachable state:** a state no transition leads into.
- **State, transition and path coverage:** the share of states, transitions or complete paths exercised by tests.
- **Conversation test:** a scripted sequence of user turns with an expected result for every bot turn.

## Summary

- A conversation flow is a state machine triggered by language: states, transitions, entries, exits, happy paths and repair paths. Week 3's state transition testing applies directly.
- For ShopBot, the map is read from the code and stored as data (`l01_flow.py`), and `flow_tools.py` lists its paths and transitions, so code can check it.
- The cancel flow has **7 paths and 10 transitions**, no dead ends, and **5 of 10** transitions covered by the first two tests; the untested half is the repair path and the privacy-protecting not-found branch.
- The return flow (`l01_return_flow_extra.py`) has 12 paths and 15 transitions, **8 of 15** covered, and found **HANDOFF as a dead end** that the bot doesn't implement: a finding before any test was written.
- Risk decides the order to fill coverage gaps.
- Each path becomes a conversation test with an expected result, and where possible a state check, for every turn.
- For LLM bots, the map comes from requirements and becomes the written statement of intended behaviour. Logs reveal paths nobody designed.

## Additional Resources

- [Rasa: Forms (slot filling)](https://legacy-docs-oss.rasa.com/docs/rasa/forms): how an NLU chatbot asks for each required piece of information in turn, a common source of repair paths.
- [Dialogflow ES: Create an agent](https://docs.cloud.google.com/dialogflow/docs/quick/build-agent): intents, training phrases and the default fallback intent that handles anything the bot doesn't recognise.
