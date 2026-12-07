# API Testing Agent Architecture

> **Goes with:** Lecture 05 (*Building an API Testing Agent*), Topic 1, handout `05-building-an-api-testing-agent.md`. **Folder:** `week09/05-building-an-api-testing-agent/`. **Files:** `api_plan.py`, `api_run.py` (built in the lecture); `api_spec.md`, `mock_api.py`, `try_mock.py` (starter); `allowlist_extra.py`, `api_trace_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Describe** the four parts of an API testing agent, and which one is the AI.
- **Explain** why the agent plans requests but never sends them.
- **Explain** what the `ALLOWED` check protects against, and why its exact text matters.
- **Predict** the mock Coupon API's answers from `api_spec.md`.
- **Decide** what the agent should be given, and what it must never see.

## Why This Matters

On Tuesday you tested US-205 through the **page**. But the page is only the front of the shop: behind it, an **API** decides whether a coupon is accepted and what the total is. The checkout page, a mobile app and a receipt email might all call the same API. If the coupon rule is wrong there, every one of them is wrong.

Week 7 tested APIs with `requests`, writing each request by hand. Today an AI agent plans the requests for you. That raises a new question, one that didn't exist for Tuesday's demo page: **what if the agent plans something dangerous?** A request to a real shop. A request that changes real data. A thousand requests by mistake. The architecture in this lesson is designed so the agent's mistakes stay on paper.

## The Concept

### 1. What an API testing agent is

An **API testing agent** turns test cases into API tests. But "the agent tests the API" hides the most important design decision: **only the planning is AI**. Everything else is plain code.

```text
test cases + data ──► ApiPlanner (agent) ──► plan gate ──► executor (code) ──► response checks (code) ──► PASS / FAIL
                       plans requests        checks the     sends requests      compares with the
                                             plan vs spec   to the mock only    plan's "expect"
```

| Part | Who | Job | Lesson |
|---|---|---|---|
| Planner | The agent (`api_planner.md`) | For each test case: the requests and the expected response | 03 |
| Plan gate | Code (`check_plan` in `api_plan.py`) | The plan fits the specification | 03 |
| Executor | Code (`send_all` in `api_run.py`) | Sends the requests, to an allowed address only | 02 |
| Response checks | Code (`check_response` in `api_run.py`) | Compares each response with the plan | 04 |

**Analogy: an architect and a building crew.** The architect draws the plans; an inspector checks them against the building code; only then does the crew build, on the site they were given. The architect never picks up a hammer, and a plan for the wrong address never leaves the inspector's desk.

### 2. Why plans and actions are separated

The agent writes its plan as **data**: a list of methods, paths and bodies. Nothing is sent until code has read and checked that list. This gives three properties you can't get if an AI calls the API directly:

- **Safe.** An invented or dangerous request is rejected on paper. Nothing reaches a server.
- **Repeatable.** A saved plan sends exactly the same requests every time. You can rerun it next week against a new build, and the results are comparable.
- **Cheap.** One planning call covers all five test cases, and rerunning a saved plan costs no AI usage at all.

Compare an AI given a live HTTP tool and told "test the coupon API". Every run makes different calls, nobody sees them in advance, and a mistake happens on a real server.

### 3. The specification is the agent's map

`api_spec.md` describes the Coupon API: three endpoints, their bodies, and every status and error message. For example:

```text
## POST /carts/{cart_id}/coupon
Apply a coupon code to the cart. Body: {"code": "SAVE10"}
- 200 OK: the cart, e.g. {"cart_id": "c1", "subtotal": "50.00", "total": "45.00", "coupon": "SAVE10"}
- 400 Bad Request: {"error": "Coupon code not recognised"}
- 400 Bad Request: {"error": "Spend $50.00 to use SAVE10"}
- 409 Conflict: {"error": "Only one coupon per order"}
- 404 Not Found: {"error": "Cart not found"}
```

In `agents.py`, the planner's instructions are the rules **plus** this specification: `API_PLANNER = read_file("api_planner.md") + "\n\n" + read_file("api_spec.md")`. The agent can only plan well what it's been shown, and the gate later checks every request against the same list.

Notice the line *"Base address: given to the test code; never hard-coded in a plan."* A plan contains only **paths** like `/carts`. The executor adds the address. So the agent can't choose **where** its requests go.

### 4. The mock Coupon API

`mock_api.py` is a small pretend Coupon API that follows the specification and runs **on your own computer**. `start_mock()` starts it on a free port and returns its address and the server:

```text
Mock Coupon API at http://127.0.0.1:14383
POST /carts                201 {'cart_id': 'c1', 'subtotal': '50.00', 'total': '50.00', 'coupon': None}
POST /carts/c1/coupon      200 {'cart_id': 'c1', 'subtotal': '50.00', 'total': '45.00', 'coupon': 'SAVE10'}
POST /carts/c1/coupon again 409 {'error': 'Only one coupon per order'}
```

That's `try_mock.py`'s output. `127.0.0.1` is your own computer (also called **localhost**), and the port changes every run. Lesson 02 explains why testing against a mock comes first.

### 5. The allow-list: only call what you're allowed to

The executor's first line of defence is in `api_run.py`:

```python
ALLOWED = "http://127.0.0.1:"        # tests may only call an API on this computer


