# Lecture 06 Starter: Deeper Validation

This folder is everything you need for Lecture 06. Copy the whole folder into your `week09` folder, **keeping its name**, and open it in VS Code. It starts from the finished Lecture 05 code (the Lecture 05 YOUR PART blocks are filled in), plus the checked API plan.

**You change 3 files**, each with one block marked `YOUR PART`: `api_run.py`, `verify_contracts.py` and `api_plan.py`. The handout tells you what to write. Every other file is ready-made: read it, don't change it.

You also need the JSON Schema library: `pip install jsonschema`.

## What Today Adds

| Topic | Checks | Catches |
|---|---|---|
| 1. Schema validation | The whole shape of every response | A missing field, a wrong type, that no test case was looking at |
| 2. Contract testing | What each consumer of the API relies on | Who an API change breaks |
| 3. Agent output validation | Whether the agent's expectations are right | A plan that expects the API's bugs |

## Files You Change

| File | What it does | Your part | Topic |
|---|---|---|---|
| `api_run.py` | Lecture 05's executor and response checks, plus **RS3**: every response checked against a JSON Schema. Now sends `designs/US-205-v2-api-plan.json` by default; its bottom part is inside `if __name__ == "__main__":` so other files can import `send_all` | `schema_problems()`: use `CART_SCHEMA` for 2xx, `ERROR_SCHEMA` for 4xx | Topic 1 |
| `verify_contracts.py` | Runs every consumer contract in `contracts/` against the mock and prints KEPT or BROKEN per consumer (CT1 status, CT2 fields and types) | CT2: report a field that's missing, then go on to the next field | Topic 2 |
| `api_plan.py` | Lecture 05's planner and plan gate, plus `check_expectations()`: are the plan's expectations right? (AO2 and the wiring are ready-made) | AO1 (error messages must be in the spec) and AO3 (a second coupon must expect 409) | Topic 3 |

Until you fill them in: the empty schema accepts any response; a missing field crashes the contract check; a wrong error message or status passes.

## Ready-Made Files

| File / folder | What it is | Used in |
|---|---|---|
| `schemas/cart.json`, `schemas/error.json` | JSON Schemas for a cart (2xx) and an error (4xx) | Topic 1 |
| `contracts/checkout-ui.json`, `contracts/email-receipt.json` | What the checkout page and the receipt email read from the API | Topic 2 |
| `designs/US-205-v2-api-plan.json` | The checked API plan from Lecture 05 | Topics 1, 2 |
| `mock_api.py` | The mock API, now with four bug modes: `no_discount`, `second_coupon_allowed`, `missing_coupon`, `total_as_number` | All topics |
| `saved_replies_trouble/api_planner/US-205-v2.txt` | Practice mode: a plan "copied from a buggy API" (passes RQ1–RQ4, fails AO1–AO3) | Topic 3 |
| `api_spec.md`, `try_mock.py`, `plans/`, `plan_data.py`, `make_tests.py`, `requirements.py`, `chain.py`, `retry.py`, ... | The finished Lectures 01–05 code | — |

## Running It

```bash
python api_run.py             # Topic 1 (try MOCK_BUG=missing_coupon and total_as_number)
python verify_contracts.py    # Topic 2 (try missing_coupon, total_as_number, no_discount)
python api_plan.py            # Topic 3 (try AI_OFFLINE=trouble)
```

Stuck? The finished files are in `solutions/06-deeper-validation/`, with a README on what they achieve.
