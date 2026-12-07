# Testing Agents Against Mocked APIs

> **Goes with:** Lecture 05 (*Building an API Testing Agent*), Topic 2, handout `05-building-an-api-testing-agent.md`. **Folder:** `week09/05-building-an-api-testing-agent/`. **Files:** `api_run.py` (built in the lecture); `mock_api.py`, `plans/sample.json` (starter); `detection_table_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why agent-planned API tests run against a mock first.
- **Name** the common kinds of test double, and say which one `mock_api.py` is.
- **Explain** bug modes as mutants: killed, or survived.
- **Explain** why a plan must pass against a correct API before its bug-catching means anything.
- **Describe** mock drift, and how to keep a mock honest.

## Why This Matters

A test that has never failed proves nothing. On Tuesday you proved the Playwright tests could fail by breaking `shop/cart.html` on purpose. The same question applies to API tests: if the coupon rule broke tomorrow, would your plan notice?

You can't ask a real API to break on purpose, and you certainly shouldn't let an agent's first plan loose on one. A **mock** solves both problems. It's safe to call, it answers the same way every time, and it can be told to get one rule wrong, so you can watch which tests catch it.

## The Concept

### 1. Why test against a mock first

A **mocked API** answers like the real one, following its specification, but runs on your own computer. Four reasons to start there:

1. **Safety.** A wrong request can't hurt anything on `127.0.0.1`.
2. **Availability.** It starts in milliseconds. The real API may not even exist yet when the story is tested.
3. **The same start every time.** `start_mock()` begins with no carts, so every run is repeatable.
4. **Failures on demand.** A mock can be told to get a rule wrong. A real API can't.

**Analogy: a flight simulator.** Pilots practise engine failures in a simulator, not on a passenger flight. The simulator behaves like the real plane, it's safe to crash, and the instructor can switch on a failure whenever they like.

### 2. Kinds of test double

**Test double** is the general name for anything that stands in for a real part of a system in a test. The common kinds:

| Kind | What it does |
|---|---|
| **Dummy** | Passed around, never used |
| **Stub** | Gives fixed answers to the calls a test makes |
| **Spy** | A stub that also records how it was called |
| **Mock** (strict sense) | Set up with expectations about the calls it should receive |
| **Fake** | A working, simplified implementation |

By that list, `mock_api.py` is really a **fake**: it has real coupon logic, a real store of carts and real HTTP. Everyday speech calls it a "mock API", and so does this course. The difference matters when you build one: a stub is enough to test how a client handles one fixed reply; a fake is needed to test **rules**, because it must apply them.

You've used a double on the other side of the pipeline all week, too: **offline mode** replaces the AI with saved replies. So this pipeline runs with a double for the model and a fake for the API, and neither is a live service.

### 3. The mock follows the specification

The specification comes first; the mock copies it. If they disagree, **the mock is wrong**. Here's the heart of `mock_api.py`'s coupon endpoint:

```python
                if cart["coupon"] and bug != "second_coupon_allowed":
                    return self.send(409, {"error": "Only one coupon per order"})
                if body.get("code") != "SAVE10":
                    return self.send(400, {"error": "Coupon code not recognised"})
                cents = round(float(cart["subtotal"]) * 100)
                if cents < 5000:
                    return self.send(400, {"error": "Spend $50.00 to use SAVE10"})
                if bug != "no_discount":
                    cart["total"] = f"{round(cents * 0.9) / 100:.2f}"
