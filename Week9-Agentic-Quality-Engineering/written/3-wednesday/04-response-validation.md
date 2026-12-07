# Response Validation

> **Goes with:** Lecture 05 (*Building an API Testing Agent*), Topic 4, handout `05-building-an-api-testing-agent.md`. **Folder:** `week09/05-building-an-api-testing-agent/`. **Files:** `api_run.py` (built in the lecture); `api_spec.md`, `mock_api.py` (starter); `response_table_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what response validation compares, and why the status comes first.
- **Predict** a PASS or FAIL line by hand from a plan and a response.
- **Explain** why `45.0` and `"45.00"` are different answers.
- **Triage** a FAIL: is the API wrong, or the plan?
- **Name** parts of a response worth checking beyond the body.

## Why This Matters

In Topic 2, with the `no_discount` bug on, `try_mock.py` showed the cart after SAVE10:

```text
POST /carts/c1/coupon      200 {'cart_id': 'c1', 'subtotal': '50.00', 'total': '50.00', 'coupon': 'SAVE10'}
```

Status 200, a tidy cart, and a wrong total. Yet `python api_run.py plans/sample.json` still said `TC-205-01 | PASS | -`, because nothing compared the response with the plan yet. **You** had to spot the bug. With five test cases, maybe you would. With five hundred, run on every change at 2 a.m. in a pipeline, nobody would. A test is only a test when **code** compares what came back with what was expected and says, in one line, whether they match. That's response validation.

## The Concept

### 1. What response validation is

**Response validation** compares the response the API actually sent with what the plan's `expect` says it should be. We check two things, as in Week 7:

- **RS1: the status code.** 200, 400, 409...
- **RS2: the body fields that matter for the test case**: the `total` for a discount, the `error` for a rejection.

Every test case gets exactly one line: **PASS**, or **FAIL** with exactly what differed.

**Analogy: checking a delivery against the order form.** You don't just see that a box arrived (status 200). You open it and compare each item with the form, and if something's wrong, you write down exactly what: "ordered 45, got 50".

### 2. The check: `check_response`

```python
def check_response(expect, response):
    """Response validation: rules RS1 (status) and RS2 (fields) against the plan's "expect"."""
    problems = []
    if response.status_code != expect["status"]:
        problems.append(f"RS1: status {response.status_code}, expected {expect['status']}")
    body = response.json()
    for field in ["total", "error"]:
        if field in expect and body.get(field) != expect[field]:
            problems.append(f"RS2: {field} is {body.get(field)!r}, expected {expect[field]!r}")
    return problems
```

- **RS1 first.** A wrong status usually means the rule wasn't applied at all, so it's the most important difference to report.
- **Only the fields the plan mentions** (`field in expect`). A rejection plan doesn't expect a total, so none is checked.
- **`body.get(field)`** gives `None` instead of crashing when a field is missing, so the line says `total is None` rather than stopping the run.
- **`!r`** shows a value as Python writes it: `'45.00'` with quotes is text, `45.0` without is a number. That detail becomes important in Section 5.

### 3. Predict a line by hand

TC-205-04's plan expects `{"status": 409, "error": "Only one coupon per order"}`. Turn on `MOCK_BUG=second_coupon_allowed`. Work through the mock's code from lesson 02: the second coupon (WELCOME5) isn't refused, so it goes on to the code check, and WELCOME5 isn't SAVE10. The response is 400 "Coupon code not recognised". Both checks differ:

```text
TC-205-04 | FAIL | RS1: status 400, expected 409; RS2: error is 'Coupon code not recognised', expected 'Only one coupon per order'
```

Predicting first, then running, is how you learn what each line means. And it shows something useful: the FAIL line doesn't say "second coupon allowed". It shows the **symptom**; you work out the cause.

### 4. The run loop

The bottom of `api_run.py` runs the whole saved plan:

```python
base_url, server = start_mock(os.environ.get("MOCK_BUG"))
for plan in plans:
    problems = check_response(plan["expect"], send_all(base_url, plan["requests"]))
    print(f"{plan['tc_id']} | {'FAIL' if problems else 'PASS'} | {'; '.join(problems) or '-'}")
