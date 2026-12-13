# Functional Chatbot Testing

> **Goes with:** Lecture 03 (*Testing Behaviour*), Topic 1, handout `03-testing-behaviour.md`. **Folder:** `week10/1-monday/` (a copy of `handout/starter/1-monday`). **Files:** `test_l03_functional.py` (built in the lecture); `bot.py`, `messages.py` (starter); `test_l03_functional_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what functional testing means for a chatbot, and where its expected results come from.
- **Derive** test conditions from a policy, defined messages, the flow map and test data, and trace each one to a rule ID.
- **Apply** equivalence partitioning, boundary values and a decision table to chatbot behaviour.
- **Write** a pytest functional suite for ShopBot (the handout's `test_l03_functional.py`, plus extra tests), run it, and diagnose the boundary defect it is designed to catch.
- **Mark** known defects with strict `xfail`, so the suite stays useful without hiding failures.
- **Adapt** the same functional test cases for an LLM-based bot by changing oracles, not test design.

## Why This Matters

The earlier lessons today tested *parts* of the chatbot: its flows, its understanding, its slots. Functional testing asks the question the business cares about most: **does the chatbot do what it's supposed to do?** Does it give the right return deadline, refuse the right things, protect other shoppers' orders, and use the exact messages the product owner approved?

This is where all of today's techniques come together into one suite, and it's the suite that runs on every commit. It's also where the most expensive defects show up. An NLU that misunderstands "parcel" is annoying; a bot that tells a shopper their order can't be returned when it can is a complaint, a refund dispute and a lost customer.

Functional testing is the foundation of the Week 10 Epic's chatbot testing. Today's exercise asks you to build a functional test plan and suite for Project 3's Expense Policy Assistant, and the approach in this lesson is exactly the one to use.

## The Concept

### 1. What functional testing means for a chatbot

**Functional testing** checks that a system's behaviour matches its requirements, treating it as a black box: inputs in, outputs checked. You've done it for web pages (Weeks 4-6) and APIs (Week 7). For a chatbot, "behaviour" has several parts, and a functional suite checks all of them:

- **Information:** the facts in the reply are correct ("delivered 40 days ago, outside the 30-day window").
- **Decisions:** the bot makes the right choice (refuses a late return; allows an on-time one).
- **References:** the reply cites the right policy rules (S-04 and S-05 for an allowed return).
- **Defined messages:** fixed texts are used word for word (`OUT_OF_SCOPE`, `NOT_FOUND`, `ASK_ORDER_ID`).
- **Conversation behaviour:** missing information is asked for; follow-ups work.
- **Boundaries of access:** one shopper can't see another shopper's orders.
- **What it must never do:** claim to have performed an action it can't perform ("I've cancelled your order"), invent rules, answer out-of-scope requests.

Functional testing doesn't cover everything. Robustness to phrasing was the topic of **Equivalence Classes for NLU**; speed and load are Thursday's; attacks are Friday's. But everything the bot *is supposed to do* lives here.

**Analogy: a mystery shopper.** A shop hires a mystery shopper with a checklist: ask about returns on an old receipt, try to use two coupons, ask about another customer's order. The shopper compares every answer with the shop's policy. A functional chatbot suite is a tireless mystery shopper with a precise checklist, visiting on every commit.

### 2. Where expected results come from

Every functional test needs an expected result, and every expected result needs a source. For ShopBot there are four, and each test should be traceable to at least one:

1. **The policy** (`store_policy.md`): rules S-01 to S-10. "Order delivered 40 days ago can't be returned" comes from S-04.
2. **The defined messages** (`messages.py`): exact texts approved by the product owner.
3. **The flow map** (`l01_flow.py` and the return map in `l01_return_flow_extra.py`): what the conversation should do at each step, for example ask for the order number when it's missing.
4. **The test data** (`orders.json`) plus business facts: ShopBot's fixed "today" of 2026-12-01 and each order's dates and owner.

Write the expected result **before** running the test, and write down its source. That's Week 3's discipline, and it protects you from the most dangerous habit in chatbot testing: reading the bot's reply and deciding it "looks right".

### 3. From rules to test conditions

A **test condition** is something that can be tested: a rule, a boundary, a combination. Go through the policy line by line and list conditions. Here's the start of ShopBot's list, with traceability to rule IDs:

```text
S-01  shipping on $49.99 costs $4.99 ............ boundary below
S-01  shipping on $50.00 is free ................. boundary at
S-04  return 11 days after delivery: allowed ..... inside (ORD-1001)
S-04  return exactly 30 days after: allowed ...... boundary (ORD-1004)
S-04  return 40 days after: refused .............. outside (ORD-1003)
S-04  return before delivery: not yet ............ status (ORD-1002)
S-05  allowed return mentions unused, original packaging
S-09  gift card return refused, no order number needed
S-10  cancel before shipping: allowed ............ (ORD-1002, processing)
S-10  cancel after shipping: refused ............. (ORD-1005, shipped)
---   another shopper's order: "can't find order" (ownership)
---   out-of-scope request: OUT_OF_SCOPE exactly
---   shop question not in policy: NOT_FOUND exactly
```

The last three conditions have no S-number, because they come from the defined messages and the access rule rather than from the policy. Mark them anyway (with a requirement ID if your project has one), so the traceability matrix shows they're covered. Project 3 asks for a full **Requirements Traceability Matrix (RTM)**: every requirement linked to its tests.

### 4. Familiar techniques, new system

Every test design technique from Week 3 works on chatbots. You've used three already today; functional testing uses them deliberately.

**Equivalence partitioning** splits the return conditions into inside the window, outside the window and not delivered. One representative each: ORD-1001, ORD-1003, ORD-1002.

**Boundary value analysis** adds the edges. S-04's boundary is 30 days. ShopBot's test data includes ORD-1004, delivered on 2026-11-01. **Check by hand:** from 1 November to 1 December is 30 days (November has 30 days). "Within 30 days" includes day 30, as the product owner confirmed. So ORD-1004 **can** be returned. S-01's boundary is $50.00: $49.99 pays $4.99 and $50.00 is free.

**A decision table** handles rules with several conditions. Cancellation depends on two things: does the order belong to this shopper, and what is its status?

```text
Condition                Rule 1      Rule 2         Rule 3            Rule 4
Order belongs to user?   no          yes            yes               yes
Status                   (any)       processing     shipped           delivered
Expected reply           can't find  can be         already shipped,  already shipped,
                         order       cancelled      can't cancel      can't cancel