```

Each `if` is one sentence of `api_spec.md` or US-205: a second coupon gives 409, an unknown code 400, under $50.00 400, otherwise 10% off. The order matters too: a second coupon is refused **before** its code is even looked at.

### 4. Bug modes are mutants

**Mutation testing** is an old idea: make one small, deliberate change to a system (a **mutant**), run the tests, and see whether any fail. If one does, the mutant is **killed**. If none does, it **survives**, and a surviving mutant is a bug your tests would miss.

The mock's **bug modes** are hand-made mutants. Each is one condition in the code above:

| `MOCK_BUG` | What changes | Which US-205 rule breaks |
|---|---|---|
| `no_discount` | SAVE10 is accepted but takes nothing off | AC1 |
| `second_coupon_allowed` | A second coupon isn't refused | AC4 |

Each mutant is a one-line difference from correct behaviour. That's deliberate: real bugs are usually small, and tests that only catch big ones aren't much protection.

### 5. Reading the results as a detection table

Run the checked plan against each mode (lesson 04 adds the checks). Lay the results out as a table:

| Mode | TC-205-01 | TC-205-02 | TC-205-03 | TC-205-04 | TC-205-05 | Killed? |
|---|---|---|---|---|---|---|
| none (control) | PASS | PASS | PASS | PASS | PASS | — |
| `no_discount` | **FAIL** | PASS | PASS | PASS | **FAIL** | Yes |
| `second_coupon_allowed` | PASS | PASS | PASS | **FAIL** | PASS | Yes |

Read it in two directions. **Down a column:** which mutants does this test case kill? TC-205-02 and TC-205-03 kill none; they guard rules no mode breaks. **Across a row:** which tests notice this bug? `no_discount` is caught twice, which is good redundancy.

The first row matters most. It's the **control**: the plan against a correct API. Every test must pass there, or nothing below it means anything.

### 6. A perfect score you can't trust

Suppose someone hands you a plan whose TC-205-01 expects a total of `"50.00"` (copied, say, from a buggy staging server). In a test against the mock:

```text
no bug:          TC-205-01 | FAIL | RS2: total is '45.00', expected '50.00'
no_discount:     TC-205-01 | PASS | -
```

It **fails** against the correct API and **passes** against the broken one: exactly backwards. And if a plan fails on everything, it "catches" every mutant: a smoke alarm that's always ringing detects every fire. That's why the control row comes first. **A detection score means nothing without a clean control.** Lesson 07 adds checks that stop such a plan before it ever runs.

### 7. Survivors point at missing tests

In Lecture 06, two more modes join the mock: `missing_coupon` (the cart arrives without its `coupon` field) and `total_as_number` (the total arrives as `45.0`, a number, instead of `"45.00"`). Lecture 05's checks only compare status, total and error, so `missing_coupon` **survives** them: every test passes, because no plan expects a `coupon` field. A survivor isn't a failure of the mock. It's a precise message: *your tests don't look at this*. Lecture 06's schema check is the test that kills it.

### 8. Timeouts are a simple performance check

`send_all` gives every request `timeout=5`. A response slower than 5 seconds raises an error instead of waiting forever. That isn't performance testing (load, many users, percentiles), but it catches the gross cases for free on every request. Set a timeout well above normal response times, so only a real slowdown crosses it; otherwise the timeout itself makes tests flaky.

### 9. Keeping the mock honest

A mock is only useful while it behaves like the real API. When they drift apart, tests pass against the mock and mean nothing. This is **mock drift**, the main risk of the whole approach. Three habits help:

- **Keep it small and close to the spec.** `mock_api.py` is about 60 lines. A mock that grows its own features becomes a second product nobody owns.
- **Check the mock with the same schemas and contracts** as the real API (Lecture 06). If the API team changes the specification, the mock fails those checks too.
- **Run the same plans against a test environment** regularly. A difference is either a real bug or drift; both are worth knowing.

**An illustrative scenario** (invented for this course): a team's payments mock returned 201 for every payment, as the original specification said. The real API later switched to 200, the specification page was updated, and nobody touched the mock. Hundreds of tests stayed green until a production client that checked for 201 treated every payment as failed.

There's a trap for agent pipelines here: a mock **generated by an AI from the real API's responses** copies the real API's bugs. Build a mock from the specification and the story, like the expected results themselves.

### 10. Worked example: the detection table, by code

Section 5's table was filled in by hand from three runs. This lesson-only script builds it by code, adds a fourth mode, builds a "copied" plan the way Section 6 describes, and checks the mock against the specification. Run it in your `05-building-an-api-testing-agent` folder after Topic 4, when `runs/US-205/3-api-plan-v2.json` exists:

```python
# detection_table_extra.py - which bug mode does each test case catch? With a control run first.
import contextlib
import io
import json
import re

