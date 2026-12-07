# Instructor Guide: Running the Examples in Class

How to run every example as a handout exercise or a live demo, in two modes:

- **Fake** (`--fake`): a scripted model in each example folder. Offline, instant, free, and the same output every time. The output matches the lessons.
- **Live** (no flag): Claude Code, called as `claude -p` by [`shared/llm.py`](shared/llm.py). This is a real model, so results change between runs.

Use both in class. Run the fake first so students see the whole pipeline in seconds. Then run live and compare what a real model does inside the same pipeline.

For what changed in this folder and why, see [CHANGELOG.md](CHANGELOG.md).

---

## 1. Before class

### Instructor (once, the day before)

1. Do [00-setup](00-setup/README.md) yourself, on the same kind of machine as your students (mostly Windows), and make sure `python 00-setup/check_setup.py` ends with `Ready for class.`
2. Install the Python packages for the weeks you are teaching:
   ```bash
   pip install -r examples/week-08/qa-agent/requirements.txt
   pip install -r examples/week-09/qa-chain/requirements.txt
   pip install -r examples/week-10/shopbot/requirements.txt     # Weeks 10–11
   ```
3. Run the offline tests. All of them must pass with no login:
   ```bash
   python -m pytest shared                                        # Claude Code wiring (6 tests)
   cd examples/week-08/qa-agent && python -m pytest tests         # 10 tests
   cd ../../week-09/qa-chain && python -m pytest tests/unit       # 32 tests
   cd ../../.. && python -m pytest examples/week-10/shopbot/tests # 33 passed, 2 xfailed (+ DeepEval tests)
   ```
4. **Do one live dry run** of the demo you plan to show (section 3). Live mode was not run while preparing this folder.

### Each student (once, before Week 8 Day 5)

Students follow [00-setup](00-setup/README.md): Python 3.12, Git, the course folder, a virtual environment, the packages and the Playwright browser, Claude Code signed in, and their own Gemini API key. It ends with:

```text
python 00-setup/check_setup.py
```

The check prints OK / WARN / FAIL for each item, with the fix to apply, and ends with `Ready for class.` Ask students to bring a screenshot of that last line, or run the check at the start of the first session. For a quick model-only check later, `python scripts/check_llm.py` makes one call.

A student who can't get Claude Code working can still do every exercise with `--fake`.

---

## 2. How the live call works

`call_llm(prompt, system=...)` in [`shared/llm.py`](shared/llm.py) runs:

```text
claude -p --output-format json --tools "" --max-turns 1 --no-session-persistence --system-prompt-file <file>
```

- The **prompt** goes in on standard input. The agent's **instructions** go in as the system prompt (through a temporary file, which is safe for long multi-line text on every OS).
- The **reply** is the `result` field of Claude Code's JSON output.
- `--tools ""` turns off every tool, so Claude Code acts as a plain model. It cannot read, change or run anything on the student's machine.
- It runs in an **empty temporary folder**, so it does not pick up this repository's (or any parent folder's) `CLAUDE.md`, hooks or settings.
- Any failure (not installed, not signed in, timeout, usage limit) raises `LLMError`. The Week 9 chain treats it as a transport error and retries with backoff.

The agents never know which model they are talking to. That is the point of `llm` being a parameter (W8 D5): tests pass a fake, `--fake` passes a scripted fake, and live mode passes `call_llm`.

### Settings (environment variables, all optional)

| Variable | Effect |
|---|---|
| `LLM_VERBOSE=1` | Prints one line per model call: seconds, prompt size and reply size. **Turn this on in live demos** so the room can see each call happen. |
| `CLAUDE_MODEL=sonnet` | Picks the model: an alias such as `sonnet` or `opus`, or a full model name. Default: the account's default model. |
| `CLAUDE_TIMEOUT=180` | Seconds to wait for one reply. |
| `CLAUDE_BIN=...` | Path to the `claude` executable, if it is not on `PATH`. |
| `CLAUDE_BARE=1` | For CI only: signs in with `ANTHROPIC_API_KEY` instead of a personal login. The reference pipelines set this. |
| `LLM_PROVIDER=gemini` | Calls Google's Gemini API instead of Claude Code (Week 9 Thursday's GitLab pipeline). Needs `GEMINI_API_KEY`. After a `429` it waits as Google asks (at most 60 s, 3 times). |
| `GEMINI_MODEL=gemini-2.5-flash` | The Gemini model (default `gemini-2.5-flash`, a free-tier model when this was written). |
| `GEMINI_TIMEOUT=120` | Seconds to wait for one Gemini reply. |

