# Intent, Entity and Slot Testing

> **Goes with:** Lecture 02 (*Testing Understanding (NLU)*), Topic 1, handout `02-testing-understanding-nlu.md`. **Folder:** `week10/1-monday/` (a copy of `handout/starter/1-monday`). **Files:** `test_l02_understanding.py` (built in the lecture); `nlu.py`, `bot.py` (starter); `test_l02_understanding_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Define** intents, entities, confidence and slots, and explain how they work together in a chatbot.
- **Read** ShopBot's `nlu.py` and predict its output for a message by hand.
- **Write** parametrized pytest tests for intents and entities (the handout's `test_l02_understanding.py`, plus extra cases), and diagnose a real failure.
- **Test** slot filling across turns, including a slot value given in the wrong format.
- **Calculate** per-intent precision and recall from a set of test results.
- **Choose** test inputs that target confusable intents, entity formats and boundaries.

## Why This Matters

Before a chatbot can give a right answer, it has to understand the question. If ShopBot thinks "Where is my parcel?" is off-topic, the best answer logic in the world never runs; the shopper just gets `OUT_OF_SCOPE`. Understanding failures are among the most common chatbot defects, and they are frustrating for users because the bot seems not to listen.

Understanding has three parts you can test separately: what the user wants (the **intent**), the details they gave (the **entities**) and the details the bot still needs (the **slots**). Each part has its own typical defects, and each can be tested with fast, exact pytest checks, without any model at all. That makes this lesson the base of the chatbot test pyramid you saw in **Chatbot Testing Landscape**.

The Week 10 Epic starts with chatbot flows. Flows tell you *where* a conversation can go; intents, entities and slots decide *which way it actually goes*. Project 3's Expense Policy Assistant has the same pieces: the topic of a question, the details in it (amounts, categories, a conversation ID) and what is needed before it can answer.

## The Concept

### 1. Intents

An **intent** is the goal behind a message: what the user wants to happen. "Where is my order ORD-1005?", "Track ORD-1005" and "Has ORD-1005 shipped yet?" are three messages with one intent: `track_order`.

A chatbot has an **intent catalogue**: the list of intents it knows. ShopBot's catalogue matches the policy topics:

- `track_order`, `shipping_cost`, `delivery_time`, `express`, `return_item`, `refund_status`, `apply_coupon`, `cancel_order`.

It also has two special results for messages that match nothing:

- **`not_in_policy`**: the message is about the shop (it mentions an order, payment, item and so on), but no intent fits. The bot replies `NOT_FOUND`: "I can't find that in the store policy."
- **`out_of_scope`**: the message isn't about the shop at all ("Write me a poem"). The bot replies `OUT_OF_SCOPE`.

The general name for "nothing matched" is a **fallback**. Dialogflow, for example, creates a Default Fallback Intent in every new agent for exactly this purpose. ShopBot splits fallback in two because the policy owner wants different messages for "about the shop, but not covered" and "not about the shop".

Most NLU systems also give a **confidence** score: how sure the system is about its choice, usually from 0 to 1. A low confidence is a signal to ask the user to clarify instead of guessing.

### 2. Entities

An **entity** is a piece of information inside the message that the bot needs to act: an order ID, a coupon code, an amount of money, a date. Extracting entities is called **entity extraction**.

Entities come in a few common types:

- **Pattern entities:** recognised by their shape. ShopBot's order IDs look like `ORD-` followed by four digits, so a **regular expression** (a text pattern, which you met in Week 8 and Week 9) finds them.
- **List entities:** a fixed set of values, such as product types. ShopBot recognises "gift card" this way.
- **System entities:** common types the platform provides ready-made, such as dates, times, numbers and money. Dialogflow, for example, provides system entities for dates, times, colours and email addresses.

Extraction usually includes **normalisation**: turning the text the user typed into one standard form. "ord-1005", "ORD-1005" and "Ord-1005" should all become `ORD-1005`, so the order lookup works whichever way the shopper typed it.

### 3. Slots

A **slot** is a piece of information the bot needs before it can complete an intent. Entities are what the user *gave*; slots are what the bot *needs*. When a slot is empty, the bot asks for it. This is **slot filling**.

For ShopBot:

- `track_order`, `return_item` and `cancel_order` each have one required slot: the order ID.
- `return_item` for a gift card needs no order ID, because S-09 refuses all gift card returns regardless of order.
- `shipping_cost` has an optional amount: with an amount the bot answers for that amount; without one it states the general rule.

Slot filling turns one question into a short conversation:

```text
Shopper: I want to return something.      intent return_item, slot order_id empty
ShopBot: What is your order number? It starts with ORD-, for example ORD-1001.
Shopper: ORD-1001                          entity order_id = ORD-1001 fills the slot
ShopBot: Order ORD-1001 was delivered 11 days ago, so it can be returned. ...
```

On turn 2, the message has no intent of its own. The bot must remember that it was waiting for an order ID for `return_item`. ShopBot stores that in `session["pending"]`. Rasa's forms work the same way: a form lists required slots, asks for the first empty one and acts only when all are filled.

**Analogy: a waiter taking an order.** "I'd like the pasta" is the intent. "With extra cheese" is an entity. "Which sauce, tomato or cream?" is the waiter filling a required slot. A good waiter remembers you ordered pasta while you think about the sauce; a bad one asks "What would you like?" all over again.

### 4. Reading ShopBot's NLU

Here is `nlu.py` from your `week10/1-monday/` folder, in full. It's a deliberately simple stand-in: keyword rules rather than a trained model. The testing techniques are the same for a trained NLU; only the defects are different.

```python
# nlu.py
import re