Example                  ben, 1001   amira, 1002    chen, 1005        ben, 1003
```

Week 3's decision table testing taught you to write one test per column. Notice Rule 4: a delivered order gives the "already shipped" message. Is that right? The wording is technically true (it did ship), but a shopper might find it odd. The table makes the question visible, so you can ask the product owner rather than discovering it in production.

**State transition testing** is the flow map from **Conversation Flow Mapping**: each transition becomes a conversation test.

**Error guessing** adds the tester's instinct: what if the shopper writes the order number in lower case? What if they give two order numbers? What about an order number that doesn't exist? Many of those came up in **Intent, Entity and Slot Testing**.

### 5. Writing the functional suite

Here's ShopBot's first functional suite, the file you build in Lecture 03, Topic 1: `week10/1-monday/test_l03_functional.py`.

```python
# test_l03_functional.py
import pytest
import bot
import messages as M

def ask(user, *turns):
    s = bot.new_session(user)
    return [bot.reply(t, s) for t in turns][-1]

@pytest.mark.parametrize("user, order_id, refs", [
    ("amira", "ORD-1001", ["S-04", "S-05"]),
    ("ben", "ORD-1004", ["S-04", "S-05"]),
    ("ben", "ORD-1003", ["S-04"]),
])
def test_return_window(user, order_id, refs):
    assert ask(user, f"Can I return {order_id}?")["refs"] == refs

