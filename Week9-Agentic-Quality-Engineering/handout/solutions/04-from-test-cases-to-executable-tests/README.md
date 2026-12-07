# Lecture 04 Solution: From Test Cases to Executable Tests

These are the finished `plan_data.py` and `make_tests.py`, with every `YOUR PART` block filled in. Compare them with yours **after** you've tried the lecture yourself. To run them, copy them into your `04-from-test-cases-to-executable-tests` folder.

## What We Achieved

Lecture 03 ended with test cases written in words. After Lecture 04 they are **tests that run**:

- **Every test case has exact data.** The data planner gives subtotals, codes and expected results in fixed formats.
- **The AI's expected results are never trusted on their own.** Our own oracle, written from the story's rule, checks every expected total. An LLM is weak at exact arithmetic, and it can't be its own oracle.
- **AI-written test code is checked before it runs.** The script writer uses only the locator map, and the gate rejects brittle CSS/XPath locators and fixed waits, the two classic causes of brittle and flaky UI tests.
- **Agent output becomes one runnable, traceable file.** `tests/test_us_205.py` is generated, never hand-edited, and every test says which test case and acceptance criteria it checks.
- **The tests find real bugs.** A "20% off" bug in the shop fails exactly the tests whose comments point to AC1 and AC4.

## What Each Part Does

| Topic | Where | What was added | Why (the AI reason) |
|---|---|---|---|
| 1. Test data agent | `expected_total()` in `plan_data.py` | SAVE10 first, subtotal ≥ 5000 cents → 10% off | An LLM's arithmetic is a claim, not a fact. The oracle comes from the story, not from the AI or the shop |
| 2. Script agent | `check_script()` in `make_tests.py` | PW3 no `page.locator(`; PW5 no `time.sleep`/`wait_for_timeout` | An LLM writes code like the code it has seen most, which often has brittle selectors and sleeps |
| 3. Mapping | `make_tests.py` | `# TC-205-04 checks AC4: ...` above each test | When an AI wrote a test, you need to know what it was for, to tell a shop bug from a wrong test |

## Expected Output

In **offline mode** (exactly). In Claude Code mode, data and code differ, but the totals must be the same (the gate makes sure) and the five tests must pass.

`python plan_data.py`:

```text
TC-205-01 | $50.00 | SAVE10 | expects $45.00
TC-205-02 | $49.99 | SAVE10 | expects $49.99
TC-205-03 | $60.00 | BOGUS | expects $60.00
TC-205-04 | $60.00 | SAVE10 then WELCOME5 | expects $54.00
TC-205-05 | $100.00 | SAVE10 | expects $90.00
```

`python make_tests.py`:

```text
TC-205-01 | OK | checks AC1
TC-205-02 | OK | checks AC2
TC-205-03 | OK | checks AC3
TC-205-04 | OK | checks AC4
TC-205-05 | OK | checks AC1
Saved tests/test_us_205.py
```

`python -m pytest -v tests`: `5 passed`.

## Every Gate, Seen Working

| Check | How you saw it |
|---|---|
| D4 (the oracle) | Practice mode: TC-205-01 at $44.00 → `FAILED | data: D4: TC-205-01 expects $44.00, the rule gives $45.00` |
| PW3 + PW5 | Practice mode: TC-205-02 with `#coupon` and `time.sleep` → `FAILED | PW3: ...; PW5: ...` |
| The tests themselves | Instructor demo: a "20% off" bug fails TC-205-01, 04 and 05 (AC1, AC4) |

## Next

Lecture 05 tests the same rules through the shop's **API**: an agent plans requests, and code sends them to a mock API and checks the responses.