def send_all(base_url, steps):
    """Send one plan's requests in order and return the last response."""
    if not base_url.startswith(ALLOWED):
        raise RuntimeError(f"not allowed to call {base_url}: tests only call a local mock")
```

An **allow-list** names what is allowed and refuses everything else. It's safer than a block-list ("don't call the payment server"), because nobody can list every dangerous address. Look at the colon at the end of `ALLOWED`. Without it, `http://127.0.0.1.example.com` would also start with `http://127.0.0.1`, and that address could be anywhere on the internet. Small details in a safety check matter.

**An illustrative scenario** (invented for this course): a team gave an AI agent a live HTTP tool and asked it to "clean up test carts after each run". One afternoon its configuration pointed at a shared staging environment, and it deleted every cart it could find, including carts another team was using for a demo. Nothing was malicious; the agent did what it was told, in the wrong place. A plan checked against an allow-list would never have been sent.

### 6. One new cart per test case

Every plan starts with `POST /carts`, so each test case gets **its own** cart. Why it matters: the mock checks for an existing coupon **before** it checks the code. In a test, applying BOGUS to a cart that already had SAVE10 returned **409** "Only one coupon per order", not 400 "Coupon code not recognised". If TC-205-03 (BOGUS) reused TC-205-01's cart, it would fail on a correct API, and the result would depend on the order the tests ran in. This is **test isolation** from Week 7.

### 7. What the agent gets, and what it doesn't

The planner's input decides what it can do well, and what it can do wrong. **Give it:** the checked test cases (`designs/US-205-v2.json`), their data (`designs/US-205-v2-data.json`) and the specification. **Never give it:**

- **The base address.** The executor adds it, so a plan can't point anywhere.
- **Passwords, tokens or keys.** If a real API needs one, the executor adds it from a secret (Week 7). Anything in a prompt can end up in a log or a reply.
- **Real customer data.** Test data only.
- **Responses from earlier runs** as a source of expected values. Expectations come from the story and the specification; lesson 07 shows what goes wrong otherwise.

### 8. Where agent-planned API tests run

- **A mock** (today): safe, fast, repeatable, and it can misbehave on purpose. But it only knows what was built into it.
- **A test environment** (often called QA or staging): a real copy of the service with test data. In a real team, the allow-list would name this host too.
- **Production**, the live shop: never. Even "read-only" requests can cost money, hit rate limits or expose data.

### 9. UI and API tests side by side

Tuesday's Playwright tests and today's API tests start from the **same** test cases, so their results can be read together:

| API | UI | What it usually means |
|---|---|---|
| FAIL | FAIL | The rule is broken in the service: start with the API result |
| PASS | FAIL | The service is right; the page shows it wrongly |
| FAIL | PASS | Suspicious: the page may apply its own copy of the rule, or a test is wrong |
| PASS | PASS | Good, but only as good as the expectations |

### 10. Worked example: testing the allow-list

Section 5 said the colon at the end of `ALLOWED` matters. A safety rule is code like any other, so test it. This lesson-only script tries six addresses on your `send_all`, without sending anything: with an empty list of steps, `send_all` either refuses the address or returns at once. Run it in your `05-building-an-api-testing-agent` folder after the lecture:

```python
# allowlist_extra.py - which addresses does send_all's allow-list let through?
import contextlib
import io
import os
from urllib.parse import urlsplit

import requests

os.environ.setdefault("AI_OFFLINE", "1")
with contextlib.redirect_stdout(io.StringIO()):    # api_run.py runs its plan when imported: hide it
    from api_run import ALLOWED, send_all
    from api_plan import check_plan
from mock_api import start_mock


def allowed_by_host(base_url):
    """A stricter allow-list: read the address's parts, then compare scheme and host exactly."""
    parts = urlsplit(base_url)
    return parts.scheme == "http" and parts.hostname == "127.0.0.1" and parts.username is None


# 1. The allow-list, tried on addresses without sending anything (an empty list of steps)
ADDRESSES = ["http://127.0.0.1:8000", "http://127.0.0.1.example.com", "http://localhost:8000",
             "https://127.0.0.1:8443", "http://[::1]:8000", "http://127.0.0.1:1@shop.example.com"]
print(f"1. ALLOWED = {ALLOWED!r}")
print("   address                               send_all   no colon   by host")
for address in ADDRESSES:
    try:
        send_all(address, [])
        verdict = "allowed"
    except RuntimeError:
        verdict = "refused"
    no_colon = "allowed" if address.startswith("http://127.0.0.1") else "refused"
    by_host = "allowed" if allowed_by_host(address) else "refused"
    print(f"   {address:37} {verdict:10} {no_colon:10} {by_host}")
print(f"   where the last one really goes: {urlsplit(ADDRESSES[-1]).hostname}")

# 1b. send_all joins the address and the plan's path: could a path change the host?
path = "@shop.example.com/carts"
print(f"1b. A path of {path!r} after http://127.0.0.1:8000 goes to: "
      f"{urlsplit('http://127.0.0.1:8000' + path).hostname}")
plan = {"tc_id": "TC-205-01", "requests": [{"method": "POST", "path": path}], "expect": {"status": 201}}
print(f"    check_plan says: {check_plan([{'id': 'TC-205-01'}], [plan])}")

# 2. Why every plan needs its own cart
base_url, server = start_mock()
cart = requests.post(base_url + "/carts", json={"subtotal": "60.00"}, timeout=5).json()["cart_id"]
first = requests.post(f"{base_url}/carts/{cart}/coupon", json={"code": "SAVE10"}, timeout=5)
shared = requests.post(f"{base_url}/carts/{cart}/coupon", json={"code": "BOGUS"}, timeout=5)
own = requests.post(base_url + "/carts", json={"subtotal": "60.00"}, timeout=5).json()["cart_id"]
alone = requests.post(f"{base_url}/carts/{own}/coupon", json={"code": "BOGUS"}, timeout=5)
server.shutdown()
print("2. BOGUS on a $60.00 cart")
print(f"   on a cart that already has SAVE10: {shared.status_code} {shared.json()}")
print(f"   on its own new cart:               {alone.status_code} {alone.json()}")
```

**What this code does:**

- It imports `ALLOWED` and `send_all` from your `api_run.py` and `check_plan` from your `api_plan.py`. Neither file has an `if __name__ == "__main__":` guard, so importing them runs them: `api_run.py` sends the saved plan to a mock and `api_plan.py` checks the plan again. `redirect_stdout` hides their lines.
- **Part 1** compares three rules on each address: `send_all`'s own check, the same check **without** the colon, and `allowed_by_host`, which splits the address into its parts with `urlsplit` and compares the scheme and host exactly.
- **Part 1b** asks whether a plan's **path** could change where a request goes.
- **Part 2** applies BOGUS to a cart that already has SAVE10, then to a new cart.

`python allowlist_extra.py` prints:

```text
1. ALLOWED = 'http://127.0.0.1:'
   address                               send_all   no colon   by host
   http://127.0.0.1:8000                 allowed    allowed    allowed
   http://127.0.0.1.example.com          refused    allowed    refused
   http://localhost:8000                 refused    refused    refused
   https://127.0.0.1:8443                refused    refused    refused
   http://[::1]:8000                     refused    refused    refused
   http://127.0.0.1:1@shop.example.com   allowed    allowed    refused
   where the last one really goes: shop.example.com
1b. A path of '@shop.example.com/carts' after http://127.0.0.1:8000 goes to: shop.example.com
    check_plan says: ["RQ2: TC-205-01 uses POST @shop.example.com/carts, which isn't in the spec", "RQ3: TC-205-01 doesn't start by creating a cart"]
2. BOGUS on a $60.00 cart
   on a cart that already has SAVE10: 409 {'error': 'Only one coupon per order'}
   on its own new cart:               400 {'error': 'Coupon code not recognised'}
```

**Reading part 1, row by row:**

