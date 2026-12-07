# Request Generation

> **Goes with:** Lecture 05 (*Building an API Testing Agent*), Topic 3, handout `05-building-an-api-testing-agent.md`. **Folder:** `week09/05-building-an-api-testing-agent/`. **Files:** `api_plan.py` (built in the lecture); `api_planner.md`, `api_spec.md` (starter); `plan_review_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Translate** a test case into API requests and an expected response, by hand.
- **Explain** rules RQ1–RQ5 and what `check_plan` checks before anything is sent.
- **Name** plan mistakes the gate can't see.
- **Explain** why requests that change data aren't safe to repeat.
- **Decide** what a planner should do with a test case the API can't test.

## Why This Matters

A test case is written in the language of the **page**: "Enter SAVE10, click Apply, *Spend $50.00 to use SAVE10* is shown". The API doesn't have a page. It has endpoints, bodies and status codes. Someone has to translate "is shown" into "status 400 with this error", and "Total is $45.00" into `"total": "45.00"`.

That translation needs understanding, so it suits an agent. But an agent translating into API calls can also invent an endpoint that sounds right, forget to create a cart, or leave out what to expect, and any of those makes a test that can't fail. **Request generation** is the agent's job; checking the result against the specification, before a single request is sent, is yours.

## The Concept

### 1. What request generation is

**Request generation** turns a test case into the concrete requests that test it, plus the response to expect. Your **API planner** does it for all five of US-205's test cases in one call, and returns one **plan** per test case.

**Analogy: an interpreter at a meeting.** The test case speaks "page"; the API speaks "HTTP". The interpreter must carry the meaning across exactly, adding nothing and leaving nothing out. A good interpreter who invents a polite sentence nobody said has still made a mistake.

### 2. From test case to request, by hand

Take TC-205-02: *SAVE10 on $49.99 → Total stays $49.99 and "Spend $50.00 to use SAVE10" is shown.* With its data row and `api_spec.md`:

| Test case says | API plan says |
|---|---|
| Add items totalling $49.99 | `POST /carts` with body `{"subtotal": "49.99"}` |
| Enter SAVE10, click Apply | `POST /carts/{cart_id}/coupon` with body `{"code": "SAVE10"}` |
| "Spend $50.00 to use SAVE10" is shown | expect status **400**, error `"Spend $50.00 to use SAVE10"` |

Two translations need the specification: that a refused coupon is **400** (not 200 with a message), and that the cart's id comes back from the first request as `{cart_id}`.

### 3. The plan format

A plan is the same shape as the hand-written `plans/sample.json`:

```json
{"tc_id": "TC-205-01",
 "requests": [{"method": "POST", "path": "/carts", "body": {"subtotal": "50.00"}},
              {"method": "POST", "path": "/carts/{cart_id}/coupon", "body": {"code": "SAVE10"}}],
 "expect": {"status": 200, "total": "45.00"}}
```

- **`tc_id`** links the plan back to its test case (traceability, as on Tuesday).
- **`requests`** are sent in order. `{cart_id}` is a placeholder the executor fills in from the `201 Created` response.
- **`expect`** describes the **last** response: always a `status`, plus `total` and/or `error` when they matter.

### 4. The rules

`api_planner.md` sets five rules, and states the most important fact first: *"You only PLAN requests. You never send them: test code does that."*

```text
- [RQ1] Give exactly one plan for every test case id you are given.
- [RQ2] Use only the endpoints in the Coupon API specification below, with their exact method and path.
  Write the cart's id as {cart_id}; the test code fills it in.
- [RQ3] Start every plan with POST /carts, so each test case gets its own new cart.
- [RQ4] "expect" always has "status" (a number). Add "total" (money as a string) and/or "error"
  (the exact error message) for the LAST response, using the test case's data.
- [RQ5] Reply with ONE JSON object and nothing else.
```

RQ4 matters most for testing: **a plan with no expectation can't fail**, so it can't test anything.

### 5. The gate: `check_plan`

```python
ENDPOINTS = [("POST", "/carts"), ("POST", "/carts/{cart_id}/coupon"), ("GET", "/carts/{cart_id}")]