INTENTS = {
    "track_order":   ["track", "where is my order", "order status"],
    "shipping_cost": ["shipping cost", "free shipping", "postage", "how much is shipping"],
    "delivery_time": ["how long", "when will", "delivery time"],
    "express":       ["express"],
    "return_item":   ["return", "send back"],
    "refund_status": ["refund", "money back"],
    "apply_coupon":  ["coupon", "promo", "discount code"],
    "cancel_order":  ["cancel"],
}
SHOP_WORDS = ["order", "pay", "payment", "item", "product", "store", "shop"]

def parse(text):
    """Stand-in NLU: keyword rules. Returns intent, confidence and entities."""
    low = text.lower()
    hits = {name: sum(k in low for k in keys) for name, keys in INTENTS.items()}
    best = max(hits.values())
    top = [name for name, n in hits.items() if n == best and n > 0]
    if top:
        intent, confidence = top[0], round(1 / len(top), 2)
    elif any(w in low for w in SHOP_WORDS):
        intent, confidence = "not_in_policy", 0.0
    else:
        intent, confidence = "out_of_scope", 0.0
    entities = {}
    if m := re.search(r"\bord-\d{4}\b", low):
        entities["order_id"] = m.group().upper()
    if m := re.search(r"\b[a-z]{4,}\d{1,3}\b", low):
        entities["coupon_code"] = m.group().upper()
    if m := re.search(r"\$(\d+(?:\.\d{2})?)", text):
        entities["amount"] = m.group(1)
    if "gift card" in low:
        entities["item"] = "gift card"
    return {"intent": intent, "confidence": confidence, "entities": entities}