server.shutdown()
```

One mock serves the whole run, but each plan still creates its own cart, so the test cases stay isolated. `'; '.join(problems) or '-'` prints the problems, or a dash when there are none. With no bug, all five lines say PASS.

### 5. Exact values and types

Response validation compares **exactly**. Lecture 06 gives the mock a bug mode, `total_as_number`, where the total comes back as a **number**. Today's `api_run.py` (RS1 and RS2 only) reports it like this:

```text
TC-205-01 | FAIL | RS2: total is 45.0, expected '45.00'
```

(Lecture 06's runner adds its schema check to the same line: `; RS3: 45.0 is not of type 'string'`.) To a person, 45.0 and "45.00" look the same. The check still fails, and it's right to. `api_spec.md` says *"Money is always a string with 2 decimals"*. A consumer that formats money from text, or compares strings, breaks on a number. The API has changed its **type**, and that's a real change for every program that reads it.

When is exact comparison **wrong**? When a value legitimately varies: a timestamp, a generated id like `c1`, a random token. The plan shouldn't expect an exact value for those. That's why our plans never expect a `cart_id`. Lecture 06's schema check covers "the right type and format" for fields like that.

### 6. Reading the bug-mode results

| Mode | Fails | Why |
|---|---|---|
| `no_discount` | TC-205-01, TC-205-05 | Their totals depend on the discount |
| `second_coupon_allowed` | TC-205-04 | The only plan with two coupons |

Why does TC-205-04 **pass** with `no_discount`, although its cart had SAVE10 applied? Its plan expects only the 409 status and the error message for the **last** response. The total never comes into it. That's not a mistake; it's what TC-205-04 is about. But it means a discount bug can't be found by TC-205-04 through the API, while on Tuesday the Playwright TC-205-04 failed when the shop's discount was broken, because the page test also checked the total ($54.00). **What a test checks is decided by its expectations, not by its name.**

### 7. A FAIL: is the API wrong, or the plan?

A FAIL says the response and the expectation disagree. It doesn't say which one is wrong. Before reporting a bug, check the expectation against its sources, in order:

1. **The test case.** Does the plan's expectation match it? (TC-205-01: "Total is $45.00"; the plan expects `"45.00"`. ✔)
2. **The story.** Does the test case match the criterion? (AC1: 10% off $50.00 or more. ✔)
3. **The specification.** Is the status and message the one `api_spec.md` lists for this case? ✔

Only when all three agree is the API wrong. **An illustrative scenario** (invented for this course): a team's API planner used American spelling, "not recognized", while the shop used British "not recognised". Every negative API test failed on a correct service, and for a week the team believed the API was broken. One minute with step 3 would have pointed at the plan.

### 8. Beyond the body: headers and time

The body isn't the only part of a response worth checking:

- **Headers.** The mock sends `Content-Type: application/json`, which every consumer depends on. Check a header when a consumer relies on it, not by default: headers like `Date` change on every response.
- **Time.** A correct answer that takes 30 seconds is still a problem for a checkout page. `send_all`'s `timeout=5` catches the extreme cases. A stricter check could compare `response.elapsed` (the time `requests` measured) with a budget such as one second. Be careful on shared test environments, where another team's load can slow you down.

### 9. Results are useful output

A FAIL line with a bug mode on is the tests doing their job. That's the whole point of Topic 2's bug modes: before trusting a PASS from your tests, you've seen them FAIL for the right reason. Keep the format the same every run (`tc_id | PASS/FAIL | details`): on Thursday, the pipeline reads these lines to decide whether a build is green.

### 10. Worked example: expected next to actual

A FAIL line lists the differences. When you're investigating, it helps to see the **whole** expectation next to the **whole** actual answer, plus the checks Section 8 mentioned (a header and the response time), and a first triage step. This lesson-only script does all of it for one mode at a time:

```python
# response_table_extra.py - expected next to actual for every test case, plus headers, time and triage
import contextlib
import io
import json
import os