def check_plan(test_cases, plans):
    """Gate for the API planner: rules RQ1-RQ4 from api_planner.md."""
    problems = []
    ids = [plan.get("tc_id") for plan in plans]
    for tc in test_cases:
        if ids.count(tc["id"]) != 1:
            problems.append(f"RQ1: {tc['id']} has {ids.count(tc['id'])} plans")
    for plan in plans:
        requests_ = plan.get("requests", [])
        for request in requests_:
            if (request.get("method"), request.get("path")) not in ENDPOINTS:
                problems.append(f"RQ2: {plan['tc_id']} uses {request.get('method')} {request.get('path')}, which isn't in the spec")
        if not requests_ or requests_[0].get("path") != "/carts":
            problems.append(f"RQ3: {plan['tc_id']} doesn't start by creating a cart")
        if "status" not in plan.get("expect", {}):
            problems.append(f"RQ4: {plan['tc_id']} doesn't say which status to expect")
    return problems
```

`ENDPOINTS` is the specification's list, written out once as `(method, path)` pairs. **RQ2** compares each request with it **exactly**: `/cart/{cart_id}/coupon` (missing an "s") or `{id}` instead of `{cart_id}` is rejected. That strictness is the point: an endpoint that's "nearly right" is wrong.

### 6. What the practice-mode plan gets wrong

In practice mode, the planner invents a plausible endpoint (`PUT /carts/{cart_id}/coupons/SAVE10`), skips the cart for TC-205-02, leaves out a status, and plans only two of five test cases. One line reports it all:

```text
US-205 | FAILED | api plan: RQ1: TC-205-03 has 0 plans; RQ1: TC-205-04 has 0 plans; RQ1: TC-205-05 has 0 plans; RQ2: TC-205-01 uses PUT /carts/{cart_id}/coupons/SAVE10, which isn't in the spec; RQ3: TC-205-02 doesn't start by creating a cart; RQ4: TC-205-02 doesn't say which status to expect
```

The invented endpoint is the classic agent mistake: it **looks** like a REST API. Without RQ2, the executor would send it, the mock (which has no `PUT` at all) would refuse it, and the test would fail for a reason that has nothing to do with coupons.

### 7. What the gate can't see

RQ1–RQ4 check that a plan **fits the specification**. They can't check that it **tests the right thing**. In a test, a plan for TC-205-01 that expected status 400 and "Coupon code not recognised" passed every RQ rule (and, as lesson 07 shows, even Lecture 06's extra checks), although TC-205-01 is the $50.00 discount test. Other mistakes that pass:

- **A wrong expected total**, such as `"50.00"` for SAVE10 on $50.00.
- **A message with one word changed** ("not recognized" for "not recognised"), which fails a correct API.
- **The wrong subtotal**, so a boundary test no longer tests the boundary.

Lecture 06 adds checks on the **meaning** of expectations. Until then, a person reads each new plan.

### 8. Every request belongs to a test case

A thorough tester might also try an unknown cart (404) or a body with no `code`. Should the planner add them? This pipeline says no: every plan has a `tc_id`, and RQ1 allows exactly one plan per test case. That keeps **traceability** (every failure maps to a requirement) and **review** (test cases were reviewed on Tuesday; extra requests would skip that). If 404 behaviour matters, it belongs in a story with a test case, so the product owner knows it's tested.

### 9. When a test case can't be tested through the API

Not every test case has an API equivalent. US-312's gift wrap and US-315's saved addresses have no endpoint in this specification. The worst answer is to **invent one**: an agent asked to plan TC-312-01 may well produce `POST /carts/{cart_id}/gift-wrap`. RQ2 rejects it, but as a failure, which hides the real situation: the test case is untestable **at this level**.

A better design gives the planner a **way out**, as Week 8's instructions did: an extra list, `"not_planned": [{"tc_id": "TC-312-01", "reason": "no gift-wrap endpoint"}]`. Then the gate checks that every test case is either planned or listed with a reason, and the gap shows up as "TC-312-01: UI only" instead of a failure or a silent omission.

### 10. Which requests are safe to repeat?

Monday's retry lesson asked one question before any retry: *what happens if this runs twice?* A plan is where to answer it:

- **`GET /carts/{cart_id}`** only reads. Twice is the same as once: it's **idempotent**, safe to retry.
- **`POST /carts/{cart_id}/coupon`** changes the cart. If the first attempt applied SAVE10 but the answer was lost in a timeout, a retry gets **409**, and the test fails although the API did exactly the right thing.

That's why `send_all` has a timeout but no automatic retry. A fuller design marks state-changing requests in the plan so the executor never repeats them.

### 11. The plan as a handoff

A checked plan is saved as `runs/US-205/3-api-plan-v2.json`, like every checked output this week. Then the executor sends exactly what was planned, a rerun next week costs no AI usage, and a failure report can show the planned request next to the actual response. The same plan, reused, is what makes results comparable between builds.

### 12. Worked example: the plan gate on real and hand-made plans

Sections 5 to 10 described what `check_plan` catches, what it misses, a way out for untestable cases, and which requests are safe to repeat. This lesson-only script tries all four on real plans:

```python
# plan_review_extra.py - the plan gate on real and hand-made plans, plus RQ6 and a way out
import contextlib
import copy
import io
import json
import os