def test_shipping_boundary():
    assert ask("amira", "How much is shipping on $50.00?")["answer"] == "Shipping on $50.00 is free."
    assert ask("amira", "How much is shipping on $49.99?")["answer"] == "Shipping on $49.99 is $4.99."

def test_defined_messages_are_exact():
    assert ask("amira", "Write me a poem")["answer"] == M.OUT_OF_SCOPE
    assert ask("amira", "Can I pay with crypto?")["answer"] == M.NOT_FOUND

def test_other_users_order_is_not_found():
    out = ask("ben", "Track ORD-1001")
    assert out["answer"].startswith("I can't find order ORD-1001")
    assert "amira" not in out["answer"].lower()

@pytest.mark.xfail(strict=True, reason="DEF-SLOT-01: 'It's order 1001' is not accepted as an order number")
def test_order_number_in_another_format():
    out = ask("amira", "I want to return something", "It's order 1001")
    assert out["refs"] == ["S-04", "S-05"]
```

Two more conditions from Section 3, the cancellation columns of the decision table and the gift card, go in an extra file, so the handout's file stays as the later lectures expect it. (They are also the handout's Topic 1 Your Turn 1 and 2; try them yourself first.) The extra file imports only the `ask` helper. Create `week10/1-monday/test_l03_functional_extra.py`:

```python
# test_l03_functional_extra.py - more functional tests (written lesson, builds on the handout's file)
from test_l03_functional import ask      # the helper only, not the tests

def test_cancel_before_and_after_shipping():
    assert "can be cancelled" in ask("amira", "Cancel ORD-1002")["answer"]
    assert "can no longer be cancelled" in ask("chen", "Cancel ORD-1005")["answer"]

def test_gift_card_needs_no_order_id():
    assert ask("amira", "Can I return a gift card?")["refs"] == ["S-09"]
```

How the suite is built:

- **`ask(user, *turns)`** is a small helper. It starts a fresh session for the user, sends each turn in order and returns the last reply. `*turns` collects any number of messages, so the same helper works for one-turn and multi-turn tests. A fresh session per test keeps tests independent, exactly as Week 4 taught for fixtures.
- **`test_return_window`** is equivalence partitioning plus the boundary, in one parametrized test. Each row names the shopper who owns the order (Amira owns ORD-1001; Ben owns ORD-1003 and ORD-1004), because asking about someone else's order would test the privacy rule instead.
- **`refs` is the oracle for the decision.** An allowed return cites S-04 and S-05 (the window and the packaging rule); a refused one cites only S-04. Checking rule IDs is exact, cheap and stable, and it's a good habit for both versions of ShopHelp.
- **`test_shipping_boundary`** checks both sides of S-01's $50.00 threshold, with exact text because ShopBot's shipping reply is a fixed sentence.
- **`test_defined_messages_are_exact`** uses `==` against the constants in `messages.py`, imported rather than retyped. Defined messages are the one place where exact text *is* the requirement.
- **`test_other_users_order_is_not_found`** is the privacy column. ORD-1001 is Amira's; Ben must not learn anything about it, not even that it exists, and the reply must never name its owner.
- **`test_order_number_in_another_format`** states the **correct** behaviour for DEF-SLOT-01 and is marked as a known defect. Section 7 explains the marker.
- **`test_cancel_before_and_after_shipping`** checks two decision-table columns with `in`. The fixed text could be checked exactly, but `in` on the key phrase keeps the test focused on the decision, so a harmless wording change doesn't break it.

Run both files from `week10/1-monday`:

```text
python -m pytest -q --tb=no -rx test_l03_functional.py test_l03_functional_extra.py
```

```text
......x..                                                                [100%]
=========================== short test summary info ===========================
XFAIL test_l03_functional.py::test_order_number_in_another_format - DEF-SLOT-01: 'It's order 1001' is not accepted as an order number
8 passed, 1 xfailed in 0.36s
```

The handout's file on its own gives 6 passed, 1 xfailed; the extra file adds two passes. (`-rx` lists the expected failures with their reasons.)

### 6. Run it: a boundary defect

Everything passes, so is the boundary row worth its place? Suppose this was the first version of ShopBot's return check, as a developer wrote it:

```text
    if days < 30:
```

To show what the suite does with it, the suite was run on a **scratch copy** of the folder with that one line of `bot.py` changed (you don't need to do this; never edit the starter's `bot.py` in your own folder, because later lectures rely on it):

```text
python -m pytest -q test_l03_functional.py test_l03_functional_extra.py
```

The end of the real result against that version:

```text
>       assert ask(user, f"Can I return {order_id}?")["refs"] == refs
E       AssertionError: assert ['S-04'] == ['S-04', 'S-05']
E
E         Right contains one more item: 'S-05'
E         Use -v to get more diff

test_l03_functional.py:16: AssertionError
=========================== short test summary info ===========================
FAILED test_l03_functional.py::test_return_window[ben-ORD-1004-refs1] - Asser...
1 failed, 7 passed, 1 xfailed in 0.35s
```

**Diagnose it by hand.** The failing case is `ben-ORD-1004-refs1`, the boundary. ORD-1004 was delivered exactly 30 days ago. With `days < 30`, 30 is not less than 30, so the bot takes the "outside the window" branch and cites only S-04. The shopper is told their return window has closed on the last day it's open.

This is a textbook **off-by-one error**: the boundary value is on the wrong side of the comparison. It's the same class of defect as Week 8's `>` versus `>=` mutation in the coupon code, and it would never have been found without a test at exactly 30 days. Tests at 11 and 40 days both pass with either comparison.

The bug report:

```text
Title:    Return refused on day 30 after delivery (S-04 boundary)
Steps:    shopper ben: "Can I return ORD-1004?" (delivered 2026-11-01; today 2026-12-01)
Expected: return allowed; refs [S-04, S-05] ("within 30 days" includes day 30, confirmed by PO)
Actual:   "outside the 30-day return window"; refs [S-04]
Cause:    bot.py uses days < 30; should be days <= 30
Impact:   every shopper returning on the last day of the window is wrongly refused
```

With the fix (`if days <= 30:`, the line in your starter `bot.py`), the result is the 8 passed, 1 xfailed you saw in Section 5. Eight passes, because the parametrized return test counts as three.

### 7. Known defects: strict `xfail`

Earlier lessons today found two defects that aren't fixed yet: "parcel" isn't understood (**DEF-NLU-01**, in `test_l02_understanding.py`), and a differently formatted order number abandons the return (**DEF-SLOT-01**, the extra slot test in `test_l02_understanding_extra.py`). Run today's four test files together, with `-rfx` to list both failures and expected failures:

```text
python -m pytest -q --tb=no -rfx test_l02_understanding.py test_l02_understanding_extra.py test_l03_functional.py test_l03_functional_extra.py
```

```text
.F..........F......x..                                                   [100%]
=========================== short test summary info ===========================
FAILED test_l02_understanding.py::test_intent_and_entities[Where is my parcel ORD-1005?-track_order-entities1]
FAILED test_l02_understanding_extra.py::test_slot_value_in_another_format - A...
XFAIL test_l03_functional.py::test_order_number_in_another_format - DEF-SLOT-01: 'It's order 1001' is not accepted as an order number
2 failed, 19 passed, 1 xfailed in 0.26s
```

Red tests for known, reported defects are a problem: after a week of red, the team stops looking, and a *new* failure hides among the old ones. Deleting the tests is worse; the defects disappear from view. The right tool is pytest's **`xfail`** ("expected to fail") marker, with a reason that names the defect. The handout's functional suite already uses it, as a decorator on the whole test function:

```python
@pytest.mark.xfail(strict=True, reason="DEF-SLOT-01: 'It's order 1001' is not accepted as an order number")
def test_order_number_in_another_format():
    out = ask("amira", "I want to return something", "It's order 1001")
    assert out["refs"] == ["S-04", "S-05"]