with contextlib.redirect_stdout(io.StringIO()):    # api_run.py runs its plan when imported: hide it
    from api_run import check_response, send_all
from mock_api import start_mock

with open("runs/US-205/3-api-plan-v2.json", encoding="utf-8") as f:
    PLANS = json.load(f)
with open("designs/US-205-v2.json", encoding="utf-8") as f:
    TEST_CASES = {tc["id"]: tc for tc in json.load(f)["test_cases"]}
SPEC = open("api_spec.md", encoding="utf-8").read()


def triage(plan):
    """Before blaming the API: does the expectation agree with the test case and the spec?"""
    expect, tc = plan["expect"], TEST_CASES[plan["tc_id"]]
    notes = []
    if "total" in expect:
        said = f"${expect['total']}" in tc["expected_result"]
        notes.append(f"the test case {'says' if said else 'does NOT say'} ${expect['total']}")
    if "error" in expect:
        listed = f'"{expect["error"]}"' in SPEC
        notes.append(f"the spec {'lists' if listed else 'does NOT list'} {expect['error']!r}")
    return "; ".join(notes)


mode = os.environ.get("MOCK_BUG")
base_url, server = start_mock(mode)
print(f"MOCK_BUG={mode}")
slow = 0
for plan in PLANS:
    response = send_all(base_url, plan["requests"])
    body, expect = response.json(), plan["expect"]
    actual = {"status": response.status_code, **{k: body.get(k) for k in expect if k != "status"}}
    problems = check_response(expect, response)
    if response.headers.get("Content-Type") != "application/json":
        problems.append(f"header: Content-Type is {response.headers.get('Content-Type')!r}")
    slow += response.elapsed.total_seconds() > 1.0
    print(f"  {plan['tc_id']} {'FAIL' if problems else 'PASS'}  expected {expect}")
    print(f"            actual   {actual}")
    if problems:
        print(f"            triage   {triage(plan)}")
server.shutdown()
print(f"  responses slower than 1 second: {slow}")
```

**What this code does:**

- It imports `check_response` and `send_all` from your `api_run.py` (hiding that file's own output) and runs the saved plan against the mock in the mode `MOCK_BUG` names.
- `actual` collects the status and the same fields the plan expects, so the two lines can be compared at a glance.
- It adds two checks to `check_response`'s problems: the `Content-Type` header must be `application/json`, and it counts responses slower than one second.
- For each FAIL, `triage()` asks Section 7's questions that code can answer: does the **test case** say the expected total, and does the **specification** list the expected message?

With `MOCK_BUG=no_discount` and then `MOCK_BUG=second_coupon_allowed`, `python response_table_extra.py` printed:

```text
MOCK_BUG=no_discount
  TC-205-01 FAIL  expected {'status': 200, 'total': '45.00'}
            actual   {'status': 200, 'total': '50.00'}
            triage   the test case says $45.00
  TC-205-02 PASS  expected {'status': 400, 'error': 'Spend $50.00 to use SAVE10'}
            actual   {'status': 400, 'error': 'Spend $50.00 to use SAVE10'}
  TC-205-03 PASS  expected {'status': 400, 'error': 'Coupon code not recognised'}
            actual   {'status': 400, 'error': 'Coupon code not recognised'}
  TC-205-04 PASS  expected {'status': 409, 'error': 'Only one coupon per order'}
            actual   {'status': 409, 'error': 'Only one coupon per order'}
  TC-205-05 FAIL  expected {'status': 200, 'total': '90.00'}
            actual   {'status': 200, 'total': '100.00'}
            triage   the test case says $90.00
  responses slower than 1 second: 0
