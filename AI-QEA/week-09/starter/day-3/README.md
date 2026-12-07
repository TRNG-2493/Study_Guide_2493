# Week 9 · Wednesday: API Testing Agents

Your folder for [Wednesday's lesson](../../day-3-api-testing-agents.md). Run every command from inside this folder (`day-3`), with your virtual environment active.

```text
python check_progress.py        which steps are done, and the next one
python day3.py <command>        the "Run it" checkpoints in the lesson
python -m pytest tests/unit     your unit tests (Step 8)
```

**Today in one sentence:** an agent **plans** API requests from the shop's spec, plain code **checks** the plan, and different plain code **sends** the requests and judges the responses. The model never touches the network.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`agents/api_request/instructions.md`](#agentsapi_request-the-new-agent) | 3 | 2. Request generation |
| [`agents/api_request/agent.py`](#agentsapi_request-the-new-agent) | 4 | 3. Agent output validation |
| [`api/executor.py`](#api-the-code-that-touches-the-network) | 5 | 4. Response validation |
| [`tests/api/test_api_plans.py`](#tests) | 6 | 5. Schema validation |
| [`api/contract.py`](#api-the-code-that-touches-the-network) | 7 | 6. Contract testing |
| [`tests/unit/test_api.py`](#tests) | 8 | 7. Testing against mocked APIs |

---

## How it fits together

**`python day3.py plan --fake`**: the agent plans, code checks:

```text
day3.py  cmd_plan()
  ├─ shop()                          starts a QA Shop on a free port, for this command only
  ├─ fetch_spec()                    GET /api/spec: the endpoints, documented statuses, Order schema
  ├─ data/api.json                   the SHOP-30 story and its test data (order numbers, products)
  ├─ chain/handoff.py   handoff()    the input fits the agent's contract?
  ├─ chain/retry.py     call_with_retry(api_request agent.run)
  │    └─ shared/agent_base.py  run_agent()  → the model writes a plan: [{id, method, path, body?, expected_status, purpose}]
  │         └─ agent.py rules()
  │              ├─ check_plan()           real endpoints only, documented statuses only, no credentials
  │              └─ coverage_problems()    every endpoint has a positive (2xx) and a negative (4xx) request
  └─ saves generated/SHOP-30.api_plan.json   the plan + the spec it was checked against
```

**`python day3.py send`**: code sends the plan, and judges each response:

```text
cmd_send()
  ├─ saved_plan()                    reads generated/SHOP-30.api_plan.json
  ├─ shop(bugs=on)                   a fresh QA Shop; API_BASE_URL points at it
  └─ for each request:  api/executor.py  execute(req, spec)
        ├─ base_url() + path         the address comes from API_BASE_URL, never from the plan
        ├─ API_TOKEN set?  → Authorization header (from the environment, never from the plan)
        ├─ status = expected?  → Content-Type is JSON?  → schema_problems(): body fits the spec's schema?
        └─ took more than MAX_MS (2000 ms)?
     → {"id", "passed", "problems", "elapsed_ms"}   then "7 of 10 passed"
```

The failures are planted bugs: an order with an unknown status (bug 3), an empty order accepted (bug 4), quantity 100 accepted (bug 2). `--no-bugs` should give 10 of 10.

**`python day3.py contract`**: does the shop still give ShopBot what it uses?

```text
cmd_contract()
  ├─ data/contracts/shopbot_orders.json   the requests ShopBot sends, and the fields it reads
  └─ api/contract.py  verify_contract(contract, base_url)
        └─ for each interaction: send it; status as expected?  check_fields(): each field there, right type or value?
```

`test-api` runs the same plan as **pytest tests** (`tests/api/test_api_plans.py`): one test per planned request.

---

## File guide

### agents/api_request/: the new agent

The same five files as every agent ([Monday's explanation](../day-1/README.md#agents-the-two-agents-provided-finished)).

| File | What it does |
|---|---|
| `instructions.md` (Step 3) | The system prompt: you're an API test designer. Cover every operation with a positive (2xx) and a negative (4xx) request; use the test data (each existing order once, the unknown order for "not found"); only statuses the spec documents; paths without the host or `/api`; no authentication headers (the executor adds them). |
| `agent.py` (Step 4) | `run(data, llm, feedback)`. `rules()` = `check_plan(plan, spec)` + `coverage_problems(plan, spec)`. `matches("/orders/12345", "/orders/{id}")` checks a concrete path fits its template. |
| `prompt_template.txt`, `input.schema.json`, `output.schema.json` | Provided: the prompt (story, spec, test data) and the contracts. The output is a list of requests, each with `id`, `method`, `path_template`, `path`, `expected_status`, `purpose`, and optionally `body`. |

The other five agents are Tuesday's, finished.

### api/: the code that touches the network

**Only this folder sends HTTP requests.** The agent's plan is data; these functions decide where it goes and what counts as a pass.

| File | What it does | Key functions | Called by |
|---|---|---|---|
| `executor.py` (Step 5) | Sends one planned request and checks the response: status, `Content-Type`, the body against the spec's schema, and time. | `base_url()` reads `API_BASE_URL` (default: the shop on `localhost:8000`); `execute(req, spec)` → `{"id", "passed", "problems", "elapsed_ms"}`; `schema_problems(req, body, spec)` finds the schema the spec documents for that status; `MAX_MS` = 2000 | `day3.py send`, `tests/api/test_api_plans.py` |
| `contract.py` (Step 7) | **Consumer-driven contract testing.** Replays a consumer's requests and checks only the fields that consumer uses. A contract can be stricter than the spec (ShopBot only understands four order statuses). | `verify_contract(contract, base_url)` → list of broken promises; `check_fields(body, fields)`: each field is there, with the right type (`"string"`, `"number"`) or one of the allowed values | `day3.py contract` |
| `__init__.py` | Empty: makes `api` a package. | | |

### data/

| File | What it is |
|---|---|
| `api.json` | The orders API story (SHOP-30) and the test data the agent may use: existing and unknown order numbers, products, the quantity range. |
| `contracts/shopbot_orders.json` | ShopBot's contract: three interactions (order 12345, order 13579, an unknown order) and the fields ShopBot reads from each response. |
| `jira_export.csv`, `pages.json`, `approved/` | Monday's and Tuesday's data. |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `api/test_api_plans.py` (Step 6) | **Pattern A for APIs:** one test per request in the saved plan, judged by `execute()`. Resets the shop once before the plan. Skips itself if there's no plan yet. | A plan (`day3.py plan`) and a shop: run it with `day3.py test-api` |
| `unit/test_api.py` (Step 8) | The plan checks (invented endpoint, undocumented status, credentials, missing negative request), the executor (schema violation, documented 404, wrong status, token from the environment) and the contract check, against a **mocked API**: the `responses` library answers every HTTP call. | Nothing: no model, no shop |
| `unit/test_agents.py`, `unit/test_chain.py`, `ui/` | Tuesday's and Monday's tests. | |

### Provided helpers

| File | What it does |
|---|---|
| `day3.py` | One command per checkpoint: `spec`, `check-plan` (the checks on a hand-made bad plan: an invented `DELETE`, a 418 status, a token), `plan`, `send`, `test-api`, `contract`. Every command that needs the API starts its own quiet QA Shop on a free port with `shop()`, and stops it afterwards. `--no-bugs` fixes the planted bugs. |
| `day2.py` | Tuesday's runner, still working. |
| `conftest.py`, `pytest.ini`, `check_progress.py`, `starter_path.py` | As on Tuesday. |

Output (empty now): `generated/SHOP-30.api_plan.json`, the request plan and the spec it was checked against.

The finished folder is [`../solutions/day-3/`](../solutions/day-3/).