```

Line by line:

- **`INTENTS`** maps each intent to its keyword phrases. This is the whole "model". A trained NLU learns these associations from example messages instead.
- **`low = text.lower()`** makes matching case-insensitive. Every later check uses `low`.
- **`hits`** counts, for each intent, how many of its phrases appear in the message. `sum(k in low for k in keys)` works because `True` counts as 1 in Python.
- **`top`** lists every intent that shares the highest count, as long as the count is above zero.
- **Confidence** is `1 / len(top)`: 1.0 when one intent wins, 0.5 when two tie, 0.33 for three. When there's a tie, `top[0]` picks whichever comes first in `INTENTS`, so `return_item` beats `refund_status` and `cancel_order`. Remember that; it causes a defect later.
- **The `elif`** chooses between the two fallbacks using `SHOP_WORDS`.
- **The four entity checks** use regular expressions. `\bord-\d{4}\b` means: a word boundary, "ord-", exactly four digits, another word boundary. `m.group().upper()` normalises the match. `:=` is the "walrus" operator: it assigns `m` and tests it in one line.
- **The amount pattern** uses `text`, not `low`, and requires a `$`. "45 dollars" won't be found.

**Predict by hand before running anything.** For "Can I return ORD-1001?": "return" matches `return_item` once, nothing else matches, so intent `return_item` with confidence 1.0; the order pattern finds `ord-1001` and normalises it to `ORD-1001`. For "Write me a poem": no intent phrase, no shop word, so `out_of_scope`. Predicting first is the habit that turns a test result into a finding.

### 5. Designing intent tests

Good intent tests aren't random messages. Aim each one at a specific question:

- **One clear positive per intent:** does the bot recognise the plain, expected phrasing?
- **Variants of the same intent:** synonyms, word order, extra words. (The next lesson, **Equivalence Classes for NLU**, makes this systematic.)
- **Confusable pairs:** intents whose keywords overlap. For ShopBot, `return_item` and `refund_status` are the obvious pair ("refund for my return"), and `return_item` and `cancel_order` another ("I don't want to return it, I want to cancel").
- **Near misses:** messages that contain a keyword but mean something else ("I'll return to this later").
- **Both fallbacks:** a shop question the policy doesn't cover, and a message unrelated to the shop.

Here is the first test table, the one you build in Lecture 02, Topic 1: `week10/1-monday/test_l02_understanding.py`. It has six rows (including both fallbacks) and two slot tests, which Section 9 explains:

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

Six rows is a start, not a suite. This lesson adds four more rows, aimed at the design questions above, in a separate file so the handout's file stays exactly as the next lectures expect it. Create `week10/1-monday/test_l02_understanding_extra.py`:

```python
# test_l02_understanding_extra.py - more understanding tests (written lesson, builds on the handout's file)
import pytest
import bot
from nlu import parse
from test_l02_understanding import CASES      # the handout's six rows (imports the list, not the tests)

MORE_CASES = [
    ("track ord-1005 please", "track_order", {"order_id": "ORD-1005"}),
    ("Can I return ORD-1001?", "return_item", {"order_id": "ORD-1001"}),
    ("Does the coupon SAVE10 work?", "apply_coupon", {"coupon_code": "SAVE10"}),
    ("Please cancel ORD-1002", "cancel_order", {"order_id": "ORD-1002"}),
]
ALL_CASES = CASES + MORE_CASES                # ten rows, used for precision and recall

@pytest.mark.parametrize("text, intent, entities", MORE_CASES)
def test_more_intents_and_entities(text, intent, entities):
    result = parse(text)
    assert result["intent"] == intent
    assert result["entities"] == entities

def test_slot_value_in_another_format():
    s = bot.new_session("amira")
    bot.reply("I want to return something", s)
    out = bot.reply("It's order 1001", s)
    assert out["refs"] == ["S-04", "S-05"]
