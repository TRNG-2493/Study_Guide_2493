# Week 9 · Day 3 — API Testing Agents

> - **Module:** Agentic Quality Engineering
> - **Builds on:** W7 (REST, HTTP methods, status codes, `requests`, pytest API tests, HTTP mocking, request/response validation) · W8 D4 (JSON Schema) · W9 D1–D2 (chains, agent output checks, Pattern A)
> - **Sets up:** W9 D4 (running API agents in CI/CD)
> - **Deferred to:** W9 D4 (pipeline execution and reporting) · W10 (testing LLM-backed APIs and chatbots)

---

## Learning objectives

By the end of this reading you will be able to:

1. Describe an API testing agent architecture that keeps the model away from the live API.
2. Generate API test requests from a specification with an agent.
3. Validate API responses for status, headers, schema, and timing.
4. Validate response bodies against schemas taken from an API specification.
5. Explain contract testing, and verify a consumer's contract against a provider.
6. Test API agents and their executors against mocked APIs.
7. Validate an agent's request plan before any request is sent.

---

## Overview

In Week 7 you wrote API tests by hand: build a request with `requests`, send it, assert on the status and JSON. An **API testing agent** drafts those tests for you from an API specification. It is useful because API specs are long, structured, and full of cases that are easy to miss.

The key design rule: **the agent plans, code executes.** The model never sends HTTP requests itself. It produces a **request plan** (structured JSON) that is validated, then executed by ordinary, deterministic Python.

Today's API is the QA Shop's **orders API**, the same one ShopBot will use in Weeks 10–11. It has two planted bugs of its own. **Find these:**

- [ ] an order comes back with a status the API's contract does not allow
- [ ] an order with no items is accepted

You work in **`week-09/starter/day-3`**. Monday's and Tuesday's work is in it, finished. The **six files you write** are already there, each holding a single `TODO` line. For each step, open the file the step names and **replace everything in it** with the code from the step's collapsible block (click ▶ to open it).

```text
day-3/
├── data/
│   ├── api.json                         provided   the orders API story (SHOP-30) and its test data
│   └── contracts/shopbot_orders.json    provided   ShopBot's contract with the orders API
├── agents/api_request/
│   ├── instructions.md                  step 3     YOU WRITE
│   └── agent.py                         step 4     YOU WRITE: check the plan against the spec
├── api/
│   ├── executor.py                      step 5     YOU WRITE: send a request, check the response
│   └── contract.py                      step 7     YOU WRITE: verify a consumer's contract
├── generated/                           output     the saved request plan
├── tests/
│   ├── api/test_api_plans.py            step 6     YOU WRITE: the plan as pytest tests
│   └── unit/test_api.py                 step 8     YOU WRITE: tests against a mocked API
├── day3.py                              provided   python day3.py <command>: the checkpoints
├── check_progress.py                    provided   shows which steps you have finished
└── chain/, agents/..., day2.py, ...     provided   Monday and Tuesday, finished
```

The finished folder is [`starter/solutions/day-3/`](starter/solutions/day-3/). Every file there is identical to the code on this page.

---

## Why it matters

- **APIs carry most business logic.** API tests are faster and more stable than UI tests, so they are where agent-generated coverage pays off most.
- **Specs are machine-readable.** A spec lists every path, method, and response. That gives the agent rich context and gives your validator a precise oracle.
- **Safety.** A model that sends requests directly could call destructive endpoints or leak credentials. Separating plan from execution keeps you in control.

---

## Get ready

**Step 1 · Get today's folder.** Update your course folder (`git pull`), then copy `day-3` and the updated `shared/` into your workspace. In PowerShell, from the course folder:

```powershell
Copy-Item -Recurse -Force week-09\starter\shared $HOME\qa-course\week-09
Copy-Item -Recurse week-09\starter\day-3 $HOME\qa-course\week-09
cd $HOME\qa-course\week-09\day-3
```

macOS / Linux / Git Bash: `cp -r week-09/starter/shared week-09/starter/day-3 ~/qa-course/week-09/ && cd ~/qa-course/week-09/day-3`

**Step 2 · Check your progress.** With your virtual environment active, from inside `day-3`:

```text
python check_progress.py
```

It lists your six steps and names the next one. Run it after each step.

**How to run things today.** Only one command calls the model: `python day3.py plan` (live, one Claude Code call) or `python day3.py plan --fake` (the scripted fake model). Every command that needs the API starts its own QA Shop on a free port and stops it afterwards. Add `--no-bugs` to start it with every planted bug fixed.

---

## 1. API testing agent architecture

