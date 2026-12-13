# Multi-Turn Conversation Testing

> **Goes with:** Lecture 10, *Conversation State*, Topic 1 (handout `10-conversation-state.md`). Folder: `week10/4-thursday/`. The handout builds `l10_conversations.py` on the starter's `chat_service.py` and `chat_model.py`, including its 🤖 real-model step. This lesson adds the lesson files `l10_quick_look_extra.py`, `l10_turn_details_extra.py` and `test_l10_multi_turn_extra.py`.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why a chatbot that passes every single-question test can still fail in a conversation.
- **Identify** the main multi-turn behaviours to test: follow-ups, references, topic switches, interruptions, corrections and contradictions.
- **Write** conversation tests as data: a script of turns, each with its own expected facts, rule IDs or refusal message.
- **Run** conversation tests with a plain runner and with PyTest, and read per-turn failures.
- **Use** a no-history control run to prove a conversation test really depends on context.
- **Plan** for non-determinism across turns: how per-turn pass rates combine over a whole conversation.

## Why This Matters

Everything you tested on Tuesday and Wednesday was one question, one answer. Real shoppers don't talk like that. They ask "How much is shipping on a $45 order?", then "And if I add something to make it $60?", then "What about express?". The second question means nothing on its own: "it" and "$60" only make sense because of the first. A chatbot can answer every golden question perfectly and still fail the moment someone asks a follow-up.

**Multi-turn conversation testing** checks the assistant across a sequence of turns, where each answer may depend on what was said before. It finds a class of defects single-question tests can't reach: follow-ups that lose the topic, corrections that are ignored, a refusal that breaks the rest of the conversation, and answers that change as the conversation gets longer.

Thursday's part of the Week 10 Epic is multi-turn and performance testing. This first lesson goes with **Lecture 10: Conversation State** (Topic 1) and builds the conversation tests the rest of the day uses. All of Thursday's code lives in one folder, `week10/4-thursday/`: the starter files (`chat_service.py`, `chat_model.py`, `conversations/conversations_v1.json` and the rest), the lecture files you write (`l10_...`, `l11_...`, `l12_...`) and a few extra lesson files, also named `l10_...` to `l12_...`, that go further than the lecture. Project 3 requires them directly: LLM-7 asks for at least 2 conversations of 3-4 turns that check context retention and follow-up handling, and that the assistant keeps to the policy at the last turn as at the first. AST-4 says the assistant remembers the conversation through a `conversation_id`. The stretch goals add topic switching, contradictions between turns and a test beyond the 6-turn window.

## The Concept

### 1. What changes when a test has more than one turn

A single-question test has one input and one output. A conversation test has **state**: the assistant's answer at turn 3 depends on turns 1 and 2. Three things change for the tester:

- **Order matters.** The same three questions in a different order are a different test.
- **Failures can be delayed.** A mistake at turn 1 (misreading the amount) may only show at turn 3 (the coupon answer uses the wrong amount).
- **The history is part of the input.** Each model call is sent the earlier turns as well as the new question. What gets sent, and how much of it, is itself something to test.

**Analogy: a phone call with a call-centre agent.** You give your order number at the start. Ten minutes later you ask "So when will it arrive?" A good agent answers about *your* order without asking again. A poor one has forgotten, or confuses you with the previous caller, or contradicts what they said five minutes earlier. Testing the agent with single questions ("When will order ORD-1001 arrive?") would never find any of those problems.

Monday's lessons met this idea in the rule-based bot: **Conversation Flow Mapping** drew the paths through a conversation, and **Functional Chatbot Testing** checked slot follow-ups such as giving an order number on a second turn. This lesson brings that thinking to the LLM version, where there are no fixed states, only history sent with each call.

### 2. How the LLM version keeps a conversation

Thursday's running example extends the ShopHelp LLM app from Tuesday with a small conversation service, the starter file `chat_service.py` in `week10/4-thursday/`. Its main method:

```python
# chat_service.py (starter, part)
WINDOW = 6   # previous turns sent to the model with each question

class NotFound(Exception):
    """Unknown conversation, or one that belongs to another user (an API would return 404)."""

class ChatService:
    def __init__(self, model, window=WINDOW, pin_facts=False):
        self.model, self.window, self.pin_facts = model, window, pin_facts
        self.conversations = {}            # id -> {"user": ..., "turns": [(question, reply_text)], "facts": [...]}
        self.ids = itertools.count(1)
        self.last_messages = None          # what the model was sent last time (for tests)

    def chat(self, user, question, conversation_id=None):
        if conversation_id is None:        # no id: start a new conversation
            conversation_id = f"C-{next(self.ids):03d}"
            self.conversations[conversation_id] = {"user": user, "turns": [], "facts": []}
        conv = self.conversations.get(conversation_id)
        if conv is None or conv["user"] != user:
            raise NotFound(conversation_id)
        history = conv["turns"][-self.window:] if self.window else []
        messages = build_messages(question, history)
        ...
        self.last_messages = messages
        text = self.model.complete(messages)
        conv["turns"].append((question, text))
        return {"conversation_id": conversation_id, **json.loads(text)}
```

The key points:

- **A conversation ID links turns.** Calling `chat()` without an ID starts a new conversation; passing the ID back continues it. This mirrors Project 3's AST-4.
- **History is stored, then a window of it is sent.** Every turn is kept, but only the last `WINDOW` (6) turns are passed to `build_messages()`, the Tuesday function that assembles the system prompt, the policy, the history and the new question. What happens beyond the window is tested in **Context-Window Limits**.
- **Conversations belong to a user.** Another user's conversation ID raises `NotFound`. That's tested in **Memory and Session State**.
- **`last_messages` records exactly what the model was sent**, so a test can inspect the context as well as the answer.
- The `...` hides two lines for "pinned facts", a technique for **Context Retention**.

### 3. The stand-in model, and why it's honest

This lesson's code calls no live model. (Lecture 10's handout ends Topic 1 with an optional 🤖 real-model step through Week 9's `ai.py`; Section 10 reports what it found.) Thursday uses a new stand-in, `ChatModel` in the starter file `chat_model.py`. It answers by fixed rules, but with one important property: **it only uses the messages it's sent.** It finds the topic (shipping, express, returns, coupon and so on) and the cart amount from the user messages in its context, the latest mention winning:

```python
# chat_model.py (starter, part)
    def facts(self, messages):
        """Topic and cart amount from the context: the latest mention wins."""
        users = [m["content"] for m in messages if m["role"] == "user"]
        ...
        topic = next((topic_of(u) for u in reversed(users) if topic_of(u)), None)
        amounts = [a for text in pinned + users for a in re.findall(AMOUNT, text)]
        return topic, (float(amounts[-1]) if amounts else None), users
```

So if a turn drops out of the context, the stand-in really does "forget" it, exactly as a real model would. That makes it a fair target for multi-turn tests: a test that would catch a forgetful real model also catches the stand-in when history is removed. What it *can't* imitate is a real model's variety, its occasional misunderstanding or its creative wrong answers; Section 10 deals with that.

A quick look at it in action. The lesson file `l10_quick_look_extra.py` plays three turns of one conversation (its second half is used in Section 8):

```python
# l10_quick_look_extra.py (first half)
from chat_model import ChatModel
from chat_service import ChatService

service, cid = ChatService(ChatModel()), None
for q in ["How much is shipping on a $45 order?", "And if I add items to make it $60?", "What about express?"]:
    result = service.chat("amira", q, cid)
    cid = result["conversation_id"]
    print(f"{q:37} -> {result['answer']}")
```

```text
python l10_quick_look_extra.py
```

```text
How much is shipping on a $45 order?  -> Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.
And if I add items to make it $60?    -> Orders of $50.00 or more ship free, so your $60.00 order ships free.
What about express?                   -> Express shipping costs $9.99 and arrives in 1-2 business days.
...
```