- **`http://127.0.0.1.example.com`** is a real-looking trap: a host name that **starts** with `127.0.0.1`. The colon in `ALLOWED` refuses it; without the colon, it would be allowed. One character is the whole difference.
- **`localhost`**, **`https://`** and **`[::1]`** are all refused. Two of them are this computer under another name. That's an allow-list being strict on purpose: refusing a safe address costs a moment's confusion, while allowing an unsafe one could cost real data.
- **`http://127.0.0.1:1@shop.example.com`** is **allowed** by `send_all`, and it goes to `shop.example.com`. In a web address, anything before `@` is a user name and password, so the host is whatever comes after it. A check on the **start of the text** can't see that. `allowed_by_host` reads the address the way `requests` does and refuses it.

### 11. Why the pipeline is still safe: defence in depth

Part 1 found a real gap in a text check. Does that make the pipeline unsafe? Look at where the address comes from:

| Layer | What it stops | Would it stop the `@` trick? |
|---|---|---|
| The plan holds **paths only** | The agent choosing a host | Yes: `base_url` comes from `start_mock()`, never from the plan |
| The plan gate (RQ2) | Any path not in the specification | Yes: part 1b shows `@shop.example.com/carts` would change the host, and RQ2 rejects it |
| `send_all`'s allow-list | A base address that isn't local | No, as part 1 shows |
| The mock listens on `127.0.0.1` | Calls from other machines | Not relevant here: it limits who can call the mock |

No single layer is perfect, and the allow-list isn't either. The design still holds because three layers each block a different route. That's **defence in depth**: when a gap is found in one layer, ask which other layer covers it, then close the gap anyway. Here, closing it means comparing parsed parts, as `allowed_by_host` does, rather than the start of a string.

Notice how the finding arrived: by **testing a safety rule with tricky inputs**, exactly as you'd test a coupon rule with boundary values. Safety code deserves the same testing as business code, and usually more.

### 12. Reading part 2: what a shared cart does

BOGUS on its **own** cart gives `400 Coupon code not recognised`, as TC-205-03 expects. On a cart that already has SAVE10, it gives `409 Only one coupon per order`. The mock checks for an existing coupon **before** it looks at the code (lesson 02 shows the code), so the second test's result depends on what the first test did.

If the five plans shared one cart, TC-205-03's result would depend on whether TC-205-01 ran first. Change the order, and a test changes from PASS to FAIL with no code change at all. That's the classic sign of tests that aren't isolated. RQ3 (every plan starts with `POST /carts`) makes it impossible.

### 13. Worked example: seeing every request

When an API test fails, the result line shows only the **last** response. The steps before it are where the explanation usually is. This lesson-only script prints every request and response of the plans you name (the handout's Your Turn 3, as a separate file):

```python
# api_trace_extra.py - every request and response of every plan, for when a test fails
import contextlib
import io
import json
import os
import sys

import requests

with contextlib.redirect_stdout(io.StringIO()):    # api_run.py runs its plan when imported: hide it
    from api_run import ALLOWED
from mock_api import start_mock


def send_all_traced(base_url, steps):
    """Like send_all in api_run.py, with the same allow-list, but prints every step."""
    if not base_url.startswith(ALLOWED):
        raise RuntimeError(f"not allowed to call {base_url}: tests only call a local mock")
    cart_id, response = None, None
    for step in steps:
        path = step["path"].replace("{cart_id}", str(cart_id))
        response = requests.request(step["method"], base_url + path, json=step.get("body"), timeout=5)
        print(f"     {step['method']} {path} {json.dumps(step.get('body'))} -> {response.status_code} {response.text}")
        if response.status_code == 201:
            cart_id = response.json()["cart_id"]
    return response


with open("runs/US-205/3-api-plan-v2.json", encoding="utf-8") as f:
    plans = json.load(f)
wanted = sys.argv[1:] or [plan["tc_id"] for plan in plans]      # e.g. python api_trace_extra.py TC-205-04
base_url, server = start_mock(os.environ.get("MOCK_BUG"))
print(f"MOCK_BUG={os.environ.get('MOCK_BUG')}")
for plan in plans:
    if plan["tc_id"] in wanted:
        print(f"  {plan['tc_id']} expects {plan['expect']}")
        send_all_traced(base_url, plan["requests"])
server.shutdown()
```

`send_all_traced` repeats `send_all`'s logic, **including its allow-list**, and prints one line per step: method, path, body, status and the raw response. A tracing tool is still a tool that sends requests, so it gets the same safety check.

`python api_trace_extra.py TC-205-04`, then the same with `MOCK_BUG=second_coupon_allowed`, printed:

```text
MOCK_BUG=None
  TC-205-04 expects {'status': 409, 'error': 'Only one coupon per order'}
     POST /carts {"subtotal": "60.00"} -> 201 {"cart_id": "c1", "subtotal": "60.00", "total": "60.00", "coupon": null}
     POST /carts/c1/coupon {"code": "SAVE10"} -> 200 {"cart_id": "c1", "subtotal": "60.00", "total": "54.00", "coupon": "SAVE10"}
     POST /carts/c1/coupon {"code": "WELCOME5"} -> 409 {"error": "Only one coupon per order"}
MOCK_BUG=second_coupon_allowed
  TC-205-04 expects {'status': 409, 'error': 'Only one coupon per order'}
     POST /carts {"subtotal": "60.00"} -> 201 {"cart_id": "c1", "subtotal": "60.00", "total": "60.00", "coupon": null}
     POST /carts/c1/coupon {"code": "SAVE10"} -> 200 {"cart_id": "c1", "subtotal": "60.00", "total": "54.00", "coupon": "SAVE10"}
     POST /carts/c1/coupon {"code": "WELCOME5"} -> 400 {"error": "Coupon code not recognised"}
```

Compare the two runs line by line. The first two steps are identical: a new $60.00 cart, then SAVE10 applied ($54.00). Only the third differs. With the bug, WELCOME5 isn't refused as a second coupon, so the mock goes on to check the code itself and refuses it as unknown: `400 Coupon code not recognised`. The result line from lesson 04 said only "status 400, expected 409". The trace says **why**: the second-coupon rule was never applied.

That's the use of a trace: it turns a symptom into a cause. Keep traces out of normal runs (they're long), and turn them on for a failing test case by naming it on the command line.