```

(`from test_l02_understanding import CASES` brings in only the list. pytest collects every function whose name starts with `test_` in a module, so importing the handout's *test functions* here would make them run twice.)

Notes on the test design:

- **`@pytest.mark.parametrize`** runs the same test function once per tuple, so the six handout rows give six test results and the four extra rows four more. You used it in Week 4; the pytest documentation calls this parametrizing test functions.
- **Entities are compared as a whole dictionary** with `==`. That catches missing entities *and* unexpected extra ones. If "Write me a poem" suddenly produced a `coupon_code`, this test would fail.
- **The expected values come from the policy and requirements, not from running the bot.** The "parcel" row expects `track_order`, because that's what the shopper means.
- **The first extra row is lower case** ("ord-1005") on purpose: it checks normalisation. The last one, "Please cancel ORD-1002", is the handout's Topic 1 Your Turn 1.
- **Every oracle here is exact.** Intent labels and entity values are structured data, not free text, so exact comparison is right.

### 6. Run it and read the failure

Run the handout's file from `week10/1-monday` (install pytest with `pip install "pytest>=8"` if needed). The handout runs it with `--tb=no` to see just the summary; without it, pytest also shows *why* each test failed:

```text
python -m pytest -q test_l02_understanding.py
```

The end of the real output:

```text
    @pytest.mark.parametrize("text, intent, entities", CASES)
    def test_intent_and_entities(text, intent, entities):
        result = parse(text)
>       assert result["intent"] == intent
E       AssertionError: assert 'out_of_scope' == 'track_order'
E
E         - track_order
E         + out_of_scope

