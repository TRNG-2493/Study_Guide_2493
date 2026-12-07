# Test Data Generation Agent

> **Goes with:** Lecture 04 (*From Test Cases to Executable Tests*), Topic 1, handout `04-from-test-cases-to-executable-tests.md`. **Folder:** `week09/04-from-test-cases-to-executable-tests/`. **Files:** `plan_data.py` (built in the lecture); `data_planner.md`, `designs/US-205-v2.json`, `shop/cart.html` (starter); `oracle_extra.py`, `test_oracle_vs_shop_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a test data agent adds to a test case, and why the values must be exact.
- **Explain** what a test oracle is, and why ours is our own code, not the AI's arithmetic.
- **Explain** why `expected_total` works in cents.
- **Name** what `check_data` checks, and a wrong row it would still let through.
- **Decide** which data jobs suit an agent and which suit plain code.

## Why This Matters

TC-205-01 says *"SAVE10 on exactly $50.00 → Total is $45.00"*. A person can run that. A script can't: it needs to know **exactly** what to put in the cart, which codes to type in which order, and which text to expect on the page. Lecture 04 turns test cases into running tests, and the first step is giving every test case its exact data.

The dangerous part isn't the inputs; it's the **expected results**. If an agent works out that 10% off $50.00 is $44.00, the test built on it expects $44.00. The shop correctly shows $45.00, the test fails, and someone "fixes" a shop that wasn't broken. A wrong expected result is worse than no test at all. This lesson is about never letting the AI's arithmetic decide what "correct" means.

## The Concept

### 1. What a test data generation agent is

A **test data generation agent** gives each test case the exact values a script needs. Your **data planner** turns one test case into one **data row**:

```json
{"tc_id": "TC-205-04", "subtotal": "60.00", "codes": ["SAVE10", "WELCOME5"], "expected_total": "54.00", "expected_message": "Only one coupon per order"}
```

Inputs (`subtotal`, `codes`) say what to do; expected values (`expected_total`, `expected_message`) say what should happen. The row joins back to its test case by `tc_id`.

**Analogy: a recipe.** "Add some flour and bake until done" works for an experienced cook. A machine needs "250 g flour, 180 °C, 25 minutes". The data planner turns a test case into the machine's recipe.

### 2. Exact formats: rules D1–D5

`data_planner.md` fixes the format of every value:

```text
- [D1] Give exactly one data row for every test case id you are given.
- [D2] subtotal: the cart subtotal from the test case, without "$" and with 2 decimals, e.g. "50.00".
- [D3] codes: the coupon codes typed into the shop, in order, e.g. ["SAVE10"].
- [D4] expected_total: the total the shop should show afterwards, without "$", e.g. "45.00".
- [D5] expected_message: the exact message from the test case's expected result, or null if it gives none.
```

Why so strict? Because the next step is code. `"50"`, `"$50.00"` and `"50.00"` mean the same to a person, but `shop_url + "?subtotal=$50"` doesn't work, and comparing `"45.0"` with `"45.00"` fails. Money is stored as **text** with two decimals, so nothing gets rounded on the way. And `codes` is a **list in order**, because TC-205-04 depends on which coupon came first.

### 3. The oracle: who decides the right answer?

An **oracle** is whatever tells you the right expected result. For US-205 it's the story's rule: SAVE10 takes 10% off $50.00 or more; anything else leaves the total unchanged; a second coupon is rejected. In `plan_data.py` that rule is a few lines of **our own** Python:

```python
def expected_total(subtotal, codes):
    """US-205's rule, written by us, not by the AI: SAVE10 takes 10% off $50.00 or more."""
    cents = round(float(subtotal) * 100)
    if codes and codes[0] == "SAVE10" and cents >= 5000:
        cents = round(cents * 0.9)
    return f"{cents / 100:.2f}"