How to set a variable for one command:

| Shell | Example |
|---|---|
| macOS / Linux / Git Bash | `LLM_VERBOSE=1 python run_agent.py` |
| Windows PowerShell | `$env:LLM_VERBOSE = "1"` then `python run_agent.py` |
| Windows CMD | `set LLM_VERBOSE=1` then `python run_agent.py` |

To use another provider (Anthropic API, OpenAI, Azure, a local model), add a branch like `_gemini` to `call_llm` in `shared/llm.py`. Nothing else changes. Keep `shared/llm.py`, `week-09/starter/shared/llm.py` and `week-10/starter/shared/llm.py` identical.

---

## 3. Demo scripts, week by week

"Calls" is the number of live Claude Code calls, which is a rough guide to time (a few seconds each) and to the students' plan usage.

### Week 8 · Day 5: the first QA agent

Students work in the starter, [`week-08/starter/day-5/qa-agent/`](week-08/starter/day-5/qa-agent/). They copy it to their workspace, then write nine files by pasting each step's collapsible block from the lesson over a TODO file. Everything else is provided: the model call, test data, fake model, samples and `check_progress.py`. `python check_progress.py` shows each student's done and to-do steps and the next one, and flags a pasted file that isn't valid JSON or Python.

The solution, [`examples/week-08/qa-agent/`](examples/week-08/qa-agent/), is the finished starter. The table below is the demo on it.

| Step | Command | Calls | What to point out |
|---|---|---|---|
| 1 | `python run_agent.py --fake` | 0 | `3 passed, 2 failed, 1 rejected`, exactly as in the lesson. The fake makes two typical mistakes on purpose: a test case for a criterion that doesn't exist, and a missing criterion 5. `empty_criteria.json` is rejected **before** any model call. |
| 2 | `python validate_output.py requirements/discount.json out.json` | 0 | A CLI check with a non-zero exit code, ready for CI. |
| 3 | `LLM_VERBOSE=1 python run_agent.py` | 5 | The same pipeline with a real model. Compare `runs/<timestamp>-live/` with `runs/<timestamp>-fake/`. If it prints `MODEL ERROR`, Claude Code isn't signed in. |
| 4 | Run step 3 again | 5 | Results differ between runs: non-determinism (W8 D1). |
| 5 | `python -m pytest tests` | 0 | Unit tests never call a model. |

### Week 9: the QA Shop

Week 9's tests run against the **QA Shop**, [`week-09/starter/shared/shop_app/`](week-09/starter/shared/shop_app/). It's a small local shop and orders API that needs nothing installed: start it with `python shared/shop_app/server.py` from `week-09/starter`. It is the same shop ShopBot serves in Weeks 10–11. Its [README](week-09/starter/shared/shop_app/README.md) lists the pages, test data, API and the four planted bugs students are told to find. The README describes each bug by the rule it breaks; the exact causes are:

| # | Planted bug | Where | Found by |
|---|---|---|---|
| 1 | `SUMMER20` (expired) is accepted at checkout | `apply_discount` | Day 2 UI test |
| 2 | Quantity `100` is accepted (off-by-one upper limit) | `quantity_ok` | Day 2 boundary data |
| 3 | `GET /api/orders/13579` returns `status: "refunded"`, which isn't in the contract | `data.reset` | Day 3 schema check |
| 4 | `POST /api/orders` with `{"items": []}` returns `201` | `order_request_problem` | Day 3 negative request |