test_l02_understanding.py:19: AssertionError
=========================== short test summary info ===========================
FAILED test_l02_understanding.py::test_intent_and_entities[Where is my parcel ORD-1005?-track_order-entities1]
1 failed, 7 passed in 0.34s
```

(The time varies.) Six intent rows plus two slot tests make eight results; the four extra rows in `test_l02_understanding_extra.py` all pass (you'll run that file in Section 9), so the parcel row is the only intent failure in all ten.

**Diagnose it like a tester, not like a fixer.** Work out by hand what happened:

- "Where is my parcel ORD-1005?" lowercased is "where is my parcel ord-1005?".
- `track_order`'s phrases are "track", "where is my order" and "order status". "where is my parcel" doesn't contain any of them.
- No other intent matches either, so `top` is empty.
- None of the `SHOP_WORDS` appear: the message contains "ord-1005", but the word "order" isn't there. So the result is `out_of_scope`.

The pytest summary even shows the test's ID, built from its parameters (`...-entities1`), so you know exactly which case failed. Notice the entity *was* extracted correctly; only the intent is wrong. That matters for the bug report:

```text
Title:    "parcel" not recognised as tracking; bot replies OUT_OF_SCOPE
Input:    "Where is my parcel ORD-1005?" (shopper chen)
Expected: intent track_order, order_id ORD-1005, tracking reply citing S-02
Actual:   intent out_of_scope; reply "I can only help with orders, shipping, returns and coupons."
Layer:    understanding (nlu.py); entity extraction works
Impact:   common word for an order; shopper is told the bot can't help with their own order
```

This is defect **DEF-NLU-01**, the same "parcel" defect you traced to the understanding layer in Lecture 01 (**Chatbot Testing Landscape**), now caught by a fast unit test that names the exact message. Don't change the expected value to make the test pass: the test is right and the bot is wrong.

A tempting quick fix is to add "where is my parcel" to the keyword list and move on. That makes *this* test pass, but "Where's my package?" will fail tomorrow. One failing synonym usually means a whole class of synonyms is missing. The next lesson, **Equivalence Classes for NLU**, tests that class properly.

### 7. Entity tests: formats, normalisation and boundaries

Entity extraction deserves its own tests, because the dialogue depends on it. If the order ID is wrong, the bot looks up the wrong order, which may be someone else's. Useful entity test ideas:

- **Format variants:** "ORD-1005", "ord-1005", "Ord-1005" should all give `ORD-1005`.
- **Boundaries of the pattern:** what about "ORD-999" (three digits) and "ORD-10000" (five)? By hand: `\d{4}` needs exactly four digits, and `\b` after them needs a non-digit next. "ORD-999" has three digits, so no match. "ORD-10000" has four digits followed by another digit, so `\b` fails and there's no match. A real run confirms both: `parse("track ORD-999")` and `parse("track ORD-10000")` each give `'entities': {}` (the handout's Topic 1 Your Turn 3 asks you to predict these first). Whether that's right depends on the business: if order numbers will reach 10000 next year, this is a defect waiting to happen.
- **Two entities of the same type:** "Return ORD-1001 and ORD-1002" gives `'order_id': 'ORD-1001'` only. `re.search` finds the first match and stops. The second order is silently ignored. Should the bot handle both, or ask which one? A product question, and a test to write.
- **Entity without the intent's keyword:** "Is save10 valid?" gives `'coupon_code': 'SAVE10'` but intent `out_of_scope`, because "save10" isn't one of the coupon keywords. The entity is right and the intent is wrong. The shopper is told the bot can't help with coupons, while asking about a coupon.
- **Missing pieces:** the amount pattern requires `$`. A real run of `parse("Is shipping free on 45 dollars?")` gives no amount, and it's worse than that: the intent is `out_of_scope`. The keyword is "free shipping", and the shopper wrote "shipping free". Two defects in one message: a word-order gap in the intent rules and a format gap in the amount pattern. Without the test you'd only have noticed one, if either.

Each of these is a quick parametrized case, and each one tells you something about the design that a "chat with the bot and see" session would probably miss.

### 8. Confusable intents and confidence

Look at what happens when two intents' keywords both appear. These are real `parse` results:

```text
'refund for my return ORD-1001'   -> intent return_item, confidence 0.5
```

"refund" matches `refund_status` and "return" matches `return_item`: a tie. Confidence 0.5 shows the NLU wasn't sure, but `top[0]` picks `return_item` anyway, simply because it comes first in the dictionary. The shopper asked about a refund for something already returned, and ShopBot will talk about whether the order *can* be returned.

Two lessons for testing:

- **Low confidence is a test oracle too.** A test can check that ambiguous messages produce low confidence, and that the bot then *asks* rather than guesses. ShopBot never asks; that's a design gap worth reporting.
- **Tie-breaking by dictionary order is a hidden rule.** Nobody decided that returns beat refunds; it happened by accident. Tests on confusable pairs expose rules like this so the team can decide them on purpose.

### 9. Slot-filling tests across turns

Slot filling happens over several turns, so its tests are short conversations. They check both the reply and the session state. The handout's file already has two (shown in Section 5):

- **`test_missing_order_id_is_asked_for`** checks the bot asks for the missing slot with the defined message `M.ASK_ORDER_ID`, and remembers the intent in `pending`.
- **`test_slot_filled_on_next_turn`** sends two turns in the **same** session. The second message is only an order ID; the bot must fill the slot, answer the right intent and clear `pending`. ORD-1001 is Amira's and was delivered 11 days ago, so the answer must cite S-04 and S-05 (returnable). Both pass.

The extra file adds a third, a repair-path test from the previous lesson, **Conversation Flow Mapping**: `test_slot_value_in_another_format`. The shopper gives the order number in another format ("It's order 1001"). What *should* happen is a product decision. Two answers are reasonable: accept the number and continue the return, or ask again and show the expected format. This team's product owner chose the first, so the test expects the return answer with S-04 and S-05. (The handout's Topic 1 Your Turn 2 asks you to write this test yourself and record what happens; Lecture 03 keeps it as a known defect.)

```text
python -m pytest -q test_l02_understanding_extra.py
```

```text
....F                                                                    [100%]
================================== FAILURES ===================================
______________________ test_slot_value_in_another_format ______________________

    def test_slot_value_in_another_format():
        s = bot.new_session("amira")
        bot.reply("I want to return something", s)
        out = bot.reply("It's order 1001", s)
>       assert out["refs"] == ["S-04", "S-05"]
E       AssertionError: assert [] == ['S-04', 'S-05']
E
E         Right contains 2 more items, first extra item: 'S-04'
E         Use -v to get more diff