with contextlib.redirect_stdout(io.StringIO()):    # api_run.py runs its plan when imported: hide it
    from api_run import check_response, send_all
from mock_api import start_mock

with open("runs/US-205/3-api-plan-v2.json", encoding="utf-8") as f:
    PLANS = json.load(f)
MODES = [None, "no_discount", "second_coupon_allowed", "missing_coupon"]


def run(plans, mode):
    """Run every plan against the mock in one mode; return {tc_id: "PASS" or "FAIL"}."""
    base_url, server = start_mock(mode)
    results = {p["tc_id"]: "FAIL" if check_response(p["expect"], send_all(base_url, p["requests"])) else "PASS"
               for p in plans}
    server.shutdown()
    return results


def table(title, plans):
    print(title)
    print("   mode                    " + " ".join(p["tc_id"][-2:] for p in plans) + "   caught?")
    for mode in MODES:
        results = run(plans, mode)
        cells = " ".join("F " if results[p["tc_id"]] == "FAIL" else ". " for p in plans)
        failed = "FAIL" in results.values()
        if mode is None:
            caught = "control: FAILS" if failed else "control: ok"
        else:
            caught = "yes" if failed else "NO"
        print(f"   {str(mode):22}  {cells}  {caught}")


# 1. The checked plan from api_plan.py
table("1. The agent's checked plan (F = FAIL, . = PASS)", PLANS)


# 2. A plan whose expectations were copied from a buggy API (the no_discount mock)
def copied_from(mode):
    base_url, server = start_mock(mode)
    copied = []
    for plan in PLANS:
        body = send_all(base_url, plan["requests"]).json()
        expect = dict(plan["expect"])
        for field in ["total", "error"]:
            if field in expect:
                expect[field] = body.get(field)           # whatever the API said, it "expects"
        copied.append(dict(plan, expect=expect))
    server.shutdown()
    return copied


table("2. The same plan, with expectations copied from the no_discount mock", copied_from("no_discount"))

# 3. Drift check: does the mock use only the error messages the specification lists?
spec = open("api_spec.md", encoding="utf-8").read()
mock = open("mock_api.py", encoding="utf-8").read()
in_spec = set(re.findall(r'"error": "([^"]+)"', spec))
in_mock = set(re.findall(r'"error": "([^"]+)"', mock))
print("3. Error messages")
print(f"   in the mock but not in the spec: {sorted(in_mock - in_spec) or 'none'}")
print(f"   in the spec but not in the mock: {sorted(in_spec - in_mock) or 'none'}")
```

**What this code does:**

- It imports `check_response` and `send_all` from your `api_run.py` (hiding the lines that file prints when imported) and runs every plan against a fresh mock for each mode.
- `table()` prints one row per mode: `F` for FAIL, `.` for PASS, and whether the mode was caught. The first row is always the control.
- `copied_from()` builds a plan the wrong way on purpose: it runs the real plan against a buggy mock and writes down whatever came back as the expected `total` or `error`. That's exactly "expectations copied from the system under test".
- Part 3 collects every `"error": "..."` message from `api_spec.md` and from `mock_api.py` with a regular expression, and compares the two sets.

`python detection_table_extra.py` prints:

```text
1. The agent's checked plan (F = FAIL, . = PASS)
   mode                    01 02 03 04 05   caught?
   None                    .  .  .  .  .   control: ok
   no_discount             F  .  .  .  F   yes
   second_coupon_allowed   .  .  .  F  .   yes
   missing_coupon          .  .  .  .  .   NO