os.environ.setdefault("AI_OFFLINE", "1")
with contextlib.redirect_stdout(io.StringIO()):    # api_plan.py runs when imported: hide its lines
    from api_plan import check_plan
from ai import read_file, read_json

with open("designs/US-205-v2.json", encoding="utf-8") as f:
    TEST_CASES = json.load(f)["test_cases"]
SAVED = read_json(read_file("saved_replies/api_planner/US-205-v2.txt"))["plans"]
TROUBLE = read_json(read_file("saved_replies_trouble/api_planner/US-205-v2.txt"))["plans"]


def changed(tc_id, change):
    """A copy of the saved plans with one plan changed by the function `change`."""
    plans = copy.deepcopy(SAVED)
    change(next(p for p in plans if p["tc_id"] == tc_id))
    return plans


def check_rq6(plans):
    """RQ6 (the handout's Your Turn): every coupon request has a body with a "code"."""
    return [f"RQ6: {p['tc_id']} applies a coupon without a code" for p in plans
            for r in p["requests"] if r["path"].endswith("/coupon") and "code" not in (r.get("body") or {})]


CASES = {
    "the saved plan": SAVED,
    "/cart instead of /carts": changed("TC-205-01", lambda p: p["requests"][0].update(path="/cart")),
    "{id} instead of {cart_id}": changed("TC-205-01", lambda p: p["requests"][1].update(path="/carts/{id}/coupon")),
    "a coupon request with no body": changed("TC-205-05", lambda p: p["requests"][1].pop("body")),
    "expect without a total": changed("TC-205-05", lambda p: p["expect"].pop("total")),
}
print("1. check_plan (RQ1-RQ4) and RQ6")
for name, plans in CASES.items():
    print(f"   {name}: {check_plan(TEST_CASES, plans) + check_rq6(plans) or 'no problems'}")
print(f"   the practice-mode plan: {len(check_plan(TEST_CASES, TROUBLE))} problems")

# 2. A test case the API can't test: invent an endpoint, or say so?
gift = [{"id": "TC-312-01", "title": "Order with exactly 10 items"}]
invented = [{"tc_id": "TC-312-01", "requests": [{"method": "POST", "path": "/carts", "body": {"subtotal": "60.00"}},
                                               {"method": "POST", "path": "/carts/{cart_id}/gift-wrap"}],
             "expect": {"status": 200}}]
print("2. TC-312-01 (gift wrap) through the Coupon API")
print(f"   an invented endpoint: {check_plan(gift, invented)}")
print(f"   no plan at all:       {check_plan(gift, [])}")


def check_planned_or_explained(test_cases, plans, not_planned):
    """A way out: every test case is planned once, or listed in not_planned with a reason."""
    problems = []
    for tc in test_cases:
        planned = [p for p in plans if p["tc_id"] == tc["id"]]
        explained = [n for n in not_planned if n["tc_id"] == tc["id"] and n.get("reason")]
        if len(planned) + len(explained) != 1:
            problems.append(f"{tc['id']}: planned {len(planned)} times, explained {len(explained)} times")
    return problems


way_out = [{"tc_id": "TC-312-01", "reason": "the Coupon API has no gift-wrap endpoint"}]
print(f"   with a way out:       {check_planned_or_explained(gift, [], way_out) or 'no problems'}")

# 3. Which requests in a plan are safe to repeat after a timeout?
SAFE = {("GET", "/carts/{cart_id}"): "yes: it only reads",
        ("POST", "/carts"): "harmless: a second new cart, nothing else changes",
        ("POST", "/carts/{cart_id}/coupon"): "NO: a repeat after success gets 409"}
print("3. TC-205-04's requests")
for r in next(p for p in SAVED if p["tc_id"] == "TC-205-04")["requests"]:
    print(f"   {r['method']} {r['path']} {json.dumps(r.get('body'))}: {SAFE[(r['method'], r['path'])]}")