```

Read it against the story:

- `cents >= 5000`: "$50.00 **or more**". Writing `>` here would be a bug in the oracle.
- `codes[0] == "SAVE10"`: only the **first** code counts, because AC4 says a second coupon is rejected. That's why TC-205-04 (SAVE10 then WELCOME5 on $60.00) expects $54.00.
- `f"{...:.2f}"`: the answer in the same two-decimal text format as D4.

**Work it by hand** for the five test cases: $45.00, $49.99, $60.00, $54.00, $90.00. If your answers match the oracle's, you've just reviewed it, which is exactly what a second person should do with any oracle.

### 4. Why cents?

Computers store ordinary decimal numbers (**floats**) in binary, and most decimal fractions can't be stored exactly. Try it in Python:

```text
>>> 0.1 + 0.2
0.30000000000000004
>>> 1.15 * 100
114.99999999999999
```

Neither is a Python bug; it's how floats work. For money it's dangerous, because tests compare **exactly**. `expected_total` turns dollars into a whole number of cents first (`round(float("1.15") * 100)` is `115`), does the maths in cents, and turns back only at the end. Whole numbers are exact. Real systems often use Python's `decimal` module instead, which is built for exact decimal arithmetic. The rule is the same: **never compare money as floats.**

### 5. The gate: `check_data`

```python
def check_data(test_cases, rows):
    """Gate for the data planner: D1 (one row per test case) and D4 (the right total)."""
    problems = []
    ids = [row.get("tc_id") for row in rows]
    for tc in test_cases:
        if ids.count(tc["id"]) != 1:
            problems.append(f"D1: {tc['id']} has {ids.count(tc['id'])} data rows")
    for row in rows:
        oracle = expected_total(row["subtotal"], row["codes"])
        if row.get("expected_total") != oracle:
            problems.append(f"D4: {row['tc_id']} expects ${row.get('expected_total')}, the rule gives ${oracle}")
    return problems
```

- **D1** loops over the **test cases**, not the rows, so a test case with no row is reported, as is one with two. (The same `count` idea as Monday's P3.)
- **D4** recomputes every expected total with the oracle and compares.

In practice mode (`$env:AI_OFFLINE = "trouble"`) the data planner gets one total wrong:

```text
US-205 | FAILED | data: D4: TC-205-01 expects $44.00, the rule gives $45.00
```

Only checked data is saved, as `runs/US-205/2-data-v2.json`, and only that file is used by the script writer next.

### 6. What the gate can't see

D4 checks that each row is **consistent with itself**: the total matches the row's own subtotal and codes. It doesn't check that the row matches its **test case**. In a test, a data row for TC-205-02 with subtotal `"50.00"` and total `"45.00"` passed the gate: $45.00 is right for $50.00. But TC-205-02 is the **$49.99** boundary test. The boundary had quietly disappeared, and nothing failed.

So a person still reads the data, or the gate grows: for example, a check that each row's subtotal appears in its test case's steps (`"$" + row["subtotal"]` in "Add items totalling $49.99"). D2, D3 and D5 aren't checked in code at all yet.

### 7. The oracle comes from the story, not the shop

It's tempting to write the oracle by copying the discount code from `shop/cart.html`. Don't. If the shop has a bug, a copied oracle has **the same bug**, so every test agrees with the bug and passes. An oracle is only useful if it's **independent** of the code under test: written from the requirement, by someone reading the story. Code that checks code against itself proves nothing.

### 8. Agent or code? Choose per job

Here, code could work out every value itself. So why use an agent at all?

- **Use an agent to read words.** Test cases are written in language: "Add items totalling $49.99", "\"Only one coupon per order\" is shown and SAVE10 stays applied". Turning varied wording into fields is a language job.
- **Use code for anything with an exact rule.** Totals, boundaries, dates exactly 30 days apart. Code is exact, free and gives the same answer every time.
- **Combine them.** The agent proposes; code checks (as `check_data` does). A rule from Week 8's *AI-Generated Test Data* still holds: **seeded code for anything that must be repeatable, AI for ideas, and checks for everything.**

### 9. Data that's true under both readings

Not every story's data is about money. In Lecture 03, a real analyst run asked whether US-312's "10 or more items" means 10 units or 10 different products. Suppose that's still open. A useful trick: **choose data that gives the same expected result under every reading.** Ten different products, one of each, is 10 units **and** 10 products, so it gets free gift wrap either way. The case that differs (10 units of one product) waits for the PO's answer instead of a guessed result.

### 10. Reviewing data as a person

Code checks the arithmetic. A person checks the data makes sense as a test:

1. **Does each row match its test case?** Especially the boundary values (Section 6).
2. **Are messages copied exactly?** One word different and a correct shop fails.
3. **Does anything depend on an open question?** Use Section 9's trick, or wait.
4. **Is anything personal?** Even invented data shouldn't look like a real person.

### 11. Worked example: the oracle, its edges and its gate

Sections 3 to 6 described the oracle and the gate. This lesson-only script tries both on many more cases than the five test cases. Run it in your `04-from-test-cases-to-executable-tests` folder after the lecture:

```python
# oracle_extra.py - the oracle around its boundaries, a rounding question, and what check_data misses
import contextlib
import io
import json
import os
from decimal import ROUND_HALF_UP, Decimal