2. The same plan, with expectations copied from the no_discount mock
   mode                    01 02 03 04 05   caught?
   None                    F  .  .  .  F   control: FAILS
   no_discount             .  .  .  .  .   NO
   second_coupon_allowed   F  .  .  F  F   yes
   missing_coupon          F  .  .  .  F   yes
3. Error messages
   in the mock but not in the spec: ['Not found']
   in the spec but not in the mock: none
```

### 11. Reading part 1: a "survivor" that isn't a mutant

The first three rows are Section 5's table: the control passes, `no_discount` is caught by TC-205-01 and TC-205-05, and `second_coupon_allowed` by TC-205-04.

The fourth row looks alarming: `missing_coupon` passes every test, so it seems to survive. But look at Lecture 05's `mock_api.py`: it only checks `bug != "second_coupon_allowed"` and `bug != "no_discount"`. It has **no** `missing_coupon` mode. `start_mock("missing_coupon")` quietly starts a **correct** mock, and the row is just a second control.

That's a trap worth remembering. A bug mode the mock doesn't know isn't an error; it's silently ignored. You'd conclude "our tests miss `missing_coupon`" when in fact nothing was broken. Two habits prevent it:

1. **A mock should refuse names it doesn't know.** One line at the top of `start_mock`, such as `if bug not in (None, "no_discount", "second_coupon_allowed"): raise ValueError(bug)`, would turn the mistake into an error. (Not run in this session: `mock_api.py` is a starter file and stays as it is.)
2. **Check that a mutant really changes something.** If a mode's responses are identical to the control's, the mode isn't running.

Lecture 06's `mock_api.py` does add `missing_coupon` and `total_as_number`. Run the same plan against that mock and `missing_coupon` really does survive Lecture 05's checks, because none of them looks at the `coupon` field. That's what lesson 05's schema check (RS3) is for.

### 12. Reading part 2: the copied plan, made by code

Section 6 described a plan copied from a buggy server. Part 2 makes one: every expected total and error was recorded from the `no_discount` mock. Read its rows from the top:

- **Control: FAILS.** TC-205-01 and TC-205-05 now expect the undiscounted totals ($50.00 and $100.00), so they fail against the **correct** API.
- **`no_discount`: no failures.** The plan agrees perfectly with the bug it was copied from.
- **`second_coupon_allowed` and `missing_coupon`: "caught"**, but only because TC-205-01 and TC-205-05 fail in **every** mode, the control included.

On a scoreboard that counts caught modes, this plan scores 2 out of 3, almost as good as the real plan. It's useless: it fails a correct API and passes the exact bug it was copied from. **A detection score means nothing until the control row is all PASS.** Read the control first, every time.

Notice also how easy the copied plan was to make. `copied_from()` is a dozen lines, and an agent given "here are some responses from staging, write the expectations" would do the same thing in one call. Lesson 07 adds checks that catch it.

### 13. Reading part 3: is the mock drifting?

The drift check compares the mock's error messages with the specification's:

- **Every message in the spec is in the mock.** Good: the mock can produce every documented error.
- **The mock also says `Not found`**, which the spec never lists. It's what the mock answers to a `GET` or `POST` on a path the spec doesn't define, such as `POST /carts/c1/gift-wrap`. (A method the mock has no handler for at all, such as the practice-mode plan's `PUT`, gets Python's own `501 Unsupported method` page instead, which isn't even JSON.)

Is that drift? Not exactly. The spec says nothing about undefined paths, and the mock had to answer something. But it **is** behaviour no document describes. Two good outcomes: add *"404 Not Found: {"error": "Not found"} for any other path"* to `api_spec.md`, so the mock and spec agree again; or accept it knowingly, because RQ2 stops plans from ever calling an undefined path. The bad outcome is not noticing.

A check like part 3 is cheap and should run whenever either file changes. It won't catch every kind of drift (it doesn't compare statuses, for example), but it catches the commonest kind: a message changed in one place and not the other.

### 14. Mutants you could add

Two mutants cover two of US-205's four criteria. A fuller set would give every criterion at least one:

| Criterion | Possible mutant | Which test should catch it |
|---|---|---|
| AC1: 10% off $50.00 or more | Boundary moved to "more than $50.00" | TC-205-01 ($50.00) |
| AC2: under $50.00 refused, with a message | A different message text | TC-205-02 |
| AC3: unknown codes refused | Lower-case `save10` accepted | None yet: no test case types `save10` |
| AC4: only one coupon | `second_coupon_allowed` (exists) | TC-205-04 |

Writing the table is already useful: the AC3 row shows a mutant **no** test case would catch, which is a question for the designer (is `save10` a valid test?) and maybe for the PO (are codes case-sensitive? Tuesday's oracle lesson asked the same). Each new mutant is a line or two in the mock. Each must be **one** small change, so a failure points at exactly one rule.

### 15. Common mistakes and how to spot them

- **No control run.** Symptom: a great detection score from a plan that fails a correct API. Fix: run with no bug first.
- **Bug modes left on.** Symptom: unexpected FAILs in a normal run. Fix: `Remove-Item Env:MOCK_BUG` after practising.
- **Treating a survivor as fine.** Symptom: "all PASS" against a bug mode. Fix: a survivor names a missing check.
- **A mock that drifts.** Symptom: green tests, broken production. Fix: one spec, checked against both.
- **A mock built from real responses.** Symptom: the mock "has" the real API's bugs. Fix: build it from the spec.
- **A bug mode the mock doesn't know.** Symptom: a "survivor" that behaves exactly like the control. Fix: make the mock refuse unknown names, and compare a mode's responses with the control's.
- **Undocumented mock behaviour.** Symptom: the mock answers something the spec never mentions. Fix: add it to the spec, or decide knowingly that tests never reach it.

## Practice Exercises

All exercises use your `05-building-an-api-testing-agent` folder, after Topic 4 of the handout unless stated. Back up any file you change and restore it afterwards.

**Exercise 1: Predict the table (easy, ✍️).** Before running anything, fill in Section 5's table from the plan lines in the handout's Topic 3 checkpoint and the code in Section 3. Then run `python api_run.py` with each `MOCK_BUG` value and compare.

**Exercise 2: Which double? (easy, ✍️).** Name the kind of test double for each: (a) offline mode's saved replies; (b) `mock_api.py`; (c) a function that always returns `{"total": "45.00"}`; (d) a fake API that also writes down every request it receives.

**Exercise 3: Backwards results (medium).** Back up `runs/US-205/3-api-plan-v2.json`. Change TC-205-01's expected total to `"50.00"`. Run `python api_run.py` with no bug, then with `no_discount`. Explain Section 6's warning in your own words. Restore the file (or run `python api_plan.py` again).

**Exercise 4: Your own mutant (medium).** Back up `mock_api.py`. Change `if cents < 5000:` to `if cents <= 5000:` (SAVE10 refused on exactly $50.00). Predict which test cases fail, then run `python api_run.py`. Is the mutant killed? By which test, and why only that one? Restore the backup.

**Exercise 5: Drift (harder, ✍️).** The API team changes the 409 message to "One coupon per order". `api_spec.md` is updated; `mock_api.py` isn't. What do your tests say against the mock? Against the real API? Write two habits from Section 9 that would have shown the difference, and when.

**Exercise 6: A fifth row (easy).** Add `"total_as_number"` to `MODES` and run the script in your Lecture 05 folder. Predict the row first. What does it tell you about Lecture 05's `mock_api.py`?

**Exercise 7: Copy from another bug (medium).** Change part 2 to copy expectations from `second_coupon_allowed` instead of `no_discount`. Predict the control row and the `second_coupon_allowed` row, then run it. Is the result as misleading as the `no_discount` copy?

**Exercise 8: Compare statuses too (medium).** Extend part 3 to collect `send(NNN, ...)` status codes from `mock_api.py` and `NNN` codes from `api_spec.md`. Does any status appear in one and not the other?

**Exercise 9: Design a mutant (harder, ✍️).** Pick the AC3 row from Section 14. Write the one-line change that would turn it into a bug mode (as a comment, without editing `mock_api.py`), the test case you'd add to catch it, and its expected response from `api_spec.md`.

## Knowledge Check

1. Give three reasons to test against a mock before a real API.
2. Which kind of test double is `mock_api.py`, and why?
3. What does it mean for a mutant to be killed, or to survive?
4. Why must the control run (no bug) pass before a detection score means anything?
5. What does a surviving mutant tell you?
6. What is mock drift, and how do you notice it?
7. Why does `missing_coupon` pass every test in the Lecture 05 folder?
8. How do you tell a real surviving mutant from a bug mode that isn't running?
9. The copied plan "catches" two of three bug modes. Why is it still useless?
10. What does the drift check find, and what are the two good ways to deal with it?
11. Which US-205 criterion has no mutant and no test case that would catch a case-sensitivity bug?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Any three of: safe, always available, the same start every run, failures on demand.
2. A fake: a working, simplified implementation with real rules, a real cart store and real HTTP.
3. Killed: at least one test fails when the mutant is switched on. Survived: no test fails.
4. A plan that fails against a correct API "catches" every bug by failing on everything; its score is meaningless.
5. That no test checks the thing the mutant broke: a missing check.
6. The mock no longer behaves like the real API; check both against the same spec, schemas and contracts, and run plans against a test environment too.
7. Lecture 05's `mock_api.py` has no `missing_coupon` mode, so `start_mock("missing_coupon")` quietly runs a correct mock: the row is a second control.
8. Compare the mode's responses with the control's: if they're identical, the mode isn't running. Better still, make the mock refuse names it doesn't know.
9. Its control row fails: it fails the correct API, and passes the bug it was copied from. Its "catches" are the same two failures it has in every mode.
10. The mock's `Not found` message (for undefined paths) isn't in the spec. Either add it to the spec, or accept it knowingly because RQ2 stops plans from calling undefined paths.
11. AC3 (unknown codes): no test types `save10` in lower case, so a mock that accepted it would survive.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Mocked API** | A pretend API on your own computer that answers like the real one |
| **Test double** | Anything that stands in for a real part of a system in a test |
| **Fake** | A test double with a working, simplified implementation |
| **Bug mode** | A switch that makes the mock break one rule on purpose |
| **Mutant** | A small, deliberate change to a system, used to test the tests |
| **Killed / survived** | A mutant some test catches / one no test catches |
| **Control run** | The run with no bug, which every test must pass |
| **Mock drift** | A mock that no longer behaves like the real API |
| **Control run** | The plan against the correct mock; it must be all PASS before any other row means anything |
| **Silent bug mode** | A mode name the mock doesn't know, which quietly runs the correct mock |
| **Drift check** | A comparison of the mock with its specification (here, their error messages) |

## Summary

- Agent-planned API tests run against a **mock** first: safe, available, repeatable, and able to fail on demand.
- `mock_api.py` is a **fake**: it applies the spec's rules for real.
- **Bug modes are mutants**; read the results as a detection table, **control row first**.
- A **survivor** names a missing check; a plan that fails the control can't be trusted at all.
- Keep the mock **honest**: small, built from the spec, checked like the real API.
- Build the detection table **by code**, and read the **control row first**: a copied plan scored 2 of 3 while failing the correct API.
- A bug mode the mock doesn't know looks like a survivor; a **drift check** keeps mock and specification in step.

## Additional Resources

- [Martin Fowler: Test Double](https://martinfowler.com/bliki/TestDouble.html): dummies, stubs, spies, mocks and fakes.
- [Wikipedia: Mutation testing](https://en.wikipedia.org/wiki/Mutation_testing): killed and surviving mutants.