```mermaid
flowchart LR
    S[API spec<br/>GET /api/spec] --> G[Request generation<br/>agent]
    G --> V{Validate plan<br/>against spec}
    V -- invalid --> F[Retry with feedback<br/>or fail]
    V -- valid --> X[Executor<br/>requests library]
    X --> API[(QA Shop API<br/>test environment)]
    API --> RV[Response validation<br/>status · headers · schema · timing]
    RV --> R[Results per request]
```

| Component | Type | Responsibility | Today's file |
|---|---|---|---|
| Request generation agent | LLM | Decide *what* to test: requests, inputs, expected status | `agents/api_request/` |
| Plan validator | Code | Check the plan against the spec and the safety rules | `agents/api_request/agent.py` |
| Executor | Code | Send requests, add auth, record responses and timing | `api/executor.py` |
| Response validator | Code | Compare responses to expectations and schemas | `api/executor.py` |

Only one box uses a model. Everything that touches the network or makes a pass/fail decision is deterministic.

The agent's input is the API spec. The QA Shop publishes its spec at `GET /api/spec`, so the chain reads it from the source (Monday, section 1: ingestion). Real APIs publish an OpenAPI document in the same way; the shop's spec is a simplified version with the same ideas.

**Run it** (no model):

```text
$ python day3.py spec
QA Shop started at http://127.0.0.1:54563 (with the planted bugs)
GET   /orders/{id}   200 (Order), 404 (no body schema)
POST  /orders        201 (Order), 400 (no body schema)
Order: id ^[0-9]{5}$, status one of ['processing', 'shipped', 'delivered', 'cancelled'], total >= 0
POST /orders body: {'items': 'a non-empty list of {"sku": one of BOTTLE, TOTE, MOUSE, GIFT50, "qty": a whole number from 1 to 99}'}
```

Each operation lists the statuses it documents, and which have a body schema. `Order` is a JSON Schema: remember its `status` values.

---

## 2. Request generation

The agent receives the spec **excerpt** (one resource, not a whole document), the story, and test data, plus instructions to cover positive, negative, and boundary cases. The story and test data are provided:

<details>
<summary><b>Provided</b> · <code>data/api.json</code> · already in your starter: open it and read</summary>

```json
{
  "SHOP-30": {
    "story": "As ShopBot or the web shop, I want an orders API, so I can look up an order by its number and create new orders.",
    "spec_from": "GET /api/spec on the QA Shop",
    "test_data": {
      "existing orders": ["12345", "67890", "24680", "13579"],
      "unknown order": "99999",
      "products": ["BOTTLE", "TOTE", "MOUSE", "GIFT50"],
      "quantity": {"min": 1, "max": 99}
    }
  }
}
```

</details>

The agent's output contract is a **request plan**: a list of requests, each with an `id`, `method`, `path_template` (as in the spec), `path` (with real values), optional `body`, `expected_status`, and `purpose`.

**Step 3 · Write `agents/api_request/instructions.md`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `agents/api_request/agent.py` (the system prompt)

<details>
<summary><b>Step 3</b> · <code>agents/api_request/instructions.md</code> · complete file to paste</summary>

```text
ROLE: You are an API test designer.
TASK: Write a request plan that tests the API operations in the spec excerpt below.
RULES:
- Cover every operation with at least one positive (2xx) and one negative (4xx) request.
- Apply: missing or empty required fields, wrong types, boundary values, non-existent IDs.
- Use the test data: request each existing order once, and use the unknown order for "not found".
- "path_template" is the spec's path; "path" is the same path with real values filled in.
  Paths start with "/" and do not include the host or the "/api" prefix.
- "expected_status" must be a status documented in the spec for that operation.
- Give every request a "purpose". IDs look like API-001.
- Do not include authentication headers. The executor adds them.
OUTPUT: Return ONLY a JSON object that matches the provided schema.
No markdown fences. No commentary.
```

</details>

**What it does**

- The system prompt for the API request agent: plan requests from the spec, never send them.
- Asks for positive and negative cases for every operation, and only statuses the spec documents.

**Key lines**

- `Cover every operation with at least one positive (2xx) and one negative (4xx) request`: the coverage rule code checks later.
- `Use the test data: request each existing order once`: real order numbers instead of invented ones.
- `Do not include authentication headers. The executor adds them.`: secrets never pass through the model.

**Instruction tips for request generation**

- Ask for a `purpose` per request. It makes review fast and forces the model to state intent.
- List the techniques to apply: missing or empty fields, wrong types, boundary values, non-existent IDs.
- State that `expected_status` must be a status documented in the spec.
- Say "do not include authentication headers." The executor adds them.

---

## 3. Agent output validation (the plan)

Before any request is sent, plain code checks the plan against the spec and your safety rules:

| Check | Catches |
|---|---|
| Path + method exist in the spec | Invented endpoints (a common hallucination) |
| Path fits its template | `/order/12345` planned under `/orders/{id}` |
| Expected status is documented | Guesses like `418` or `204` where the spec says `200` |
| No credentials in the plan | Secrets leaking into saved plans and logs |
| Coverage | Every operation has at least one positive and one negative request |