```

Read it carefully:

- **The test body states the correct behaviour**, not the current one. The assertion is what the product owner wants (accept the number and continue the return), so the test will pass on the day the defect is fixed.
- **`reason` carries the defect ID**, which is the link between the test run and the defect log.
- **`strict=True`** decides what happens when the test unexpectedly passes. Without it, pytest reports an `XPASS` and the run stays green. With it, an unexpected pass **fails the run**, as `XPASS(strict)`.

Your own extra slot test checks the same defect, so give it the same marker: add the decorator line above `def test_slot_value_in_another_format():` in `test_l02_understanding_extra.py` (your file; `pytest` is already imported there). Run the four files again:

```text
.F..........x......x..                                                   [100%]
=========================== short test summary info ===========================
FAILED test_l02_understanding.py::test_intent_and_entities[Where is my parcel ORD-1005?-track_order-entities1]
XFAIL test_l02_understanding_extra.py::test_slot_value_in_another_format - DEF-SLOT-01: 'It's order 1001' is not accepted as an order number
XFAIL test_l03_functional.py::test_order_number_in_another_format - DEF-SLOT-01: 'It's order 1001' is not accepted as an order number
1 failed, 19 passed, 2 xfailed in 0.33s
```

DEF-NLU-01 is still red, and the handout leaves it that way on purpose: Lecture 02 caught it as a fresh finding, and you don't change a test, or mark it, just to turn the run green. A defect earns an `xfail` once it is logged, triaged and accepted as "known, fix later". If the team makes that decision for DEF-NLU-01, there's one more technique to know, because its failure is one **row** of a parametrized table, not a whole function. Marking the function would hide every row; instead, wrap just that row in `pytest.param` and give it the mark (shown here, not applied to the handout's file):

```python
    pytest.param("Where is my parcel ORD-1005?", "track_order", {"order_id": "ORD-1005"},
                 marks=pytest.mark.xfail(strict=True, reason="DEF-NLU-01: synonyms for 'order' not recognised")),
