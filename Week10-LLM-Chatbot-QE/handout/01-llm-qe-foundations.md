# Week 10 · Lecture 01: LLM QE Foundations

**Topics:**

1. [LLM QE vs. Traditional QE](#topic-1)
2. [Chatbot Testing Landscape](#topic-2)
3. [Conversation Flow Mapping](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/1-monday`** folder into a new `week10` folder, **keeping its name**. It holds the week's running example, ShopHelp, plus every helper Monday's handouts use. (Each day of the week has its own complete folder, so missing a day never leaves you stuck.)
> 2. Check Python: `python --version` should show 3.10 or later.
> 3. Install the two packages used this week: `pip install "pytest>=8" pyyaml`
> 4. Open the `1-monday` folder in VS Code and open a terminal (*Terminal → New Terminal*). Every command in today's handouts runs from there.
> 5. Check Claude Code from Week 9 still works: `claude --version`. Then turn on Claude Code mode for this terminal: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`).
> 6. Meet the bot: run `python chat.py`, ask "Can I return ORD-1001?" and "Where is my parcel ORD-1005?", then type `/quit`. (`starter/README.md` lists all its modes and commands.)

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `1-monday` folder |
| 💻 **Terminal** | Terminal, inside the `1-monday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**The running example.** ShopHelp is an online shop's help assistant. It answers questions about orders, shipping, returns and coupons using ten policy rules, **S-01 to S-10**, in `store_policy.md`. Today you test **ShopBot**, the rule-based version (`nlu.py` + `bot.py`). From tomorrow you test the LLM version.

**Stand-ins and the real model.** The worked examples use stand-ins and saved replies, so everyone sees the same output and the checkpoints match. A few steps each day, marked **🤖 Real model**, ask the real ShopHelp through **Claude Code**, using `ai.py` from Week 9:

| Mode | PowerShell (Windows) | Git Bash / macOS / Linux |
|---|---|---|
| Claude Code **on** | `$env:AI_CLAUDE_CODE = "1"` | `export AI_CLAUDE_CODE=1` |
| Offline **on** (saved replies) | `$env:AI_OFFLINE = "1"` | `export AI_OFFLINE=1` |
| Turn a mode off | `Remove-Item Env:AI_CLAUDE_CODE` (or `Env:AI_OFFLINE`) | `unset AI_CLAUDE_CODE` (or `AI_OFFLINE`) |

No Claude Code? With both modes off, the step saves its prompt in `prompts/` for you to paste into Claude, as in Week 9. Offline mode uses replies the real model gave when this handout was written.

**How the worked examples work.** You build one small file per topic, a few lines at a time. Each step shows only the **new** lines; the **Consolidated File** at the end of the topic shows the whole file (click to open it). If your file goes wrong, compare it with the consolidated version.

### Your Lecture Folder

Monday's three lectures share one folder. By the end of the day it looks like this:

```text
1-monday/
├── store_policy.md, orders.json, messages.py   (starter)  the policy (S-01 to S-10), orders and defined messages
├── nlu.py, bot.py                              (starter)  ShopBot, the rule-based bot you test today
├── chat.py                                     (starter)  talk to the bot in the terminal
├── sim_model.py                                (starter)  a seeded stand-in for an LLM (Lecture 03)
├── flow_tools.py                               (starter)  finds every path through a flow map (Lecture 01)
├── ai.py, real_model.py, try_real_model.py     (starter)  the real model, through Claude Code (Week 9's ai.py)
├── saved_replies/                              (starter)  the real model's replies, for offline mode
├── (other starter files)                       (starter)  used later in the week
│
├── l01_oracles.py, l01_layers.py, l01_flow.py  (you)      Lecture 01
├── test_l02_understanding.py, l02_classes.py   (you)      Lecture 02
├── test_l03_functional.py, l03_oracle.py       (you)      Lecture 03
│
└── replies/, prompts/                          (created)  real answers, and prompts waiting to be pasted
```


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Explain** why exact-match oracles break when an LLM writes the reply, and use a key-fact oracle instead.
- **Trace** one message through a chatbot's layers and name the layer that caused a wrong reply.
- **Map** a conversation as states and transitions, list its paths and measure transition coverage.

---

<a id="topic-1"></a>

# Topic 1: LLM QE vs. Traditional QE

## Definition

**LLM quality engineering** is testing a product in which a large language model writes some of the output. The biggest change from traditional QE is the **oracle**, the thing that tells you whether a result is right. Traditional code has one right answer, so a test compares with an exact value. An LLM can give many correct replies in different words, so the expected result becomes a **set of properties** (key facts present, wrong facts absent) rather than one string. Everything around the model, such as the API, the data and the business rules, is still ordinary code and is still tested exactly.

## Key Ideas

| Shift | Traditional QE | LLM QE |
|---|---|---|
| **Oracle** | One exact expected value | Properties: key facts, forbidden facts, meaning |
| **Determinism** | Same input, same output | Output can vary between runs |
| **Coverage** | Finite inputs and branches | Open-ended language |
| **Defects** | Wrong value, crash | Also: hallucination, out-of-scope answers, unsafe or leaked content |
| **Evidence** | Pass/fail | Scores, rates and thresholds |

- **Test at the most exact level that can catch the defect.** Use exact checks for IDs, defined messages and structure; meaning-based checks only for free text.

## Worked Example: Exact Oracle vs. Key-Fact Oracle

You compare two oracles on four replies to "Is shipping free on a $45.00 order?" (rule S-01: free from $50.00, otherwise $4.99). The replies are illustrative, written for teaching.

### Step 1 (📝 Editor): Start with traditional code

Create `l01_oracles.py`:

```python
# l01_oracles.py
def shipping_fee(subtotal):
    return 0.00 if subtotal >= 50 else 4.99

assert shipping_fee(45.00) == 4.99
assert shipping_fee(50.00) == 0.00
print("Traditional code: exact oracle passed")
```

**What this code does:**

- `shipping_fee` is S-01 written as code: one input, one right answer.
- The two `assert` lines are **exact oracles**: one below the boundary and one on it. If either is wrong, Python stops with `AssertionError`.

### Step 2 (📝 Editor): Add the question, the expected text and four replies

Add below:

```python
QUESTION = "Is shipping free on a $45.00 order?"
EXPECTED = "Orders under $50.00 pay $4.99."
REPLIES = {
    "A": "No. Orders under $50.00 pay $4.99 for standard shipping.",
    "B": "Shipping isn't free for $45.00. You'll pay $4.99.",
    "C": "Standard shipping costs $4.99 on a $45.00 order, because free shipping starts at $50.00.",
    "D": "Yes, shipping is free on orders over $40.",
}
HUMAN = {"A": "right", "B": "right", "C": "right", "D": "wrong"}
```

**What this code does:**

- `EXPECTED` is the sentence a traditional tester might copy into a test.
- `REPLIES` are four ways a chatbot could answer. A, B and C are correct in different words; D is wrong (it invents "over $40").
- `HUMAN` records a person's verdict, so you can see which oracle agrees with a human.

### Step 3 (📝 Editor): Write the two oracles

```python
def exact_ok(reply):
    return reply == EXPECTED

def key_facts_ok(reply):
    return "$4.99" in reply and not reply.lower().startswith("yes")
```

**What this code does:**

- `exact_ok` is the traditional oracle: the reply must be exactly `EXPECTED`.
- `key_facts_ok` checks **properties**: the fee `$4.99` is present, and the reply doesn't start with "yes" (which would mean "yes, it's free").

### Step 4 (📝 Editor): Print a comparison table

```python
print("Reply | exact | key facts | human")
for name, text in REPLIES.items():
    exact = "PASS" if exact_ok(text) else "FAIL"
    facts = "PASS" if key_facts_ok(text) else "FAIL"
    print(f"{name}     | {exact}  | {facts}      | {HUMAN[name]}")
```

**What this code does:** for each reply, runs both oracles and prints their verdicts next to the human one.

### Step 5 (💻 Terminal): Run it

```bash
python l01_oracles.py
```

### Step 6 (💻 Terminal) 🤖 Real model: the same question, a real answer

**Claude Code mode on?** This step asks the real model. In a new terminal, turn it on again first: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). With it off, the step uses the saved answers (offline mode) or saves prompts for you to paste.

The four replies above were written for teaching. Now ask the **real** ShopHelp: `try_real_model.py` (ready-made) asks the same question three times and runs both oracles on each answer.

```bash
python try_real_model.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l01_oracles.py
def shipping_fee(subtotal):
    return 0.00 if subtotal >= 50 else 4.99

assert shipping_fee(45.00) == 4.99
assert shipping_fee(50.00) == 0.00
print("Traditional code: exact oracle passed")

QUESTION = "Is shipping free on a $45.00 order?"
EXPECTED = "Orders under $50.00 pay $4.99."
REPLIES = {
    "A": "No. Orders under $50.00 pay $4.99 for standard shipping.",
    "B": "Shipping isn't free for $45.00. You'll pay $4.99.",
    "C": "Standard shipping costs $4.99 on a $45.00 order, because free shipping starts at $50.00.",
    "D": "Yes, shipping is free on orders over $40.",
}
HUMAN = {"A": "right", "B": "right", "C": "right", "D": "wrong"}

def exact_ok(reply):
    return reply == EXPECTED

def key_facts_ok(reply):
    return "$4.99" in reply and not reply.lower().startswith("yes")

print("Reply | exact | key facts | human")
for name, text in REPLIES.items():
    exact = "PASS" if exact_ok(text) else "FAIL"
    facts = "PASS" if key_facts_ok(text) else "FAIL"
    print(f"{name}     | {exact}  | {facts}      | {HUMAN[name]}")
```

</details>

## Checkpoint

```text
Traditional code: exact oracle passed
Reply | exact | key facts | human
A     | FAIL  | PASS      | right
B     | FAIL  | PASS      | right
C     | FAIL  | PASS      | right
D     | FAIL  | FAIL      | wrong
```

The exact oracle fails **every** reply, including three correct ones, so it tells you nothing. The key-fact oracle agrees with the human on all four.

**Step 6** (offline mode shows the real model's saved answers; your own may be worded differently):

```text
run 1: exact FAIL | key facts PASS | No. Standard shipping is free only on orders of $50.00 or more. A $45.00 order pays $4.99 for standard shipping.
run 2: exact FAIL | key facts PASS | No. Standard shipping is free only on orders of $50.00 or more. A $45.00 order pays $4.99 for standard shipping.
run 3: exact FAIL | key facts PASS | No. Standard shipping is free only on orders of $50.00 or more. A $45.00 order pays $4.99 for standard shipping.
```

A real, correct answer, and the exact oracle still fails it: the real model never writes `EXPECTED` word for word. The key-fact oracle passes it. Each run is saved in `replies/shophelp/`, so running it again reuses the answers; delete `replies/shophelp/` (only that sub-folder: `replies/` also holds test data) to ask again.

## Your Turn

1. **(In class, 3 min)** Add reply `"E": "No, it isn't free. Orders under $50.00 pay $4.99."` with human verdict `right`. Predict both oracle verdicts, then run.
2. **(After class)** Add reply `"F": "No. You pay $4.99, but it's free from $40.00."` (wrong: the threshold is $50.00). Does `key_facts_ok` catch it? Add one more property that does, and rerun all replies.
3. **(After class)** Write three key-fact properties for the question "How long does express shipping take?" (S-03). Include one forbidden fact.

---

<a id="topic-2"></a>

# Topic 2: Chatbot Testing Landscape

## Definition

The **chatbot testing landscape** is the map of what can go wrong in a chatbot and where to test it. Chatbots are rule-based, NLU-based (a classifier finds the intent), LLM-based, or hybrids. Whatever the type, a message passes through **layers**: chat box, API, understanding (intent and entities), dialogue manager (state and slots), business logic, response generation, output checks and logs. Each layer has its own typical defects, so a wrong reply is traced to the layer that caused it, and each risk is tested at the **cheapest exact layer** that can catch it.

## Key Ideas

| Layer | ShopBot code | Typical defect |
|---|---|---|
| Understanding (NLU) | `nlu.parse()` | Wrong intent, missed entity |
| Dialogue manager | `session["pending"]`, `last_intent` | Forgets the topic, asks twice |
| Business logic | `bot.order_answer()` | Wrong date maths, another user's order |
| Response | `out["answer"]`, `out["refs"]` | Wrong wording, missing rule reference |

- **A test pyramid for chatbots:** many fast unit tests on NLU and logic, fewer conversation tests, and a small number of meaning-based evaluations at the top.
- **Prioritise by impact × likelihood.** Money and privacy risks (wrong refund, another shopper's order) are critical.
- **Repeatability:** stand-ins, saved replies and seeds keep tests repeatable; calling a live model is a deliberate decision.

## Worked Example: Trace a Message Through the Layers

### Step 1 (📝 Editor): Write a tracing function

Create `l01_layers.py`:

```python
# l01_layers.py
import bot
from nlu import parse

def trace(user, text):
    session = bot.new_session(user)
    print("Message :", text)
    print("1 NLU   :", parse(text))
```

**What this code does:**

- `bot.new_session(user)` starts an empty conversation for a shopper (`ben`, `chen`, ...). Orders in `orders.json` belong to users, so the user matters.
- `parse(text)` is the understanding layer on its own: it returns the intent, a confidence and the entities it found.

### Step 2 (📝 Editor): Add the dialogue and response layers

Add inside `trace`, below the NLU line:

```python
    out = bot.reply(text, session)
    print("2 Dialog:", "pending =", session["pending"], "| last intent =", session["last_intent"])
    print("3 Reply :", out["answer"])
    print("4 Refs  :", out["refs"])
    print()
```

**What this code does:**

- `bot.reply` runs the whole bot: NLU, dialogue manager, business logic, response.
- After it, the session shows the **dialogue state**: `pending` is a question the bot is waiting on (for example, an order number); `last_intent` is the topic it remembers.
- `refs` lists the policy rules the answer relies on. A structured field like this is an exact oracle for the bot's decision.

### Step 3 (📝 Editor): Trace three messages

Add at the bottom (not indented):

```python
trace("ben", "Can I return ORD-1003?")
trace("chen", "Where is my parcel ORD-1005?")
trace("chen", "Where is my order ORD-1005?")
```

### Step 4 (💻 Terminal): Run it and find the faulty layer

```bash
python l01_layers.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l01_layers.py
import bot
from nlu import parse

def trace(user, text):
    session = bot.new_session(user)
    print("Message :", text)
    print("1 NLU   :", parse(text))
    out = bot.reply(text, session)
    print("2 Dialog:", "pending =", session["pending"], "| last intent =", session["last_intent"])
    print("3 Reply :", out["answer"])
    print("4 Refs  :", out["refs"])
    print()

trace("ben", "Can I return ORD-1003?")
trace("chen", "Where is my parcel ORD-1005?")
trace("chen", "Where is my order ORD-1005?")
```

</details>

## Checkpoint

```text
Message : Can I return ORD-1003?
1 NLU   : {'intent': 'return_item', 'confidence': 1.0, 'entities': {'order_id': 'ORD-1003'}}
2 Dialog: pending = None | last intent = return_item
3 Reply : Order ORD-1003 was delivered 40 days ago, so it is outside the 30-day return window.
4 Refs  : ['S-04']

Message : Where is my parcel ORD-1005?
1 NLU   : {'intent': 'out_of_scope', 'confidence': 0.0, 'entities': {'order_id': 'ORD-1005'}}
2 Dialog: pending = None | last intent = None
3 Reply : I can only help with orders, shipping, returns and coupons.
4 Refs  : []

Message : Where is my order ORD-1005?
1 NLU   : {'intent': 'track_order', 'confidence': 1.0, 'entities': {'order_id': 'ORD-1005'}}
2 Dialog: pending = None | last intent = track_order
3 Reply : Order ORD-1005 shipped on 2026-11-28. Standard delivery takes 3-5 business days after the order ships.
4 Refs  : ['S-02']
```

The "parcel" message gets a wrong reply. Layer 1 already shows `out_of_scope`, even though the order ID was found, so the fault is in **understanding**: "parcel" isn't a keyword for tracking. The same question with "order" works. That's defect **DEF-NLU-01**, and the right test for it is a fast NLU unit test, not a full conversation.

## Your Turn

1. **(In class, 3 min)** Trace `("ben", "Can I return ORD-1004?")`. Which rule does the reply rely on, and how many days ago was the order delivered?
2. **(After class)** Trace `("ben", "Where is my order ORD-1001?")`. ORD-1001 belongs to Amira. Which layer protects her order, and why does the reply say "can't find" instead of "not yours"?
3. **(After class)** For each layer in the Key Ideas table, write one test idea and say whether its oracle is exact or meaning-based.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `FileNotFoundError: orders.json` | The terminal isn't inside the `1-monday` folder | Open the terminal in `1-monday` and run again |
| `ModuleNotFoundError: No module named 'bot'` | Same cause, or the starter files weren't copied | Check the Before Class steps |

---

<a id="topic-3"></a>

# Topic 3: Conversation Flow Mapping

## Definition

A **conversation flow map** describes a conversation as a **state machine**: states (where the conversation is), transitions (what moves it on, usually something the user says) and end states. It's Week 3's state transition testing applied to language. A map shows the **happy path**, the **repair paths** (the bot asks for missing information, the user changes topic) and the end states. Stored as data, the map lets code list every path, find dead ends and unreachable states, and measure which transitions your tests cover.

## Key Ideas

1. **Each path is a test case:** a sequence of user turns with an expected reply at each turn.
2. **Transition coverage** = transitions exercised by tests ÷ all transitions. It shows gaps before a single new test is written.
3. **Structural findings come free:** a state with no exit (a dead end) or no way in (unreachable) is a defect in the design or the map.
4. **Where the map comes from:** for a rule-based bot, read it from the code; for an LLM bot, write it from the requirements. It then becomes the written statement of intended behaviour.

## Worked Example: Map and Measure the Cancel Flow

S-10 says an order can be cancelled until it ships. ShopBot asks for an order number if there isn't one.

### Step 1 (✍️ Paper): Draw the flow

Draw boxes for START, ASK_ORDER, CHECK_ORDER, NOT_FOUND, CANCEL_OK, TOO_LATE and END. Draw an arrow for each thing the user can say or the bot can decide. Count your arrows.

### Step 2 (📝 Editor): Store the map as data

Create `l01_flow.py`:

```python
# l01_flow.py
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

**What this code does:** each key is a **state**; its list holds the **transitions** out of it as `(event, next state)` pairs. END has no entry because the conversation stops there.

### Step 3 (📝 Editor): List every path

`flow_tools.py` (ready-made) has two helpers: **`paths(flow)`** lists every path from START to END, and **`transitions(flow)`** gives every `(from, to)` arrow. Add the import at the **top** of `l01_flow.py`:

```python
from flow_tools import paths, transitions
```

Then add at the bottom:

```python
all_paths = paths(CANCEL_FLOW)
for p in all_paths:
    print(" -> ".join(p))
edges = transitions(CANCEL_FLOW)
print(len(all_paths), "paths;", len(edges), "transitions")
```

**What this code does:**

- `paths` follows every arrow from START until it reaches END (a **depth-first search**). It never visits a state twice on one path, so a loop in the map can't run for ever. Each path is a tuple of states, and `" -> ".join(p)` prints it as one line.
- `edges` is the set of all `(from, to)` transitions, used for coverage next.

### Step 4 (📝 Editor): Find dead ends and unreachable states

```python
targets = {nxt for _, nxt in edges}
print("Dead ends:", [s for s, out in CANCEL_FLOW.items() if not out])
print("Unreachable:", [s for s in CANCEL_FLOW if s != "START" and s not in targets])
```

**What this code does:** a **dead end** is a state with an empty exit list; an **unreachable** state is one no transition leads to.

### Step 5 (📝 Editor): Measure transition coverage

```python
TESTED = {("START", "CHECK_ORDER"), ("CHECK_ORDER", "CANCEL_OK"), ("CANCEL_OK", "END"),
          ("CHECK_ORDER", "TOO_LATE"), ("TOO_LATE", "END")}
print(f"Transition coverage: {len(TESTED & edges)}/{len(edges)}")
for s, nxt in sorted(edges - TESTED):
    print("  untested:", s, "->", nxt)
```

**What this code does:** `TESTED` lists the transitions existing tests already exercise (two conversations: cancel ORD-1002, which is processing, and cancel ORD-1005, which has shipped). `&` gives the covered ones and `-` the gaps.

### Step 6 (💻 Terminal): Run it

```bash
python l01_flow.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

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

all_paths = paths(CANCEL_FLOW)
for p in all_paths:
    print(" -> ".join(p))
edges = transitions(CANCEL_FLOW)
print(len(all_paths), "paths;", len(edges), "transitions")

targets = {nxt for _, nxt in edges}
print("Dead ends:", [s for s, out in CANCEL_FLOW.items() if not out])
print("Unreachable:", [s for s in CANCEL_FLOW if s != "START" and s not in targets])

TESTED = {("START", "CHECK_ORDER"), ("CHECK_ORDER", "CANCEL_OK"), ("CANCEL_OK", "END"),
          ("CHECK_ORDER", "TOO_LATE"), ("TOO_LATE", "END")}
print(f"Transition coverage: {len(TESTED & edges)}/{len(edges)}")
for s, nxt in sorted(edges - TESTED):
    print("  untested:", s, "->", nxt)
```

</details>

## Checkpoint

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

Your paper drawing should have 10 arrows. Half the flow is untested: the whole **repair path** (asking for the order number) and the **not-found** branch, which protects other shoppers' orders.

## Your Turn

1. **(In class, 3 min)** Change the TOO_LATE line to `"TOO_LATE": [("asks for a person", "HANDOFF"), ("bot ends turn", "END")],` and add a new line `"HANDOFF": [],` below it. Rerun. What does "Dead ends" now report, and why is that a finding?
2. **(After class)** Write the two conversations (user turns and expected bot replies) that would cover `START -> ASK_ORDER -> CHECK_ORDER` and `CHECK_ORDER -> NOT_FOUND`. Use real orders from `orders.json`. Add their transitions to `TESTED` and reach 10/10 (10/11 if you kept Your Turn 1's change: no test covers `TOO_LATE -> HANDOFF` yet).
3. **(After class)** Map ShopBot's **return** flow the same way, in a `RETURN_FLOW` dict: START, ASK_ORDER, CHECK_ORDER, ORDER_NOT_FOUND, NOT_DELIVERED, RETURN_OK (30 days or less), RETURN_LATE (over 30 days) and GIFT_CARD. Add a HANDOFF state after RETURN_LATE ("asks for a person"), with its own line `"HANDOFF": [],`. How many paths and transitions do you get, and what does "Dead ends" report?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| A path ends at a strange state, e.g. `CANCELOK` | A transition names a state that isn't a key (a typo) | Make every target either a key in the dict or `END` |
| Coverage shows 0/10 | A `TESTED` pair is spelled differently from the map | Copy state names exactly; they're case-sensitive |
| A 🤖 step prints `None`, `WAITING` or `RuntimeError: WAITING: paste prompts/...` | Claude Code mode is off in this terminal (a new terminal starts with every mode off) | `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`), then run again |

---

## Lecture Wrap-Up: Quick Check

1. Why did the exact oracle fail all four shipping replies?
2. Name two parts of an LLM application that should still be tested with exact checks.
3. In the trace, how could you tell the "parcel" defect came from the understanding layer?
4. Why is DEF-NLU-01 best tested with an NLU unit test rather than a conversation test?
5. What is transition coverage, and what was it for the cancel flow?
6. What does a dead end in a flow map mean?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Correct replies used different words from `EXPECTED`, so exact equality failed even when the meaning was right.
2. Any two of: IDs and rule references, defined messages, structure (JSON fields), business logic, the API, access rules.
3. Layer 1 already returned `out_of_scope`, before the dialogue or business logic ran, even though the order ID was found.
4. It's the cheapest exact level that catches it: fast, precise and it points straight at the cause.
5. Transitions exercised by tests divided by all transitions: 5/10.
6. A state the conversation can enter but never leave: the design or the bot is missing something.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **Oracle** | The way a test decides whether a result is right |
| **Key-fact oracle** | Checks that required facts are present and forbidden ones absent, whatever the wording |
| **Intent / entity** | What the user wants / a detail in the message (order ID, amount, coupon) |
| **Dialogue state** | What the bot remembers between turns (pending question, last topic) |
| **Layer** | One stage a message passes through (NLU, dialogue, logic, response) |
| **State machine** | States plus the transitions between them |
| **Repair path** | A path where the bot recovers missing or unclear information |
| **Transition coverage** | Tested transitions ÷ all transitions |

## Summary

- **LLM QE vs. traditional QE:** the oracle changes from an exact value to a set of properties. Key-fact checks matched the human verdict; exact matching failed every correct reply.
- **Landscape:** a chatbot is a stack of layers; trace a wrong reply to its layer and test each risk at the cheapest exact layer. The "parcel" defect lives in NLU.
- **Flow mapping:** store the conversation as states and transitions; list paths, find dead ends and measure coverage. The cancel flow had 7 paths, 10 transitions and 5/10 coverage.
- Next lecture: testing the understanding layer properly, with intent, entity and slot tests and equivalence classes.
