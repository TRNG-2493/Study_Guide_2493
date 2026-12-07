# Lecture 05 Solution: Building an API Testing Agent

These are the finished `api_run.py` and `api_plan.py`, with every `YOUR PART` block filled in. Compare them with yours **after** you've tried the lecture yourself. To run them, copy them into your `05-building-an-api-testing-agent` folder.

## What We Achieved

Lecture 04 tested US-205 through the web page. After Lecture 05, the same rules are tested through the shop's **API**:

- **The agent plans; code does the rest.** The API planner turns every test case into requests and an expected response, as data. It never sends anything itself.
- **Tests can only call the local mock.** The safety check is code, not an instruction to the agent, so a hallucinated address can never reach a real system.
- **Invented endpoints are caught before anything is sent.** The plan gate checks every request against the API specification, plus one plan per test case, a new cart first and an expected status.
- **Every response is checked.** Status (RS1) and body fields (RS2) are compared with the plan, with a precise message for each difference.
- **The tests are proven to fail when they should.** Against the mock's bug modes, exactly the right test cases fail. Without response checks, a buggy API passed.

## What Each Part Does

| Topic | Where | What was added | Why (the AI reason) |
|---|---|---|---|
| 1. Architecture | — (paper prediction) | — | Keep the AI on the planning side and code on the doing side: an agent with the power to act can act wrongly |
| 2. Mocked APIs | `send_all()` in `api_run.py` | Refuse any `base_url` that doesn't start with `http://127.0.0.1:` | An instruction can be ignored; a line of code always runs |
| 3. Request generation | `check_plan()` in `api_plan.py` | RQ2 only real `(method, path)` pairs; RQ4 an expected status | An LLM invents plausible endpoints, a hallucination in API form |
| 4. Response validation | `check_response()` in `api_run.py` | RS1 status; RS2 total and error | Judging a response is plain comparison: code does it the same way every time. (The expectations still come from the AI: Lecture 06.) |

## Expected Output

`python api_plan.py` in **offline mode** (in Claude Code mode the plans differ in detail, but each starts with `POST /carts` and uses only spec endpoints):

```text
TC-205-01 | POST /carts -> POST /carts/{cart_id}/coupon | expect {'status': 200, 'total': '45.00'}
TC-205-02 | POST /carts -> POST /carts/{cart_id}/coupon | expect {'status': 400, 'error': 'Spend $50.00 to use SAVE10'}
TC-205-03 | POST /carts -> POST /carts/{cart_id}/coupon | expect {'status': 400, 'error': 'Coupon code not recognised'}
TC-205-04 | POST /carts -> POST /carts/{cart_id}/coupon -> POST /carts/{cart_id}/coupon | expect {'status': 409, 'error': 'Only one coupon per order'}
TC-205-05 | POST /carts -> POST /carts/{cart_id}/coupon | expect {'status': 200, 'total': '90.00'}
```

`python api_run.py`: all five `PASS`. With `MOCK_BUG=no_discount`:

```text
TC-205-01 | FAIL | RS2: total is '50.00', expected '45.00'
TC-205-02 | PASS | -
TC-205-03 | PASS | -
TC-205-04 | PASS | -
TC-205-05 | FAIL | RS2: total is '100.00', expected '90.00'
```

With `MOCK_BUG=second_coupon_allowed`, only `TC-205-04 | FAIL | RS1: status 400, expected 409; RS2: error is 'Coupon code not recognised', expected 'Only one coupon per order'`.

## Every Check, Seen Working

| Check | How you saw it |
|---|---|
| Safety (`ALLOWED`) | `base_url = "https://example.com"` → `RuntimeError: not allowed to call https://example.com: tests only call a local mock` |
| RQ1–RQ4 | Practice mode: the bad plan → `FAILED | api plan: RQ1 ...; RQ2 ...; RQ3 ...; RQ4 ...` |
| RS1, RS2 | Both bug modes fail exactly the test cases that depend on the broken rule |

## Next

Lecture 06 adds deeper checks: the whole response's **shape** (schema), the promises the API makes to other teams (**contracts**), and checking the agent's **expectations** against the specification.