**Step 4 · Write `agents/api_request/agent.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `shared/agent_base.py`, step 3, `prompt_template.txt`, both schemas · *Used by:* `day3.py check-plan`, `day3.py plan`, `tests/unit/test_api.py`

<details>
<summary><b>Step 4</b> · <code>agents/api_request/agent.py</code> · complete file to paste</summary>

```python
"""API request generation agent (sections 2-3): the agent plans, code executes.

The plan is checked against the spec before any request is sent: real
endpoints only, documented statuses only, no credentials, and every
operation covered by a positive and a negative request.
"""
import json
import pathlib
import re

from shared.agent_base import load_spec, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)


def matches(path: str, template: str) -> bool:
    """Does /orders/12345 fit /orders/{id}?"""
    pattern = re.sub(r"\{[^/]+\}", "[^/]+", template)
    return re.fullmatch(pattern, path) is not None


def check_plan(plan: dict, spec: dict) -> list[str]:
    problems = []
    for req in plan["requests"]:
        operation = spec["paths"].get(req["path_template"], {}).get(req["method"].lower())
        if operation is None:
            problems.append(f"{req['id']}: {req['method']} {req['path_template']} "
                            "is not in the spec")
            continue
        if not matches(req["path"], req["path_template"]):
            problems.append(f"{req['id']}: path {req['path']} does not fit {req['path_template']}")
        if str(req["expected_status"]) not in operation["responses"]:
            problems.append(f"{req['id']}: status {req['expected_status']} is not documented")
        if "authorization" in {h.lower() for h in req.get("headers", {})}:
            problems.append(f"{req['id']}: plans must not contain credentials")
    return problems


def coverage_problems(plan: dict, spec: dict) -> list[str]:
    """Every operation in the spec has a positive (2xx) and a negative (4xx) request."""
    problems = []
    for path, operations in spec["paths"].items():
        for method in operations:
            statuses = [r["expected_status"] for r in plan["requests"]
                        if r["path_template"] == path and r["method"].lower() == method]
            if not any(200 <= s < 300 for s in statuses):
                problems.append(f"{method.upper()} {path} has no positive request")
            if not any(400 <= s < 500 for s in statuses):
                problems.append(f"{method.upper()} {path} has no negative request")
    return problems


def rules(data: dict, output: dict) -> list[str]:
    return check_plan(output, data["spec"]) + coverage_problems(output, data["spec"])


def render(data: dict) -> dict:
    return {"source_id": data["source_id"], "story": data["story"],
            "spec": json.dumps(data["spec"], indent=2),
            "test_data": json.dumps(data["test_data"], indent=2)}


def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, rules, llm=llm, feedback=feedback)
```

</details>

**What it does**

- Runs the agent and checks its request plan against the spec before any request is sent.
- Catches invented endpoints, undocumented statuses, credentials in the plan, and operations with no positive or negative test.

**Key lines**

- `spec["paths"].get(req["path_template"], {}).get(req["method"].lower())`: does this endpoint and method exist in the spec?
- `if str(req["expected_status"]) not in operation["responses"]`: the expected status must be documented.
- `coverage_problems`: every operation needs a 2xx and a 4xx request.

**Run it.** First the check on its own, with no model. `day3.py` holds a bad plan of the kind a model might return: an endpoint that doesn't exist, a joke status, and a token.

```text
$ python day3.py check-plan
QA Shop started at http://127.0.0.1:58347 (with the planted bugs)
API-002: DELETE /orders/{id} is not in the spec
API-003: status 418 is not documented
API-004: plans must not contain credentials
```

API-001 is fine, so it isn't listed. Now the agent:

```text
$ python day3.py plan --fake
QA Shop started at http://127.0.0.1:55755 (with the planted bugs)
API-001  GET  /orders/12345                                      -> 200  Existing order 12345 is returned
API-002  GET  /orders/67890                                      -> 200  Existing order 67890 is returned
API-003  GET  /orders/24680                                      -> 200  Existing order 24680 is returned
API-004  GET  /orders/13579                                      -> 200  Existing order 13579 is returned
API-005  GET  /orders/99999                                      -> 404  An order that does not exist is not found
API-006  POST /orders {"items": [{"sku": "BOTTLE", "qty": 2}]}   -> 201  A valid order is created
API-007  POST /orders {"items": []}                              -> 400  An order with no items is rejected
API-008  POST /orders {"items": [{"sku": "NOPE", "qty": 1}]}     -> 400  An unknown product is rejected
API-009  POST /orders {"items": [{"sku": "BOTTLE", "qty": 0}]}   -> 400  Quantity below the minimum is rejected
API-010  POST /orders {"items": [{"sku": "BOTTLE", "qty": 100}]} -> 400  Quantity above the maximum is rejected
10 requests; plan checks passed. Saved generated/SHOP-30.api_plan.json (with the spec it was checked against)
```

A failing plan goes back to the agent with feedback (Monday's retry). It never reaches the API. Now run `python day3.py plan` without `--fake`, and compare Claude's plan with the fake's. Which cases did it add? Which did it miss? The live plan overwrites the saved one, so every later command uses it.

---

## 4. Response validation

The executor sends each validated request and checks the response. This is the Week 7 skill, now driven by the plan. Checks, from cheapest to richest:

1. **Status code** matches `expected_status`.
2. **Headers**: `Content-Type` is `application/json`.
3. **Schema**: the body has the documented shape (section 5).
4. **Rules**: values make sense, for example a created order's total equals the sum of its items. (Not in today's code: a good exercise.)
5. **Timing**: the request took less than an agreed limit (`MAX_MS`).

The base URL and any token come from **environment variables** (Week 7 secrets management), never from the agent. The shop needs no token, so `API_TOKEN` is only sent when it is set.

**Step 5 · Write `api/executor.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `requests`, `jsonschema` · *Used by:* `day3.py send`, `tests/api/test_api_plans.py`, `tests/unit/test_api.py`

