# Week 09 · Lecture 05: Building an API Testing Agent

**Topics:**

1. [API Testing Agent Architecture](#topic-1)
2. [Testing Agents Against Mocked APIs](#topic-2)
3. [Request Generation](#topic-3)
4. [Response Validation](#topic-4)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/05-building-an-api-testing-agent`** folder into your `week09` folder, **keeping its name**. It contains everything this lecture needs, including the finished Lecture 04 code and US-205's test data.
> 2. Open the folder in VS Code and open a terminal (*Terminal → New Terminal*).
> 3. Check the `requests` library is installed (Week 7): `python -c "import requests"`. If it isn't, run `pip install requests`.
> 4. Turn on Claude Code mode for this terminal: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`).

---

## Today in One Picture

```text
   L01–02              L03–04                ★ L05–06              L07–08
 ┌───────────┐      ┌─────────────────────┐   ┌──────────────┐   ┌──────────────────┐
 │ CHAIN     │ ───► │ requirements → test │──►│ API testing  │──►│ CI/CD pipeline   │
 │ agents +  │      │ cases → Playwright  │   │ agent        │   │ + report agent   │
 │ gates     │      │ tests               │   │              │   │                  │
 └───────────┘      └─────────────────────┘   └──────────────┘   └──────────────────┘
                                              ★ you are here: testing the same rules through the API
```

Lecture 04 tested US-205 through the **web page**. Today you test the same rules through the shop's **API**, the way Week 7 tested APIs with `requests`:

```text
test cases + data ──► ApiPlanner (agent) ──► plan gate ──► executor (code) ──► response checks (code) ──► PASS / FAIL
                       plans requests        RQ1–RQ4       sends requests      RS1–RS2
                                                           to the mock only
```

**Files you change today: 2.**

| File | Your part | Topic |
|---|---|---|
| `api_run.py` | The safety check: only call the local mock; the response checks RS1 and RS2 | Topics 2, 4 |
| `api_plan.py` | Two rules of the plan gate: RQ2 (only real endpoints) and RQ4 (an expected status) | Topic 3 |

Everything else is ready-made: read it, don't change it.

---

## How to Use This Handout

**Every step tells you where to do it:**

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Read or edit a file in your lecture folder |
| 💻 **Terminal** | Terminal, inside the `05-building-an-api-testing-agent` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Every topic has the same shape:** 💡 **The idea** · 🧠 **What's AI about this?** · ✏️ **Your part** · ▶️ **Run it** · ✅ **Check it**.

**Two kinds of switch today.** `AI_CLAUDE_CODE` / `AI_OFFLINE` choose where the **agent's** answer comes from, as all week. New today, **`MOCK_BUG`** makes the pretend **API** misbehave on purpose:

| `MOCK_BUG` | PowerShell | Git Bash / macOS / Linux | The mock API… |
|---|---|---|---|
| off | `Remove-Item Env:MOCK_BUG` | `unset MOCK_BUG` | follows the specification |
| `no_discount` | `$env:MOCK_BUG = "no_discount"` | `export MOCK_BUG=no_discount` | ignores the SAVE10 discount |
| `second_coupon_allowed` | `$env:MOCK_BUG = "second_coupon_allowed"` | `export MOCK_BUG=second_coupon_allowed` | lets a second coupon through |

### Your Lecture Folder

```text
05-building-an-api-testing-agent/
├── api_run.py          ✏️ YOUR PART ×2   the executor + response checks (Topics 2, 4)
├── api_plan.py         ✏️ YOUR PART ×1   the agent plans requests; code checks the plan (Topic 3)
│
├── api_spec.md         (ready-made)  the Coupon API's specification
├── mock_api.py         (ready-made)  a pretend Coupon API on your computer, with bug modes
├── try_mock.py         (ready-made)  three requests to the mock, to see how it answers
├── plans/sample.json   (ready-made)  one plan written by hand (TC-205-01)
├── api_planner.md      (ready-made)  ApiPlanner's instructions (RQ1–RQ5) + the spec: new today
├── designs/US-205-v2.json, designs/US-205-v2-data.json   (ready-made)  test cases and data from Lecture 04
├── agents.py           (ready-made)  now also loads API_PLANNER
│
├── plan_data.py, make_tests.py, requirements.py, chain.py, retry.py, ...   (Lectures 01–04)
│
└── runs/US-205/3-api-plan-v2.json   (created)  the checked API plan
```

---

## Learning Objectives

By the end of this lecture you will be able to:

- Explain why an API testing agent **plans** requests but never **sends** them.
- Test against a **mock API**, and use its bug modes to prove the tests can fail.
- Gate an agent's request plan against the **API specification**, so invented endpoints are caught.
- Check every response's **status** and **fields** against the plan.

---

<a id="topic-1"></a>

# Topic 1: API Testing Agent Architecture

## 💡 The Idea

An **API testing agent** is more than "an AI that tests an API". It has four parts, each with one job:

| Part | Who | Job |
|---|---|---|
| **ApiPlanner** | The agent | For each test case: which requests to send, and what the response should be |
| **Plan gate** | Code | Check the plan against the API specification |
| **Executor** | Code | Send the requests, **only** to an allowed address |
| **Response checks** | Code | Compare every response with the plan's `expect` |

Each test case also starts by creating its **own cart**, so one test can't spoil the next (test isolation, as in Week 7).

## 🧠 What's AI About This?

- **The agent only writes a plan, as data.** It never sends a request itself. Then nothing is sent before the plan is checked, and the same plan always sends the same requests.
- **An agent with the power to act can act wrongly.** If an agent could call APIs directly, a hallucinated address or a wrong method could reach a real shop or payment system. Keeping the AI on the **planning** side and code on the **doing** side is the safest way to build any agent that touches real systems.
- **One AI call plans many tests.** The plan is saved and can be sent again and again, costing no AI usage.

## Step 1 (📝 Editor): Read the Specification

Open `api_spec.md`. Find the three endpoints, the body each one expects, and every status code and error message.

## Step 2 (✍️ Paper): Predict Three Responses

`try_mock.py` creates a cart with subtotal $50.00, applies SAVE10, then applies SAVE10 **again**. Using the specification, write the status code and the important part of the body for each of the three requests. This prediction is your part in this topic.

## Step 3 (💻 Terminal): ▶️ Run It

```bash
python try_mock.py
```

## ✅ Check It

```text
Mock Coupon API at http://127.0.0.1:14383
POST /carts                201 {'cart_id': 'c1', 'subtotal': '50.00', 'total': '50.00', 'coupon': None}
POST /carts/c1/coupon      200 {'cart_id': 'c1', 'subtotal': '50.00', 'total': '45.00', 'coupon': 'SAVE10'}
POST /carts/c1/coupon again 409 {'error': 'Only one coupon per order'}
```

The port number after `127.0.0.1:` changes every run: `start_mock()` picks any free port. No AI is involved in this step, so everyone sees the same answers.

## Your Turn

1. **(In class)** For TC-205-03 (unknown code BOGUS on a $60.00 cart), write the two requests and the response you'd expect.
2. **(After class)** Why does each test case create its **own** cart? What could go wrong if all five shared one cart?
3. **(After class)** In `mock_api.py`, find the line that decides the 409 response. Which acceptance criterion of US-205 is it?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `ModuleNotFoundError: No module named 'requests'` | The library isn't installed | `pip install requests` |
| A firewall pop-up appears | The mock listens on your computer | Allow it for private networks; it only accepts calls from your own machine (`127.0.0.1`) |

---

<a id="topic-2"></a>

# Topic 2: Testing Agents Against Mocked APIs

## 💡 The Idea

A **mocked API** is a pretend version of a real API. It answers like the real one, following its specification, but runs on your own computer. Testing against it means no real shop is needed, nothing real is changed, it costs nothing, and every run starts the same way. If the mock and the specification disagree, the mock is wrong.

A good mock can also **misbehave on purpose**: our mock's **bug modes** (`MOCK_BUG`) each break one rule, so you can prove your tests notice when the API is wrong. A test suite that still passes against a buggy API isn't testing much.

## 🧠 What's AI About This?

- **The mock is the safe playground for an agent's plans.** An agent's plan might be wrong in ways you haven't spotted yet. Run against a mock, a wrong plan costs nothing; run against a real system, it could change real data.
- **The safety rule lives in code, not in the agent's instructions.** You could tell the agent "only use the local address", but an instruction is a request, not a guarantee. A one-line check in the executor can't be talked round.

## Step 1 (📝 Editor): Read the Executor

Open `api_run.py` and read `send_all(base_url, steps)`. It sends one plan's requests in order with `requests.request(method, url, json=body)` (Week 7). `{cart_id}` in a path is replaced with the cart created earlier, remembered when a response says `201 Created`. `timeout=5` stops a request waiting forever.

Then open `plans/sample.json`: the plan for TC-205-01, written by hand in the same format the agent will use, with a list of `requests` and an `expect`.

## Step 2 (✏️ Your Part): The Safety Check

Find **YOUR PART (Topic 2)** at the top of `send_all`. `ALLOWED` is `"http://127.0.0.1:"`, the start of every address on your own computer.

✏️ Write the check: if `base_url` doesn't start with `ALLOWED`, stop with `raise RuntimeError(f"not allowed to call {base_url}: tests only call a local mock")`, **before** a single request is sent.

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: text has `.startswith(...)`.

```python
    if not base_url.startswith(ALLOWED):
        raise RuntimeError(f"not allowed to call {base_url}: tests only call a local mock")
```

</details>

## Step 3 (💻 Terminal): ▶️ Run the Sample Plan, Then with a Bug

`api_run.py` normally sends the agent's plan; give it a file name to send that file instead:

```bash
python api_run.py plans/sample.json
```

Then turn on a bug: `$env:MOCK_BUG = "no_discount"`. Run `python try_mock.py` (look at the total), then `python api_run.py plans/sample.json` again. Turn the bug off afterwards.

## ✅ Check It

**No bug:** `TC-205-01 | PASS | -`.

**With `no_discount`:** `try_mock.py` shows `'total': '50.00'` after SAVE10: the API is wrong. But `api_run.py` still says `TC-205-01 | PASS | -`! Nothing compares the response with `expect` yet, so **a test with no checks passes against a broken API**. Topic 4 fixes that.

**Prove your safety check works:** in `api_run.py`, add the line `base_url = "https://example.com"` just below the `base_url, server = start_mock(...)` line, and run `python api_run.py plans/sample.json`. It must stop with `RuntimeError: not allowed to call https://example.com: tests only call a local mock`. Remove the line.

## Your Turn

1. **(In class)** If `plans/sample.json` had a subtotal of `"49.99"`, which status and error should come back? Use the specification. (You can try it after Topic 4: change it, run `python api_run.py plans/sample.json`, change it back.)
2. **(After class)** Without your safety check, what would the `example.com` test have done?
3. **(After class)** Add a print inside the `for` loop of `send_all` so every request and its status code is shown. Why is that useful when a test fails?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `FileNotFoundError: runs/US-205/3-api-plan-v2.json` | You ran `python api_run.py` without a file name before Topic 3 | Use `python api_run.py plans/sample.json` for now |
| `KeyError: 'cart_id'` | The first request didn't create a cart | Every plan must start with `POST /carts` |
| The output still shows the bug | `MOCK_BUG` is still set in this terminal | `Remove-Item Env:MOCK_BUG` |

---

<a id="topic-3"></a>

# Topic 3: Request Generation

## 💡 The Idea

**Request generation** turns a test case into the concrete API requests that test it. The **API planner** agent does it for all five of US-205's test cases at once: it gets the test cases, their data (from Lecture 04) and the API specification, and returns one plan per test case.

Like every agent output, the plan is checked **before** anything is sent:

| Rule | The plan must… |
|---|---|
| RQ1 | Have exactly one plan per test case |
| RQ2 | Use only endpoints in the specification: the exact method **and** path |
| RQ3 | Start by creating a new cart |
| RQ4 | Say which status to expect |

A plan with no expected status can't fail, so it can't test anything. As a tester you'd send that test case back in a review.

## 🧠 What's AI About This?

- **An LLM invents plausible endpoints.** `PUT /carts/{cart_id}/coupons/SAVE10` looks like a real REST API, and many APIs work like that. It just isn't **this** API. That's a hallucination in API form.
- **The specification is both the agent's map and the gate's checklist.** `API_PLANNER` is the instructions **plus** `api_spec.md`, so the agent can see what really exists. Then RQ2 checks every request against the same list. Giving an agent the facts reduces invention; checking against the facts catches the rest.

## Step 1 (✍️ Paper): Review a Bad Plan

This is the practice-mode plan (two of its test cases). Which rules does it break?

```json
{"tc_id": "TC-205-01",
 "requests": [{"method": "POST", "path": "/carts", "body": {"subtotal": "50.00"}},
              {"method": "PUT", "path": "/carts/{cart_id}/coupons/SAVE10"}],
 "expect": {"status": 200, "total": "45.00"}},
{"tc_id": "TC-205-02",
 "requests": [{"method": "POST", "path": "/carts/{cart_id}/coupon", "body": {"code": "SAVE10"}}],
 "expect": {"error": "Spend $50.00 to use SAVE10"}}
```

## Step 2 (📝 Editor): Read `api_plan.py`

The bottom part sends the test cases and data to the planner, checks the plans with `check_plan`, saves them as `runs/US-205/3-api-plan-v2.json`, and prints one line per test case. At the top, **`ENDPOINTS`** is the specification's list of `(method, path)` pairs:

```python
ENDPOINTS = [("POST", "/carts"), ("POST", "/carts/{cart_id}/coupon"), ("GET", "/carts/{cart_id}")]
```

In `check_plan`, RQ1 and RQ3 are ready-made. (The variable is called `requests_`, with an underscore, so it doesn't clash with the `requests` library.)

## Step 3 (✏️ Your Part): Write RQ2 and RQ4

Find the two **YOUR PART (Topic 3)** blocks in `check_plan`. You're inside `for plan in plans:`; `requests_` is the plan's list of requests.

✏️ **RQ2:** loop over `requests_`; if `(request.get("method"), request.get("path"))` is **not in** `ENDPOINTS`, add `RQ2: TC-205-01 uses PUT /carts/..., which isn't in the spec`.

✏️ **RQ4:** if `"status"` is not in the plan's `expect` (use `plan.get("expect", {})`), add `RQ4: TC-205-02 doesn't say which status to expect`.

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: `(a, b)` makes a pair, and `pair not in ENDPOINTS` checks it against the list.

```python
        for request in requests_:
            if (request.get("method"), request.get("path")) not in ENDPOINTS:
                problems.append(f"RQ2: {plan['tc_id']} uses {request.get('method')} {request.get('path')}, which isn't in the spec")
```

```python
        if "status" not in plan.get("expect", {}):
            problems.append(f"RQ4: {plan['tc_id']} doesn't say which status to expect")
```

</details>

## Step 4 (💻 Terminal): ▶️ Run It, Then Practice Mode

```bash
python api_plan.py
```

Then run it in practice mode (`$env:AI_OFFLINE = "trouble"`), compare with your Step 1 answer, and switch back. **Run it once more normally** before Topic 4, which needs the saved plan.

## ✅ Check It

**What to look for (Claude Code):** five lines, one per test case, each starting with `POST /carts`. TC-205-04 should have **three** requests (create, SAVE10, a second code), and every expectation should match the specification's status codes (200, 400 or 409) and messages. Your wording of a plan may differ; the gate makes sure the shape is right.

**In offline mode, exactly:**

```text
TC-205-01 | POST /carts -> POST /carts/{cart_id}/coupon | expect {'status': 200, 'total': '45.00'}
TC-205-02 | POST /carts -> POST /carts/{cart_id}/coupon | expect {'status': 400, 'error': 'Spend $50.00 to use SAVE10'}
TC-205-03 | POST /carts -> POST /carts/{cart_id}/coupon | expect {'status': 400, 'error': 'Coupon code not recognised'}
TC-205-04 | POST /carts -> POST /carts/{cart_id}/coupon -> POST /carts/{cart_id}/coupon | expect {'status': 409, 'error': 'Only one coupon per order'}
TC-205-05 | POST /carts -> POST /carts/{cart_id}/coupon | expect {'status': 200, 'total': '90.00'}
```

**Practice mode:**

```text
US-205 | FAILED | api plan: RQ1: TC-205-03 has 0 plans; RQ1: TC-205-04 has 0 plans; RQ1: TC-205-05 has 0 plans; RQ2: TC-205-01 uses PUT /carts/{cart_id}/coupons/SAVE10, which isn't in the spec; RQ3: TC-205-02 doesn't start by creating a cart; RQ4: TC-205-02 doesn't say which status to expect
```

(Before your part, the RQ2 and RQ4 problems are missing: the invented endpoint would have slipped through.)

**Step 1 answer:** TC-205-01 uses an endpoint that isn't in the spec (RQ2). TC-205-02 doesn't create a cart first (RQ3) and has no expected status (RQ4). And three test cases have no plan at all (RQ1).

## Your Turn

1. **(In class)** In the good plan, TC-205-04 has three requests. Why three?
2. **(After class)** Add a rule RQ6: every `POST /carts/{cart_id}/coupon` request must have a body with a `"code"`. Add it to `api_planner.md` and to `check_plan`.
3. **(After class)** Could the plan pass the gate and still expect the **wrong** answer? Give an example. (Next lecture is about exactly this.)

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| RQ2 for a path that looks right | A tiny difference, e.g. `/cart` instead of `/carts`, or `{id}` instead of `{cart_id}` | That's the gate working: the path must match the spec exactly |
| `KeyError: 'plans'` | Claude used a different key | A real agent mistake: delete its reply in `replies/api_planner/` and run again, or make `api_planner.md` stricter |
| Every test case shows `WAITING` | Claude Code mode is off in this terminal | `$env:AI_CLAUDE_CODE = "1"`, then run again |

---

<a id="topic-4"></a>

# Topic 4: Response Validation

## 💡 The Idea

**Response validation** compares what the API actually answered with what the plan expected. As in Week 7, two checks:

| Rule | Compares |
|---|---|
| **RS1** | The **status code**. A wrong status (200 instead of 409) usually means a rule wasn't applied at all |
| **RS2** | The **body fields** the plan names: `total` for a discount, `error` for a rejection |

Every test case gets one line: **PASS**, or **FAIL** with exactly what differed ("total is '50.00', expected '45.00'"), so a developer can fix it without re-running anything. And running the same checks against the bug modes proves they can catch a broken API.

## 🧠 What's AI About This?

- **The AI's job ends at the plan.** Judging the response is plain comparison in code: the same answer every time, free and instant. You don't need an AI to compare `"45.00"` with `"50.00"`, and you wouldn't want one, because it could get it wrong.
- **But the expectations came from the AI.** RS1 and RS2 trust the plan's `expect`. If the agent expected the wrong thing, the test checks the wrong thing, and a passing gate can't tell. That's next lecture's problem.

## Step 1 (✏️ Your Part): Write RS1 and RS2

Find **YOUR PART (Topic 4)** in `check_response(expect, response)`. Right now it returns no problems, which is why the buggy API passed in Topic 2.

✏️ **RS1** is yours: if `response.status_code` isn't `expect["status"]`, add `RS1: status 400, expected 409`.

Then type **RS2** below it: it checks only the fields the plan mentions (`field in expect`), and `body.get(field)` gives `None` instead of crashing when a field is missing:

```python
    body = response.json()
    for field in ["total", "error"]:
        if field in expect and body.get(field) != expect[field]:
            problems.append(f"RS2: {field} is {body.get(field)!r}, expected {expect[field]!r}")
```

<details>
<summary><strong>👉 RS1 answer</strong></summary>

```python
    if response.status_code != expect["status"]:
        problems.append(f"RS1: status {response.status_code}, expected {expect['status']}")
```

</details>

## Step 2 (💻 Terminal): ▶️ Run the Agent's Whole Plan, Then Both Bugs

```bash
python api_run.py
```

With no file name, it sends the agent's plan from Topic 3. Then run it with `$env:MOCK_BUG = "no_discount"`, then with `$env:MOCK_BUG = "second_coupon_allowed"`. ✍️ Before each run, predict which test cases fail. Turn the bug off at the end.

## ✅ Check It

**No bug:** all five **PASS**. (In Claude Code mode, this is the real check of the agent's plan: if a test fails with **no** bug on, the agent's expectation is wrong. Read its plan.)

**`MOCK_BUG=no_discount`:**

```text
TC-205-01 | FAIL | RS2: total is '50.00', expected '45.00'
TC-205-02 | PASS | -
TC-205-03 | PASS | -
TC-205-04 | PASS | -
TC-205-05 | FAIL | RS2: total is '100.00', expected '90.00'
```

**`MOCK_BUG=second_coupon_allowed`:** the other four PASS, and:

```text
TC-205-04 | FAIL | RS1: status 400, expected 409; RS2: error is 'Coupon code not recognised', expected 'Only one coupon per order'
```

The mock let the second coupon through to the normal code check, so WELCOME5 was rejected as unknown instead of as a second coupon.

Run `python api_run.py plans/sample.json` with `no_discount` again: the Topic 2 test that passed against a broken API now fails.

## Your Turn

1. **(In class)** With `no_discount`, why does TC-205-04 still pass, even though its cart had SAVE10 applied?
2. **(After class)** For a 200 response, also check that `coupon` in the body is `"SAVE10"`. Which bug mode would that help with?
3. **(After class)** Compare today's results with Lecture 04's Playwright results for the same test cases. Why test the same rules through both the page and the API?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `FileNotFoundError: runs/US-205/3-api-plan-v2.json` | Topic 3 didn't save a plan (it failed, or ran in practice mode) | Run `python api_plan.py` again normally |
| Everything FAILs with RS1 | A bug mode is still on, or the plan was edited | Check `MOCK_BUG`; run `python api_plan.py` again |
| `JSONDecodeError` from `response.json()` | The response had no JSON body | Print `response.text` to see what came back |

---

## Lecture Wrap-Up: Quick Check

1. Which part of an API testing agent is the AI, and which parts are plain code?
2. Why does the agent never send requests itself?
3. Why is the `ALLOWED` check written in code, and not just in the agent's instructions?
4. Why test against a mock with bug modes?
5. What does rule RQ2 check, and what kind of AI mistake does it catch?
6. What do RS1 and RS2 compare, and what can't they catch?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The AI only plans the requests and the expected responses. Code checks the plan, sends the requests and checks the responses.
2. So nothing is sent before the plan is checked, a hallucinated address or method can't reach a real system, and the same plan always sends the same requests.
3. An instruction is a request the agent might not follow; a line of code always runs.
4. A mock is safe, free and the same every run. Bug modes break one rule on purpose, which proves the tests can catch a broken API: a test with no checks passed against one.
5. That every request's method and path exists in the specification. It catches invented, plausible-looking endpoints: a hallucination in API form.
6. RS1: the status code. RS2: the body fields the plan expects. They trust the plan's `expect`, so a wrong expectation from the agent goes unnoticed.

</details>

**Finished files** for this lecture are in `solutions/05-building-an-api-testing-agent/`. Compare them with yours after class.

---

## Glossary

| Term | Meaning |
|---|---|
| **API testing agent** | An agent that plans API requests and expected responses; code sends and checks them |
| **Plan** | One test case's requests and expected response, as data |
| **Executor** | The code that sends a plan's requests |
| **Mocked API** | A pretend API on your own computer that follows the specification |
| **Bug mode** | A setting (`MOCK_BUG`) that makes the mock break one rule on purpose |
| **Request generation** | Turning a test case into the API requests that test it |
| **Response validation** | Comparing a response's status and fields with what was expected |
| **Test isolation** | Each test case starts from its own new data (here, its own cart) |

## Summary

- An **API testing agent** splits the work: the AI **plans**, code **checks, sends and judges**. Keeping the AI away from real requests is the safe way to build any agent that touches real systems.
- A **mock API** with **bug modes** makes testing safe, free and repeatable, and proves the tests can fail. The **safety check** that only allows the local mock is code, not an instruction.
- The **plan gate** checks the agent's requests against the **specification**, catching invented endpoints.
- **Response checks** compare status and fields with the plan; next lecture asks what happens when the plan itself expects the wrong thing.