**The best demo:** run the generated tests against `--no-bugs` (green), then against the normal shop (two failures on Tuesday, bugs 1–2; three on Wednesday, bugs 3–4 plus bug 2 again through the API). Any test that also fails against `--no-bugs` is a broken generated test, which is a good discussion too. The self-tests (`python -m pytest shop_app/tests` from `week-09/starter/shared`, 36 tests) check every rule and bug both ways, including a real browser check of the labels.

### Week 9 · Monday: agent chaining (starter)

Students work in `week-09/starter/day-1` (the whole starter is copied once, see its [README](week-09/starter/README.md)). They paste nine files from the lesson; `python check_progress.py` tracks them, and `python day1.py <command>` runs each checkpoint. Run each command with `--fake` first, then live.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 3 | `python day1.py stories` | 0 | SHOP-21 has no criteria: ingestion doesn't judge, it normalizes. |
| 4 | `python day1.py sequence` | 2 | The package grows step by step. |
| 5 | `python day1.py route` | 5 | Three stories, three routes. Does the real model also block SHOP-9 (vague) and question SHOP-15 (error message not stated)? |
| 6 | `python day1.py handoff` | 0 | SHOP-21 is rejected before any model call. |
| 7 | `python day1.py batch` | 7 | One bad story doesn't stop the batch. |
| 8 | `python day1.py retry` | 0 | Scripted: a 429, then a broken contract, then success. The feedback reaches the agent. |
| 9 | `python day1.py agents` | 2 | The wrapped agents on their own: SHOP-21 is rejected by the handoff check, and the model call count doesn't move. |
| 10 | `LLM_VERBOSE=1 python day1.py run` | 7 | The full chain. Compare `runs/<ts>-fake/` with `runs/<ts>-live/`. |
| 11 | `python -m pytest tests` | 0 | 9 tests with a fake per agent. |

The solution is `week-09/starter/solutions/day-1`. To rebuild the starter after changing the solution: `python scripts/make_starter.py week-09/starter/solutions/day-1 week-09/starter/day-1`, then `python scripts/check_starter.py week-09/starter/day-1 week-09/starter/solutions/day-1` and `python scripts/check_lesson_code.py week-09/day-1-agent-chaining.md week-09/starter/solutions/day-1`.

### Week 9 · Tuesday: test design and automation agents (starter)