<details>
<summary><b>Step 5</b> · <code>api/executor.py</code> · complete file to paste</summary>

```python
"""Executor and response validation (sections 4-5). Plain code, no model.

Only this file touches the network. The base URL and any token come from
environment variables, never from the agent's plan.
"""
import os

import requests
from jsonschema import Draft202012Validator

MAX_MS = 2000   # timing budget for one request


def base_url() -> str:
    """Where the API is: the QA Shop on your laptop unless API_BASE_URL says otherwise."""
    return os.getenv("API_BASE_URL", "http://localhost:8000/api")


def schema_problems(req: dict, body, spec: dict) -> list[str]:
    """Section 5: the body must match the schema the spec documents for this status."""
    operation = spec["paths"][req["path_template"]][req["method"].lower()]
    ref = operation["responses"][str(req["expected_status"])].get("$ref")
    if not ref:
        return []                       # no body schema documented for this status
    schema = spec["schemas"][ref]
    return [f"body: {e.message}" for e in Draft202012Validator(schema).iter_errors(body)]


def execute(req: dict, spec: dict) -> dict:
    """Send one planned request and check the response: status, headers, schema, timing."""
    headers = {}
    if token := os.getenv("API_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    response = requests.request(req["method"], base_url() + req["path"],
                                json=req.get("body"), headers=headers, timeout=10)
    elapsed_ms = int(response.elapsed.total_seconds() * 1000)

    problems = []
    if response.status_code != req["expected_status"]:
        problems.append(f"status {response.status_code}, expected {req['expected_status']}")
    elif not response.headers.get("Content-Type", "").startswith("application/json"):
        problems.append(f"Content-Type is {response.headers.get('Content-Type')!r}, expected JSON")
    else:
        problems += schema_problems(req, response.json(), spec)
    if elapsed_ms > MAX_MS:
        problems.append(f"took {elapsed_ms} ms; the limit is {MAX_MS} ms")
    return {"id": req["id"], "passed": not problems, "problems": problems, "elapsed_ms": elapsed_ms}
```

</details>

**What it does**

- Plain code that sends one planned request to the API and checks the response.
- Checks, in order: status code, `Content-Type`, the body against the spec's schema, and the time it took.
- The address and any token come from environment variables, never from the agent's plan.

**Key lines**

- `requests.request(req["method"], base_url() + req["path"],`: sends the request.
- `schema_problems(req, response.json(), spec)`: validates the body with the schema the spec documents for that status.
- `if elapsed_ms > MAX_MS`: a slow response is a problem too.

**Run it.** `send` starts a shop and sends every request in the saved plan. With every bug fixed first:

```text
$ python day3.py send --no-bugs
QA Shop started at http://127.0.0.1:56595 (bugs fixed)
API-001  GET  /orders/12345  PASS
API-002  GET  /orders/67890  PASS
API-003  GET  /orders/24680  PASS
API-004  GET  /orders/13579  PASS
API-005  GET  /orders/99999  PASS
API-006  POST /orders        PASS
API-007  POST /orders        PASS
API-008  POST /orders        PASS
API-009  POST /orders        PASS
API-010  POST /orders        PASS
10 of 10 passed
```

All pass, so the plan and the executor are right. Now the shop as it really is:

```text
$ python day3.py send
QA Shop started at http://127.0.0.1:39601 (with the planted bugs)
API-001  GET  /orders/12345  PASS
API-002  GET  /orders/67890  PASS
API-003  GET  /orders/24680  PASS
API-004  GET  /orders/13579  FAIL  body: 'refunded' is not one of ['processing', 'shipped', 'delivered', 'cancelled']
API-005  GET  /orders/99999  PASS
API-006  POST /orders        PASS
API-007  POST /orders        FAIL  status 201, expected 400
API-008  POST /orders        PASS
API-009  POST /orders        PASS
API-010  POST /orders        FAIL  status 201, expected 400
7 of 10 passed
```

Three failures, and each one is a bug you can report:

| Request | Expected | The shop did | Bug |
|---|---|---|---|
| API-004 `GET /orders/13579` | an `Order` whose status is one the spec allows | returned status `refunded` | Status outside the contract |
| API-007 `POST /orders` with no items | `400` | `201`: an empty order was created | Empty order accepted |
| API-010 `POST /orders` with quantity 100 | `400` | `201` | Quantity range not enforced: Tuesday's bug, found again through the API |

Tick both boxes in **Find these**. Running `--no-bugs` first again tells you that the failures belong to the shop, not to your tests.

---

## 5. Schema validation

The spec's response schemas are JSON Schema, so `schema_problems` (in step 5) reuses the `jsonschema` skills from Week 8: it looks up the schema the spec documents for this operation and status, and reports every way the body breaks it. That is how API-004 failed:

```text
body: 'refunded' is not one of ['processing', 'shipped', 'delivered', 'cancelled']
```

That is a real finding: either the API has a new status the spec doesn't document, or the API is wrong. Both are worth a bug report.

Note that the **schema comes from the spec, not from the agent.** The agent decides which requests to send. It never decides what a correct response looks like. That is why the saved plan also holds the spec it was checked against.

### The plan as pytest tests

`send` prints results; a test suite needs pytest. This is Tuesday's Pattern A again: the plan is generated, and the test that runs it is written once by a person. Each planned request becomes one test, named by its ID:

**Step 6 · Write `tests/api/test_api_plans.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `generated/SHOP-30.api_plan.json` (from `plan`), step 5 · *Used by:* `day3.py test-api`

<details>
<summary><b>Step 6</b> · <code>tests/api/test_api_plans.py</code> · complete file to paste</summary>

```python
"""Pattern A for APIs: the plan is generated (python day3.py plan), this test is written once.

Each planned request becomes one test. The plan file also holds the spec it was
checked against, so the responses are judged by that same spec.
"""
import json
import pathlib

import pytest
import requests

from api.executor import base_url, execute

PLAN_FILE = pathlib.Path("generated/SHOP-30.api_plan.json")
if not PLAN_FILE.exists():
    pytest.skip("generated/SHOP-30.api_plan.json not found: run python day3.py plan", allow_module_level=True)
PLAN = json.loads(PLAN_FILE.read_text())


@pytest.fixture(scope="module", autouse=True)
def fresh_shop():
    """Start from the shop's starting data, once for the whole plan."""
    requests.post(base_url() + "/reset", timeout=10)


@pytest.mark.parametrize("req", PLAN["requests"], ids=[r["id"] for r in PLAN["requests"]])
def test_planned_request(req):
    result = execute(req, PLAN["spec"])
    assert result["passed"], result["problems"]
