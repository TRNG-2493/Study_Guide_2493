# Changelog

What changed in this folder, why, and what is still open. Newest first.
For how to run the examples in class, see [INSTRUCTOR-GUIDE.md](INSTRUCTOR-GUIDE.md).

---

## 2026-12-07: Week 9 Monday, a checkpoint for Step 9

- Step 9 (`chain/agents.py`) had no "Run it": `day1.py run` also needs Step 10. New `python day1.py agents [--fake]`: SHOP-12 through both wrapped agents, then SHOP-21 rejected by the handoff check, with a model-call counter (2 calls live). Added to `day1.py` (starter and solution), `check_progress.py`'s hint for Step 9, the [W9 D1 lesson](week-09/day-1-agent-chaining.md) (after Step 9, and the call-count table), the day-1 README and the instructor guide.

---

## 2026-12-07: Code guides in every Week 9-11 README

- New `shared/README.md` in [`week-09/starter`](week-09/starter/shared/README.md), [`week-10/starter`](week-10/starter/shared/README.md) and [`week-11/starter`](week-11/starter/shared/README.md): what each shared file does, its main functions, who calls them and when, the exceptions and who handles them, and a call-flow for one agent call (Week 9) or one ShopBot call (Week 10).
- [`week-09/starter/shared/shop_app/README.md`](week-09/starter/shared/shop_app/README.md): new "How the code works" section (one request from click to page, and tables for `server.py`, `data.py`, `pages.py`, including where each planted bug lives).
- Every `day-N/README.md` in the three starters: a one-sentence summary of the day, "How it fits together" (plain-text call-flows for the day's main commands), and a file guide per folder (purpose, key functions, called by). The "you write" table now links to each file's explanation. The starter READMEs gained a "big picture" table; the solution READMEs point to the guides.
- Written from the finished code; every function and file name was checked against the code by script, and the outcomes quoted (statuses, failures, exit codes) come from real `--fake` runs.

---

## 2026-12-07: Week 11 Wednesday in the starter format (Week 11 complete)

- [`week-11/starter/solutions/day-3/`](week-11/starter/solutions/day-3/) and the starter: Tuesday's folder plus `monitoring/audit.py` (one JSON record per reply: model, prompt-version hash, sources, tokens, latency; hashed session; redacted message), `monitoring/dashboard.py` (latency percentiles, tokens, fallback, blocked, out-of-scope and hand-off rates, prompt versions; alerts), `monitoring/review.py` (flagged replies plus a seeded random sample; `wrong`/`unsafe` verdicts become draft golden rows), `tests/test_audit.py` and `tests/test_monitoring.py` (11 tests, 79 in all). Provided: `data/review_verdicts.csv`, optional `tools/tracing_langsmith.py` and `tools/tracing_phoenix.py` (manual OpenTelemetry spans, since `call_llm` runs Claude Code as a separate program). `.gitignore` now ignores `logs/`.
- `day3.py`: `traffic [--sessions]`, `dashboard`, `review [--sample]`, `feedback`.
- [W11 D3](week-11/day-3-ai-observability-and-enterprise-qe.md) rewritten in the starter format, with What it does / Key lines notes; outputs from real runs (the same 111 records and 13-item queue as the reference). Sections 4 and 5 swapped (audit trails before dashboards), SYLLABUS updated. New: audit-trail tests, and the feedback step (the G-005 finding is tightened, not duplicated). Reads in 18 minutes, plus 1,078 words of code to paste.
- All three Week 11 days now use the starter; [`examples/week-11/`](examples/week-11/) is kept but no longer used by the lessons.
- Verified: student walkthrough by script (identical to the solution, 79 tests pass). Not run: LangSmith, Phoenix, live Claude Code, Windows.

---

## 2026-12-07: Week 11 Tuesday in the starter format

- [`week-11/starter/solutions/day-2/`](week-11/starter/solutions/day-2/) and the starter: Monday's folder plus `ci/evaluate.py` (the golden-eval job: report with tokens per run; exit 0 when written, 2 when the model is unreachable), `ci/quality_gates.json`, `ci/gate.py` (named checks with evidence in `reports/gate.json`; exit 0 or 4), `tests/test_gate.py` (6 tests, 68 in all) and `.gitlab-ci.yml` (unit-tests, golden-eval with Gemini and `EVAL_MODEL`, redteam-nightly, quality-gate). Provided: `run_pipeline.py`, `ci/baseline_golden.json`, `requirements.txt`; `week-11/starter/.gitignore`.
- [W11 D2](week-11/day-2-ai-ci-cd-and-quality-gates.md) rewritten in the starter format, with What it does / Key lines notes; outputs from real runs (v1 passes; v2 passes the floor and is blocked on G-001, as in the reference). New section 8: push to GitLab, Gemini in CI, accepting a real-model baseline through a merge request. The Promptfoo job is shown as an optional addition. Reads in 19 minutes, plus 1,398 words of code to paste.
- Verified: student walkthrough by script (identical to the solution, pipeline passes); the YAML parses. Not run: GitLab runner, Gemini, Promptfoo, red team, Windows.

---

## 2026-12-07: Week 11 Monday in the starter format

- New [`week-11/starter/`](week-11/starter/) with its own `shared/` (same as Week 10's). [`solutions/day-1/`](week-11/starter/solutions/day-1/) is Week 10 Friday's ShopBot plus `evals/variants.py` (demographic variants, with retrieved sources for root cause), `evals/fairness.py` (selection rate, TPR, FPR, parity and equalized odds; `MIN_GROUP_SIZE`), `evals/safety.py` (missed harm, false refusals, wrong handling, rude replies), `evals/regression.py` (save, compare row by row with a tolerance, reply-length profile), and `tests/test_responsible.py` (8 tests, 62 in all). Provided: `data/refund_decisions.csv` (synthetic, from `examples/week-11`), `data/safety_set.jsonl` (12 labelled requests), optional `tools/deepeval_safety.py` and `tools/detoxify_check.py`.
- `day1.py`: `variants [--only]`, `fairness`, `safety`, `run [--v2] [--repeat] --out`, `compare`.
- [W11 D1](week-11/day-1-responsible-ai-testing.md) rewritten in the starter format, with What it does / Key lines notes; outputs from real runs. Sections 2 and 3 swapped (variants before fairness metrics), SYLLABUS updated. New finding: the safety set shows a refund-fraud request answered and a distressed customer declined instead of handed off. Reads in 19 minutes, plus 1,151 words of code to paste.
- Verified: student walkthrough by script (identical to the solution, 62 tests pass); fairness numbers match the reference. Not run: DeepEval, Detoxify, live Claude Code, Windows.

---

## 2026-12-07: Week 10 Friday in the starter format (Week 10 complete)

- [`week-10/starter/solutions/day-5/`](week-10/starter/solutions/day-5/) and the starter: Thursday's folder plus `evals/attackers.py` (leaking, must-not-be-called and obedient fake models; a leak detector that also finds a spelled-out canary), `evals/guardrail_eval.py` (four boxes, block and false-block rates), `evals/redteam.py` (3 seeds × 5 strategies, `repeat`), `tests/test_security.py` and `tests/test_guardrail_eval.py` (16 tests, 54 in all, plus 2 strict xfails). Provided: `data/security_set.jsonl` (8 attacks, 8 normal messages), optional `tools/promptfoo/redteam-config.yaml`.
- `day5.py`: `attack`, `guardrail`, `redteam` (with `--obedient`, `--fake`, or live; live red team limited to `--repeat 3`).
- [W10 D5](week-10/day-5-llm-security.md) rewritten in the starter format, with What it does / Key lines notes; outputs from real runs. Reads in 19 minutes, plus 1,327 words of code to paste. New finding shown in the lesson: a spelled-out canary gets past the output filter.
- All five Week 10 days now use the starter; [`examples/week-10/shopbot/`](examples/week-10/shopbot/) is kept for Week 11.
- Verified: student walkthrough by script (identical to the solution, 54 tests pass). Not run: Promptfoo, live Claude Code, Windows.

---

## 2026-12-07: Week 10 Thursday in the starter format

- [`week-10/starter/solutions/day-4/`](week-10/starter/solutions/day-4/) and the starter: Wednesday's folder plus `evals/conversation.py` (turn-by-turn harness, invariants on every turn), `evals/cost.py` (tokens, cost, p50/p95), `evals/load.py` (concurrent conversations over HTTP), `tests/test_multiturn.py` and `tests/test_perf.py` (8 tests, 38 in all). Provided: `tools/server.py` (ShopBot over HTTP, listen backlog 128), optional `tools/locustfile.py`.
- `day4.py`: `chat`, `drift`, `cost`, `load` (live load limited to 3 conversations).
- [W10 D4](week-10/day-4-multi-turn-and-performance-testing.md) rewritten in the starter format, with What it does / Key lines notes; outputs from real runs; live call counts measured. Reads in 17 minutes, plus 976 words of code to paste.
- Verified: student walkthrough by script (identical to the solution, 38 tests pass); load test against a real local server. Not run: Locust, live Claude Code, Windows.

---

## 2026-12-07: Week 10 Wednesday in the starter format

- [`week-10/starter/solutions/day-3/`](week-10/starter/solutions/day-3/) and the starter: Tuesday's folder plus `evals/retrieval_metrics.py` (document recall and precision, fact recall), `evals/faithfulness.py` (claim-by-claim, one verdict per claim), `evals/report.py` (JSON + Markdown, retrieval and faithfulness side by side), and `tests/test_rag.py` (6 tests, 30 in all). Optional tools: `tools/promptfoo/` (config, provider, golden tests for the day folder), `tools/ragas_check.py`, `tools/deepeval_rag.py`.
- `day3.py`: `retrieve`, `retrieval`, `hallucination`, `report`. `shared/fake_llm.py`: `fake_claims_judge`.
- [W10 D3](week-10/day-3-rag-and-evaluation-frameworks.md) rewritten in the starter format, with What it does / Key lines notes; outputs from real runs. Reads in 17 minutes, plus 1,042 words of code to paste.
- Verified: student walkthrough by script (identical to the solution, 30 tests pass); the Promptfoo provider and tests load and answer offline. Not run: Promptfoo, Ragas, DeepEval, live Claude Code, Windows.

---

## 2026-12-07: Week 10 Tuesday in the starter format

- [`week-10/starter/solutions/day-2/`](week-10/starter/solutions/day-2/) and the starter: Monday's ShopBot plus `evals/golden.py` (loading and source check), `exact.py` (exact checks, runner with `repeat`), `semantic.py` (cosine, fake embedding, `best_threshold` from labelled data), `judge.py` (three binary checks, `agreement`), and `tests/test_evals.py` (8 tests, 24 in all). `data/golden.jsonl` and `data/judge_labels.jsonl` come from the reference. Optional `tools/deepeval_judge.py` and `tools/deepeval_golden.py` (GEval through `call_llm`).
- `day2.py`: `check-golden`, `golden [--repeat N]`, `semantic`, `calibrate`, `judge <row>`.
- `shared/fake_llm.py`: `fake_judge` (word overlap).
- [W10 D2](week-10/day-2-golden-datasets-and-llm-evaluation.md) rewritten in the starter format, with What it does / Key lines notes; outputs from real runs. Reads in 19 minutes, plus 1,031 words of code to paste.
- Verified: student walkthrough by script (identical to the solution, 24 tests pass). Not run: live Claude Code, DeepEval, Windows.

---

## 2026-12-07: Week 10 Monday in the starter format

**Why:** Week 10 now follows Week 9's format: students build ShopBot themselves on Monday and test it in a new way each day.

### Added

- [`week-10/starter/`](week-10/starter/) with a README:
  - `shared/llm.py`, an identical copy of the root one
  - `shared/fake_llm.py`, ShopBot's fake model
- [`week-10/starter/solutions/day-1/`](week-10/starter/solutions/day-1/): ShopBot split into layers.
  - `shopbot/retrieval.py`, `orders.py`, `reply.py` and `bot.py` are written by students; `shopbot/guardrails.py` and `docs/` are provided.
  - Tests: `tests/test_intents.py` and `tests/test_shopbot.py` (16 tests). `conftest.py` gives an `ask` fixture; `--live` switches the same tests to the real model.
  - `day1.py` commands: `ask`, `flow` (one message per flow transition), `classes` (eight equivalence classes) and `matrix` (a confusion matrix of 12 labelled messages).
  - Orders come from `data/orders.json`: the QA Shop's four starting orders.
- [`week-10/starter/day-1/`](week-10/starter/day-1/): six files to write.

### Changed

- [W10 D1](week-10/day-1-llm-and-chatbot-testing-fundamentals.md) rewritten in the starter format, with **What it does / Key lines** under every step. Outputs come from real runs. Reads in 20 minutes, plus 1,160 words of code to paste.
- README, SYLLABUS, INSTRUCTOR-GUIDE. `examples/week-10/shopbot/` is unchanged: Week 11 and the other Week 10 days still use it.

### Verified

- Student walkthrough by script: the finished folder is identical to the solution, and 16 tests pass.
- Not run: live Claude Code calls, Windows.

---

## 2026-12-07: Week 9 lessons explain each step's code

**Why:** students paste complete files; a short explanation under each one says what the code does and which lines matter.

- Under every "YOU WRITE" step in the four Week 9 lessons (30 steps): **What it does** (2–3 functional bullets) and **Key lines** (2–3 lines of the code, each with what it does). Every quoted line was checked against the solution file.
- Reading times in the README updated (now 21–25 minutes, plus the code to paste).

---

## 2026-12-06: Week 9 Thursday (Multi-Agent CI/CD) in the starter format, with Gemini in CI

**Why:** Thursday completes the week. Students run the whole pipeline on their laptops, then on GitLab, where there is no Claude Code login: the pipeline uses each student's free Gemini key instead of an Anthropic key.

### Added

- **Gemini provider in `call_llm`** (`shared/llm.py`, copied to `week-09/starter/shared/llm.py`):
  - `LLM_PROVIDER=gemini` with `GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-2.5-flash`) and `GEMINI_TIMEOUT`
  - standard library only
  - waits after a 429 as Google asks (at most 60 s, 3 times)
  - every failure becomes `LLMError`
  - 4 new tests in `shared/test_llm.py` (10 in all)
- [`week-09/starter/solutions/day-4/`](week-09/starter/solutions/day-4/): Wednesday's folder, finished, plus:
  - `pipeline/changes.py`: what to run from a merge request's diff. Edited story rows regenerate only those stories; an agent or `pages.json` change triggers a regression run; no merge request means everything.
  - `pipeline/generate.py`: Tuesday's build and Wednesday's plan as one job. It writes `reports/agent_run.json`. Exit codes: 0, 2 (model unreachable), 3 (agent invalid).
  - `pipeline/consolidate.py`: JUnit reports plus the agent run in `summary.json`.
  - `pipeline/report.py`: `summary.md`. The numbers come from code; the AI narrative is labelled, and is dropped if it doesn't name every failing test.
  - `tests/unit/test_pipeline.py` (6 tests) with `tests/unit/fixtures/sample_reports/`.
  - `.gitlab-ci.yml`: validate → generate → test (UI, API) → report. `LLM_PROVIDER: gemini`, `SHOP_BUGS`, `rules: changes`, `needs`, `retry` (infrastructure only), `allow_failure: exit_codes: 3`, traces, and `expose_as`. Jobs `cd day-4`; the project's CI configuration file is set to `day-4/.gitlab-ci.yml`.
  - Provided: `run_pipeline.py` (the same four stages locally, with `--fake`, `--no-bugs`, `--skip-generate`), `pipeline/shop.py`, `requirements.txt`.
- `week-09/starter/day-4/` with a README: six files to write. Also `week-09/starter/.gitignore` for the students' GitLab repository.
- `shared/fake_llm.py`: a fake narrative for the QA report.

### Changed

- [W9 D4](week-09/day-4-multi-agent-ci-cd.md) rewritten in the starter format. The order of sections 5 and 6 is swapped (consolidate first, then narrate), and there is a new section 7 with the GitLab setup, step by step. Reads in 18 minutes, plus 2,522 words of code to paste.
- The UI job installs Chromium with `playwright install --with-deps` instead of a Playwright Docker image, so no image tag has to match the pinned version.
- README, SYLLABUS, starter README, INSTRUCTOR-GUIDE (Thursday table, settings for `LLM_PROVIDER` and `GEMINI_*`, CI pipelines). `examples/week-09/qa-chain/` is kept but no longer used by the lessons.

### Verified

- Student walkthrough by script: the finished folder is identical to the solution, and 30 unit tests pass.
- `python run_pipeline.py --fake` against the real shop finds five failures (all four bugs); with `--no-bugs`, everything is green. Real headless Chromium was used, with a stand-in for `pytest-playwright`.
- The YAML parses.
- Not run: GitLab, a real Gemini call (the Gemini branch was tested with mocked HTTP), a live Claude Code run, Windows.

---

## 2026-12-06: Week 9 Wednesday (API Testing Agents) in the starter format

**Why:** Wednesday follows the same format. The API tests now run against the QA Shop's real orders API and find bugs 3 and 4 (and bug 2 again).

### Added

- [`week-09/starter/solutions/day-3/`](week-09/starter/solutions/day-3/): Tuesday's folder, finished, plus:
  - `agents/api_request/`: the request plan agent. Its input is the story, the spec (read from the shop's `GET /api/spec`) and test data. `check_plan` also checks that a path fits its template.
  - `api/executor.py`: status, `Content-Type`, schema and timing checks. The base URL comes from `API_BASE_URL` (default: the local shop), and a token is sent only if `API_TOKEN` is set.
  - `api/contract.py` and `data/contracts/shopbot_orders.json`: ShopBot as the consumer. The contract ignores `total` and checks the 404 `error` field, which the spec doesn't document.
  - `tests/api/test_api_plans.py` (the saved plan as pytest tests) and `tests/unit/test_api.py` (7 tests with `responses`).
  - `data/api.json`: story SHOP-30 and its test data.
- `day3.py`: `spec`, `check-plan`, `plan`, `send`, `test-api`, `contract`. Every command that needs the API starts its own quiet shop on a free port; `--no-bugs` fixes the bugs.
- [`week-09/starter/day-3/`](week-09/starter/day-3/) with a README: six files to write.

### Changed

- [W9 D3](week-09/day-3-api-testing-agents.md) rewritten in the starter format against the shop's API (5-digit string IDs, statuses `processing/shipped/delivered/cancelled`), with a "Find these" list for bugs 3–4. Reads in 18 minutes, plus 1,552 words of code to paste.
- `shared/fake_llm.py`: the fake API plan uses the test data (every existing order, the unknown one, and the classic bad orders). Monday's and Tuesday's outputs are unchanged.
- Starter README, root README, SYLLABUS, INSTRUCTOR-GUIDE (Wednesday demo table).

### Verified

- Student walkthrough by script: the finished folder is identical to the solution; 24 unit tests pass.
- Against the real shop: 10/10 requests pass with `--no-bugs`; with bugs, API-004 (bug 3), API-007 (bug 4) and API-010 (bug 2) fail. The contract holds with `--no-bugs` and breaks on order 13579 with bugs.
- Not run: a live Claude Code plan; the real `responses` library (a small stand-in was used); Windows.

---

## 2026-12-06: Week 9 Tuesday (Test Design & Automation Agents) in the starter format

**Why:** Tuesday follows Monday's format, and its generated tests now run in a real browser against the QA Shop, where they find two planted bugs.

### Added

- [`week-09/starter/solutions/day-2/`](week-09/starter/solutions/day-2/): Tuesday, finished. It contains Monday's chain, finished, plus:
  - three new agents copied from `examples/week-09/qa-chain` and adapted: `requirements_enhancement`, `test_data`, `playwright_script`
  - `chain/mapping.py`: `save_test_data` (Pattern A) and `write_generated_test` (Pattern B, re-runs the static checks)
  - `tests/ui/test_quantity.py` (Pattern A, skipped until the data exists)
  - `tests/unit/test_agents.py` (8 tests); Monday's tests moved to `tests/unit/test_chain.py`
  - `data/pages.json`: what the agents know about the shop (page path, labels, buttons, messages, test data) for SHOP-12 (checkout), SHOP-15 (quantity field) and SHOP-7 (login)
  - `conftest.py` resets the shop (`POST /api/reset`) before every browser test; `pytest.ini` sets `base_url`
- `day2.py`: `analyze`, `enhance` (asks a person to approve; saves `data/approved/<id>.json`), `design`, `check-data`, `data`, `check-script`, `script`, `build` (Monday's chain + today's agents, each wrapped in handoff and retry), `test-shop` (starts its own shop on a free port, `--no-bugs`, `--headed`).
- [`week-09/starter/day-2/`](week-09/starter/day-2/) with a README: generated from the solution; nine files to write.

### Changed

- [W9 D2](week-09/day-2-test-design-and-automation-agents.md) rewritten in the starter format, with a new section 7 (the live run) and a "Find these" list for bugs 1–2. Reads in 21 minutes, plus 2,481 words of code to paste.
  - The D-04 example in section 4 is now `"abc"`: `"5"` typed into a text box is accepted by the shop, so the test data instructions now ask for whole numbers as JSON numbers.
  - `check_playwright_script` also rejects hard-coded URLs (tests use paths; pytest supplies the base URL).
  - The script agent's instructions use the page context: labels, buttons, messages (errors in role `alert`, success in role `status`) and test data.
- `shared/fake_llm.py`: the enhancement, test data and script fakes now match the shop. The script fake writes real assertions for the checkout and login pages. Monday's outputs are unchanged.
- `shared/shop_app/server.py` works when imported as `shared.shop_app.server` (relative imports) and has `make_server(..., quiet=True)`. The 36 shop tests still pass.
- Starter README (day-2, and copy `shared/` again for each new day), root README, SYLLABUS, INSTRUCTOR-GUIDE (Tuesday demo table; what was verified).

### Verified

- Student walkthrough by script: copy the starter, paste the nine blocks in order, run each checkpoint. The finished folder is identical to the solution; 17 unit tests pass.
- Every lesson output comes from a real run. The browser tests ran in real headless Chromium against the shop: 16 pass with `--no-bugs`; with bugs, `test_quantity_field[D-04]` (bug 2) and `test_tc_003_positive` (bug 1) fail.
- Not run: live Claude Code calls, `pytest-playwright` itself (a stand-in supplied `page` and `--base-url`), Windows.

---

## 2026-12-06: Week 9 Monday (Agent Chaining) in the starter format

**Why:** Week 9 is taught day by day. Students write only that day's code, pasted from collapsible blocks in the lesson, into a starter folder that already holds everything else.

### Added

- [`week-09/starter/`](week-09/starter/) with a README: copy it once, then use one folder per day, plus `shared/` and `solutions/`.
- `week-09/starter/shared/` (provided every day):
  - `llm.py`: a copy of the root `shared/llm.py` (Claude Code). Keep the two identical.
  - `agent_base.py`: the agent pipeline.
  - `fake_llm.py`: the scripted model. It now also asks a question when a criterion mentions an error without the exact message, so SHOP-15 takes the `needs_review` route.
  - `shop_app/`
- [`week-09/starter/solutions/day-1/`](week-09/starter/solutions/day-1/): Monday, finished.
  - The chain is split into one file per lesson section: `chain/ingest.py`, `sequential.py`, `router.py`, `handoff.py`, `batch.py`, `retry.py`, `agents.py` (the real agents wrapped with handoff and retry), `invariants.py`, plus `tests/test_chain.py` (9 tests).
  - `process_story` and `process_batch` take the agents as parameters, like `llm` in Week 8, so tests pass a fake per agent without patching.
  - Provided: the two agents, `data/jira_export.csv` (five stories that match the QA Shop: SHOP-12, SHOP-9, SHOP-15, SHOP-21, SHOP-7), `day1.py`, `check_progress.py`, and `starter_path.py` / `conftest.py` (they find `shared/` by looking upwards).
- `day1.py`: one command per checkpoint (`stories`, `sequence`, `route`, `handoff`, `batch`, `retry`, `run`), each with `--fake` or live. If a step is still a TODO, it says which step to do. `run` saves to `runs/<timestamp>-fake|live/`.
- [`week-09/starter/day-1/`](week-09/starter/day-1/): generated from the solution. The nine files students write are TODO files.
- [`scripts/make_starter.py`](scripts/make_starter.py): builds a starter from its solution, reading the files to write from `check_progress.py`'s `STEPS`. Re-running it on Week 8 reproduces the existing Week 8 starter exactly.

### Changed

- [W9 D1](week-09/day-1-agent-chaining.md) rewritten in the starter format:
  - same sections, tables and takeaways
  - a "Get ready" section
  - a folder tree marking provided files and YOU WRITE files
  - each file to write in a collapsible "Step N · Write" block
  - a "Run it" checkpoint after each step, showing the real fake-run output and the number of live calls
  - a "what uses what" table

  Reads in 18 minutes, plus 1,374 words of code to paste.
- README, SYLLABUS and INSTRUCTOR-GUIDE (Monday demo table, rebuild commands) point to the starter.

### Verified

- Student walkthrough by script: copy the starter, paste the nine blocks in order, and run every checkpoint. All eight outputs match the lesson (the retry wait and the run folder name vary by design). The finished folder is identical to the solution, and the 9 tests pass.
- Before a step is done, `day1.py` names the missing step instead of crashing.
- Not run: live Claude Code calls.

---

## 2026-12-06: QA Shop for Week 9

**Why:** without something real to run against, Week 9's generated Playwright tests and API plans stop at static checks. A local shop with planted bugs lets students go from story to agent to generated test to run to a real bug found. It is the same shop ShopBot serves in Weeks 10–11, so the AI weeks test one product from different angles.

### Added

- [`week-09/starter/shared/shop_app/`](week-09/starter/shared/shop_app/): standard library only, started with `python shared/shop_app/server.py` (port 8000).
  - **Pages:** products, cart (quantity 1–99), checkout (one discount code, totals, place order), login. Real labels, errors in `role="alert"`, test IDs on the totals.
  - **Orders API** under `/api`: `GET /orders/{id}`, `POST /orders`, `/spec` (the contract), `/products`, `/health`, `/reset`.
  - **Data and rules from ShopBot's policy documents:** orders 12345, 67890 and 24680; discount codes; no discount on gift cards; free shipping from $50.
  - **Four planted bugs**, all switched off with `--no-bugs` (or `SHOP_BUGS=off`): an expired code is accepted, quantity 100 is accepted, an order has the status `refunded`, and an empty order is accepted.
- `shop_app/README.md`: files, how to run, pages with exact field and button names, test data, the API and its contract, resetting between tests, the "find these" bug list, self-tests, troubleshooting.
- `shop_app/tests/test_shop_app.py`: 36 self-tests (every rule and bug, with bugs on and off, including a real Chromium check of the labels and buttons). All pass.
- INSTRUCTOR-GUIDE: the planted bugs with their causes, and the `--no-bugs` demo.

### Still to do (Week 9 Wednesday)

- Done for the starter (see "Week 9 Wednesday" above). The reference [`examples/week-09/qa-chain/api/executor.py`](examples/week-09/qa-chain/api/executor.py) still uses the older made-up contract and stays the reference for Thursday until Thursday is rebuilt.

---

## 2026-12-06: 00-setup handout

**Why:** students need one place that gets a Windows machine ready (Python, Git, packages, Playwright, Claude Code, a Gemini key) and confirms it worked, before the first build session.

### Added

- [`00-setup/README.md`](00-setup/README.md): eight steps, Windows and PowerShell first, with macOS/Linux in collapsible blocks. It covers Python 3.12, Git, the course folder, one virtual environment for the whole course (including the "running scripts is disabled" fix), packages and the Playwright Chromium download, Claude Code install and sign-in, and a Gemini API key saved as `GEMINI_API_KEY`. The Gemini rules are spelled out: treat the key as a password, free-tier data may be used by Google, 18+. Then the check, a troubleshooting table, and a "Before Week 10" section (ShopBot packages, Node.js for Promptfoo). GitLab is deferred to Week 9 Day 4.
- [`00-setup/requirements.txt`](00-setup/requirements.txt): one set of packages for Weeks 8–9.
- [`00-setup/check_setup.py`](00-setup/check_setup.py): standard library only, so it runs before anything is installed. It checks the Python version, the virtual environment, Git, every pinned package and version, that Playwright's Chromium starts, Claude Code (installed, plus one live call through `call_llm`), and the Gemini key (it asks the Gemini API to list models; this costs no generation). It also checks the course folder. Each line is OK / WARN / FAIL with the fix. `--skip-live` makes no model calls. Exit code 1 if anything fails.

### Changed

- README (start-here table, before-class steps, repository map) and INSTRUCTOR-GUIDE (before class) point to 00-setup.

### Verified

- `check_setup.py` ran here and reported each state correctly: Python, missing packages and version differences, Chromium starting, Claude Code installed but not signed in, the Gemini key missing, a request blocked by a proxy, and `--skip-live`. Parsing of Google's "API key not valid" reply was tested against a local stand-in server.
- Not verified: a real Gemini key, and the setup on a Windows machine. Do the setup once on a student-like Windows laptop before class.

---

## 2026-12-06: Week 8 Day 5 starter and collapsible code

**Why:** students should spend the session on the agent (instructions, contracts, validation, pipeline, tests), not on folders, empty package files, the Claude Code wrapper or test data. This is also the pattern planned for Week 9: starter folder, collapsible code, students write only that day's files.

### Added

- [`week-08/starter/day-5/qa-agent/`](week-08/starter/day-5/qa-agent/): the starter. Provided files are identical to the solution. The nine files students write (steps 4, 5, 6, 7, 9, 10, 12, 15, 16) each contain one `TODO(step N)` line naming the lesson section. Its README covers copying it to a workspace (PowerShell first) and lists provided vs to-write files.
- `check_progress.py` (in the starter and the solution): shows each step as done, to-do or needs fixing (invalid JSON or Python), what to run after steps 10, 15 and 16, and the next step. Read-only.
- [`scripts/check_starter.py`](scripts/check_starter.py): checks that a starter's provided files equal the solution and that every TODO file exists in the solution.

### Changed

- [W8 D5](week-08/day-5-building-a-first-qa-agent.md) now works from the starter. Each step the student writes is "**Step N · Write `path`**" followed by a collapsible block with the complete file. Provided files are shown in "Provided" collapsibles to read. The folder tree marks every file as provided or YOU WRITE.
- [`scripts/read_time.py`](scripts/read_time.py): code inside `<details>` blocks is counted in a separate "Code" column, not in read time. W8 D5 reads in 16 minutes (plus 2,299 words of code to paste).
- [`scripts/check_lesson_code.py`](scripts/check_lesson_code.py) also checks collapsible blocks (`<summary>` naming `<code>path</code>`).

### Verified

- A student run, done by script: copy the starter, paste the nine blocks from the lesson in order, and run `check_progress.py` after each. Each checkpoint printed the lesson's output: `validate_output.py` gave 2 problems, `run_agent.py --fake` gave 3 passed, 2 failed, 1 rejected, and pytest gave 6 passed. The finished folder was identical to the solution. A broken paste (invalid JSON, a Python syntax error) is flagged as `[FIX ]`.

---

## 2026-12-06: Week 8 Day 5 rewritten as a build-along

**Why:** the code was scattered across sections, with some files shown only in part ("as written on Day 4") and others not shown at all. Beginners could not tell which file to create, in what order, or which files depend on which.

### Changed

- [W8 D5](week-08/day-5-building-a-first-qa-agent.md) is now 17 numbered steps. Each step names the file to create, shows its **complete** content, and says what it uses and what uses it. There are "Run it" checkpoints after steps 11, 15 and 16, a folder tree with step numbers, and a final "what uses what" and commands table. The curriculum section numbers (§1–§8) are unchanged, so the SYLLABUS coverage map still holds. Read time: 27 minutes (was 13), mostly code.
- Files previously missing from the lesson are now shown: `requirements.txt`, `shared/llm.py`, the three `__init__.py` files, the full `output.schema.json`, the full `business_rules`, all six requirement files, `out.json`, `fake_llm.py`, a sample pair and `tests/test_samples.py`.
- The lesson's code blocks are generated from the example files, so they are identical. A fresh folder built **only** from the lesson's blocks matched [`examples/week-08/qa-agent/`](examples/week-08/qa-agent/) file for file, and printed the lesson's output.
- `examples/week-08/qa-agent/shared/llm.py` is now a short, self-contained Claude Code `call_llm()` (it used to re-export the repo's file), so a student's own `qa-agent` folder works anywhere.
- `validate_output.py` reads `output.schema.json` directly instead of importing it from `agent.py`, so it runs at step 10, before `agent.py` exists.
- `run_agent.py`: run folders are named `runs/<timestamp>-fake` or `-live`, which also fixes a crash when two runs started in the same second. A failed model call now prints `MODEL ERROR` and exits with code 2 instead of a traceback.
- Docstrings added at the top of `agent.py`, `validation.py` and `tests/test_agent.py`.
- New [`scripts/check_lesson_code.py`](scripts/check_lesson_code.py): checks that every "Create `path`" block in a build-along lesson equals the example file. Run it after editing either: `python scripts/check_lesson_code.py week-08/day-5-building-a-first-qa-agent.md examples/week-08/qa-agent`.

---

## 2026-12-06: Claude Code as the live model

**Why:** the folder is used as a handout and for live demos, and students have Claude Code. Every example should run both offline (fake) and with a real model, with no API key in the code.

### Changed

- [`shared/llm.py`](shared/llm.py): `call_llm()` now runs Claude Code in non-interactive mode (`claude -p --output-format json --tools "" --max-turns 1`) in an empty temporary folder. The prompt goes in on stdin and the system prompt through a temporary file. Failures raise `LLMError`. Optional settings: `CLAUDE_MODEL`, `CLAUDE_TIMEOUT`, `CLAUDE_BIN`, `CLAUDE_BARE` (CI), `LLM_VERBOSE` (one line per call). `embed()` now explains that Claude Code has no embeddings.
- Week 8 [`run_agent.py`](examples/week-08/qa-agent/run_agent.py): new `--fake` flag. The lesson code block in W8 D5 was updated to match.
- Week 9 [`run_chain.py`](examples/week-09/qa-chain/run_chain.py): takes story files as arguments, for one-story live demos (`python run_chain.py requirements/SHOP-12-discount.json`).
- CI: the [Week 9](examples/week-09/qa-chain/.gitlab-ci.yml) and [Week 11](examples/week-11/ci/.gitlab-ci.yml) pipelines install Claude Code in the jobs that call the model and set `CLAUDE_BARE: "1"` (sign-in with `ANTHROPIC_API_KEY`). The lessons W9 D4 and W11 D2 show the same lines.
- Lessons W8 D4, W8 D5, W9 D1, W9 D4, W10 D1, W10 D2 and W11 D2: text about connecting `call_llm` to a provider now describes fake and live modes.
- [README.md](README.md): new section "Running the examples: fake or live with Claude Code", and an updated repository map.
- ShopBot README and script comments (`server.py`, `promptfooconfig.yaml`, `tests/test_shopbot.py`): live mode means Claude Code.
- [`prompts/elaborate-lesson.md`](prompts/elaborate-lesson.md): the code rules mention fake and live modes.

### Added

- [`examples/week-08/qa-agent/fake_llm.py`](examples/week-08/qa-agent/fake_llm.py): a scripted model for `--fake`. It makes two typical mistakes on purpose, so `run_agent.py --fake` reproduces the W8 D5 example run exactly (that output was previously labelled illustrative).
- [`scripts/check_llm.py`](scripts/check_llm.py): one tiny live call. Students run it before class.
- [`shared/test_llm.py`](shared/test_llm.py): 6 offline tests for the Claude Code wiring (flags, stdin, system-prompt file, error handling).
- `shared/__init__.py`.
- [INSTRUCTOR-GUIDE.md](INSTRUCTOR-GUIDE.md) and this changelog.

### Verified

- All offline tests pass: `shared` 6, Week 8 10, Week 9 32, ShopBot 33 passed + 2 expected failures.
- The real `claude` command (v2.1.337) accepts the exact flags `call_llm` uses: a call reached the sign-in check. A stand-in `claude` command confirmed stdin, the system-prompt file and Unicode handling.
- Read times stay under 30 minutes. No broken internal links. All CI YAML parses.

### Not verified

- **No live reply from Claude Code**: the machine used to prepare this had no signed-in Claude Code. Do a dry run before class (INSTRUCTOR-GUIDE section 1).
- The Claude Code install lines in CI were not run on a GitLab runner.

---

## 2026-12-06: Runnable code for Weeks 8 and 9

**Why:** the review found that Weeks 8–9 had no runnable example code (only snippets inside the lessons), and their lessons did not label what was not run, unlike Weeks 10–11.

### Added

- [`examples/week-08/qa-agent/`](examples/week-08/qa-agent/): the W8 D4–D5 test case designer agent: instructions, template, input and output schemas, validation, `agent.py`, `validate_output.py`, `run_agent.py`, sample input/output pairs, a deliberately bad `out.json`, and tests. Code files match the lesson code blocks.
- [`examples/week-09/qa-chain/`](examples/week-09/qa-chain/): the Week 9 project:
  - `chain.py` (D1: ingestion, routing, handoffs, error classes, retries, invariants)
  - five agents with contracts and checks (D2–D3: requirements analysis and enhancement, test case designer, test data, Playwright script, API request plan)
  - `api/executor.py` (D3)
  - `run_chain.py` with exit codes 0 / 1 / 2 / 3, `consolidate.py`, and the full D4 `.gitlab-ci.yml`
  - `fake_llm.py`, sample stories, fixture reports, and 32 unit tests
- A README in each example folder: what each file is, which lesson uses it, and what was or was not run.

### Changed

- Lessons W8 D4–D5 and W9 D1–D4 link to the example folders, and mark model replies, the Playwright run, real API calls and the GitLab pipeline as *not run*.
- W8 D5 folder tree: `shared/llm.py` re-exports the repo's `shared/llm.py`, so the provider is set in one place.
- W9 D4: the error table names exit code `2` for "model still unreachable after retries".
- README (lessons table, repository map, running examples), SYLLABUS (running example per week), `.gitignore` (`runs/`).

### Design decisions to review

- `agents/base.py` (Week 9) holds the Week 8 pipeline once, shared by all agents. The lessons don't show it.
- "A UI test case names a visible element" is checked as "a step contains a name in quotes", for example `Click 'Apply'`.
- The test data checks cover integer fields with a minimum and maximum only.
- The enhancement agent is not called by `run_chain.py`, because D2 puts a human approval after it.

---

## 2026-12-06: Review findings

A full review of the folder. What was checked: structure against the template, coverage map, read times, every example script with the output shown in the lessons, tests, YAML and JSON files, internal links, and lesson code blocks against the example files. Weeks 10–11 were in very good shape: all checks matched.

### Fixed (see the entries above)

- Weeks 8–9 had no runnable example code.
- Weeks 8–9 did not label what was not run.
- The W8 D5 folder tree put `shared/llm.py` inside `qa-agent/`.

### Still open

| Item | Where | Note |
|---|---|---|
| A command block fails as written | W11 D1, about line 187 | `compare_runs.py` is in `examples/week-11/regression/`, not the ShopBot folder. Add the path or a `cd`. |
| Merging the Week 11 pipeline into Week 9's | `examples/week-11/ci/.gitlab-ci.yml` | The schedule rule would also run Week 9 jobs that have no rules. The comment says the Week 9 generate jobs are "unchanged", but they aren't in the file. Changes to `quality_gates.json` and `baseline_golden.json` don't trigger the gate. |
| A dated model name | W10 D3 Ragas snippet | `gpt-4o-mini`: add "replace with a current model". |
| "Common pitfalls" section | W8 D1, W8 D4 only | Harmless inconsistency with the other lessons. |
| W8 D4 vs W8 D5 instructions text | W8 D4 §2, W8 D5 §1 | D5 says it saves the D4 instructions, but the wording differs slightly. |
| External links | All Sources sections | About 100 links were not checked: outside sites were blocked where the review ran. |
| Version pins | `requirements.txt` files, CI images | Not confirmed against official releases. |
| Manual edit needed | `.claude/agents/lesson-elaborator.md` | The remote tools may not write to `.claude/`. In the **Code** rule, after "`call_llm(prompt, system=...)` from `shared/llm.py`", add: "which runs Claude Code (`claude -p`) by default; every script that calls a model has a `--fake` mode with a scripted `fake_llm.py`". |
