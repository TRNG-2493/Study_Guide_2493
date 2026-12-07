# Lecture 06 Solution: Deeper Validation

These are the finished `api_run.py`, `verify_contracts.py` and `api_plan.py`, with every `YOUR PART` block filled in. Compare them with yours **after** you've tried the lecture yourself. To run them, copy them into your `06-deeper-validation` folder.

## What We Achieved

Lecture 05 checked a few values in each response and the shape of the agent's plan. After Lecture 06, three deeper checks run:

- **Every response's full shape is checked.** A JSON Schema catches a missing field or a wrong type, even in fields no agent-planned test was looking at.
- **Every consumer's needs are checked.** Contract tests say, per consumer, KEPT or BROKEN, so you know **who** an API change breaks before it ships.
- **The agent's expectations are checked for truth, not just form.** A plan copied from a buggy API passes every shape rule; checking its expectations against the specification and the story's rule catches all three wrong expectations.

## What Each Part Does

| Topic | Where | What was added | Why (the AI reason) |
|---|---|---|---|
| 1. Schema validation | `schema_problems()` in `api_run.py` | Cart schema for 2xx, error schema for 4xx | The agent only checks the fields it thought of; the schema checks every field |
| 2. Contract testing | `check_interaction()` in `verify_contracts.py` | CT2: a missing field is reported, then the next field is checked | Contracts hold what people know and the spec doesn't; they protect consumers when agents change code |
| 3. Agent output validation | `check_expectations()` in `api_plan.py` | AO1 error message in the spec; AO3 a second coupon expects 409 (AO2 ready-made) | An AI asked to make tests pass will expect the bugs. Expectations must come from the spec and the story, never from the system under test |

## Expected Output

No AI is called for the first two, so everyone sees exactly this.

`python api_run.py` with `MOCK_BUG=missing_coupon`:

```text
TC-205-01 | FAIL | RS3: 'coupon' is a required property
TC-205-02 | PASS | -
TC-205-03 | PASS | -
TC-205-04 | PASS | -
TC-205-05 | FAIL | RS3: 'coupon' is a required property
```

`python verify_contracts.py`:

| `MOCK_BUG` | checkout-ui | email-receipt |
|---|---|---|
| off | KEPT | KEPT |
| `missing_coupon` | KEPT | BROKEN: `'coupon' is missing` |
| `total_as_number` | BROKEN: `'total' is a float` | BROKEN: `'total' is a float` |
| `no_discount` | KEPT | KEPT (a functional bug, not a contract one) |

`python api_plan.py` in practice mode (`AI_OFFLINE=trouble`):

```text
US-205 | FAILED | api plan: AO2: TC-205-01 expects total 50.00, the rule gives 45.00; AO1: TC-205-02 expects the error 'Spend more to use SAVE10', which isn't in the spec; AO3: TC-205-04 applies 2 coupons but expects status 200, not 409
```

In Claude Code mode, a real plan normally passes: the same five plan lines as Lecture 05.

## Next

Lecture 07 runs the agents and all these tests **automatically in a CI/CD pipeline**, on every change.