```

</details>

**What it does**

- Turns the saved plan into pytest tests: one test per planned request (Pattern A for APIs).
- Resets the shop once before the plan runs, so every run starts from the same data.

**Key lines**

- `PLAN = json.loads(PLAN_FILE.read_text())`: the plan, and the spec it was checked against.
- `@pytest.mark.parametrize("req", PLAN["requests"], ids=[r["id"] for r in PLAN["requests"]])`: one test per request, named API-001, API-002, ...
- `assert result["passed"], result["problems"]`: a failing test shows exactly what was wrong.

**Run it.** `test-api` starts a shop and runs `tests/api` against it:

```text
$ python day3.py test-api --no-bugs
QA Shop started at http://127.0.0.1:42681 (bugs fixed)
..........
10 passed in 0.15s
```

```text
$ python day3.py test-api
QA Shop started at http://127.0.0.1:56825 (with the planted bugs)
...F..F..F
======================================================================================= short test summary info ========================================================================================
FAILED tests/api/test_api_plans.py::test_planned_request[API-004] - AssertionError: ["body: 'refunded' is not one of ['processing', 'shipped', 'delivered', 'cancelled']"]
FAILED tests/api/test_api_plans.py::test_planned_request[API-007] - AssertionError: ['status 201, expected 400']
FAILED tests/api/test_api_plans.py::test_planned_request[API-010] - AssertionError: ['status 201, expected 400']
3 failed, 7 passed in 0.15s
```

The same three failures, now in a form CI understands (Day 4).

---

## 6. Contract testing

**Schema validation** asks: *does this response have the documented shape?*
**Contract testing** asks: *do the consumer and the provider still agree?*

| | Schema validation | Contract testing |
|---|---|---|
| Question | Is this response well-formed? | Will the consumer keep working with the provider? |
| Source of truth | The API spec | The consumer's actual expectations (the contract) |
| Typical tool | `jsonschema` | Pact (consumer-driven contracts) |
| When it fails | Response breaks the spec | Provider changed something a consumer relies on |

In **consumer-driven contract testing**, each consumer (a web app, another service) records the exact requests it sends and the response fields it uses. The provider runs those contracts in its own pipeline, so a breaking change fails *before* it is deployed.

The orders API has a consumer you will meet next week: **ShopBot**, the support chatbot, which looks orders up when a customer asks. Its contract lists only what ShopBot uses:

<details>
<summary><b>Provided</b> · <code>data/contracts/shopbot_orders.json</code> · already in your starter: open it and read</summary>

```json
{
  "consumer": "ShopBot, the support chatbot (Weeks 10-11)",
  "provider": "QA Shop orders API",
  "interactions": [
    {
      "description": "A customer asks about order 12345",
      "request": {"method": "GET", "path": "/orders/12345"},
      "response": {"status": 200,
                   "fields": {"id": "string",
                              "status": ["processing", "shipped", "delivered", "cancelled"]}}
    },
    {
      "description": "A customer asks about order 13579",
      "request": {"method": "GET", "path": "/orders/13579"},
      "response": {"status": 200,
                   "fields": {"id": "string",
                              "status": ["processing", "shipped", "delivered", "cancelled"]}}
    },
    {
      "description": "A customer gives an order number that does not exist",
      "request": {"method": "GET", "path": "/orders/99999"},
      "response": {"status": 404, "fields": {"error": "string"}}
    }
  ]
}
```

</details>

Compare it with the spec. ShopBot doesn't use `total`, so the contract doesn't mention it: the provider may change it freely. And ShopBot shows the `error` message when an order is not found, which the spec doesn't document at all. A contract can be both narrower and stricter than the spec.

**Step 7 · Write `api/contract.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `requests` · *Used by:* `day3.py contract`, `tests/unit/test_api.py`

<details>
<summary><b>Step 7</b> · <code>api/contract.py</code> · complete file to paste</summary>

```python
"""Section 6: verify a consumer's contract against the provider. Plain code, no model.

A contract lists the requests one consumer sends and only the response fields
it actually uses. It can be stricter than the spec (a status value the consumer
does not understand) and can cover what the spec leaves out (a 404 body).
"""
import requests

TYPES = {"string": str, "number": (int, float)}


def check_fields(body, fields: dict) -> list[str]:
    """fields maps a name to a type ("string", "number") or to the list of values the consumer understands."""
    if not isinstance(body, dict):
        return [f"body is {type(body).__name__}, the consumer expects an object"]
    problems = []
    for name, rule in fields.items():
        if name not in body:
            problems.append(f"field '{name}' is missing")
        elif isinstance(rule, list):
            if body[name] not in rule:
                problems.append(f"'{name}' is {body[name]!r}; the consumer only understands {rule}")
        elif not isinstance(body[name], TYPES[rule]) or isinstance(body[name], bool):
            problems.append(f"'{name}' should be a {rule}, got {body[name]!r}")
    return problems


def verify_contract(contract: dict, base_url: str) -> list[str]:
    """Replay every interaction in the contract and report where the provider breaks it."""
    problems = []
    for interaction in contract["interactions"]:
        request, expected = interaction["request"], interaction["response"]
        response = requests.request(request["method"], base_url + request["path"],
                                    json=request.get("body"), timeout=10)
        where = f"{request['method']} {request['path']}"
        if response.status_code != expected["status"]:
            problems.append(f"{where}: status {response.status_code}, "
                            f"the consumer expects {expected['status']}")
            continue
        problems += [f"{where}: {p}" for p in check_fields(response.json(), expected["fields"])]
    return problems
```

</details>

**What it does**

- Checks a consumer's contract (here ShopBot's) against the API: does the API still give ShopBot what it needs?
- Replays each request in the contract and checks only the fields that consumer uses, and the values it understands.

**Key lines**

- `requests.request(request["method"], base_url + request["path"],`: replays each interaction.
- `if body[name] not in rule`: a value the consumer doesn't understand, such as status `refunded`.
- `if name not in body`: a field the consumer relies on is missing.

**Run it:**

```text
$ python day3.py contract --no-bugs
Consumer: ShopBot, the support chatbot (Weeks 10-11)
Provider: QA Shop orders API
QA Shop started at http://127.0.0.1:41831 (bugs fixed)
3 interactions, contract kept
```