os.environ["AI_OFFLINE"] = "1"
with contextlib.redirect_stdout(io.StringIO()):    # plan_data.py runs when imported: hide its lines
    from plan_data import check_data, expected_total
from ai import read_file, read_json

# 1. The oracle around the $50.00 boundary, and with different codes
print("1. expected_total")
for subtotal in ["0.00", "49.98", "49.99", "50.00", "50.01", "99.99", "100.00"]:
    print(f"   ${subtotal:>6} + SAVE10 -> ${expected_total(subtotal, ['SAVE10'])}")
for codes in [[], ["save10"], ["WELCOME5"], ["SAVE10", "WELCOME5"], ["BOGUS", "SAVE10"]]:
    print(f"   $ 60.00 + {codes} -> ${expected_total('60.00', codes)}")

# 2. Half a cent: Python's round() and "round half up" disagree
print("2. Rounding 10% off when the result ends in half a cent")
for subtotal in ["50.05", "50.15", "50.25"]:
    exact = Decimal(subtotal) * Decimal("0.9")
    half_up = exact.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    print(f"   ${subtotal}: exact {exact}, oracle ${expected_total(subtotal, ['SAVE10'])}, half up ${half_up}")
differ = 0
for cents in range(5000, 20001):
    subtotal = f"{cents / 100:.2f}"
    half_up = (Decimal(subtotal) * Decimal("0.9")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    differ += expected_total(subtotal, ["SAVE10"]) != str(half_up)
print(f"   subtotals from $50.00 to $200.00 where they differ: {differ} of 15001")

# 3. Practice mode's wrong total, caught by D4
design = json.loads(read_file("designs/US-205-v2.json"))
trouble = read_json(read_file("saved_replies_trouble/data_planner/US-205-v2.txt"))["data"]
print(f"3. Practice mode: {check_data(design['test_cases'], trouble)}")

# 4. What check_data can't see, and two checks that can
rows = read_json(read_file("saved_replies/data_planner/US-205-v2.txt"))["data"]
by_id = {tc["id"]: tc for tc in design["test_cases"]}


def check_rows_match_steps(rows):
    """Each row's subtotal and codes must appear in its own test case's steps."""
    problems = []
    for row in rows:
        steps = " ".join(by_id[row["tc_id"]]["steps"])
        if f"${row['subtotal']}" not in steps:
            problems.append(f"{row['tc_id']}: subtotal ${row['subtotal']} isn't in its steps")
        for code in row["codes"]:
            if f"Enter {code}" not in steps:
                problems.append(f"{row['tc_id']}: code {code} isn't in its steps")
    return problems


def check_d5(rows):
    """D5: a message in quotes in the expected result must be copied exactly."""
    problems = []
    for row in rows:
        expected = by_id[row["tc_id"]]["expected_result"]
        quoted = expected.split('"')[1] if expected.count('"') >= 2 else None
        if row.get("expected_message") != quoted:
            problems.append(f"D5: {row['tc_id']} has message {row.get('expected_message')!r}, "
                            f"the test case says {quoted!r}")
    return problems


moved = [dict(r, subtotal="50.00", expected_total="45.00") if r["tc_id"] == "TC-205-02" else r for r in rows]
moved = [dict(r, expected_message=None) if r["tc_id"] == "TC-205-02" else r for r in moved]
retyped = [dict(r, expected_message="Spend $50 to use SAVE10") if r["tc_id"] == "TC-205-02" else r
           for r in rows]
print("4. Two changed versions of the saved rows")
for name, changed in [("TC-205-02 moved to $50.00", moved), ("TC-205-02's message retyped", retyped)]:
    print(f"   {name}:")
    print(f"     check_data:            {check_data(design['test_cases'], changed) or 'no problems'}")
    print(f"     check_rows_match_steps: {check_rows_match_steps(changed) or 'no problems'}")
    print(f"     check_d5:              {check_d5(changed) or 'no problems'}")
print(f"   the saved rows: {check_rows_match_steps(rows) + check_d5(rows) or 'no problems'}")
```

**What this code does:**

- It imports `check_data` and `expected_total` from your `plan_data.py`. That file has no `if __name__ == "__main__":` guard, so importing it **runs** it: it asks the data planner and saves `runs/US-205/2-data-v2.json` again, exactly as `python plan_data.py` would. `contextlib.redirect_stdout` hides its five printed lines, and offline mode makes the run free and identical.
- **Part 1** runs the oracle on subtotals around $50.00 and on five lists of codes.
- **Part 2** compares the oracle with "round half up" on totals that end in half a cent (Section 12).
- **Part 3** runs the gate on the practice-mode reply, read straight from `saved_replies_trouble/`.
- **Part 4** changes the saved rows in two ways and runs `check_data` and two new checks written in this file: `check_rows_match_steps` (each row's subtotal and codes must appear in its own test case's steps) and `check_d5` (the Your Turn exercise for rule D5).

`python oracle_extra.py` prints:

```text
1. expected_total
   $  0.00 + SAVE10 -> $0.00
   $ 49.98 + SAVE10 -> $49.98
   $ 49.99 + SAVE10 -> $49.99
   $ 50.00 + SAVE10 -> $45.00
   $ 50.01 + SAVE10 -> $45.01
   $ 99.99 + SAVE10 -> $89.99
   $100.00 + SAVE10 -> $90.00
   $ 60.00 + [] -> $60.00
   $ 60.00 + ['save10'] -> $60.00
   $ 60.00 + ['WELCOME5'] -> $60.00
   $ 60.00 + ['SAVE10', 'WELCOME5'] -> $54.00
   $ 60.00 + ['BOGUS', 'SAVE10'] -> $60.00
2. Rounding 10% off when the result ends in half a cent
   $50.05: exact 45.045, oracle $45.04, half up $45.05
   $50.15: exact 45.135, oracle $45.14, half up $45.14
   $50.25: exact 45.225, oracle $45.22, half up $45.23
   subtotals from $50.00 to $200.00 where they differ: 750 of 15001
3. Practice mode: ['D4: TC-205-01 expects $44.00, the rule gives $45.00']
4. Two changed versions of the saved rows
   TC-205-02 moved to $50.00:
     check_data:            no problems
     check_rows_match_steps: ["TC-205-02: subtotal $50.00 isn't in its steps"]
     check_d5:              ["D5: TC-205-02 has message None, the test case says 'Spend $50.00 to use SAVE10'"]
   TC-205-02's message retyped:
     check_data:            no problems
     check_rows_match_steps: no problems
     check_d5:              ["D5: TC-205-02 has message 'Spend $50 to use SAVE10', the test case says 'Spend $50.00 to use SAVE10'"]
   the saved rows: no problems
```

**Reading part 1.** The boundary works as the story says: $49.99 stays $49.99, $50.00 becomes $45.00, $50.01 becomes $45.01. `save10` in lower case gets no discount, because the oracle compares exactly; the story doesn't say whether codes are case-sensitive, so the oracle's choice is a choice someone should confirm. The last line looks innocent: an unknown code **then** SAVE10 on $60.00 gives $60.00, because only the first code counts. Section 13 shows why that one matters.

### 12. Half a cent: a question nobody asked

10% off $50.05 is exactly $45.045. Which is right, $45.04 or $45.05? Part 2 shows the oracle says **$45.04**, while ordinary "round half up" says **$45.05**.

The difference comes from Python's `round()`. It uses **round half to even** (sometimes called banker's rounding): an exact half goes to the even neighbour, so `round(4504.5)` is `4504` and `round(4513.5)` is `4514`. That's why $50.15 agrees (45.135 rounds to 45.14 either way) and $50.05 and $50.25 don't. Between $50.00 and $200.00, **750 of 15,001** possible subtotals give a different total.

Is the oracle wrong? Not exactly. The story says "10% off" and nothing about rounding, so **both** answers are defensible. That's the real finding: the oracle has quietly made a decision the PO never made. It's the same kind of gap the analyst looks for in lesson 01, found by code this time. The fix is a question (*"When 10% off ends in half a cent, do we round up or to the even cent?"*), and then the oracle follows the answer, for example with `Decimal(...).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)` if the PO says round up.

### 13. Worked example: asking the shop the same questions

The five test cases never use $50.05, and never type an unknown code before SAVE10. So what does the shop do? This lesson-only Playwright test asks it, using your oracle for the expected total:

```python
# test_oracle_vs_shop_extra.py - does the demo shop agree with our oracle on cases no test case covers?
import contextlib
import io
import os
import pathlib