### 14. Common mistakes and how to spot them

- **Letting the agent send requests.** Symptom: different calls every run, nobody saw them first. Fix: plan as data, then check, then send.
- **A base address in the plan.** Symptom: tests that could point anywhere. Fix: paths only; the executor adds the address.
- **A block-list instead of an allow-list.** Symptom: a new dangerous host nobody thought of. Fix: allow only the mock.
- **Shared carts.** Symptom: results that change when the test order changes. Fix: `POST /carts` first in every plan.
- **Secrets in prompts.** Symptom: a token in a saved prompt or reply. Fix: the executor adds secrets; the agent never sees them.
- **Checking an address as text.** Symptom: `http://127.0.0.1:1@shop.example.com` passes a `startswith` check. Fix: parse the address and compare the host exactly.
- **Untested safety rules.** Symptom: a gap found only when something goes wrong. Fix: test every safety check with tricky inputs.

## Practice Exercises

All exercises use your `05-building-an-api-testing-agent` folder. Don't change the ready-made files: copy them if an exercise asks you to experiment.

**Exercise 1: Plan by hand (easy, ✍️).** Using `api_spec.md` and the test cases in `designs/US-205-v2.json`, write the requests and the expected response for TC-205-02 and TC-205-04. How many requests does each need, and why?

**Exercise 2: Predict the mock (easy, ✍️ then 💻).** Predict the status and body for: (a) `GET /carts/c9` when no carts exist; (b) BOGUS on a $49.99 cart; (c) BOGUS on a cart that already has SAVE10. Then copy `try_mock.py` to `my_try.py`, change its requests, and check. Which prediction surprised you, and what does it tell you about test isolation?

**Exercise 3: Attack the allow-list (medium, ✍️).** For each address, say whether `send_all` would allow it: (a) `http://127.0.0.1:5000`; (b) `http://localhost:5000`; (c) `https://127.0.0.1:5000`; (d) `http://127.0.0.1.example.com`. Which of the refused ones are actually safe? Is refusing them a problem?

**Exercise 4: An agent with a live tool (medium, 🤖 Claude).** In a Claude chat, paste `api_spec.md` and ask: *"Write Python with `requests` that tests the coupon rules of this API."* Read the reply without running it. Which address does it call? Does each test create its own cart? List everything this lesson's architecture would have stopped.

**Exercise 5: More limits (harder, ✍️).** The allow-list limits **where** requests go. Write three more limits the executor could enforce (for example, which methods are allowed, or how many requests one plan may send). For each, give a plan mistake it would stop.

**Exercise 6: More tricky addresses (easy).** Add three addresses to `ADDRESSES`: `HTTP://127.0.0.1:8000` (capital letters), `http://127.0.0.1:8000/../`, and `http://127.0.0.2:8000`. Predict all three columns for each, then run it. Which one shows the difference between "starts with" and "is"?

