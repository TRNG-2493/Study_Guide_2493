# Lecture 05 Starter: Building an API Testing Agent

This folder is everything you need for Lecture 05. Copy the whole folder into your `week09` folder, **keeping its name**, and open it in VS Code. It starts from the finished Lecture 04 code, plus US-205's test cases and data.

**You change 2 files:** `api_run.py` and `api_plan.py`. Each has blocks marked `YOUR PART`; the handout tells you what to write. Every other file is ready-made: read it, don't change it.

You also need the `requests` library (Week 7): `pip install requests`.

## What Today Adds

```text
test cases + data ──► ApiPlanner (agent) ──► plan gate ──► executor (code) ──► response checks (code) ──► PASS / FAIL
                       plans requests        RQ1–RQ4       sends requests      RS1–RS2
                                                           to the mock only
```

## Files You Change

| File | What it does | Your part | Topic |
|---|---|---|---|
| `api_run.py` | Starts the mock API, sends every plan's requests (`send_all`), checks each response (`check_response`) and prints PASS/FAIL. `python api_run.py` sends the agent's plan; `python api_run.py plans/sample.json` sends that file instead | The safety check: refuse any address that isn't the local mock | Topic 2 |
| | | `check_response()`: RS1 (status) and RS2 (total, error) | Topic 4 |
| `api_plan.py` | Asks the API planner for one plan per test case, checks the plans and saves them as `runs/US-205/3-api-plan-v2.json` | `check_plan()`: RQ2 (only endpoints in the spec) and RQ4 (an expected status) | Topic 3 |

Until you fill them in: any address can be called; every response "passes", even from a buggy API; an invented endpoint passes the plan gate.

## Ready-Made Files

| File / folder | What it is | Used in |
|---|---|---|
| `api_spec.md` | The Coupon API's specification: three endpoints, their bodies, status codes and error messages | All topics |
| `mock_api.py` | `start_mock(bug)`: a pretend Coupon API on your computer. Bug modes: `no_discount`, `second_coupon_allowed` (set with `MOCK_BUG`) | Topics 1, 2, 4 |
| `try_mock.py` | Three requests to the mock, printed, so you can see how it answers (uses `MOCK_BUG` too) | Topics 1, 2 |
| `plans/sample.json` | One plan written by hand (TC-205-01), in the same format the agent uses | Topic 2 |
| `api_planner.md` | ApiPlanner's instructions: rules RQ1–RQ5. `agents.py` adds `api_spec.md` to them as `API_PLANNER` | Topic 3 |
| `designs/US-205-v2.json`, `designs/US-205-v2-data.json` | US-205's test cases and their data from Lecture 04 | Topic 3 |
| `saved_replies/api_planner/`, `saved_replies_trouble/api_planner/` | The agent's plan offline, and a bad plan for practice mode (invented endpoint, no cart, no status, three plans missing) | Topic 3 |
| `plan_data.py`, `make_tests.py`, `requirements.py`, `coverage.py`, `chain.py`, `retry.py`, ... | The finished Lectures 01–04 code | — |

## Files That Appear When You Run

| File | What's in it |
|---|---|
| `runs/US-205/3-api-plan-v2.json` | The checked API plan, used by `api_run.py` |
| `replies/`, `prompts/` | As before |

## Running It

```bash
python try_mock.py                      # Topic 1
python api_run.py plans/sample.json     # Topic 2
python api_plan.py                      # Topic 3
python api_run.py                       # Topic 4
```

| Switch | What it does |
|---|---|
| `AI_CLAUDE_CODE` / `AI_OFFLINE` | Where the agent's answer comes from, as all week (`AI_OFFLINE=trouble` for the bad plan) |
| `MOCK_BUG` | Makes the mock API break one rule: `no_discount` or `second_coupon_allowed` |

Stuck? The finished files are in `solutions/05-building-an-api-testing-agent/`, with a README on what they achieve.