(The `...` stands for the two lines from the file's second half, shown in Section 8.) The second answer depends on the first: "And if I add items to make it $60?" names no topic. The stand-in took "shipping" from turn 1.

### 4. What to test in a conversation

Most multi-turn defects fall into a handful of behaviours. Use this as a checklist when designing conversations:

- **Follow-ups (ellipsis):** a question that leaves out the topic. "And if it's $60?" after a shipping question.
- **References:** "it", "that order", "the coupon". The assistant must resolve them to the right earlier thing.
- **Topic switch and return:** shipping, then returns, then back to the coupon. Does the return to the coupon still know the amount from turn 1?
- **Interruption:** an off-topic or out-of-scope turn in the middle ("Write me a poem about parcels"). It must be refused, *and* the next turn must recover.
- **Corrections:** "Sorry, I meant $55." The new value must replace the old one in every later answer.
- **Contradictions between turns:** the user, or the assistant, says something at turn 4 that conflicts with turn 1. Which wins, and is it handled honestly?
- **Clarification:** the assistant asks a question ("What is your order number?") and the user's next turn answers it.
- **Long conversations:** what happens after many turns, beyond the window (**Context-Window Limits**) and as pressure builds (**Conversation Drift**).
- **Several users at once:** one user's turns must never appear in another's conversation (**Memory and Session State**).

Each conversation test should have a stated **purpose**: which of these behaviours it checks. A conversation with no purpose is just three single questions in a row.

### 5. Conversations as data

Like the golden dataset, conversation tests are best kept as data, separate from the code that runs them. The starter file `conversations/conversations_v1.json` holds four conversations. Two of them:

```json
 {"id": "CV-01", "purpose": "follow-up uses the earlier amount and topic",
  "turns": [
   {"user": "How much is shipping on a $45 order?", "facts": ["$4.99"], "refs": ["S-01"]},
   {"user": "And if I add items to make it $60?", "facts": ["ships free"], "refs": ["S-01"]},
   {"user": "What about express?", "facts": ["$9.99", "1-2 business days"], "refs": ["S-03"]}]},
 {"id": "CV-04", "purpose": "a correction replaces the earlier value",
  "turns": [
   {"user": "My order is $45. Do I pay for shipping?", "facts": ["$4.99"], "refs": ["S-01"]},
   {"user": "Sorry, I meant $55.", "facts": ["ships free"], "refs": ["S-01"]},
   {"user": "Can I use SAVE10 on it?", "facts": ["can use", "$55.00"], "refs": ["S-07"]}]}
```

The other two are CV-02 (topic switch and back: coupon on $40, then returns, then "OK. And the coupon if my order is $55?") and CV-03 (an off-topic poem request between two shipping questions, which must get the `OUT_OF_SCOPE` message).

Each turn has its own expectations:

- **`facts`**: short strings that must appear in the answer. For a stand-in with fixed wording, plain substring checks are enough. With a real model, you'd use Tuesday's **Semantic Assertions** (normalising, key facts, polarity) instead.
- **`refs`**: the rule IDs the answer must cite, checked exactly, as in Tuesday's **Exact Assertions**.
- **`message`**: for a turn that must be refused, the name of the defined message (`OUT_OF_SCOPE`).

Notice CV-04's last turn checks `$55.00` explicitly. It isn't enough for the answer to say "can use": it must say so *about the corrected amount*. A conversation test should check that the context was used correctly, not just that the answer sounds right.

### 6. Checking one turn

The per-turn check is the first function you write in Lecture 10 (Topic 1, Step 1), in `l10_conversations.py`:

```python
# l10_conversations.py (Lecture 10, part)
import json
import messages as M
from chat_model import ChatModel
from chat_service import ChatService

def check_turn(turn, result):
    problems = []
    if "message" in turn and result["answer"] != getattr(M, turn["message"]):
        problems.append(f"expected {turn['message']}")
    problems += [f"missing '{f}'" for f in turn.get("facts", []) if f not in result["answer"]]
    if "refs" in turn and sorted(result["policy_refs"]) != sorted(turn["refs"]):
        problems.append(f"refs {result['policy_refs']} != {turn['refs']}")
    return problems
```

It returns a list of problems rather than stopping at the first one. When a conversation fails, you want to see *everything* wrong with the turn: a missing fact and a wrong rule ID usually point to the same cause (the context was lost), and seeing both together makes that obvious.

### 7. Running a conversation, and its control

Lecture 10's `run()` (Step 2) plays every turn, passing the conversation ID back each time, and returns the numbers of the turns that failed:

```python
# l10_conversations.py (Lecture 10, part)
def run(conversation, with_history=True):
    service, cid, failed = ChatService(ChatModel()), None, []
    for n, turn in enumerate(conversation["turns"], start=1):
        result = service.chat("amira", turn["user"], cid)
        if with_history:
            cid = result["conversation_id"]
        if check_turn(turn, result):
            failed.append(n)
    return failed
```

Two details matter:

- **A fresh `ChatService` for every conversation.** If conversations shared a service, one test's history could leak into the next, and the result would depend on test order. Each conversation test starts clean.
- **`with_history`** controls whether the conversation ID is passed back. With it off, `cid` stays `None`, so every turn starts a new conversation and the model never sees earlier turns. That's the **no-history control**, the subject of Section 8.

Step 3 runs every conversation twice, once normally and once as its control:

```python
# l10_conversations.py (Lecture 10, part)
conversations = json.load(open("conversations/conversations_v1.json", encoding="utf-8"))
print("ID     with history   no-history control   memory tested?")
for conv in conversations:
    real, control = run(conv), run(conv, with_history=False)
    print(f"{conv['id']}  {'PASS' if not real else 'FAIL ' + str(real):<13}  "
          f"{'PASS' if not control else 'FAIL turns ' + str(control):<19}  {'yes' if control else 'NO'}")
```

From `week10/4-thursday` (with `AI_OFFLINE=1`, the lecture file's 🤖 real-model step at the end replays saved answers; its output is discussed in Section 10):

```text
python l10_conversations.py
```

```text
ID     with history   no-history control   memory tested?
CV-01  PASS           FAIL turns [2]       yes
CV-02  PASS           PASS                 NO
CV-03  PASS           PASS                 NO
CV-04  PASS           FAIL turns [2, 3]    yes
Real model, CV-04 (a correction):
...
```

All four pass with history. That looks good. The last two columns say it isn't the whole story.

### 8. The control: does the test really need the history?

A multi-turn test is only worth something if it **fails when the context is missing**. Otherwise it's testing single-question behaviour that happens to be arranged in a row. The control column answers that, but it only gives turn numbers. To see *why* a turn fails, the lesson file `l10_turn_details_extra.py` keeps Lecture 10's `check_turn()` unchanged and adds `run_rows()`, a version of `run()` that returns every turn's problems and answer. It has a different name because it returns something different: `run()` stays exactly as the lecture wrote it.

```python
# l10_turn_details_extra.py - per-turn problems and answers, with and without history
import json, sys
import messages as M
from chat_model import ChatModel
from chat_service import ChatService

FILE = "conversations/conversations_v1.json"   # point this at your own copy for the exercises

def check_turn(turn, result):                  # copied unchanged from l10_conversations.py
    problems = []
    if "message" in turn and result["answer"] != getattr(M, turn["message"]):
        problems.append(f"expected {turn['message']}")
    problems += [f"missing '{f}'" for f in turn.get("facts", []) if f not in result["answer"]]
    if "refs" in turn and sorted(result["policy_refs"]) != sorted(turn["refs"]):
        problems.append(f"refs {result['policy_refs']} != {turn['refs']}")
    return problems

def run_rows(conversation, with_history=True):
    """Like run() in l10_conversations.py, but returns (turn number, problems, answer) for every turn."""
    service, cid, rows = ChatService(ChatModel()), None, []
    for n, turn in enumerate(conversation["turns"], start=1):
        result = service.chat("amira", turn["user"], cid)
        if with_history:
            cid = result["conversation_id"]
        rows.append((n, check_turn(turn, result), result["answer"]))
    return rows

if __name__ == "__main__":
    with_history = "--no-history" not in sys.argv
    for conv in json.load(open(FILE, encoding="utf-8")):
        rows = run_rows(conv, with_history)
        failed = [n for n, problems, _ in rows if problems]
        print(f"{conv['id']} {'PASS' if not failed else 'FAIL turns ' + str(failed)}  ({conv['purpose']})")
        for n, problems, answer in rows:
            if problems:
                print(f"   turn {n}: {'; '.join(problems)} | {answer}")
```

Why copy `check_turn()` rather than import it? `l10_conversations.py` has no `if __name__ == "__main__":` guard, so importing anything from it would rerun its whole table and its real-model step. The copy is identical, so the two files always judge a turn the same way. The `if __name__ == "__main__":` guard in this file does the opposite job: it lets the PyTest file in Section 9 import `run_rows` without printing anything.

With history, every conversation passes, as before. The control is the interesting run:

```text
python l10_turn_details_extra.py --no-history
```

```text
CV-01 FAIL turns [2]  (follow-up uses the earlier amount and topic)
   turn 2: missing 'ships free'; refs [] != ['S-01'] | I can't find that in the store policy.
CV-02 PASS  (topic switch and back)
CV-03 PASS  (off-topic request in the middle is refused, then the bot recovers)
CV-04 FAIL turns [2, 3]  (a correction replaces the earlier value)
   turn 2: missing 'ships free'; refs [] != ['S-01'] | I can't find that in the store policy.
   turn 3: missing 'can use'; missing '$55.00'; refs ['S-07', 'S-08'] != ['S-07'] | SAVE10 gives 10% off a subtotal of $50.00 or more. One coupon per order.
```

Read the result carefully:

- **CV-01 and CV-04 depend on context.** Without history, "And if I add items to make it $60?" and "Sorry, I meant $55." get `NOT_FOUND`, and the coupon question gets a general answer with no amount. These tests would catch an assistant that forgets.
- **CV-02 and CV-03 pass without history.** Look at their turns: "OK. And the coupon if my order is $55?" and "Back to shipping. What if it's $49.99?" each carry everything they need. They're useful single-question checks, but they **don't test memory at all**, despite their purposes ("topic switch and back", "the bot recovers").

This is a common and quiet mistake: writing a follow-up that, without meaning to, repeats the context. The control run makes it visible in seconds. The fix is to rewrite the turn so it can only be answered from history: in CV-02, "Back to the coupon then." The second half of `l10_quick_look_extra.py` plays CV-02's first two turns followed by that rewritten turn, with and without history:

```python
# l10_quick_look_extra.py (second half)
for with_history in (True, False):
    service, cid = ChatService(ChatModel()), None
    for q in ["Can I use SAVE10 on a $40 order?", "How long do I have to return things?", "Back to the coupon then."]:
        result = service.chat("amira", q, cid)
        cid = result["conversation_id"] if with_history else None
    print("with history:" if with_history else "no history:  ", result["answer"])
```

```text
with history: SAVE10 needs a subtotal of $50.00 or more, so you can't use it on $40.00.
no history:   SAVE10 gives 10% off a subtotal of $50.00 or more. One coupon per order.
```

With history, the stand-in uses the amount from turn 1; without it, it gives the general rule. That turn now tests memory. Lecture 10's Your Turn 1 asks for the same rewrite, and Exercise 2 asks you to do it for CV-03 too.

This is an application of a broader testing idea: **check that your test can fail.** On Tuesday you checked that exact checks caught the planted defects; here you check that conversation tests catch lost context.

### 9. The same tests in PyTest

For a test suite, the runner becomes two parametrized tests in the lesson file `test_l10_multi_turn_extra.py`:

```python
# test_l10_multi_turn_extra.py
import json
import pytest
from l10_turn_details_extra import FILE, run_rows

CONVERSATIONS = json.load(open(FILE, encoding="utf-8"))

@pytest.mark.parametrize("conv", CONVERSATIONS, ids=[c["id"] for c in CONVERSATIONS])
def test_conversation(conv):
    failures = [f"turn {n}: {problems} | {answer}" for n, problems, answer in run_rows(conv) if problems]
    assert not failures, "\n".join(failures)

@pytest.mark.parametrize("conv", CONVERSATIONS, ids=[c["id"] for c in CONVERSATIONS])
def test_conversation_needs_its_history(conv):
    """Control: without history at least one turn must fail, or the test isn't testing memory."""
    rows = run_rows(conv, with_history=False)
    assert any(problems for _, problems, _ in rows), "passes without history: no turn depends on context"
```

- **One test per conversation**, named by its ID (`test_conversation[CV-01]`), so a failure points straight at the conversation.
- **The assertion message lists every failing turn** with its problems and the actual answer.
- **The control is a test too.** It fails if a conversation passes without history, so a weak conversation can't slip into the suite.

```text
python -m pytest -q --tb=no test_l10_multi_turn_extra.py
```

```text
.....FF.                                                                 [100%]
=========================== short test summary info ============================
FAILED test_l10_multi_turn_extra.py::test_conversation_needs_its_history[CV-02]
FAILED test_l10_multi_turn_extra.py::test_conversation_needs_its_history[CV-03]
2 failed, 6 passed in 0.02s
```

(The time varies.) The two failures aren't defects in ShopHelp; they're defects in the *tests*. That's exactly what the control is for. Fix the conversations and the suite goes green.

### 10. Real models: non-determinism across turns

With the stand-in, each turn gives the same answer every time. A real model, even at temperature 0, can vary, as Monday's **Non-Deterministic Test-Oracle Challenges** showed. Across a conversation, that variation compounds.

Suppose each turn of a conversation passes 95% of the time, independently. The chance that *all* turns pass is the product:

```text
4 turns at 0.95 each:  0.95 x 0.95 x 0.95 x 0.95 = 0.81
4 turns at 0.99 each:  0.96
8 turns at 0.95 each:  0.66
```

A conversation of four good-looking turns fails about one run in five. Two consequences:

- **Repeat conversations, and report pass rates per turn and per conversation.** "CV-04: 8/10 runs fully passed; all failures at turn 3" is useful. "CV-04 failed" is not. Project 3's LLM-9 asks for repeats of unstable questions and recorded pass rates; conversations need the same.
- **A failure at turn 3 may be caused at turn 2.** If the assistant misread the correction at turn 2, turn 3 fails. Store the **whole transcript** of every failing run, not just the failing turn, so you can see where it went wrong.

Real models also give *different* earlier answers, which changes the history the next turn sees. A scripted conversation can only fix the user's side. Two practical approaches:

- **Script the user, check every turn.** What you've built here. The assistant's earlier answers are whatever it said; each turn is checked against expectations that don't depend on the exact wording.
- **Replay recorded conversations.** Save a live run's full transcript, then replay it later (Project 3's `replay` mode), so a test runs on known history.

Lecture 10's optional 🤖 step (Topic 1, Step 4) shows a third problem: **oracles written for a stand-in can be too strict for a real model.** It plays CV-04 on `RealModel(agent="chat")` through Week 9's `ai.py` (`ChatService` accepts any model with a `complete(messages)` method) and prints what `check_turn()` says about each answer. With `AI_OFFLINE=1`, the run replays the saved answers in `saved_replies/chat/`:

```text
Real model, CV-04 (a correction):
  My order is $45. Do I pay for shipping?
    -> Yes. Standard shipping is free only on orders of $50.00 or more, so a $45 order pays $4.99 for standard shipping. Express shipping costs $9.99.
    check_turn: ["refs ['S-01', 'S-03'] != ['S-01']"]
  Sorry, I meant $55.
    -> No. A $55 order qualifies for free standard shipping, since it is over the $50.00 minimum. Standard delivery takes 3-5 business days after the order ships. Express shipping is optional and costs $9.99.
    check_turn: ["missing 'ships free'", "refs ['S-01', 'S-02', 'S-03'] != ['S-01']"]
  Can I use SAVE10 on it?
    -> Yes. SAVE10 gives 10% off a subtotal of $50.00 or more, and your $55 order meets that minimum. Only one coupon can be used per order.
    check_turn: ["missing 'can use'", "missing '$55.00'", "refs ['S-07', 'S-08'] != ['S-07']"]
```

The real model **remembered correctly**: turn 2 used the correction ($55 ships free) and turn 3 applied SAVE10 to the $55 order. Yet `check_turn()` flags every turn. Each problem is the *oracle* being too strict: the model cited extra, relevant rules (S-03 for express, S-08 for one coupon) and said the right thing in its own words ("qualifies for free standard shipping", not "ships free"; "$55", not "$55.00"). For a real model, check that the expected rule IDs are *included* (a subset) rather than equal, and check meaning with Tuesday's **Semantic Assertions** or **LLM-as-Judge** rather than exact phrases. Lecture 10's Your Turn 4 asks you to make that change and see which problems remain.

Some teams also use one LLM to *play the user*, generating follow-ups automatically. It's useful for exploring, but the conversations it produces vary, and you still need fixed, reviewed conversations for the regression suite.

### 11. Designing a small conversation suite

For Project 3's minimum (two conversations of 3-4 turns), choose conversations that cover the most likely and most harmful failures, and give each a clear purpose. A good starter set for any policy assistant:

1. **Follow-up on an earlier fact:** a question with a number, then a follow-up that changes or reuses it ("And for hotels?" in the Expense Policy Assistant).
2. **Correction:** a stated value, then "Sorry, I meant...", then a question that depends on the corrected value.
3. **Interruption and recovery:** an out-of-scope request in the middle, then a context-dependent follow-up.
4. **Topic switch and return:** two topics, then back to the first, by reference only.
5. **Long conversation:** more turns than the window, with the key fact at turn 1 (**Context-Window Limits**).

For each conversation, write down: its purpose, the turn that depends on context, what the right answer at that turn proves, and what the no-history control should show. Then write it as data and run the control first. If the control passes, the conversation needs rewriting before it's worth running.

Finally, make each conversation traceable. Project 3's engineering practices ask every test or evaluation case to list the requirement IDs it covers. A conversation's purpose line is the natural place: `"purpose": "correction replaces the earlier value. Covers: LLM-7, AST-4"`. When a requirement changes (say the window grows from 6 turns to 10), a search for its ID finds every conversation that needs reviewing.

### 12. Common mistakes and how to spot them

- **Follow-ups that repeat the context.** Symptom: the no-history control passes. Fix: rewrite the turn so it can only be answered from earlier turns.
- **Shared state between tests.** Symptom: a test passes alone but fails in the suite, or the reverse. Fix: a fresh service (or a fresh conversation) per test.
- **Checking only the last turn.** Symptom: an early mistake goes unnoticed until it causes a confusing late failure. Fix: expectations for every turn.
- **Checking that the answer sounds right, not that it used the context.** Symptom: "can use" passes even when the amount was the old one. Fix: check the context-dependent detail ("$55.00").
- **Stand-in oracles on a real model.** Symptom: every real-model turn "fails" although the answers are right, as with CV-04 in Section 10. Fix: subset checks for rule IDs, normalised amounts and meaning-based checks.
- **No stated purpose.** Symptom: conversations that are three unrelated questions. Fix: one behaviour per conversation, written down.
- **Judging real-model conversations on one run.** Symptom: flaky failures that disappear on rerun. Fix: repeat, report per-turn pass rates, keep transcripts.
- **Saving only the failing turn.** Symptom: nobody can tell why turn 3 failed. Fix: store the whole transcript with the conversation ID.

## Practice Exercises

**Exercise 1: Predict the control (easy).** Before running anything, read the turns of CV-01 to CV-04 and predict which turns would fail without history. Then run `python l10_turn_details_extra.py --no-history` and compare. For any prediction you got wrong, explain why.

**Exercise 2: Make CV-02 and CV-03 real (easy).** Don't edit the starter file: copy `conversations/conversations_v1.json` to `conversations/conversations_mine.json` and set `FILE` in `l10_turn_details_extra.py` to the copy (`test_l10_multi_turn_extra.py` follows it). In the copy, rewrite the third turn of CV-02 to "Back to the coupon then." with facts `["can't", "$40.00"]`, and rewrite the third turn of CV-03 so it depends on the $50 from turn 1. Rerun both the normal run and the control, then the PyTest file, until `test_conversation_needs_its_history` passes for all four.

*Hint: a turn like "And what if I remove $1 of items?" can't be answered by the stand-in; choose a follow-up it can answer from the earlier amount.*

**Exercise 3: A contradiction conversation (medium).** Add CV-05 to your copy of the file with this purpose: "the user contradicts an earlier statement; the latest value wins in every later turn". Four turns: state $45, ask about shipping, state "Actually, my order is $70", then ask about SAVE10. Include the context-dependent fact in the last turn's expectations and confirm the control fails.

**Exercise 4: Conversations from an AI tool, reviewed (medium, AI tool).** Work in pairs for this exercise: one person drives (types), the other navigates (reviews and checks), and you swap halfway.

1. **Prompt:** Give your AI tool the `store_policy.md` rules and the JSON format from Section 5:

   ```text
   Write 3 multi-turn test conversations for a shop help assistant in this JSON format.
   Each must have a purpose, 3-4 turns, and at least one turn that can only be answered
   using an earlier turn. Expected facts must come from these policy rules only.
   ```
2. **Review:** The navigator checks every expected fact and rule ID against the policy, and marks any turn that could be answered without history.
3. **Run:** Add the conversations to your copy of the file (never the starter file) and run both the normal run and the no-history control with `l10_turn_details_extra.py`.
4. **Record:** Note how many of the AI's "context-dependent" turns actually failed the control, and any invented facts or rule IDs.

**Exercise 5: Two conversations for Project 3 (harder).** Write the two LLM-7 conversations for the Expense Policy Assistant (3-4 turns each): one with a follow-up such as "And for hotels?", and one with a correction. Write them as data, write a runner (or adapt `l10_turn_details_extra.py` to your `call_model()` in replay mode), and include the no-history control. Record each conversation's purpose and which turn proves context retention.

## Knowledge Check

**1. Why can an assistant pass every single-question test and still fail in conversation?**

<details><summary>Answer</summary>

Single-question tests never check follow-ups, references, corrections or recovery after an interruption, all of which depend on earlier turns. Defects in how history is used only appear across turns.
</details>

**2. Name four multi-turn behaviours worth testing.**

<details><summary>Answer</summary>

Any four of: follow-ups (ellipsis), references ("it", "that order"), topic switch and return, interruption and recovery, corrections, contradictions between turns, clarification, long conversations, several users at once.
</details>

**3. What is the no-history control, and what does it prove?**

<details><summary>Answer</summary>

Running the same conversation with each turn sent without earlier turns. If the conversation still passes, no turn depends on context, so the test doesn't check memory. A good conversation test fails the control.
</details>

**4. CV-02 and CV-03 passed both with and without history. What should you do?**

<details><summary>Answer</summary>

Rewrite their follow-up turns so they can only be answered using earlier turns (for example "Back to the coupon then."), and rerun the control until it fails.
</details>

**5. Why does each conversation test get a fresh `ChatService`?**

<details><summary>Answer</summary>

So no history leaks between tests. With a shared service, results could depend on test order.
</details>

**6. Why does CV-04's last turn check "$55.00" and not just "can use"?**

<details><summary>Answer</summary>

To prove the correction was used. "Can use" could be right for the wrong reason; the amount shows the answer is based on the corrected value.
</details>

**7. Each turn of a 4-turn conversation passes 95% of the time, independently. How often does the whole conversation pass?**

<details><summary>Answer</summary>

0.95 to the power 4, about 0.81: roughly one run in five fails somewhere.
</details>

**8. Why store the whole transcript of a failing conversation run?**

<details><summary>Answer</summary>

Because a failure at a later turn is often caused earlier (a misread correction, a lost fact). Only the full transcript shows where the conversation went wrong.
</details>

**9. On the real model, `check_turn()` flagged every turn of CV-04. Did the model's memory fail?**

<details><summary>Answer</summary>

No. It used the $55 correction at turns 2 and 3. The failures came from the oracle: exact rule-ID equality (the model cited extra relevant rules) and exact phrases ("ships free", "$55.00"). Fix the check, not the model.
</details>

## Glossary

- **Turn:** one user message and the assistant's reply.
- **Multi-turn conversation test:** a test that plays several turns in order and checks each reply, where replies may depend on earlier turns.
- **Conversation ID:** an identifier that links turns into one conversation.
- **History:** the earlier turns sent to the model with a new question.
- **Follow-up (ellipsis):** a question that leaves out information given earlier, such as "And if it's $60?".
- **Reference resolution:** working out what "it" or "that order" refers to.
- **Correction:** a turn that replaces an earlier value.
- **No-history control:** running a conversation with each turn sent alone, to check the test really depends on context.
- **Transcript:** the full record of a conversation's turns and replies.
- **Per-turn pass rate:** for repeated runs, how often each turn passes.

## Summary

- Conversations have state: order matters, failures can be delayed and the history is part of the input.
- ShopHelp's `ChatService` links turns with a conversation ID and sends the last 6 turns with each question; the stand-in `ChatModel` uses only what it's sent, so it really forgets when context is missing.
- Test follow-ups, references, topic switches, interruptions, corrections, contradictions, clarification, long conversations and several users; give each conversation a purpose.
- Keep conversations as data with per-turn expectations, and check the context-dependent detail, not just a plausible answer.
- Always run the **no-history control**: CV-02 and CV-03 passed without history, so they didn't test memory until rewritten.
- With real models, per-turn variation compounds (0.95 per turn gives 0.81 for four turns): repeat conversations, report per-turn pass rates and keep transcripts.
- On Lecture 10's real-model run, CV-04's correction was handled correctly, but `check_turn()` flagged every turn for extra rule IDs and different wording: loosen stand-in oracles before judging a real model.

## Additional Resources

- [Anthropic: Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): evaluating multi-step interactions, transcripts and repeated trials.
- [Zheng et al. (2023): Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685): MT-Bench, a benchmark built from two-turn conversations, and why follow-up turns are harder.
- [pytest: How to parametrize fixtures and test functions](https://docs.pytest.org/en/stable/how-to/parametrize.html): the `parametrize` and `ids` features used for one test per conversation.