```

**What this code does:**

- It imports `check_plan` from your `api_plan.py`, which runs that file (offline, its lines hidden), and reads the saved plan and the practice-mode plan straight from their reply files.
- `changed()` makes a copy of the saved plans with **one** plan changed, so each case tests exactly one thing. `copy.deepcopy` matters: a plain copy would share the inner dictionaries, and one case's change would leak into the next.
- `check_rq6()` is the handout's Your Turn 2 (every coupon request has a body with a `code`), written as a separate function so `api_plan.py` stays as it is.
- Part 2 tries a test case the API can't test, three ways. `check_planned_or_explained()` is Section 9's way out.
- Part 3 labels each request in TC-205-04 by whether it's safe to repeat.

`python plan_review_extra.py` prints:

```text
1. check_plan (RQ1-RQ4) and RQ6
   the saved plan: no problems
   /cart instead of /carts: ["RQ2: TC-205-01 uses POST /cart, which isn't in the spec", "RQ3: TC-205-01 doesn't start by creating a cart"]
   {id} instead of {cart_id}: ["RQ2: TC-205-01 uses POST /carts/{id}/coupon, which isn't in the spec"]
   a coupon request with no body: ['RQ6: TC-205-05 applies a coupon without a code']
   expect without a total: no problems
   the practice-mode plan: 6 problems
2. TC-312-01 (gift wrap) through the Coupon API
   an invented endpoint: ["RQ2: TC-312-01 uses POST /carts/{cart_id}/gift-wrap, which isn't in the spec"]
   no plan at all:       ['RQ1: TC-312-01 has 0 plans']
   with a way out:       no problems
3. TC-205-04's requests
   POST /carts {"subtotal": "60.00"}: harmless: a second new cart, nothing else changes
   POST /carts/{cart_id}/coupon {"code": "SAVE10"}: NO: a repeat after success gets 409
   POST /carts/{cart_id}/coupon {"code": "WELCOME5"}: NO: a repeat after success gets 409