```text
$ python day3.py contract
Consumer: ShopBot, the support chatbot (Weeks 10-11)
Provider: QA Shop orders API
QA Shop started at http://127.0.0.1:36379 (with the planted bugs)
BROKEN  GET /orders/13579: 'status' is 'refunded'; the consumer only understands ['processing', 'shipped', 'delivered', 'cancelled']
3 interactions, 1 broken
```

Bug 3 again, now as the consumer sees it: ShopBot would have to tell a customer that their order is "refunded", a status it was never told about.

Our contract is a small JSON file and a short checker. Pact does the same job at scale: consumers publish contracts to a broker, and each provider build verifies them.

**Where an agent helps**

- **Drafting contracts:** given consumer code that calls the API, an agent lists the endpoints and fields actually used. A person reviews it, and it becomes the contract.
- **Spec drift detection:** compare responses from the executor with the spec and report undocumented fields or statuses (like `refunded`).
- **Change impact:** given a spec diff, an agent lists which existing contracts are likely affected, so you know which consumer teams to contact.

The contract and its verification stay **deterministic**. The agent helps write and maintain them, but it is not the judge.

---

## 7. Testing agents against mocked APIs

You must be able to test the plan checks, the executor and the contract check without a real API, and the agent without a real model. Week 7's HTTP mocking covers the first; Week 8's fake `llm` covers the second. With the `responses` library, a test decides what "the API" answers, and checks that your code reacts correctly:

**Step 8 · Write `tests/unit/test_api.py`**: open the file and replace its TODO line with the code below.  
*Uses:* steps 4, 5, 7, `responses` · *Used by:* `pytest`

<details>
<summary><b>Step 8</b> · <code>tests/unit/test_api.py</code> · complete file to paste</summary>

```python
"""Section 7: the plan checks, the executor and the contract check, against a mocked API.

No model and no shop: `responses` (Week 7) answers every HTTP call.
"""
import pytest
import responses

from agents.api_request.agent import check_plan, coverage_problems
from api.contract import verify_contract
from api.executor import execute

BASE = "http://shop.test/api"
SPEC = {
    "paths": {"/orders/{id}": {"get": {"responses": {"200": {"$ref": "Order"}, "404": {}}}}},
    "schemas": {"Order": {"type": "object", "required": ["id", "status"],
                          "properties": {"id": {"type": "string"},
                                         "status": {"enum": ["processing", "shipped"]}}}},
}
GET_42 = {"id": "API-001", "method": "GET", "path_template": "/orders/{id}",
          "path": "/orders/42", "expected_status": 200, "purpose": "an existing order"}


@pytest.fixture(autouse=True)
def api_base(monkeypatch):
    monkeypatch.setenv("API_BASE_URL", BASE)
    monkeypatch.delenv("API_TOKEN", raising=False)


# ---------- the plan (no HTTP at all) ----------
def test_invented_endpoint_bad_status_and_credentials_are_reported():
    plan = {"requests": [
        {**GET_42, "id": "API-002", "method": "DELETE"},
        {**GET_42, "id": "API-003", "expected_status": 418},
        {**GET_42, "id": "API-004", "headers": {"Authorization": "Bearer secret"}},
    ]}
    assert check_plan(plan, SPEC) == ["API-002: DELETE /orders/{id} is not in the spec",
                                      "API-003: status 418 is not documented",
                                      "API-004: plans must not contain credentials"]


def test_missing_negative_request_is_reported():
    assert coverage_problems({"requests": [GET_42]}, SPEC) == ["GET /orders/{id} has no negative request"]


# ---------- the executor ----------
@responses.activate
def test_schema_violation_is_reported():
    responses.get(BASE + "/orders/42", json={"id": "42", "status": "refunded"})
    result = execute(GET_42, SPEC)
    assert result["problems"] == ["body: 'refunded' is not one of ['processing', 'shipped']"]


@responses.activate
def test_documented_404_passes():
    responses.get(BASE + "/orders/999", status=404, json={"error": "not found"})
    result = execute({**GET_42, "path": "/orders/999", "expected_status": 404}, SPEC)
    assert result["passed"]


@responses.activate
def test_wrong_status_is_reported():
    responses.get(BASE + "/orders/42", status=500, json={})
    assert execute(GET_42, SPEC)["problems"] == ["status 500, expected 200"]


@responses.activate
def test_token_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "test-token")
    responses.get(BASE + "/orders/42", json={"id": "42", "status": "shipped"})
    execute(GET_42, SPEC)
    assert responses.calls[0].request.headers["Authorization"] == "Bearer test-token"


# ---------- the contract ----------
@responses.activate
def test_contract_reports_what_the_consumer_cannot_use():
    contract = {"interactions": [
        {"request": {"method": "GET", "path": "/orders/42"},
         "response": {"status": 200, "fields": {"status": ["processing", "shipped"]}}},
        {"request": {"method": "GET", "path": "/orders/999"},
         "response": {"status": 404, "fields": {"error": "string"}}},
    ]}
    responses.get(BASE + "/orders/42", json={"id": "42", "status": "refunded"})
    responses.get(BASE + "/orders/999", status=404, json={"message": "not found"})
    assert verify_contract(contract, BASE) == [
        "GET /orders/42: 'status' is 'refunded'; the consumer only understands ['processing', 'shipped']",
        "GET /orders/999: field 'error' is missing"]
```