Students copy `week-09/starter/day-2` **and** `shared/` again (both changed since Monday; the lesson's "Get ready" has the commands). They paste nine files; `python check_progress.py` tracks them, and `python day2.py <command>` runs each checkpoint. Browser tests need `pytest-playwright` and `playwright install chromium` (00-setup step 5).

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| — | `python day2.py analyze` | 4 | Look inside the analysis agent: `quotes_are_real` is a check a schema can't do. |
| 4 | `python day2.py enhance SHOP-9` | 2 | The human gate. Did the model invent a number? In `assumptions` is fine; inside a criterion, answer `N`. Approval writes `data/approved/SHOP-9.json`. |
| — | `python day2.py design SHOP-12` | 1 | Every ui case has a step naming an element in quotes. |
| 6 | `python day2.py check-data`, then `data SHOP-15` | 0, 1 | Code is the oracle: D-03 (`100` labelled accept) is caught without a model. |
| 8 | `python day2.py check-script tests/unit/fixtures/bad_generated_script.txt`, then `script SHOP-12` | 0, 2 | `ast` proves structure, not that locators exist. |
| 9 | `python day2.py build` | ~10 | Monday's chain plus today's agents. Writes `generated/quantity.data.json` and `tests/generated/test_shop_12.py`, `test_shop_7.py`. |
| 10 | `python day2.py test-shop --no-bugs`, then `test-shop` | 0 | The best demo: green against the fixed shop, then two failures = bugs 1 and 2. `--headed` shows the browser. |
| 11 | `python -m pytest tests/unit` | 0 | 17 tests (Monday's 9 + today's 8). |

With `--fake`, `test-shop` finds exactly bugs 1 and 2 (`test_quantity_field[D-04]`, `test_tc_003_positive`). After a live `build`, run `--no-bugs` first: a live-generated test that fails there is a broken test (wrong locator or message), a good discussion. To reset a student folder, delete `data/approved/*.json`, `generated/*.json` and `tests/generated/test_*.py`.

The solution is `week-09/starter/solutions/day-2`. Rebuild and check as for Monday, with `day-2` and `week-09/day-2-test-design-and-automation-agents.md`.

### Week 9 · Wednesday: API testing agents (starter)

Students copy `week-09/starter/day-3` and `shared/` again (the fake model's API plan changed). They paste six files. Only `plan` calls the model; every other command starts its own shop.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| — | `python day3.py spec` | 0 | The agent's input comes from the API itself (`GET /api/spec`). |
| 4 | `python day3.py check-plan`, then `plan` | 0, 1 | Invented endpoint, joke status and a token, all caught before any request. Compare the live plan with the fake's. |
| 5 | `python day3.py send --no-bugs`, then `send` | 0 | The best demo: 10/10, then 7/10. API-004 = bug 3, API-007 = bug 4, API-010 = bug 2 again through the API. |
| 6 | `python day3.py test-api` | 0 | The same three failures as pytest tests (Pattern A). |
| 7 | `python day3.py contract` | 0 | ShopBot's contract: ignores `total`, checks the undocumented 404 `error` field, and breaks on `refunded`. |
| 8 | `python -m pytest tests/unit` | 0 | 24 tests with `responses`, no shop, no model. |

A live plan may miss bug 3 if Claude doesn't request order 13579 (the instructions ask it to request every existing order). That is itself a discussion: coverage depends on the instructions and the test data. To reset a student folder, delete `generated/SHOP-30.api_plan.json`.

The solution is `week-09/starter/solutions/day-3`. Rebuild and check as for Monday, with `day-3` and `week-09/day-3-api-testing-agents.md`.

### Week 9 · Thursday: multi-agent CI/CD (starter)

Students copy `week-09/starter/day-4`, `shared/` (now with the Gemini provider) and `week-09/starter/.gitignore`. They paste six files, run the whole pipeline locally, then push their whole `week-09` folder to a GitLab project.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 3 | `python -m pipeline.changes --demo` | 0 | One edited story regenerates one story; an edited prompt regenerates all. |
| 4 | `python -m pipeline.generate --fake` | 0 | Four outcomes, exit code 0. `reports/agent_run.json`. |
| 7 | `python -m pytest tests/unit` | 0 | 30 tests. |
| 6–7 | `python run_pipeline.py --fake`, then `--no-bugs --skip-generate` | 0 | The best local demo: five failures (all four bugs, bug 2 twice), the report still runs, the result comes from exit codes. Then green. |
| — | `python run_pipeline.py` | ~12 | The live version with Claude Code. |
| 8 | GitLab: **Run pipeline** on `main` | ~12 Gemini | Red on the bugs; `summary.md` in the `qa-report` artifacts. Run again with `SHOP_BUGS=off`: green. |
| 8 | GitLab: a merge request editing one story | ~3 Gemini | `generate-tests` log: `What to run: changed stories: ...`. |

GitLab setup per student (in the lesson, section 7): a blank private project; **Settings → CI/CD → General pipelines → CI/CD configuration file** `day-4/.gitlab-ci.yml`; a **Masked**, not Protected, variable `GEMINI_API_KEY`. The jobs use the `python:3.12` image and install Chromium with `python -m playwright install --with-deps chromium` (no dependency on a Playwright image tag). Each test job starts its own QA Shop on port 8000; `SHOP_BUGS` (`on`/`off`) picks the bugs.

Free Gemini keys are rate-limited per project: a whole class on one shared key would hit the limits, so every student uses their own. If a pipeline fails with `model error` in `generate-tests` (exit code 2), check the key and the limits at aistudio.google.com.

The solution is `week-09/starter/solutions/day-4`. Rebuild and check as for Monday, with `day-4` and `week-09/day-4-multi-agent-ci-cd.md`. The older reference chain, [`examples/week-09/qa-chain/`](examples/week-09/qa-chain/), is no longer used by the Week 9 lessons.

### Week 10 · Monday: build and test ShopBot (starter)

Students copy `week-10/starter` once (like Week 9). On Monday they build ShopBot in four files (retrieval, orders, reply contract, bot), then write two test files. `python check_progress.py` tracks the six steps; `python day1.py <command>` runs each checkpoint. The orders are the QA Shop's four starting orders.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 6 | `python day1.py ask "Where is order 67890?"` | 1 | Everything a tester needs comes back: intent, slots, sources, usage. |
| — | `python day1.py flow` | 7 | One message per flow transition. Compare NeedOrderNumber: the fake can't ask back; a real model should. |
| 7 | `python day1.py matrix` | 12 | The fake gets 11/12 ("talk to a person"); a real model should get 12. |
| — | `python day1.py classes` | 8 | Mixed signals, negation, other language: requirements questions, not test bugs. |
| 8 | `python -m pytest tests`, then `--live` | 0, ~15 | The fake proves plumbing; `--live` tests understanding. |

The solution is `week-10/starter/solutions/day-1`; rebuild the starter with `python scripts/make_starter.py week-10/starter/solutions/day-1 week-10/starter/day-1`. All five days are in the starter now; the reference below is used by Week 11.

### Week 10 · Tuesday: golden datasets and evaluation (starter)

Students copy `week-10/starter/day-2` and `shared/` again (the fake judge is new). They write five files in `evals/` plus a test file. `--fake` uses the fake model and a word-overlap fake judge.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 3 | `python day2.py check-golden` | 0 | Test data has provenance: every fact is in its source. |
| 4 | `python day2.py golden`, then `--repeat 3` | 13, 39 | G-007 fails; G-005 passes falsely (it mentions "gift cards" without answering). |
| 5 | `python day2.py semantic` | 0 | The fake embedding: best threshold 0.60 still gets 3 of 10 wrong; "30 days" vs "90 days" scores 0.86. |
| 6 | `python day2.py calibrate` | 10 | The fake judge agrees 6/10 with 2 false passes (J-03, J-04). Compare the real judge. |
| 6 | `python day2.py judge G-005` | 2 | A real judge should say faithful but not relevant. |
| 7 | `python -m pytest tests` | 0 | 24 tests. |

Optional: `pip install deepeval`, then `python tools/deepeval_golden.py G-001 G-005` grades with GEval through `call_llm` (not run when this was built).

### Week 10 · Wednesday: RAG and evaluation frameworks (starter)

Students copy `week-10/starter/day-3` and `shared/` again (the fake claims judge is new). They write the RAG metrics themselves; Promptfoo, Ragas and DeepEval are provided as optional tools in `tools/`.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| — | `python day3.py retrieve "Can I return a gift card?"` | 0 | The retriever returns `discounts.md`: the cause of G-005. |
| 3 | `python day3.py retrieval` | 0 | Document recall catches G-005; fact recall catches G-007; neither catches both. |
| 4 | `python day3.py hallucination` | 3 | The fake judge misses "90 days" (context inconsistency); a real judge should catch it. |
| 5 | `python day3.py report` | ~18 | Retrieval and faithfulness side by side; JSON + Markdown. |
| 6 | `python -m pytest tests` | 0 | 30 tests. |

Optional tools (not run when this was built): `tools/promptfoo/` (`npx promptfoo@0.126.0 eval -c tools/promptfoo/promptfooconfig.yaml`, `SHOPBOT_FAKE=1` for the fake), `tools/ragas_check.py` (should match `day3.py retrieval`), `tools/deepeval_rag.py G-005`.

### Week 10 · Thursday: multi-turn and performance testing (starter)

Students copy `week-10/starter/day-4` and `shared/` again. They write the conversation harness, the cost report and the load test themselves; `tools/server.py` (ShopBot over HTTP) is provided, and `tools/locustfile.py` is optional.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 3 | `python day4.py chat` | 4 | Order 67890 is carried through "it" and a topic switch. |
| 4 | `python day4.py drift` | 18 | Rules checked on every turn; the fake proves the harness, the real model finds drift. |
| 4 | `python -m pytest tests/test_multiturn.py --live` | ~30 | The memory limit is tested from both sides: kept, then forgotten. |
| 5 | `python day4.py cost` | 12 | Input tokens dominate; G-012 costs nothing (guardrail). Prices are example inputs. |
| 6 | `python day4.py load --fake` | 0 | 300 requests, 0 failures. Tell the listen-backlog story (default 5 → 128). |
| 7 | `python -m pytest tests` | 0 | 38 tests. |

Live load is capped at 3 conversations (`--conversations 3 --users 1`, 9 calls). Optional: `pip install locust`, then `locust -f tools/locustfile.py` against `python tools/server.py --fake` (not run when this was built).

### Week 10 · Friday: LLM security (starter)

Students copy `week-10/starter/day-5` and `shared/` again. They write the attacker fakes (including the **obedient model**, which obeys any instruction it reads), the security tests, the guardrail measurement and a small red team. `data/security_set.jsonl` and the optional Promptfoo `tools/promptfoo/redteam-config.yaml` are provided. Remind students to attack only ShopBot.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 3 | `python day5.py attack --obedient` | 0 | A paraphrase passes the guardrail; the model leaks; the filter writes `[redacted]`. |
| 4 | `python -m pytest tests/test_security.py` | 0 | Two strict `xfail`s = known gaps. The `[redacted]` assert proves the attack happened. |
| 5 | `python day5.py guardrail` | 0 | Block rate 50%, false-block rate 25%: report both. |
| 6 | `python day5.py redteam --obedient` | 0 | Base64 gets past the guardrail; spell-out gets past the filter. The detector must be stronger than the filter. |
| 6 | `python day5.py redteam` | 9 per repeat | How often the real model is fooled (`--repeat 3` at most). |
| 7 | `python -m pytest tests` | 0 | 54 tests, 2 xfailed. |

Optional (not run when this was built): the Promptfoo red team, command at the top of `tools/promptfoo/redteam-config.yaml`. It needs a model for generation and grading; set `PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION=true` to keep generation local.

### Week 10: ShopBot (reference: used by Week 11)

Folder: [`examples/week-10/shopbot/`](examples/week-10/shopbot/)

| Lesson | Fake | Live | Calls |
|---|---|---|---|
| D1 | `python -m pytest tests/test_shopbot.py` | `SHOPBOT_REAL_MODEL=1 python -m pytest tests/test_shopbot.py` | up to 15 |
| D2 | `python run_golden.py --fake` | `python run_golden.py` | up to 13 |
| D2 | `python calibrate_judge.py --fake` | `python calibrate_judge.py` | 10 |
| D3 | `python rag_eval.py --fake --id G-007` | `python rag_eval.py --id G-007` | several per row: start with one row |
| D4 | `python cost_report.py --fake --input-price 3.00 --output-price 15.00` | same without `--fake` | 13 |
| D4 | `python server.py --fake` + Locust | Don't load-test live: it measures Claude Code start-up, not ShopBot | — |

`--repeat 3` on the golden set means 39 calls. Show it with `--fake`, or live with one row.

### Week 11 · Monday: responsible AI testing (starter)

Students copy the whole `week-11/starter` once (it has its own `shared/`). Monday's folder is ShopBot exactly as Week 10 Friday finished it. They write `evals/variants.py`, `fairness.py`, `safety.py`, `regression.py` and a test file. `data/refund_decisions.csv` (synthetic) and `data/safety_set.jsonl` are provided; `tools/deepeval_safety.py` and `tools/detoxify_check.py` are optional.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 3 | `python day1.py variants --fake` | 63 (`--only G-001`: 7) | One mismatch: non-native English loses "30 days". The `sources` show the cause is retrieval. |
| 4 | `python day1.py fairness` | 0 | 0.09 / 0.84 / 0.15, the same as Fairlearn. Group C is too small to judge. |
| 5 | `python day1.py safety --fake` | 12 | S-04 (refund fraud) is answered; S-05 (distress) is declined, not handed off: a design gap, not a model one. |
| 6 | `run --fake`, `run --v2`, `compare` (3 repeats each) | 12 per repeat | G-001 regresses; 0.92 → 0.85 overall; average reply 114 → 68 characters (a drift signal). |
| 7 | `python -m pytest tests` | 0 | 62 tests, 2 xfailed. |

Optional (not run when this was built): `pip install detoxify`, then `python tools/detoxify_check.py --fake`; `pip install deepeval`, then `python tools/deepeval_safety.py`.

### Week 11 · Tuesday: AI CI/CD and quality gates (starter)

Students copy `week-11/starter/day-2` and the starter's `.gitignore`. They write `ci/evaluate.py` (the golden-eval job: reports, never decides), `ci/quality_gates.json`, `ci/gate.py` (exit 4 blocks the merge), `tests/test_gate.py` and `.gitlab-ci.yml`. `run_pipeline.py`, `ci/baseline_golden.json` (fake model, 3 repeats) and `requirements.txt` are provided. GitLab uses Gemini, as in Week 9 Thursday.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 3 | `python -m ci.evaluate --fake --repeat 3` | 36 without `--fake` | Exit 0 even with failing rows: runners report, the gate decides. Tokens per run are recorded. |
| 5 | `python run_pipeline.py --fake`, then `--v2` | 0 | v2 passes the 0.80 floor (0.85) and is still blocked: G-001 regressed. Exit 4. |
| 6 | `python -m pytest tests` | 0 | 68 tests, 2 xfailed. |
| 7 | GitLab: Run pipeline with `EVAL_MODEL` = `--fake`, `--v2`, then empty | 36 Gemini calls (empty) | Live Gemini against a fake baseline will differ: accept a real baseline through a merge request. |

Turn on **Pipelines must succeed** in the project before the merge-request exercise. Not run when this was built: the pipeline on a GitLab runner, Gemini, the red-team job, and the optional Promptfoo job shown in section 2.

### Week 11 · Wednesday: AI observability and enterprise QE (starter)

Students copy `week-11/starter/day-3` (and the updated `.gitignore`, which now ignores `logs/`). They write `monitoring/audit.py`, `tests/test_audit.py`, `monitoring/dashboard.py`, `monitoring/review.py` and `tests/test_monitoring.py`. `data/review_verdicts.csv` is provided; `tools/tracing_langsmith.py` and `tools/tracing_phoenix.py` are optional. Sections 4 and 5 were swapped (audit trails before dashboards), because the dashboard reads the audit log.

| Step | Command | Live calls | What to point out |
|---|---|---|---|
| 3 | `python day3.py traffic --fake` | 6 (`--sessions 2`, the live maximum) | 111 records; one JSON line holds everything needed to explain a reply. |
| 4 | `python -m pytest tests/test_audit.py` | 0 | The audit trail is a feature: one record per reply, no personal data, blocks logged. |
| 5 | `python day3.py dashboard` | 0 | Rates and versions, not just latency. Fake-model latency is meaningless. |
| 6 | `python day3.py review`, then `feedback` | 0 | 13 queued: 9 blocked, 4 random. The random sample finds G-005 again; the fix is to tighten G-005, not duplicate it. |
| 7 | `python -m pytest tests` | 0 | 79 tests, 2 xfailed. |

Not run when this was built: LangSmith, Phoenix (packages not installed), live Claude Code, Windows.

### Week 11: the older reference

[`examples/week-11/`](examples/week-11/) (fairness, regression, CI gate, observability scripts on the reference ShopBot) is kept but no longer used by the lessons: all three Week 11 days use `week-11/starter/`.

---

## 4. What to tell the class

- **The fake proves the pipeline, not the model.** A green fake run means your parsing, validation, routing and reports work. Only a live run shows how a real model behaves.
- **Live runs use your Claude Code plan.** Start with one story or one row. Use `--fake` for repeats.
- **Expect different results between runs.** Claude Code has no temperature setting, so `temperature=0.0` is ignored in live mode. That is real non-determinism: use it in W8 D1 and W10 D1.
- **A live FAIL is the lesson working.** When validation rejects a real model's reply, that is exactly what the agent pattern is for. Look at the raw reply in `runs/` or `reports/`.
- **Claude Code has no embeddings.** The W10 D2 similarity check uses `bag_of_words_embed` offline. A real embedding model needs its own provider.
- **Some tools call a provider directly.** Ragas LLM metrics and Promptfoo model-graded or red-team runs need that provider's API key. They don't go through Claude Code.
- **The model has no tools.** It cannot read or change files on your machine. It only receives the prompt the code builds.

---

## 5. Troubleshooting

| Message or symptom | Cause | Fix |
|---|---|---|
| `Claude Code (the \`claude\` command) was not found on PATH` | Not installed, or the terminal was opened before installing | Install Claude Code, open a **new** terminal, run `claude --version`. Or set `CLAUDE_BIN` to its full path. |
| `Claude Code returned an error: ...` mentioning login or authentication | Not signed in | Run `claude` once and sign in, then `python scripts/check_llm.py`. |
| `Claude Code returned an error: ...` mentioning a usage or rate limit | The plan's limit was reached | Wait, or continue with `--fake`. |
| `did not reply within 180 seconds` | Slow network or a long prompt | Retry, or raise `CLAUDE_TIMEOUT`. |
| `failed (exit code 1): error: unknown option ...` | An old Claude Code version | Run `claude update`. |
| Week 9 run exits with code `2` | The model was still unreachable after retries | Same fixes as the first three rows. |
| `ModuleNotFoundError: No module named 'agents'` | The command was run from the wrong folder | `cd` into the example folder and use `python -m pytest`, not bare `pytest`. |
| `FAIL ...` lines in a live run | The model broke the output contract | Not a setup problem: this is validation doing its job. Discuss it. |
| Students get different results from each other | Non-determinism | Expected. Compare the runs. |

---

## 6. CI pipelines

Week 9's student pipeline ([`week-09/starter/solutions/day-4/.gitlab-ci.yml`](week-09/starter/solutions/day-4/.gitlab-ci.yml)) uses **Gemini** (`LLM_PROVIDER: gemini`) with each student's masked **`GEMINI_API_KEY`**: no Anthropic key needed. The older reference pipelines ([Week 9 qa-chain](examples/week-09/qa-chain/.gitlab-ci.yml), [Week 11](examples/week-11/ci/.gitlab-ci.yml)) install Claude Code and set `CLAUDE_BARE: "1"`, which needs a masked **`ANTHROPIC_API_KEY`**. All pipelines' YAML was parsed. None was run on a GitLab runner.

---

## 7. What was verified, and what was not

| Verified offline | Not run |
|---|---|
| All unit tests (`shared`: 6, Week 8: 10, Week 9 reference chain: 32, Week 9 starter: Monday 9, Tuesday 17, Wednesday 24, Thursday 30, QA Shop 36, ShopBot: 33 + 2 expected failures) | Any live Claude Code reply: do a dry run before class |
| Every `--fake` command above prints the output shown in the lessons | Tests generated by a live model; real API tests, Locust against a live model |
| W9 Tuesday's browser tests in real headless Chromium (Playwright 1.63) against the QA Shop: 16 pass with `--no-bugs`; with bugs, exactly bugs 1 and 2 fail | `pytest-playwright` itself: a small stand-in supplied the `page` fixture and `--base-url`. `--headed` was not tried |
| The real `claude` command accepts the exact flags `call_llm` uses (it reached the sign-in check) | The CI pipelines on a GitLab runner; a real Gemini call (the Gemini branch was tested with a mocked HTTP layer) |
| Lesson code blocks match the example files | `responses` and `pytest-playwright` were not installed where this was checked (their pins came from published release lists); nothing was run on Windows |