import pytest
from playwright.sync_api import Page, expect

os.environ.setdefault("AI_OFFLINE", "1")
with contextlib.redirect_stdout(io.StringIO()):    # plan_data.py runs when imported: hide its lines
    from plan_data import expected_total

CART = pathlib.Path(__file__).resolve().parent / "shop" / "cart.html"


@pytest.fixture
def cart_url():
    return CART.as_uri()


@pytest.mark.parametrize("subtotal, codes", [
    ("50.00", ["SAVE10"]),             # the boundary: both agree
    ("49.99", ["SAVE10"]),             # just below it
    ("50.05", ["SAVE10"]),             # 10% off ends in half a cent: $45.045
    ("60.00", ["BOGUS", "SAVE10"]),    # an unknown code first, then SAVE10
])
def test_shop_total_matches_the_oracle(page: Page, cart_url, subtotal, codes):
    page.goto(cart_url + "?subtotal=" + subtotal)
    for code in codes:
        page.get_by_label("Coupon code").fill(code)
        page.get_by_role("button", name="Apply").click()
    expect(page.get_by_test_id("total")).to_have_text("$" + expected_total(subtotal, codes))
```

It sits in the lecture folder, not in `tests/`, so it gets the shop's address from its own small `cart_url` fixture instead of `tests/conftest.py`'s `shop_url`. It imports the oracle the same way as `oracle_extra.py`.

`python -m pytest -q --tb=no test_oracle_vs_shop_extra.py` printed (run in the cloud workspace for this lesson, with Playwright 1.63 and a small stand-in for pytest-playwright's `page` fixture):

```text
..FF                                                                     [100%]
=========================== short test summary info ============================
FAILED test_oracle_vs_shop_extra.py::test_shop_total_matches_the_oracle[50.05-codes2]
FAILED test_oracle_vs_shop_extra.py::test_shop_total_matches_the_oracle[60.00-codes3]
2 failed, 2 passed in 11.05s
```

With `--tb=short`, the two failures say:

```text
E   AssertionError: Locator expected to have text '$45.04'
E   Actual value: $45.05 
E   AssertionError: Locator expected to have text '$60.00'
E   Actual value: $54.00
```

The shop and the oracle agree on the boundary, and disagree on both new cases:

| Case | Oracle | Shop | Why they differ |
|---|---|---|---|
| $50.05 + SAVE10 | $45.04 | $45.05 | The shop's JavaScript uses `Math.round`, which rounds a half up; Python's `round` rounds a half to even |
| $60.00 + BOGUS, then SAVE10 | $60.00 | $54.00 | The oracle counts only the **first code typed**; the shop counts only the **first coupon applied**, and BOGUS was never applied |

Neither is a shop bug, and neither is an oracle bug. Both are **open questions in the requirement**. For the second one, re-read AC4 v2: *"entering a second coupon shows 'Only one coupon per order' and the first coupon stays applied."* Is an unknown code a "first coupon"? The shop says no; the oracle says yes. Only the PO can say.

What to do with these two tests now:

- **Don't change the oracle to match the shop.** That would make the shop's behaviour "expected" without anyone deciding it (Section 7).
- **Send both questions to the PO**, the same way as the analyst's findings.
- **Keep the tests**, marked `@pytest.mark.xfail(reason="waiting for the PO: rounding")` until the answer comes, so the question stays visible. When the PO answers, update the story (a new version), the oracle and, if needed, the shop.

This is the strongest argument for an independent oracle: because it was written from the story, not copied from the shop, the two could disagree, and their disagreement found two questions nobody had asked.

### 14. Reading parts 3 and 4: what the gate catches, and two new checks

**Part 3** is the class demo: the practice-mode data planner says $44.00 for TC-205-01, and D4 catches it.

**Part 4** shows Section 6's gap and how to close it:

| Changed rows | `check_data` | `check_rows_match_steps` | `check_d5` |
|---|---|---|---|
| TC-205-02 moved to $50.00 (total $45.00, no message) | no problems | subtotal $50.00 isn't in its steps | message `None`, the test case says *Spend $50.00 to use SAVE10* |
| TC-205-02's message retyped as *Spend $50 to use SAVE10* | no problems | no problems | message differs from the test case |
| The saved rows | no problems | no problems | no problems |

`check_data` passes both broken versions, because each row is consistent **with itself**. The two new checks compare each row with **its own test case**, which is where both problems are visible. Notice that each new check catches something the other doesn't. And both pass the real saved rows, so adding them to the gate wouldn't stop a correct run. That's the test for any new gate rule: **it must fail the bad case and pass the good one.**

Why aren't these in `plan_data.py` already? They depend on the design's wording (`"Add items totalling $49.99"`, `"Enter SAVE10"`), which is exactly lesson 03's step vocabulary. A check like this only works when the steps follow it. With a stable vocabulary, it's worth adding.

### 15. Common mistakes and how to spot them

- **Trusting the AI's arithmetic.** Symptom: tests that fail on a correct shop. Fix: an independent oracle in code.
- **Floats for money.** Symptom: `114.99999999999999`. Fix: cents (or `decimal`).
- **Copying the oracle from the shop.** Symptom: a shop bug that every test "expects". Fix: write it from the story.
- **`>` for "or more".** Symptom: the $50.00 boundary test "fails" on a correct shop. Fix: read the story's words into the oracle carefully.
- **Looping over rows, not test cases.** Symptom: a test case with no data is silently skipped. Fix: D1 loops over the test cases.
- **An oracle that decides silently.** Symptom: rounding or "which coupon counts" built into code nobody reviewed. Fix: list every choice the oracle makes that the story doesn't state, and ask the PO.
- **Fixing the oracle to match the shop.** Symptom: a disagreement "solved" by copying the shop's behaviour. Fix: a disagreement is a question for the PO.

## Practice Exercises

All exercises use your `04-from-test-cases-to-executable-tests` folder after Topic 1, in offline mode (`$env:AI_OFFLINE = "1"`) unless stated. Back up any file you change and restore it afterwards.

**Exercise 1: Be the oracle (easy, ✍️).** Work out `expected_total` by hand for: (a) `"50.01"`, `["SAVE10"]`; (b) `"200.00"`, `["WELCOME5", "SAVE10"]`; (c) `"49.99"`, `[]`; (d) `"75.50"`, `["SAVE10"]`. Then paste the function into a Python shell (`python`) and check.

**Exercise 2: Floats on screen (easy).** In a Python shell, try `0.29 * 100` and `round(0.29 * 100)`. Which one does `expected_total` use, and what would go wrong without `round`?

**Exercise 3: A bug in the oracle (medium).** In `plan_data.py`, change `cents >= 5000` to `cents > 5000`. Predict which D4 line appears, then run `python plan_data.py`. Is the shop wrong, the data wrong, or the oracle wrong? Put it back.

**Exercise 4: A boundary disappears (medium).** In `saved_replies/data_planner/US-205-v2.txt`, change TC-205-02's subtotal to `"50.00"` and its expected total to `"45.00"`. Run `python plan_data.py`. Does the gate notice? Write the extra check from Section 6, add it to `check_data` as rule D2, and run again. Restore the file, then run `python plan_data.py` once more so the saved data is correct.

**Exercise 5: Real data (medium, 🤖 Claude).** Delete `replies/data_planner/US-205-v2.txt` if it exists, and run `python plan_data.py` in Claude Code mode. Compare each row with the saved reply. Did Claude use `null` for test cases with no message (D5)? Did any total fail D4?

**Exercise 6: Round half up (easy).** In a lesson-only copy of the oracle (`oracle_half_up_extra.py`, with a new name such as `expected_total_half_up`), use `Decimal` and `ROUND_HALF_UP` instead of `round()`. Run it on $50.05, $50.15 and $50.25. Which totals change? Which oracle would you keep until the PO answers?

**Exercise 7: More questions for the shop (medium).** Add three cases to `test_oracle_vs_shop_extra.py`: `["save10"]` on $60.00, `["SAVE10", "SAVE10"]` on $60.00, and `[" SAVE10"]` (a space before the code) on $60.00. Predict the oracle and the shop for each before running. Read `shop/cart.html` to explain any disagreement, and write the question you'd send the PO.

**Exercise 8: Put the checks in the gate (medium).** In a lesson-only copy of `plan_data.py` (`plan_data_strict_extra.py`), add `check_rows_match_steps` and `check_d5` to the gate. Run it offline and in practice mode. Does anything change for the saved rows? For the practice-mode rows?

**Exercise 9: An oracle for US-312 (harder, ✍️).** Write `gift_wrap_offered(items)` for US-312 v1 (*"Orders of 10 or more items get free gift wrap"*). List every choice your function makes that the story doesn't state (for example units or products, as in Section 9). Turn each one into a question for the PO.

## Knowledge Check

1. What does a test data agent add to a test case?
2. What is an oracle, and why is ours written in code?
3. Why does `expected_total` work in cents?
4. Why does `codes[0] == "SAVE10"` look only at the first code?
5. Give one wrong data row that passes `check_data`.
6. Why must the oracle not be copied from `shop/cart.html`?
7. Why does importing `plan_data.py` run it, and how does `oracle_extra.py` keep that harmless?
8. Why does the oracle give $45.04 for $50.05 + SAVE10, and is that wrong?
9. The shop gives $54.00 for an unknown code then SAVE10 on $60.00; the oracle gives $60.00. Who is right?
10. Why shouldn't you change the oracle to match the shop?
11. What does `check_rows_match_steps` compare that `check_data` doesn't?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Exact values: the subtotal, the codes in order, and the total and message to expect.
2. Whatever tells you the right expected result. The AI's arithmetic can be wrong, and a wrong expected result fails a correct shop, so our own code applies the story's rule.
3. Floats can't store most decimal fractions exactly; whole cents are exact, so comparisons work.
4. AC4: a second coupon is rejected, so only the first one can give a discount.
5. A row consistent with itself but not with its test case, e.g. TC-205-02 with $50.00 → $45.00 instead of $49.99 → $49.99.
6. A shop bug would be copied into the oracle, so the tests would "expect" the bug and pass.
7. It has no `if __name__ == "__main__":` guard, so its main code runs on import. The script turns on offline mode (free and identical) and hides the printed lines with `redirect_stdout`.
8. Python's `round()` rounds an exact half to the even neighbour (4504.5 → 4504). The story doesn't say how to round, so it's a choice, not a mistake, and it needs the PO's answer.
9. Neither, yet: AC4 doesn't say whether an unknown code counts as a "first coupon". It's a question for the PO.
10. The shop would become its own oracle: its behaviour would be "expected" without anyone deciding it, and a bug in it could never be found.
11. Each row against its **own test case's steps** (subtotal and codes), not just against itself. It catches a row that drifted to another test's values.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Test data** | The exact values a test uses: inputs and expected results |
| **Data row** | One test case's data, joined to it by `tc_id` |
| **Oracle** | Whatever tells you the right expected result; here, our own code for US-205's rule |
| **Independent oracle** | An oracle written from the requirement, not from the code under test |
| **Float** | Python's ordinary decimal number, stored in binary and often slightly inexact |
| **Round half to even** | Python's `round()`: an exact half goes to the even neighbour (4504.5 → 4504); also called banker's rounding |
| **Round half up** | An exact half always goes up (4504.5 → 4505); JavaScript's `Math.round` does this for positive numbers |
| **Open question (in data)** | A choice the oracle or the shop has to make that the story doesn't state |

## Summary

- The **data planner** turns each test case into an exact **data row**, in fixed formats (D1–D5).
- An **independent oracle** in our own code recomputes every expected total (D4); the AI's arithmetic never decides.
- Money is handled in **cents** (or `decimal`), never compared as floats.
- The gate checks each row against itself, not against its test case, so **a person still reads the data**.
- **Agents read words; code does exact rules; checks cover everything.**
- Run the oracle on **more cases than the test cases**: rounding and "which coupon counts" are two open questions an independent oracle found.
- New gate rules compare each row with **its own test case**; a good new rule fails the bad case and passes the good one.

## Additional Resources

- [Python tutorial: Floating-point arithmetic](https://docs.python.org/3/tutorial/floatingpoint.html): why `0.1 + 0.2` isn't `0.3`.
- [Python `decimal` module](https://docs.python.org/3/library/decimal.html): exact decimal arithmetic for money.