**Exercise 7: Trace another test (easy).** Run `python api_trace_extra.py TC-205-01` with no bug and with `MOCK_BUG=no_discount`. Which line of the trace shows the bug? Which field would a developer look at first?

**Exercise 8: A safer `send_all` (medium).** In a lesson-only file, `safe_send_extra.py`, write `safe_send_all(base_url, steps)` that uses `allowed_by_host` instead of `startswith`, then calls your `send_all` for the actual sending. Run part 1's addresses through it. Does it refuse everything `send_all` refuses, plus the `@` address?

**Exercise 9: Isolation by hand (medium, ✍️).** Imagine the five plans shared one cart, in the order TC-205-01 to TC-205-05. Using the mock's order of checks (lesson 02), predict the status each test case would get. How many would FAIL on a correct API?

## Knowledge Check

1. Which part of an API testing agent is the AI, and which parts are code?
2. Give three benefits of the agent planning requests as data instead of sending them.
3. Why does a plan contain paths but no base address?
4. Why is an allow-list safer than a block-list?
5. Why does every plan start with `POST /carts`?
6. Name two things the planner must never be given.
7. Why does the colon at the end of `ALLOWED` matter? Give an address it stops.
8. Why does `send_all` allow `http://127.0.0.1:1@shop.example.com`, and where does that address really go?
9. Why is the pipeline still safe from that trick?
10. Why does BOGUS get 409 on a cart that already has SAVE10?
11. What does a request trace show that a result line doesn't?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The AI only plans (requests and expected responses). Code checks the plan, sends the requests and checks the responses.
2. Safe (checked before anything is sent), repeatable (the same plan sends the same requests), cheap (one call plans many tests; reruns cost nothing).
3. So the agent can't choose where requests go; the executor adds the allowed address.
4. It refuses everything not named, including dangerous addresses nobody thought to list.
5. So each test case has its own cart, and one test can't change another's result (test isolation).
6. Any two of: the base address, passwords or tokens, real customer data, earlier responses as expectations.
7. Without it, a host name that merely starts with `127.0.0.1`, such as `http://127.0.0.1.example.com`, would pass the check.
8. The check only looks at how the text starts. In a web address, everything before `@` is a user name, so the host is `shop.example.com`.
9. The base address comes from `start_mock()`, never from a plan, and the plan gate (RQ2) rejects any path that isn't in the specification, such as one starting with `@`. Several layers cover each other.
10. The mock checks for an existing coupon before it looks at the code, so a second coupon is refused as a second coupon, whatever its code.
11. Every step: each request, its body and its response. That shows where a failure started, not just how the last response differed.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **API testing agent** | An agent that plans API requests and expected responses; code checks, sends and validates |
| **Request plan** | For one test case: the requests to send, in order, and the response to expect |
| **Executor** | Code that sends a plan's requests (`send_all`) |
| **Allow-list** | The addresses tests may call; anything else is refused |
| **Mock API** | A pretend API on your own computer that answers like the real one |
| **Localhost / 127.0.0.1** | Your own computer, as a network address |
| **Defence in depth** | Several independent layers, each blocking a different route to the same harm |
| **User info (in an address)** | The part before `@` in `http://user:password@host`; the real host comes after it |
| **Request trace** | A printout of every request and response in one test, used to find where a failure started |

## Summary

- An API testing agent has four parts: the **agent plans**; code **checks the plan**, **sends** the requests and **checks the responses**.
- Plans are **data**, so they're safe, repeatable and cheap; the agent never sends a request.
- The **specification** is the agent's map; plans hold **paths only**.
- The **allow-list** in `send_all` refuses any address but the local mock.
- **One new cart per test case** keeps tests isolated.
- **Test safety rules** with tricky inputs: a `startswith` check let `http://127.0.0.1:1@shop.example.com` through, and other layers (paths only, RQ2) kept the pipeline safe.
- A **request trace** turns a failing result line into a cause.

## Additional Resources

- [requests: Quickstart](https://requests.readthedocs.io/en/latest/user/quickstart/): sending requests and reading responses, as in Week 7.
- [OWASP API Security Top 10](https://owasp.org/API-Security/): the main security risks for APIs, including unrestricted resource consumption.
- [Python `urllib.parse`](https://docs.python.org/3/library/urllib.parse.html): `urlsplit`, used to read an address's scheme and host.