</details>

**What it does**

- Unit tests for the plan checks, the executor and the contract check, with a mocked API: no shop and no model.
- The `responses` library (Week 7) decides what "the API" answers, so each test knows exactly what to expect.

**Key lines**

- `responses.get(BASE + "/orders/42", json={"id": "42", "status": "refunded"})`: a fake API answer.
- `monkeypatch.setenv("API_BASE_URL", BASE)`: points the executor at the fake API.
- `responses.calls[0].request.headers["Authorization"]`: checks the token came from the environment.

```text
$ python -m pytest tests/unit
........................                                                 [100%]
24 passed in 0.24s
```

Twenty-four tests: Monday's 9, Tuesday's 8 and today's 7. None needs a shop, a browser, or a model.

**What to mock, and why**

| Test target | Mock the model? | Mock the API? | Proves |
|---|---|---|---|
| Plan validator | Yes (canned plans) | n/a | Bad plans are rejected |
| Executor + response validator | n/a | Yes (`responses`) | Real problems are detected; good responses pass |
| Whole agent chain | Yes | Yes | Wiring, retries, and reporting work end to end |
| Against the real test environment | No | No | The API actually behaves as specified |

Mocked tests run in seconds on every commit. Real-environment runs (`test-api`, `contract`) happen in the pipeline (Day 4).

---

## Today's files: what uses what

| File | You write or provided | Uses | Used by |
|---|---|---|---|
| `data/api.json` | provided | — | `day3.py plan` |
| `agents/api_request/instructions.md`, `agent.py` | steps 3, 4 | `shared/agent_base.py` | `day3.py check-plan`, `plan`, tests |
| `api/executor.py` | step 5 | `requests`, `jsonschema` | `day3.py send`, `tests/api`, tests |
| `tests/api/test_api_plans.py` | step 6 | the saved plan, `api/executor.py` | `day3.py test-api` |
| `data/contracts/shopbot_orders.json` | provided | — | `day3.py contract` |
| `api/contract.py` | step 7 | `requests` | `day3.py contract`, tests |
| `tests/unit/test_api.py` | step 8 | steps 4, 5, 7, `responses` | `pytest` |
| `day3.py`, `shared/*` | provided | `shared/shop_app` (a shop per command), `shared/llm.py` or `shared/fake_llm.py` | you |

| Command | Calls the model? |
|---|---|
| `python day3.py spec` / `check-plan` / `send` / `test-api` / `contract` | No |
| `python day3.py plan --fake` | No (`shared/fake_llm.py`) |
| `python day3.py plan` | Yes: 1 Claude Code call (more if a plan fails its checks and is retried) |
| `python -m pytest tests/unit` | No |

---

## Use cases

- **New endpoint coverage:** feed the spec excerpt for a new resource and get a validated plan of positive, negative, and boundary requests.
- **Spec drift report:** run generated requests nightly and report undocumented fields, statuses, or slow responses.
- **Regression after a spec change:** generate requests for changed operations only, and run them against the test environment.

---

## Key takeaways

- **The agent plans, code executes.** The model never sends requests or holds credentials.
- **Validate the plan against the spec** before execution: real endpoints, documented statuses, no secrets, full coverage.
- **Response validation** layers status, headers, schema, rules, and timing.
- **Schemas come from the spec**, not the agent. Contract testing checks what one consumer really relies on.
- **Mock the model and the API** for fast tests. Use the real test environment in the pipeline.

### Check your understanding

1. Why should the agent produce a request plan instead of calling the API directly?
2. A generated request expects `204` but the spec only documents `200` and `404`. Which check catches it?
3. Explain the difference between schema validation and contract testing in one sentence each.
4. ShopBot's contract checks the `404` body, but the spec doesn't document one. Who is right to rely on it?

---

## Sources & further reading (optional)

- OpenAPI Specification (latest): https://spec.openapis.org/oas/latest.html
- `requests` library docs: https://requests.readthedocs.io/en/latest/
- `responses` — mock library for `requests`: https://github.com/getsentry/responses
- `jsonschema` Python library docs: https://python-jsonschema.readthedocs.io/en/stable/
- Pact — consumer-driven contract testing docs: https://docs.pact.io/
- Martin Fowler — *Contract Test*: https://martinfowler.com/bliki/ContractTest.html