```

### 13. Reading part 1: strict where it should be, blind where it can't see

- **`/cart` instead of `/carts`** breaks two rules: RQ2 (not in the spec) and RQ3 (the first request isn't `/carts`). One typo, two messages, both true.
- **`{id}` instead of `{cart_id}`** is rejected by RQ2. It's the same endpoint in meaning, but the executor only knows how to fill in `{cart_id}`. If it had been sent, the path would have gone out as `/carts/{id}/coupon`, literally, and the mock would have answered 404. Rejecting it on paper gives a clear message instead of a confusing test failure.
- **A coupon request with no body** passes RQ1–RQ4. Only RQ6 catches it. Without RQ6 it would be sent, the mock would read the missing code as "not SAVE10", and TC-205-05 would fail with `Coupon code not recognised`: a plan mistake that looks exactly like an API bug.
- **An `expect` without a total** passes **every** check here. TC-205-05 still expects status 200, so it would pass on `no_discount` too. The gate checks that a status is there, not that the expectation is complete. That's lesson 07's subject: whether an expectation is **right** and **enough** needs the test case and the story, not just the plan.
- **The practice-mode plan** has 6 problems, the full list from the handout's checkpoint.

### 14. Reading part 2: three answers to an untestable test case

TC-312-01 (an order of exactly 10 items gets free gift wrap) can't be tested through the Coupon API: it has no gift-wrap endpoint. Part 2 shows three possible answers from a planner:

| Answer | Gate | Who learns what |
|---|---|---|
| An invented `POST /carts/{cart_id}/gift-wrap` | RQ2 | The planner guessed; nobody learns the real reason |
| No plan at all | RQ1: 0 plans | Something is missing, but not why |
| A `not_planned` entry with a reason | no problems | The reader learns exactly what's missing: an endpoint |

The third is the only one that turns an agent's limitation into information. It needs two changes, both small: a sentence in `api_planner.md` ("if a test case can't be tested with these endpoints, list it in `not_planned` with a one-sentence reason") and a gate that accepts a test case as either planned **or** explained, never both, never neither. `check_planned_or_explained()` is that gate. It uses the same "exactly once" idea as RQ1, counting plans and explanations together.

A `not_planned` list is also a useful report on its own. A sprint where many test cases are "not planned: no endpoint" tells the team that the API tests cover less of the product than the UI tests, which is worth knowing before anyone says "fully tested".

### 15. Reading part 3: marking requests that mustn't be repeated

TC-205-04's three requests behave very differently if they're sent twice:

- **`POST /carts`** creates a new cart each time. That isn't strictly idempotent (two calls make two carts), but it's **harmless** here: the second cart is simply unused.
- **`POST /carts/{cart_id}/coupon`** isn't safe at all. If SAVE10 was applied and the answer was lost, a repeat gets **409**, and the test reports a bug that doesn't exist.
- **`GET /carts/{cart_id}`** (not in this plan) only reads, so it's always safe.

That's why `send_all` has a timeout but no retry. If you ever add retries to the executor, add a label to the plan format first, for example `"repeat": "safe"` on each request, and let the executor retry only those. Monday's rule applies here unchanged: **only retry what's safe to repeat**, and decide it per request, not per test.

### 16. The planner's input, measured

The planner gets three things: the test cases, their data and the specification. How much of each? From the starter files: `designs/US-205-v2.json` holds the five test cases, `designs/US-205-v2-data.json` their five data rows, and `API_PLANNER` is `api_planner.md` plus `api_spec.md`. One call plans all five test cases.

Two consequences follow:

1. **One bad reply spoils five plans.** If the planner gets one plan wrong, the gate rejects the whole reply (one FAILED line for US-205), and nothing is saved. That's the right default: a half-checked plan file would be harder to trust than none. If you'd rather keep the four good plans, check plan by plan and save only those that pass, but then the run must report "4 of 5 planned", as Tuesday's `make_tests.py` should.
2. **Asking again costs one call, not five.** With `ask_json`'s re-ask (Monday), a reply that isn't JSON is retried once for the whole story. A reply that fails the gate isn't retried: a FAILED plan means the instructions or inputs need attention, exactly as for every agent this week.

### 17. Common mistakes and how to spot them

- **"Nearly right" paths.** Symptom: RQ2 for a path that looks fine. Fix: match the specification exactly.
- **Plans with no expectation.** Symptom: tests that never fail. Fix: RQ4.
- **Trusting the gate for meaning.** Symptom: a plan that tests the wrong thing passes. Fix: a person reads new plans; Lecture 06 checks expectations.
- **Invented endpoints for untestable cases.** Symptom: RQ2 failures for gift wrap. Fix: a `not_planned` way out.
- **Retrying a POST.** Symptom: a 409 that wasn't the API's fault. Fix: retry only idempotent requests.
- **A request body nobody checks.** Symptom: a coupon request without a `code`, sent and "failing" as if the API were wrong. Fix: RQ6.
- **Shallow copies in tests.** Symptom: one hand-made case changes the next. Fix: `copy.deepcopy` before changing nested plans.

## Practice Exercises

All exercises use your `05-building-an-api-testing-agent` folder after Topic 3, in offline mode (`$env:AI_OFFLINE = "1"`) unless stated. Back up any file you change and restore it afterwards.

**Exercise 1: Translate by hand (easy, ✍️).** Write the full plans for TC-205-04 and TC-205-05 in the format of Section 3, using `designs/US-205-v2.json` and `designs/US-205-v2-data.json`. Then compare with `runs/US-205/3-api-plan-v2.json`.

**Exercise 2: Nearly right (easy).** In `saved_replies/api_planner/US-205-v2.txt`, change one TC-205-03 path from `/carts/{cart_id}/coupon` to `/cart/{cart_id}/coupon`. Predict the line, then run `python api_plan.py`. Restore the file and run it again.

**Exercise 3: Passes, but wrong (medium).** In the same saved reply, change TC-205-01's `expect` to `{"status": 200, "total": "50.00"}`. Does `check_plan` notice? Run `python api_run.py` against the correct mock: who finds the mistake, and how late? Restore the file and run `python api_plan.py` again.

**Exercise 4: A real plan (medium, 🤖 Claude).** Delete `replies/api_planner/US-205-v2.txt` if it exists, and run `python api_plan.py` in Claude Code mode. Did the real plan pass the gate? Compare it with the saved plan: are the expected statuses and messages the same, word for word?

**Exercise 5: A way out (harder, ✍️).** Design the `not_planned` rule from Section 9: write the new line for `api_planner.md` (call it RQ7), and describe in plain English how `check_plan`'s RQ1 should change so that a test case is either planned once or listed with a reason.

**Exercise 6: Two more broken plans (easy).** Add two cases to `CASES`: a plan whose `expect` has `"status": "200"` (a string), and one whose second request uses `"post"` in lower case. Predict the gate's answer for each. Does either reveal something RQ2 or RQ4 should check?

**Exercise 7: The way out, in the instructions (medium).** Write the sentence you'd add to a **copy** of `api_planner.md` (`api_planner_mine.md`) to allow `not_planned`, and the JSON shape of the list. Run `check_planned_or_explained()` on an answer that both plans and explains TC-312-01. What does it report?

**Exercise 8: Mark the safe requests (medium).** Write a lesson-only function that adds `"repeat": "safe"` or `"repeat": "never"` to each request of the saved plan, using `SAFE` from part 3. Then write the one-line rule an executor would use to decide whether it may retry a request.

**Exercise 9: Plan by plan (harder).** In a lesson-only copy of `api_plan.py` (`api_plan_each_extra.py`), check each plan on its own and save only the plans that pass, printing `N of 5 planned` at the end. Run it in practice mode. How many plans are saved, and which test cases are missing?

## Knowledge Check

1. What does the API planner produce for each test case?
2. Why does RQ2 compare paths exactly?
3. Why must every plan have an expected `status`?
4. Give two plan mistakes that pass RQ1–RQ4.
5. Why aren't extra requests (like an unknown cart) allowed in the plan?
6. Why is `GET` safe to retry and `POST .../coupon` not?
7. Why is `{id}` instead of `{cart_id}` rejected, although it means the same?
8. What happens if a coupon request without a `code` is sent, and which rule catches it first?
9. An `expect` without a total passes the gate. Why is that a problem for TC-205-05?
10. What does a `not_planned` entry give you that a missing plan doesn't?
11. Why does `send_all` have a timeout but no retry?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. A plan: its `tc_id`, the requests to send in order, and the expected last response.
2. A nearly-right endpoint doesn't exist; sending it would fail for a reason unrelated to the test case.
3. A plan with no expectation can't fail, so it tests nothing.
4. Any two of: a wrong expected total, a changed error message, the wrong subtotal, an expectation that doesn't match the test case.
5. Every plan must trace to a reviewed test case; extra requests would skip that review and have no requirement behind them.
6. `GET` only reads, so repeating it changes nothing; a repeated coupon request may hit 409 because the first one already worked.
7. The executor only fills in `{cart_id}`. `{id}` would be sent literally and get a 404, which looks like an API failure; RQ2 rejects it on paper with a clear message.
8. The mock treats the missing code as an unknown code and answers 400 "Coupon code not recognised", so the test fails as if the API were wrong. RQ6 catches it before anything is sent.
9. It still expects status 200, so it would pass even on the `no_discount` bug: the test no longer checks the discount it's for.
10. A reason, in words: for example, that the API has no gift-wrap endpoint. A missing plan only says something is missing.
11. Applying a coupon isn't safe to repeat: a retry after a lost answer gets 409 and reports a bug that doesn't exist.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Request generation** | Turning a test case into the API requests that test it |
| **Plan** | One test case's requests, in order, and its expected response |
| **Placeholder** | `{cart_id}` in a path, filled in by the executor |
| **Way out** | An allowed answer such as `not_planned`, so an agent isn't forced to invent |
| **Idempotent** | Doing it twice has the same effect as doing it once |
| **RQ6** | Every coupon request has a body with a `code` (the handout's Your Turn 2) |
| **Way out (`not_planned`)** | A list of test cases the planner can't plan, each with a reason |
| **Deep copy** | A copy that also copies everything inside it, so changing the copy never changes the original |

## Summary

- The **API planner** translates page-language test cases into requests and expectations.
- `check_plan` checks **RQ1–RQ4** against the specification **before anything is sent**; RQ2 matches paths exactly.
- The gate checks **fit**, not **meaning**: wrong expectations pass until Lecture 06.
- Every plan traces to a test case; untestable cases need a **way out**, not an invented endpoint.
- Only **idempotent** requests are safe to retry; checked plans are saved and reused.
- The plan gate catches wrong paths and missing carts; **RQ6** catches missing bodies, and an incomplete `expect` still needs lesson 07's checks.
- Give the planner a **way out** for untestable cases, and mark which requests are **safe to repeat**.

## Additional Resources

- [MDN: HTTP request methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods): which methods are safe and idempotent.
- [MDN: HTTP response status codes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Status): 200, 201, 400, 404 and 409.
