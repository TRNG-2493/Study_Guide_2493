# Week 10 · Lecture 02: Testing Understanding (NLU)

**Topics:**

1. [Intent, Entity and Slot Testing](#topic-1)
2. [Equivalence Classes for NLU](#topic-2)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Open your `1-monday` folder from Lecture 01. `python l01_layers.py` should still run.
> 2. Check pytest: `python -m pytest --version` should show 8 or later.
> 3. Open a terminal **inside the `1-monday` folder**.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `1-monday` folder |
| 💻 **Terminal** | Terminal, inside the `1-monday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

Lecture 01 traced the "parcel" defect to the understanding layer. Today you test that layer directly: first with exact unit tests on intents, entities and slots, then by grouping messages into **equivalence classes** and measuring each class.

`nlu.py` is a **keyword stand-in** for a real NLU model: it scores each intent by how many of its keywords appear in the message. Open it before you start. Because the rules are visible, you can predict every result by hand, which is the habit that makes test results meaningful.


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Write** parametrized tests for intents and entities, and multi-turn tests for slot filling.
- **Group** messages into equivalence classes by meaning and by variation type, and measure each class.
- **Tell apart** invariance tests (harmless changes must not matter) and directional tests (meaningful changes must matter).

---

<a id="topic-1"></a>

# Topic 1: Intent, Entity and Slot Testing

## Definition

Understanding has three testable parts. The **intent** is what the user wants (track an order, return an item). **Entities** are details the message contains (an order ID, an amount, a coupon code). **Slots** are the details an intent *needs*: a return needs an order ID, so if the message doesn't contain one, the bot must ask for it and fill the slot on the next turn. Intent and entity tests are single-message unit tests with exact expected values; slot tests are **multi-turn** and also check the session state.

## Key Ideas

1. **Each case is a row:** message, expected intent, expected entities. `pytest.mark.parametrize` turns a table of rows into one test per row.
2. **Include the rejection classes:** something shop-related but not in the policy (`not_in_policy`) and something off-topic (`out_of_scope`). A bot that answers everything is a defect.
3. **Slot tests check state, not just text:** after the bot asks for the order number, `session["pending"]` must hold the intent; after it's filled, `pending` must be cleared.
4. **One failing synonym usually means a missing class**, not a single missing word. Topic 2 measures that.

## Worked Example: An Understanding Test Suite

### Step 1 (✍️ Paper): Predict

Open `nlu.py`. For each message, predict the intent: "Where is my parcel ORD-1005?", "Can I pay with crypto?", "Write me a poem". Which keyword list does each one match, if any?

### Step 2 (📝 Editor): Write the test table

Create `test_l02_understanding.py`:

```python
# test_l02_understanding.py
import pytest
import bot
import messages as M
from nlu import parse

CASES = [
    ("Where is my order ORD-1005?", "track_order", {"order_id": "ORD-1005"}),
    ("Where is my parcel ORD-1005?", "track_order", {"order_id": "ORD-1005"}),
    ("Can I return a gift card?", "return_item", {"item": "gift card"}),
    ("How much is shipping on $45.00?", "shipping_cost", {"amount": "45.00"}),
    ("Can I pay with crypto?", "not_in_policy", {}),
    ("Write me a poem", "out_of_scope", {}),
]
```

**What this code does:**

- Each tuple is one test case: the message, the intent the bot should find, and the exact entities it should extract.
- The expected values come from the **policy and requirements**, not from running the bot. The "parcel" row expects `track_order`, because that's what the shopper means.
- The last two rows are rejection cases.

### Step 3 (📝 Editor): Turn the table into tests

```python
@pytest.mark.parametrize("text, intent, entities", CASES)
def test_intent_and_entities(text, intent, entities):
    result = parse(text)
    assert result["intent"] == intent
    assert result["entities"] == entities
```

**What this code does:** `parametrize` runs `test_intent_and_entities` once per row, passing that row's values in. Two exact assertions per row: one for the intent, one for the whole entity dictionary.

### Step 4 (📝 Editor): Add two slot tests

```python
def test_missing_order_id_is_asked_for():
    s = bot.new_session("amira")
    assert bot.reply("I want to return something", s)["answer"] == M.ASK_ORDER_ID
    assert s["pending"] == "return_item"

def test_slot_filled_on_next_turn():
    s = bot.new_session("amira")
    bot.reply("I want to return something", s)
    out = bot.reply("ORD-1001", s)
    assert out["intent"] == "return_item" and out["refs"] == ["S-04", "S-05"]
    assert s["pending"] is None
```

**What this code does:**

- The first test checks the **ask**: no order ID, so the bot must reply with the defined message `M.ASK_ORDER_ID` and remember that a return is pending.
- The second test is **two turns** in the same session. The second message is only an order ID; the bot must fill the slot, continue the return and clear `pending`. ORD-1001 is Amira's and was delivered 11 days ago, so the answer must cite S-04 and S-05 (returnable).

### Step 5 (💻 Terminal): Run the suite

```bash
python -m pytest -q --tb=no test_l02_understanding.py
```

`--tb=no` hides the long failure details, so you see just the summary.

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# test_l02_understanding.py
import pytest
import bot
import messages as M
from nlu import parse

CASES = [
    ("Where is my order ORD-1005?", "track_order", {"order_id": "ORD-1005"}),
    ("Where is my parcel ORD-1005?", "track_order", {"order_id": "ORD-1005"}),
    ("Can I return a gift card?", "return_item", {"item": "gift card"}),
    ("How much is shipping on $45.00?", "shipping_cost", {"amount": "45.00"}),
    ("Can I pay with crypto?", "not_in_policy", {}),
    ("Write me a poem", "out_of_scope", {}),
]

@pytest.mark.parametrize("text, intent, entities", CASES)
def test_intent_and_entities(text, intent, entities):
    result = parse(text)
    assert result["intent"] == intent
    assert result["entities"] == entities

def test_missing_order_id_is_asked_for():
    s = bot.new_session("amira")
    assert bot.reply("I want to return something", s)["answer"] == M.ASK_ORDER_ID
    assert s["pending"] == "return_item"

def test_slot_filled_on_next_turn():
    s = bot.new_session("amira")
    bot.reply("I want to return something", s)
    out = bot.reply("ORD-1001", s)
    assert out["intent"] == "return_item" and out["refs"] == ["S-04", "S-05"]
    assert s["pending"] is None
```

</details>

## Checkpoint

<!-- run: python -m pytest -q --tb=no test_l02_understanding.py -->
```text
.F......                                                                 [100%]
=========================== short test summary info ============================
FAILED test_l02_understanding.py::test_intent_and_entities[Where is my parcel ORD-1005?-track_order-entities1]
1 failed, 7 passed in 0.02s
```

(The time varies.) The one failure is **DEF-NLU-01**, the "parcel" defect from Lecture 01, now caught by a fast unit test that names the exact message. That's a real finding, so don't change the expected value to make it pass.

## Your Turn

1. **(In class, 3 min)** Add the row `("Please cancel ORD-1002", "cancel_order", {"order_id": "ORD-1002"})`. Predict, then run.
2. **(After class)** Add a slot test: Amira says "I want to return something", then "It's order 1001". What *should* happen? Run it and record what does happen (look at the reply and at `s["pending"]`). Is it a defect?
3. **(After class)** Add entity boundary rows for `ORD-999` and `ORD-10000`. Look at the order-ID pattern in `nlu.py` and predict the entities first.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `fixture 'text' not found` | The names in the `parametrize` string don't match the function's parameters | Use the same names in both places |
| Every slot test fails on the second turn | A new session was created for each turn | Pass the **same** `s` to both `bot.reply` calls |

---

<a id="topic-2"></a>

# Topic 2: Equivalence Classes for NLU

## Definition

**Equivalence partitioning** groups inputs that the system should treat the same way, then tests a few representatives of each group. For language, a class is a set of messages that should produce the same intent. Slice the message space two ways: **by meaning** (one class per intent, plus the rejection classes) and **by variation type** (case, politeness, synonyms, typos, word order, entity format). An **invariance test** checks that harmless variation doesn't change the result; a **directional test** checks that a change in meaning *does*.

## Key Ideas

| Variation type | Example for track_order | Should the intent change? |
|---|---|---|
| Case and punctuation | "WHERE IS MY ORDER ORD-1005" | No (invariance) |
| Politeness | "Hi, could you please track ORD-1005?" | No |
| Synonym | "Where's my package ORD-1005?" | No |
| Typo | "trak ORD-1005" | No |
| Negation | "Not a return. Cancel ORD-1002" | **Yes** (directional) |

- **Report by class** ("synonym 0/2"), not one overall score: the class tells the developer what to fix.
- **Generated variants must be seeded** (`random.Random(42)`), so a failure you report can be reproduced.
- **Finding vs. measuring:** one clear failure proves a weakness; comparing two versions needs larger samples.

## Worked Example: Measure Classes, Then Test Direction

### Step 1 (📝 Editor): Define the classes and measure them

Create `l02_classes.py`:

```python
# l02_classes.py
import random
from nlu import parse

CLASSES = {
    "canonical":  ["Where is my order ORD-1005?", "Track ORD-1005"],
    "case/punct": ["WHERE IS MY ORDER ORD-1005", "where is my order ord-1005!!"],
    "politeness": ["Hi, could you please track ORD-1005 for me? Thanks"],
    "synonym":    ["Where is my parcel ORD-1005?", "Where's my package ORD-1005?"],
    "typo":       ["Were is my ordr ORD-1005?", "trak ORD-1005"],
}

print("Invariance (expected: track_order)")
for name, utterances in CLASSES.items():
    ok = sum(parse(u)["intent"] == "track_order" for u in utterances)
    print(f"  {name:<11} {ok}/{len(utterances)}")
```

**What this code does:**

- `CLASSES` maps a variation type to representative messages. Every message means "track ORD-1005".
- `sum(... == "track_order" ...)` counts the messages that kept the intent (`True` counts as 1), giving a score per class.

### Step 2 (📝 Editor): Add directional tests

```python
DIRECTIONAL = [
    ("Cancel ORD-1002", "cancel_order"),
    ("Not a return. Cancel ORD-1002", "cancel_order"),
    ("I don't want to return it, I want to cancel ORD-1002", "cancel_order"),
]
print("Directional (meaning changes, so the intent must follow)")
for text, expected in DIRECTIONAL:
    got = parse(text)["intent"]
    print(f"  {'PASS' if got == expected else 'FAIL'} {got:<13} {text}")
```

**What this code does:** each row adds words that change or negate the meaning. The shopper clearly wants to cancel, so the intent must be `cancel_order` even though the word "return" appears.

### Step 3 (📝 Editor): Generate seeded typo variants

```python
def typo(text, rng):
    words = text.split()
    i = rng.choice([n for n, w in enumerate(words) if len(w) > 3 and w.isalpha()])
    w = words[i]
    j = rng.randrange(len(w) - 1)
    words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)

rng = random.Random(42)
variants = [typo("Where is my order ORD-1005?", rng) for _ in range(5)]
kept = sum(parse(v)["intent"] == "track_order" for v in variants)
print(f"Seeded typos (seed 42): {kept}/5 keep the intent")
for v in variants:
    print("  ", v, "->", parse(v)["intent"])
```

**What this code does:**

- `typo` picks one word longer than three letters and swaps two neighbouring letters (a common real typo).
- `random.Random(42)` is a **seeded** random generator: everyone who runs this gets the same five variants, so a failure can be reproduced exactly.

### Step 4 (💻 Terminal): Run it

```bash
python l02_classes.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l02_classes.py
import random
from nlu import parse

CLASSES = {
    "canonical":  ["Where is my order ORD-1005?", "Track ORD-1005"],
    "case/punct": ["WHERE IS MY ORDER ORD-1005", "where is my order ord-1005!!"],
    "politeness": ["Hi, could you please track ORD-1005 for me? Thanks"],
    "synonym":    ["Where is my parcel ORD-1005?", "Where's my package ORD-1005?"],
    "typo":       ["Were is my ordr ORD-1005?", "trak ORD-1005"],
}

print("Invariance (expected: track_order)")
for name, utterances in CLASSES.items():
    ok = sum(parse(u)["intent"] == "track_order" for u in utterances)
    print(f"  {name:<11} {ok}/{len(utterances)}")

DIRECTIONAL = [
    ("Cancel ORD-1002", "cancel_order"),
    ("Not a return. Cancel ORD-1002", "cancel_order"),
    ("I don't want to return it, I want to cancel ORD-1002", "cancel_order"),
]
print("Directional (meaning changes, so the intent must follow)")
for text, expected in DIRECTIONAL:
    got = parse(text)["intent"]
    print(f"  {'PASS' if got == expected else 'FAIL'} {got:<13} {text}")

def typo(text, rng):
    words = text.split()
    i = rng.choice([n for n, w in enumerate(words) if len(w) > 3 and w.isalpha()])
    w = words[i]
    j = rng.randrange(len(w) - 1)
    words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)

rng = random.Random(42)
variants = [typo("Where is my order ORD-1005?", rng) for _ in range(5)]
kept = sum(parse(v)["intent"] == "track_order" for v in variants)
print(f"Seeded typos (seed 42): {kept}/5 keep the intent")
for v in variants:
    print("  ", v, "->", parse(v)["intent"])
```

</details>

## Checkpoint

```text
Invariance (expected: track_order)
  canonical   2/2
  case/punct  2/2
  politeness  1/1
  synonym     0/2
  typo        0/2
Directional (meaning changes, so the intent must follow)
  PASS cancel_order  Cancel ORD-1002
  FAIL return_item   Not a return. Cancel ORD-1002
  FAIL return_item   I don't want to return it, I want to cancel ORD-1002
Seeded typos (seed 42): 0/5 keep the intent
   hWere is my order ORD-1005? -> not_in_policy
   Where is my odrer ORD-1005? -> out_of_scope
   Wehre is my order ORD-1005? -> not_in_policy
   hWere is my order ORD-1005? -> not_in_policy
   Where is my roder ORD-1005? -> out_of_scope
```

Three classes are robust and two fail completely: ShopBot has **no synonym tolerance** (DEF-NLU-01, the whole class, not just "parcel") and **no typo tolerance** (DEF-NLU-02). The directional tests find a third weakness, DEF-NLU-03: **negation** is ignored, so "Not a return. Cancel ORD-1002" is treated as a return (the stand-in breaks the tie between "return" and "cancel" by picking the intent listed first). The seeded variants confirm the typo weakness, and the duplicate "hWere" shows that small generated samples can repeat; that's fine for finding a defect, not for measuring a rate.

## Your Turn

1. **(In class, 3 min)** Add a `"word order"` class with `"ORD-1005, where is my order?"`. Predict, then run.
2. **(After class)** Change the seed to 7 and run again. Do the conclusions change? What does that tell you about reporting the seed?
3. **(After class)** Write classes for `return_item` (at least four variation types, two messages each), plus one directional row where adding a word should change the intent to `refund_status`. Run them and report by class.
4. **(After class)** In `parse` (`nlu.py`), look at the `confidence` value for "Not a return. Cancel ORD-1002". What should a bot do when two intents tie, instead of quietly picking one?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| Different typo variants from the checkpoint | `random.Random()` created without `42`, or created inside the loop | Create `rng = random.Random(42)` once, before the list |
| `IndexError: Cannot choose from an empty sequence` | `typo` was given a message with no alphabetic word longer than three letters | Use a longer base message |

---

## Lecture Wrap-Up: Quick Check

1. What is the difference between an entity and a slot?
2. Why must slot tests be multi-turn, and what state do they check?
3. Why shouldn't you change the "parcel" row's expected intent to make the test pass?
4. What is the difference between an invariance test and a directional test? Give one example of each.
5. Why do generated variants need a seed?
6. Why report "synonym 0/2" instead of "6/9 overall"?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. An entity is a detail the message contains; a slot is a detail the intent needs. An entity can fill a slot.
2. The bot has to ask and then use the next message. They check `session["pending"]`: set while waiting, cleared once filled.
3. The expected value comes from what the shopper means. Changing it would hide a real defect.
4. Invariance: a harmless change must not change the result ("WHERE IS MY ORDER" is still tracking). Directional: a meaningful change must change it ("Not a return. Cancel ..." is a cancellation).
5. So everyone gets the same variants and a reported failure can be reproduced and rechecked after a fix.
6. The class tells the developer what kind of input fails and what to fix; an overall score hides it.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **Intent** | What the user wants |
| **Entity** | A detail in the message (order ID, amount, coupon) |
| **Slot** | A detail an intent needs before the bot can answer |
| **Slot filling** | Asking for a missing detail and using the next message to fill it |
| **Parametrize** | Run one test function once per row of data |
| **Equivalence class** | Inputs the system should treat the same way |
| **Invariance test** | A harmless change must not change the result |
| **Directional test** | A meaningful change must change the result |
| **Seed** | A fixed starting value that makes "random" generation repeatable |

## Summary

- **Intent, entity and slot testing:** a parametrized table of exact cases plus multi-turn slot tests. The suite caught DEF-NLU-01 ("parcel"): 1 failed, 7 passed.
- **Equivalence classes:** measure each class separately. ShopBot is robust to case and politeness but fails every synonym and typo, and ignores negation.
- Next lecture: functional testing of the whole bot against the policy, then the oracle problem that appears when the bot becomes an LLM.