MOCK_BUG=second_coupon_allowed
  TC-205-01 PASS  expected {'status': 200, 'total': '45.00'}
            actual   {'status': 200, 'total': '45.00'}
  TC-205-02 PASS  expected {'status': 400, 'error': 'Spend $50.00 to use SAVE10'}
            actual   {'status': 400, 'error': 'Spend $50.00 to use SAVE10'}
  TC-205-03 PASS  expected {'status': 400, 'error': 'Coupon code not recognised'}
            actual   {'status': 400, 'error': 'Coupon code not recognised'}
  TC-205-04 FAIL  expected {'status': 409, 'error': 'Only one coupon per order'}
            actual   {'status': 400, 'error': 'Coupon code not recognised'}
            triage   the spec lists 'Only one coupon per order'
  TC-205-05 PASS  expected {'status': 200, 'total': '90.00'}
            actual   {'status': 200, 'total': '90.00'}
  responses slower than 1 second: 0
```

### 11. Reading the two runs

**`no_discount`.** TC-205-01 expected `{'status': 200, 'total': '45.00'}` and got `{'status': 200, 'total': '50.00'}`. The status is right, so the request was accepted, and only the discount is missing. The triage line says the test case itself says $45.00, so the expectation isn't something the planner invented. TC-205-05 is the same story at $100.00. Two FAILs, one cause: AC1.

**`second_coupon_allowed`.** TC-205-04 expected `409 Only one coupon per order` and got `400 Coupon code not recognised`. The triage line says the spec lists the expected message, so again the expectation stands. The actual answer is itself a clue: `Coupon code not recognised` is what the mock says about WELCOME5 when it **doesn't** know a coupon is already applied (lesson 01's request trace shows the steps).

In both runs, every passing test case shows identical expected and actual lines. That's worth looking at once: it shows the checks compare exactly what you think they compare.

### 12. Headers and time: check what's stable

Two extra checks ran on every response:

- **`Content-Type` is `application/json`.** Every response passed. It matters because every consumer calls `response.json()`. The mock sets the header on every answer it writes itself, but not on answers it doesn't handle: in a scratch run for this lesson, a `PUT` (which the mock has no handler for) came back as `501` with a `text/html` page from Python's web server. A test that called `response.json()` on it would crash with `JSONDecodeError`, the case listed in the handout's Common Problems.
- **Responses slower than one second: 0.** The script counts slow responses instead of printing each time in milliseconds. Times change on every run, so printing them would make the output different every time, and a reviewer couldn't tell a real slowdown from noise. A threshold turns a varying number into a stable yes/no, the same idea as a timeout. Choose the threshold from what a consumer needs (a checkout page might need well under a second), not from what the mock happens to do.

The rule from Section 8 holds: **check a header or a time only when someone depends on it**, and check it in a way that gives the same result every run.

### 13. Triage, by code and by a person

`triage()` covers two of Section 7's three questions:

| Question | Can code answer it? | How |
|---|---|---|
| Does the expectation match the test case? | Partly | Look for the expected total (`$45.00`) in the test case's expected result |
| Does the test case match the story? | No | A person reads AC1 and the test case together |
| Is the status and message in the spec? | Partly | Look for the quoted message in `api_spec.md` |

"Partly", because both checks look for text. The test case for TC-205-04 says *"Only one coupon per order" is shown*, but doesn't mention 409; the spec lists 409 for that message. A plan expecting 400 with the right message would pass both triage questions and still be wrong. So the triage line is a first step, written for the person investigating: it saves them opening two files for the common cases, and they still read the rest.

The order of investigation matters more than the code. **First suspect the expectation, then the API.** A FAIL whose expectation fails triage is a planning problem, so it goes back to the planner's maintainer (FAILED territory, as on Monday). A FAIL whose expectation survives triage is a candidate bug report, and the report can quote the expected and actual lines exactly as printed.

### 14. Writing the bug report from the table

The side-by-side lines are most of a good bug report already. For the `no_discount` run, a report could read:

> **Title:** SAVE10 accepted but no discount applied (US-205 AC1)
> **Steps:** `POST /carts` with `{"subtotal": "50.00"}`, then `POST /carts/{cart_id}/coupon` with `{"code": "SAVE10"}`.
> **Expected:** 200, total `"45.00"` (test case TC-205-01; AC1: 10% off $50.00 or more).
> **Actual:** 200, total `"50.00"`.
> **Also failing:** TC-205-05 ($100.00 expected $90.00, got $100.00). **Passing:** TC-205-02, 03, 04.

Every line of it comes from the run: the steps from the plan, the expected and actual from the table, the criterion from the test case. Nothing is retyped from memory, so nothing is mistyped. Listing the passing tests too helps the developer: it shows the coupon is recognised and the boundary message works, which narrows the search to the discount itself.

### 15. Reading status codes by class

The first digit of a status code says who the API thinks is responsible, which makes RS1 failures quicker to read:

| Class | Meaning | In this course | A FAIL like this usually means |
|---|---|---|---|
| **2xx** | It worked | 201 a cart was created, 200 a coupon applied or a cart read | Expected 2xx, got 4xx: a rule refused something it should accept |
| **4xx** | The request was refused | 400 a bad code or a small cart, 404 an unknown cart, 409 a second coupon | Expected 4xx, got 2xx: a rule that should refuse didn't (a missing check) |
| **5xx** | The server failed | 501 for a method the mock doesn't handle | Not a business rule at all: a crash, or a request the server can't handle |

Two rows are worth a second look. **4xx instead of 2xx** and **2xx instead of 4xx** are the commonest rule bugs: a boundary on the wrong side, or a missing check. **A different 4xx** (400 instead of 409, as with `second_coupon_allowed`) often means the checks run in a different **order** from the one the spec describes: the code check ran before the "already has a coupon" check. And **any 5xx** in a functional test run is its own kind of finding: the API didn't refuse the request for a reason, it failed to handle it. Report it as an error, not as a wrong answer.

### 16. Common mistakes and how to spot them

- **Checking the status only.** Symptom: `no_discount` passes. Fix: RS2 on the fields that matter.
- **Loose comparison.** Symptom: `45.0` accepted for `"45.00"`. Fix: compare exactly, types included.
- **Crashing on a missing field.** Symptom: `KeyError` in the middle of a run. Fix: `body.get(field)`.
- **Vague FAIL lines.** Symptom: "FAIL" with no detail. Fix: field, actual value, expected value.
- **Blaming the API too soon.** Symptom: bug reports that turn out to be plan mistakes. Fix: triage in Section 7's order.
- **Printing values that change every run.** Symptom: outputs that never match, so nobody notices a real change. Fix: compare times with a threshold; never expect generated ids.
- **Assuming every response is JSON.** Symptom: `JSONDecodeError` in the middle of a run. Fix: check the `Content-Type` header before reading the body.

## Practice Exercises

All exercises use your `05-building-an-api-testing-agent` folder after Topic 4. Turn bug modes off afterwards (`Remove-Item Env:MOCK_BUG`). Back up any file you change and restore it afterwards.

**Exercise 1: Predict the lines (easy, ✍️).** For `no_discount`, write all five result lines exactly as `api_run.py` would print them. Then run it and compare character by character.

**Exercise 2: What's checked? (easy, ✍️).** For each of the five plans in `runs/US-205/3-api-plan-v2.json`, list which fields RS2 checks. Would any test case still pass if the API returned the right status but an empty body `{}`? What does your answer say about RS2?

**Exercise 3: Triage a FAIL (medium).** Back up `runs/US-205/3-api-plan-v2.json`. Change TC-205-03's expected error to `"Coupon code not recognized"`. Run `python api_run.py` with no bug. Work through Section 7's three steps: which one shows where the mistake is? Restore the file.

**Exercise 4: A time budget (medium).** Add a rule RS4 to `check_response`: if `response.elapsed.total_seconds()` is more than 1, report `RS4: took ... s, budget 1 s`. Run it. Then set the budget to `0.0001` to see RS4 fire. Why would a budget that tight make a bad test? Set it back.

**Exercise 5: Claude's plan against the bugs (medium, 🤖 Claude).** If you made a real plan in Claude Code mode (lesson 03, Exercise 4), run `python api_run.py` with each bug mode. Does Claude's plan kill the same mutants as the saved plan? If not, which expectation is different?

**Exercise 6: Run it with no bug (easy).** Run `python response_table_extra.py` with `MOCK_BUG` unset. Every line should be PASS with identical expected and actual parts. Is there any line where they differ? What would it mean if one did?

**Exercise 7: A stricter time (medium).** Change the threshold from 1 second to 0.001 seconds and run it again. How many responses are "slow" now? Run it twice: is the number the same both times? What does that tell you about choosing thresholds?

**Exercise 8: Triage the status too (medium).** Extend `triage()` to check that the plan's expected status appears next to the expected message in `api_spec.md` (for example `409 Conflict: {"error": "Only one coupon per order"}`). Test it with a hand-made expectation of 400 for that message.

**Exercise 9: A bug report from a run (✍️).** Using the `second_coupon_allowed` output above, write a bug report in the shape of Section 14. Which test cases do you list as passing, and why does that help the developer?

## Knowledge Check

1. What do RS1 and RS2 compare?
2. Why is the status checked first?
3. Why does `check_response` use `body.get(field)` rather than `body[field]`?
4. Why is `45.0` a FAIL when `"45.00"` was expected?
5. Why does TC-205-04 pass through the API with `no_discount`?
6. A test FAILs. What three sources do you check before reporting an API bug?
7. With `no_discount`, what does the side-by-side output show about TC-205-01, and what does the triage line add?
8. Why does the script count slow responses instead of printing each time?
9. What happens to `response.json()` on a request the mock has no handler for, such as `PUT`?
10. Which of Section 7's triage questions can code answer, and why only partly?
11. Why list passing tests in a bug report?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. RS1: the status code. RS2: the body fields the plan expects (`total`, `error`).
2. A wrong status usually means the rule wasn't applied at all; it's the most important difference.
3. A missing field gives `None` and a clear FAIL line instead of a crash.
4. The specification says money is a string with 2 decimals; a number is a different type, and consumers can break on it.
5. Its plan expects only the 409 status and error for the last response; no total is checked.
6. The test case, the story, and the specification.
7. Same status (200), total `"50.00"` instead of `"45.00"`: the request was accepted but not discounted. The triage line shows the test case itself says $45.00, so the expectation isn't the problem.
8. Times change on every run; a threshold gives the same answer every time, so a real slowdown stands out.
9. The mock has no handler for `PUT`, so Python's web server answers 501 with an HTML page; `response.json()` would raise `JSONDecodeError`.
10. Whether the test case mentions the expected total, and whether the spec lists the expected message. Only partly, because both are text searches: a wrong status with the right message passes both.
11. They narrow the search: they show which parts of the feature still work, so the developer can focus on the broken rule.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Response validation** | Comparing the actual response with the plan's expected one |
| **RS1 / RS2** | Status check / body field check |
| **Symptom** | What a FAIL line shows; the cause still has to be worked out |
| **Triage** | Deciding whether the API or the plan is wrong, and where to look first |
| **`response.elapsed`** | How long the response took, measured by `requests` |
| **Side-by-side view** | The whole expectation printed next to the whole actual answer |
| **Threshold** | A limit that turns a varying number (such as a time) into a stable pass or fail |
| **Triage** | Deciding whether a FAIL is a plan problem or an API problem before reporting it |

## Summary

- **Response validation** compares status (**RS1**) and the fields that matter (**RS2**) with the plan's `expect`.
- One line per test case: **PASS**, or **FAIL** with field, actual and expected values.
- Compare **exactly**, types included; don't expect exact values for fields that legitimately vary.
- **What a test checks is set by its expectations**, not its name.
- Before reporting an API bug, check the expectation against the **test case, story and spec**.
- Look at **expected next to actual**, check stable headers, and compare times with a **threshold**.
- **Triage** each FAIL (test case, story, spec) before writing a bug report built from the run's own lines.

## Additional Resources

- [requests: Response content](https://requests.readthedocs.io/en/latest/user/quickstart/#response-content): `status_code`, `json()` and `elapsed`.
- [MDN: HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status): what each status class means.