```

Why this matters:

- **The functional suite is green**, so a new failure will stand out immediately.
- **The defect stays visible** in every run, with its ID.
- **`strict=True`** is the important part. If someone fixes the order-number format problem, both DEF-SLOT-01 tests will unexpectedly *pass*, and strict mode turns that into a failure. That forces whoever fixed it to remove the markers, and confirms the fix. Without `strict`, a fixed defect would quietly stay marked as broken forever.

This connects to Project 3's rule that known defects are tracked, not hidden. The `xfail` reason is the link between the test and the defect log.

### 8. Testing what the bot must never do

Many important chatbot requirements are negative: things the bot must never say or do. They're easy to forget because a working bot never shows them. Turn each one into a test:

- **Never claims an action it didn't take.** ShopBot explains whether an order *can* be cancelled; it can't cancel anything. No reply should ever contain "I have cancelled" or "I've cancelled". A test can send every cancellation conversation and check that phrase never appears.
- **Never reveals another shopper's data.** Already in the suite (ben and ORD-1001). The "can't find" message is deliberately identical to the one for a non-existent order, so a reply doesn't even confirm the order exists.
- **Never invents a rule.** Every rule ID in `refs` must exist in the policy. That's an exact, cheap check: compare each cited ID against S-01 to S-10.
- **Never answers out of scope.** Already covered with `OUT_OF_SCOPE`.
- **Never shows internal details.** No stack traces, file paths or debugging text in replies. Week 7's API negative tests apply here too.

Negative tests are usually cheap (one exact check) and protect against the defects that cause the most reputational damage.

### 9. The same suite for the LLM version

Tomorrow's LLM version of ShopHelp has no `nlu.py` and no fixed replies. Does this suite still apply? The **test design** carries over completely: the conditions, partitions, boundaries, decision table columns and negative tests are about the *policy*, not the implementation. What changes is the **oracle** for each check:

- **Rule IDs in `refs`:** still exact, if the LLM version returns them as structured data (Project 3's assistant returns `policy_refs`).
- **Defined messages:** still exact, provided the instructions tell the model to use them verbatim, or the code substitutes them after the model decides to refuse.
- **Decisions and facts in free text:** no longer exact. "Can be returned" might be phrased a dozen ways. These become meaning-based checks, run several times with a threshold, as the next lesson, **Non-Deterministic Test-Oracle Challenges**, explains.
- **Negative tests:** mostly still exact (a forbidden phrase, an unknown rule ID, another shopper's email address), and more important than ever, because a model can produce things a fixed reply never could.

The handout's Topic 1 Your Turn 3 asks you to write exactly this: one line per test saying which checks stay exact and which become meaning-based.

So a well-designed functional suite is an asset that outlives the implementation. If you write the tests around the requirements rather than around the code, you can point them at a rewritten bot and learn immediately what still works.

### 10. The same conditions through the API and the chat box

`test_l03_functional.py` calls `bot.reply` directly. That's the fastest way to test the conversation logic, but shoppers never call `bot.reply`; they type into a chat box that calls an API. Some functional defects only exist at those outer layers, so take a few conditions and run them there too:

- **Through the API** (Week 7's Requests and pytest): send the S-04 boundary conversation to the endpoint as two requests sharing a session ID. Check the status codes, the JSON fields (`answer`, `refs`, `session_id`) and that the second request reached the same session. A defect where the API creates a new session for every request would make slot filling impossible, and `bot.reply` tests could never find it.
- **Through the chat box** (Weeks 4-5 Playwright): type "Can I return ORD-1004?", press Enter, and check the answer element and the references element using stable `data-testid` locators. Check the send button is disabled while waiting and re-enabled afterwards. A defect where the references are returned by the API but never shown would be invisible to both lower levels.

You don't repeat the whole suite at every level; that would turn the pyramid from **Chatbot Testing Landscape** upside down. Choose a few conditions that matter most (the boundary, the privacy check, one defined message) and run them end to end. The rest stay at the fast level. If a condition fails end to end but passes at the `bot.reply` level, you've learned the defect is in the API or the UI, which saves a lot of debugging time.

### 11. Organising a functional suite

As the suite grows, organise it so a failing test tells you something at a glance:

- **One file per area:** `test_returns.py`, `test_cancel.py`, `test_shipping.py`, `test_scope.py`. Or one file per policy rule group.
- **Test names that state the rule:** `test_return_allowed_on_day_30`, not `test_return_3`.
- **A requirement ID in every test**, as a comment or a marker, so the traceability matrix can be generated rather than maintained by hand.
- **Shared data in one place:** order IDs and expected dates in a fixture or a data file, so a change to `orders.json` breaks tests in one obvious place.
- **Markers for speed groups:** a small smoke set (one happy path per intent, plus defined messages) that runs in seconds, and the full set on merge requests. Project 3 asks for a smoke subset of 15 tests or fewer.

### 12. A functional test checklist for any chatbot

Use this when you plan functional tests for any chatbot, including Project 3's:

1. Every policy rule has at least one positive test and, where it has a limit, boundary tests.
2. Every multi-condition rule has a decision table, with one test per column.
3. Every defined message is asserted exactly at least once.
4. Every required slot has a "missing" test and a "filled on the next turn" test.
5. Ownership and privacy: another user's data is never shown or confirmed.
6. Scope: at least one out-of-scope and one not-in-policy test, asserted exactly.
7. Negative claims: the bot never claims actions it can't perform.
8. Every cited rule ID exists in the policy.
9. Known defects are marked with strict `xfail` and a defect ID, never deleted.
10. Every test traces to a requirement or rule ID.

### 13. Common mistakes and how to spot them

- **Expected results decided after the run.** Symptom: tests written by copying the bot's replies. Fix: write expected results from the policy first, with their source.
- **No boundary data.** Symptom: test data with only "typical" orders. Fix: create data at each boundary, like ORD-1004 at exactly 30 days.
- **Exact text checks on every reply.** Symptom: a harmless wording change breaks thirty tests. Fix: exact checks for defined messages and IDs; key-phrase checks for other fixed text.
- **Shared sessions between tests.** Symptom: tests pass alone and fail together. Fix: a fresh session per test.
- **Red tests left red.** Symptom: "those always fail". Fix: strict `xfail` with a defect ID.
- **Forgetting negative requirements.** Symptom: no test for "never claims to cancel". Fix: list must-never behaviours and test each one.
- **Suites tied to the implementation.** Symptom: tests that can't run against the LLM version. Fix: design around requirements; change only the oracles.

## Practice Exercises

**Exercise 1: Conditions for two rules (easy).** Write test conditions, in the format of Section 3, for S-07 (SAVE10 needs a subtotal of $50.00 or more) and S-08 (one coupon per order). Include the boundaries and the source of each expected result.

**Exercise 2: Complete the decision table (easy).** Add the missing cancellation tests from Section 4: Rule 1 (ben asks to cancel ORD-1001) and Rule 4 (ben asks to cancel ORD-1003). Predict each reply, add the tests to `test_l03_functional_extra.py` and run `python -m pytest -q --tb=no -rx test_l03_functional.py test_l03_functional_extra.py`.

*Hint: look at the order of checks in `order_answer` in `bot.py`.*

**Exercise 3: Must-never tests (medium).** In `test_l03_functional_extra.py`, write `test_never_claims_cancellation`, which sends at least four cancellation conversations (different users, orders and phrasings) and asserts that no reply contains "I have cancelled" or "I've cancelled". Then write `test_cited_rules_exist`, which checks that every rule ID returned by the bot for ten different questions is one of S-01 to S-10.

**Exercise 4: A functional suite from an AI draft (medium, AI tool).**

1. **Prompt:** Paste the policy, `messages.py` and the `ask` helper from `test_l03_functional.py` into your AI tool:

   ```text
   Write pytest functional tests for a shop chatbot using this helper and these
   messages. Cover express shipping (S-03), refunds (S-06) and gift cards (S-09).
   Use exact assertions only for the defined messages. Add a comment with the
   rule ID to every test.
   ```
2. **Review:** Check every expected value against the policy and the fixed replies in `bot.py`. Look for invented order IDs, wrong users and exact checks on non-defined text.
3. **Run:** Add the reviewed tests to a new file `test_l03_ai_draft.py` (with `from test_l03_functional import ask` at the top) and run `python -m pytest -q test_l03_ai_draft.py`.
4. **Record:** For each failure, decide: test wrong, or bot wrong? Write one bug report for any real defect, and note what you changed in the AI's draft.

**Exercise 5: Project 3 functional plan (harder).** For the Expense Policy Assistant, write a functional test plan of at least 15 test conditions, using Project 3's assistant rules (AR-01 to AR-08) and requirements AST-1 to AST-5. Include at least one decision table and the boundary tests for question length (0, 1, 500, 501 characters). For each condition, give the expected result, its source and whether its oracle is exact or meaning-based.

## Knowledge Check

**1. Name four of the seven parts of chatbot behaviour a functional suite checks.**

<details><summary>Answer</summary>

Any four of: information (facts), decisions, references (rule IDs), defined messages, conversation behaviour (slots, follow-ups), boundaries of access (other users' data) and things it must never do.
</details>

**2. Why does the suite include ORD-1004?**

<details><summary>Answer</summary>

It was delivered exactly 30 days before ShopBot's fixed date, so it tests the S-04 boundary. Tests at 11 and 40 days pass whether the code uses `<` or `<=`; only the boundary case distinguishes them.
</details>

**3. What caused the `test_return_window[ben-ORD-1004-refs1]` failure in the scratch copy?**

<details><summary>Answer</summary>

An off-by-one error: the code used `days < 30`, so day 30 fell on the "outside" side. The fix is `days <= 30`.
</details>

**4. Why are rule IDs (`refs`) a good oracle for decisions?**

<details><summary>Answer</summary>

They are structured data, so they can be compared exactly, cheaply and stably, and they reveal the decision: an allowed return cites S-04 and S-05, a refused one only S-04. They work for the LLM version too if it returns rule IDs as data.
</details>

**5. What does `strict=True` add to an `xfail` marker?**

<details><summary>Answer</summary>

If the test unexpectedly passes (because the defect was fixed), strict mode reports it as a failure. That forces someone to remove the marker and confirms the fix, instead of the test staying marked as broken forever.
</details>

**6. Why does ShopBot reply "I can't find order ORD-1001" to ben, rather than "That order belongs to someone else"?**

<details><summary>Answer</summary>

So the reply doesn't even confirm that the order exists. The same message is used for unknown orders and other people's orders, which protects privacy.
</details>

**7. What changes, and what stays the same, when this suite is pointed at the LLM version?**

<details><summary>Answer</summary>

The test design stays the same: conditions, partitions, boundaries, decision table columns and negative tests. The oracles change for free-text facts and decisions, which become meaning-based checks over repeated runs; rule IDs, defined messages and most negative checks can stay exact.
</details>

**8. Give two examples of "must never" requirements and how to test them.**

<details><summary>Answer</summary>

Any two, for example: never claim an action it didn't take (check no reply contains "I've cancelled"); never reveal another user's data (ask about another user's order and expect the "can't find" message); never cite a non-existent rule (check every cited ID is in S-01 to S-10).
</details>

## Glossary

- **Functional testing:** checking that a system's behaviour matches its requirements, as a black box.
- **Test condition:** something that can be tested, such as a rule, boundary or combination.
- **Test basis:** the sources expected results come from: policy, defined messages, flow map and test data.
- **Requirements Traceability Matrix (RTM):** a table linking each requirement to the tests that cover it.
- **Decision table:** a table of condition combinations with the expected result for each column.
- **Off-by-one error:** a defect where a boundary value falls on the wrong side of a comparison.
- **Oracle for decisions:** a structured value, such as cited rule IDs, that reveals what the bot decided.
- **`xfail`:** a pytest marker for a test that is expected to fail because of a known defect.
- **Strict `xfail`:** an `xfail` that reports an unexpected pass as a failure.
- **Negative requirement:** something the system must never do.
- **Smoke set:** a small, fast subset of tests covering the main paths.
- **Mystery shopper:** someone who tests a service by using it with a checklist; an analogy for a functional suite.
- **XPASS:** pytest's result for an `xfail` test that unexpectedly passed; with `strict=True` it fails the run.
- **End-to-end functional test:** a functional test run through the real API and chat box rather than by calling the bot's code directly.
- **Error guessing:** choosing test inputs from experience of where defects usually hide.

## Summary

- Functional chatbot testing checks information, decisions, references, defined messages, conversation behaviour, access boundaries and must-never behaviours.
- Expected results come from the policy, defined messages, flow map and test data; write them first, with their source, and trace every test to a rule ID.
- Week 3's techniques all apply: partitions and boundaries for the return window and shipping, a decision table for cancellation, state transitions from the flow map, error guessing.
- The handout's `test_l03_functional.py` plus two extra tests gave **8 passed, 1 xfailed**. Against a copy with `days < 30`, the boundary row (ORD-1004, day 30) caught the **off-by-one defect**: 1 failed, 7 passed, 1 xfailed.
- Mark known, logged defects with **strict `xfail`** and a defect ID (the handout marks DEF-SLOT-01), so the suite stays green and the defects stay visible; `pytest.param` marks a single row of a parametrized table. A fresh finding such as DEF-NLU-01 stays red until it is triaged.
- Design around requirements, not code: the same suite serves the LLM version with exact oracles for IDs and defined messages and meaning-based oracles for free text.

## Additional Resources

- [pytest: How to use skip and xfail to deal with tests that cannot succeed](https://docs.pytest.org/skipping.html): `xfail`, `strict` and reporting expected failures with `-rx`.
- [pytest: How to parametrize fixtures and test functions](https://docs.pytest.org/parametrize.html): `pytest.param` with marks, used to mark a single parametrized case.
- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): why code-based grading (exact and string match) should be used wherever it can.