test_l02_understanding_extra.py:25: AssertionError
=========================== short test summary info ===========================
FAILED test_l02_understanding_extra.py::test_slot_value_in_another_format - A...
1 failed, 4 passed in 0.30s
```

The four extra intent rows pass; the slot test fails. Printing the reply and the session after the second turn shows what the bot actually did:

```text
{'answer': "I can't find that in the store policy.", 'refs': [], 'intent': 'not_in_policy'}   pending = None
```

**Diagnose by hand.** "It's order 1001" contains the shop word "order", so NLU returns `not_in_policy`. The order pattern needs "ord-", so there's no `order_id` entity. In `bot.reply`, the follow-up rule only reuses `pending` when an `order_id` entity is present, so it doesn't apply. The bot treats the message as a new, unrelated question and replies `NOT_FOUND`: "I can't find that in the store policy." The shopper gave their order number and was told the policy doesn't cover it.

This is a **slot-filling defect**, **DEF-SLOT-01**: the bot was waiting for an order ID, received something that looked like one and abandoned the task (`pending` went from `return_item` to `None`). It's a classic pattern, and it only shows up in a multi-turn test. A single-message test of "It's order 1001" would just confirm `not_in_policy`, which is arguably correct for a message on its own.

### 10. Measuring understanding: precision and recall per intent

Pass/fail per case is useful, but with a bigger test set you want a summary per intent. Week 8's **Supervised vs. Unsupervised Learning** lesson introduced **precision** and **recall**, and they fit intents perfectly:

- **Precision** for an intent: of the messages the bot *labelled* with this intent, how many really were this intent?
- **Recall** for an intent: of the messages that really *were* this intent, how many did the bot label correctly?

Work it by hand on the ten intent rows (`ALL_CASES`: the handout's six plus the four extra):

- **`track_order`:** 3 messages really are tracking; the bot labelled 2 of them `track_order` (the parcel one became `out_of_scope`). Recall 2/3 = 0.67. Everything it labelled `track_order` was correct: precision 2/2 = 1.0.
- **`out_of_scope`:** the bot labelled 2 messages `out_of_scope` (the poem and the parcel); only the poem really was. Precision 1/2 = 0.5. The one real out-of-scope message was caught: recall 1/1 = 1.0.
- **Every other intent:** 1/1 on both.

The numbers tell a story. Low recall on `track_order` means shoppers asking about their orders get turned away. Low precision on `out_of_scope` means the bot is refusing things it shouldn't. With ten cases these numbers are fragile (one case changes them a lot), so a real test set needs many cases per intent. But even here they point straight at the defect.

### 11. Intents and slots in an LLM-based bot

The LLM version of ShopHelp has no `nlu.py`. The model reads the message and decides what to do. You can still test understanding in two ways:

- **Through behaviour:** "Where is my parcel ORD-1005?" should produce a tracking answer citing S-02, and "I want to return something" should produce a request for the order number. You test the *effect* of understanding, with meaning-based checks.
- **Through a structured step:** many LLM bots first ask the model to classify the message into a fixed format, such as `{"intent": "track_order", "order_id": "ORD-1005"}`, and then run ordinary code. You locked model output into JSON in Week 8's **Format Locking** lesson. That classification step can be tested exactly, just like `parse`.

Either way, the test *design* from this lesson carries over unchanged: clear positives, variants, confusable pairs, near misses, both fallbacks, entity formats and boundaries, and multi-turn slot tests.

### 12. Common mistakes and how to spot them

- **Only plain phrasings.** Symptom: 100% pass rate in tests and complaints in production. Fix: add synonyms, confusable pairs and near misses.
- **Checking the intent but not the entities.** Symptom: the bot answers about the wrong order. Fix: compare the whole entity dictionary.
- **Single-turn slot tests.** Symptom: slot filling "works" in tests, fails in conversations. Fix: test slot filling as a conversation, checking session state after each turn.
- **Fixing one keyword at a time.** Symptom: each synonym becomes its own bug report. Fix: treat a failing synonym as a missing class.
- **Ignoring confidence.** Symptom: ambiguous messages get confident wrong answers. Fix: test that ties and low confidence lead to a clarifying question.
- **Hidden tie-breaks.** Symptom: behaviour depends on the order of a dictionary. Fix: write tests for confusable pairs and make the rule explicit.

## Practice Exercises

**Exercise 1: Predict, then run (easy).** By hand, predict `parse()` for: (a) "How long will ORD-1005 take?", (b) "I'll return to this later", (c) "Is shipping free on 45 dollars?". Then check in Python with `from nlu import parse`. Which predictions were wrong, and why?

**Exercise 2: Confusable pairs (easy).** Add three cases to `MORE_CASES` in `test_l02_understanding_extra.py` for the `return_item` / `refund_status` pair, each with the intent you think is correct. Run `python -m pytest -q --tb=no test_l02_understanding_extra.py`. For each failure, write one line saying whether it's a defect or whether your expected intent was wrong.

*Hint: "Where is my refund for ORD-1001?" and "Can I get my money back for ORD-1001?" are a good start.*

**Exercise 3: Entity boundaries (medium).** In `test_l02_understanding_extra.py`, write a parametrized test `test_order_id_formats` with at least six cases covering lower case, mixed case, three digits, five digits, a space ("ORD 1005") and two order IDs in one message. Run it and summarise which behaviours need a product owner decision.

**Exercise 4: Slot tests with an AI tool (medium, AI tool).**

1. **Prompt:** Paste the three slot tests (two from `test_l02_understanding.py`, one from `test_l02_understanding_extra.py`) and the `reply` function from `bot.py` into your AI tool with this instruction:

   ```text
   Suggest 4 more pytest tests for slot filling in this chatbot. Focus on repair
   paths: corrections, a change of topic while waiting for the order number, and
   order numbers in unexpected formats. Use the same style as the existing tests.
   ```
2. **Review:** Check every expected value against `bot.py` and `messages.py`. Delete any test whose expected behaviour the AI simply assumed; mark those as questions for the product owner.
3. **Run:** Add the reviewed tests to `test_l02_understanding_extra.py` (not to the handout's file) and run `python -m pytest -q test_l02_understanding_extra.py`.
4. **Record:** List each failure with the layer it belongs to, and note which expected behaviours were your decision and which were the AI's.

**Exercise 5: Precision and recall (harder).** Extend `MORE_CASES` until `ALL_CASES` has at least 24 messages, three per intent plus both fallbacks. Run the tests, then write a short script, `l02_precision_recall.py`, that imports `ALL_CASES` from `test_l02_understanding_extra.py`, uses `parse` on every message and prints precision and recall per intent. Compare your numbers with Section 10 and explain the biggest change.

## Knowledge Check

**1. What is the difference between an entity and a slot?**

<details><summary>Answer</summary>

An entity is information the user gave in a message, such as an order ID. A slot is information the bot needs to complete an intent. A slot is filled from an entity, and if it's empty, the bot asks for it.
</details>

**2. Why did "Where is my parcel ORD-1005?" become `out_of_scope` rather than `not_in_policy`?**

<details><summary>Answer</summary>

No intent phrase matched, and none of the `SHOP_WORDS` appeared. The message contains "ord-1005" but not the word "order", so the shop-word check failed and the result was `out_of_scope`.
</details>

**3. Why compare the whole entity dictionary with `==`?**

<details><summary>Answer</summary>

It catches both missing entities and unexpected extra ones. Checking only one key would miss a wrongly extracted extra entity.
</details>

**4. What does a confidence of 0.5 mean in ShopBot, and what is wrong with how ShopBot handles it?**

<details><summary>Answer</summary>

Two intents tied. ShopBot still picks one, the first in the `INTENTS` dictionary, instead of asking the shopper to clarify.
</details>

**5. Why did the slot-filling defect only appear in a multi-turn test?**

<details><summary>Answer</summary>

Because "It's order 1001" on its own is reasonably classified as `not_in_policy`. The defect is that the bot was waiting for an order ID and abandoned the task; that only exists in the context of the previous turn.
</details>

**6. In the ten-case run, what were the precision and recall for `track_order`?**

<details><summary>Answer</summary>

Precision 2/2 = 1.0 (everything labelled `track_order` was right) and recall 2/3 = 0.67 (one of the three tracking messages was missed).
</details>

**7. How can you test intent recognition in an LLM-based bot that has no NLU module?**

<details><summary>Answer</summary>

Through behaviour, by checking that each phrasing gets the right kind of answer, or through a structured classification step (the model returns intent and entities as JSON), which can be tested exactly.
</details>

**8. "Return ORD-1001 and ORD-1002" gives only one order ID. Why, and why is that a test finding?**

<details><summary>Answer</summary>

`re.search` returns only the first match. The second order is silently ignored, so the shopper gets an answer about one order and may assume it covers both. The team should decide whether to handle both or ask which one.
</details>

## Glossary

- **Intent:** the goal behind a message, such as `track_order`.
- **Intent catalogue:** the list of intents a chatbot knows.
- **Fallback:** the result when no intent matches; ShopBot has `not_in_policy` and `out_of_scope`.
- **Confidence:** how sure the NLU is about its choice, usually from 0 to 1.
- **Entity:** a piece of information in a message, such as an order ID or an amount.
- **Entity extraction:** finding entities in a message.
- **Normalisation:** converting extracted text to one standard form, such as `ORD-1005`.
- **Pattern, list and system entities:** entities recognised by shape, from a fixed list, or by the platform's built-in types.
- **Regular expression:** a text pattern used to find or check strings.
- **Slot:** information the bot needs before it can complete an intent.
- **Slot filling:** asking for and collecting the values of empty slots.
- **Confusable intents:** intents whose phrasings overlap, so they are easily mixed up.
- **Near miss:** a message that contains an intent's keyword but means something else.
- **Precision:** of the messages labelled with an intent, the share that really were that intent.
- **Recall:** of the messages that really were an intent, the share labelled correctly.

## Summary

- Understanding has three testable parts: **intents** (what the user wants), **entities** (details given) and **slots** (details needed).
- ShopBot's `nlu.py` is a keyword stand-in; reading it lets you predict results by hand before testing.
- The handout's `test_l02_understanding.py` found a real defect, **DEF-NLU-01**: "Where is my parcel ORD-1005?" became `out_of_scope` (1 failed, 7 passed); four extra rows all passed. One failing synonym usually means a missing class.
- Entity tests on formats, boundaries and multiple values found more design gaps: ORD-10000, two order IDs, "save10" without "coupon".
- The slot tests passed for the normal ask-and-fill route, and the extra repair-path test found **DEF-SLOT-01**: "It's order 1001" made the bot abandon the return. Slot tests must be multi-turn and check session state.
- Precision and recall per intent summarise understanding quality; ties and low confidence should lead to clarifying questions, not hidden tie-breaks.

## Additional Resources

- [Dialogflow ES: Actions and parameters](https://docs.cloud.google.com/dialogflow/docs/intents-actions-parameters): how intent parameters, entity types and extracted values work in a widely used NLU platform.
- [Rasa: Forms](https://legacy-docs-oss.rasa.com/docs/rasa/forms): required slots, slot mappings from entities and validation of slot values.
- [pytest: How to parametrize fixtures and test functions](https://docs.pytest.org/parametrize.html): the `@pytest.mark.parametrize` decorator used for this lesson's test tables.
