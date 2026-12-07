# Week 9 Starter Files

These folders hold the ready-made files for the Week 9 handouts: one folder for each lecture. Every agent gets its answer through one shared file, `ai.py`, and students write at most two short files per lecture.

> Every lecture folder is **complete on its own**: it holds the finished code from the lectures before it, so a student who missed a lecture can still start the next one.

## How to use

1. **Before each lecture:** copy that lecture's whole starter folder into `week09`, **keeping its name** (for example `week09/01-building-agent-chains`), and open it in VS Code.
2. **Every lecture folder is complete on its own.** It holds everything the lecture needs: the finished Week 8 agent, the finished code from earlier lectures (as the starting point), and the new ready-made files. Nothing from one lecture can break the next, and a student who missed a lecture can still start the next one.
3. **Once, before Lecture 01:** each student installs **Claude Code** and signs in with their own Claude Pro account (see handout `00-setup.md`). Keep Claude open in the browser too, as a backup.

## Where each agent's answer comes from

`call_ai()` in `ai.py` looks for a reply in this order:

| # | Source | When |
|---|---|---|
| 1 | `saved_replies/<agent>/<story>.txt` | **Offline mode** is on (`AI_OFFLINE` is set). Instant and free, and it matches the handout checkpoints exactly |
| 2 | `replies/<agent>/<story>.txt` | A reply has already been saved (by Claude Code mode, API mode, or a student pasting) |
| 3 | Claude Code (`claude -p`) | **Claude Code mode** is on (`AI_CLAUDE_CODE` is set). Uses the student's own Claude login, Sonnet, no tools; the main way to run agents this week |
| 4 | Claude, called with an API key | `ANTHROPIC_API_KEY` is set (**API mode**, shown at the end of the week; needs `pip install anthropic` and API credit) |
| 5 | None yet | The prompt is saved in `prompts/<agent>/<story>.txt` and the story shows **WAITING** (**copy-paste mode**, the backup) |

Turning the modes on and off:

| Mode | PowerShell (Windows) | Git Bash / macOS / Linux |
|---|---|---|
| Claude Code on / off | `$env:AI_CLAUDE_CODE = "1"` / `Remove-Item Env:AI_CLAUDE_CODE` | `export AI_CLAUDE_CODE=1` / `unset AI_CLAUDE_CODE` |
| Offline on / off | `$env:AI_OFFLINE = "1"` / `Remove-Item Env:AI_OFFLINE` | `export AI_OFFLINE=1` / `unset AI_OFFLINE` |

**Cost:** Claude Code, copy-paste and offline modes cost nothing beyond each student's own Claude subscription. Claude Code mode counts toward that subscription's usage limits; one Lecture 01 run is about 9 small calls (5–15 seconds each). `ai.py` removes `ANTHROPIC_API_KEY` before starting Claude Code, so Claude Code mode can't bill an API key by accident. Only API mode is billed (pay-as-you-go API credit, separate from a Claude Pro subscription).

**Note for instructors:** Anthropic's consumer terms restrict scripted access to a subscription except through API keys. Each student uses only their own account, but check that you're comfortable with scripted use before relying on Claude Code mode; copy-paste mode is the fully manual alternative.

## Sequence

| # | Lecture | Starter folder | Copy before | You write in class |
|---|---|---|---|---|
| 01 | Building Agent Chains | `01-building-agent-chains/` | Monday, Lecture 1 | YOUR PART blocks in `chain.py`, `ingest.py` |
| 02 | Making Chains Reliable | `02-making-chains-reliable/` | Monday, Lecture 2 | YOUR PART blocks in `chain.py`, `retry.py`, `test_chain.py` |
| 03 | From Requirements to Test Cases | `03-from-requirements-to-test-cases/` | Tuesday, Lecture 1 | YOUR PART blocks in `requirements.py`, `coverage.py` |
| 04 | From Test Cases to Executable Tests | `04-from-test-cases-to-executable-tests/` | Tuesday, Lecture 2 | YOUR PART blocks in `plan_data.py`, `make_tests.py` |
| 05 | Building an API Testing Agent | `05-building-an-api-testing-agent/` | Wednesday, Lecture 1 | YOUR PART blocks in `api_run.py`, `api_plan.py` |
| 06 | Deeper Validation | `06-deeper-validation/` | Wednesday, Lecture 2 | YOUR PART blocks in `api_run.py`, `verify_contracts.py`, `api_plan.py` |
| 07 | Running Agents in the Pipeline | `07-running-agents-in-the-pipeline/` | Thursday, Lecture 1 | YOUR PART blocks in `ci_chain.py`, `tests/test_api.py` (`.gitlab-ci.yml` is ready-made) |
| 08 | Pipeline Resilience and Results | `08-pipeline-resilience-and-results/` | Thursday, Lecture 2 | YOUR PART blocks in `ci/practice.yml`, `consolidate.py`, `report_agent.py` (`.gitlab-ci.yml` is ready-made) |

## What's in `01-building-agent-chains/`

Each lecture folder from 01 on has its own `README.md` for students (what every file is for), and `handout/solutions/<lecture>/` holds the finished files with a README on what the lecture achieved.

| File | Kind | Used in |
|---|---|---|
| `chain.py` | Ready-made chain with four **YOUR PART** blocks: gate 2 rules P2/P3 (Topic 1), `HANDOFF_FIELDS` (Topic 3), the route (Topic 4) | All topics |
| `ingest.py` | Ready-made ingestion with one **YOUR PART** block: the three rules in `problem_with()` | Topic 2 |
| `ai.py` | Ready-made: `call_ai()` gets each agent's reply (Claude Code, saved, pasted or API) or saves the prompt to paste; `read_json()` reads the JSON in a reply. Used all week | All topics |
| `check_reply.py`, `instructions_v1.1.md`, `examples.txt`, `input_template.txt`, `stories/` | The finished Week 8 TestCaseDesigner (identical to the Week 8 handouts) | All topics |
| `agents.py` | Ready-made: loads both agents' instructions; `designer_input()` (the Week 8 template code) and `save()` | All topics |
| `prioritiser.md` | TestPrioritiser's instructions (rules P1–P3) | Topic 1 |
| `inbox/stories.csv` | Sample data: this sprint's tracker export, with three bad rows on purpose | Topic 2 |
| `saved_replies/designer/*.txt`, `saved_replies/prioritiser/*.txt` | Saved replies for offline mode (US-205, 311, 312, 313, 315) | All topics |
| `README.md` | For students: what each file is for | — |

Students write about 16 lines in the YOUR PART blocks (`solutions/01-building-agent-chains/` has the answers).

## What's in `02-making-chains-reliable/`

Everything from `01-building-agent-chains/` (with the Lecture 01 YOUR PART blocks filled in), plus:

| File | Kind | Used in |
|---|---|---|
| `chain.py` | The finished Lecture 01 chain plus `run_story()`, with **YOUR PART** blocks: catch `RuntimeError`/`ValueError` → ERROR (Topic 1); call both agents through `ask_json()` (Topic 2) | Topics 1, 2 |
| `retry.py` | Ready-made `ask()` (retry, backoff, cap) and `ask_json()` (re-ask once), with one **YOUR PART**: `REASK_NOTE` | Topic 2 |
| `test_chain.py` | Ready-made fixture, `run_all()` and two tests, with **YOUR PART** blocks: `REVIEWED_RUN`, `REVIEWED_TROUBLE_RUN`, and the test "a WAITING_FOR_PO story never reaches the prioritiser" | Topic 3 |
| `stories/US-315.json` | The story ingested in Lecture 01 | All topics |
| `ai.py` | Same as Lecture 01, plus practice failures: `AI_OFFLINE=trouble` reads `saved_replies_trouble/` first; a file starting `!FAIL` pretends the call failed (`!FAIL_ONCE` fails only the first time) | All topics |
| `saved_replies_trouble/` | Practice failures: US-205 prioritiser reply cut off; US-312 designer times out once; US-313 designer hits the usage limit every time | All topics |
| `saved_replies/prioritiser/US-205-retry.txt` | The good answer to the re-ask for US-205 | Topic 2 |

Topic 3 needs pytest (`pip install pytest`). From Lecture 03 on, every folder holds the finished Lecture 02 `chain.py`, `retry.py`, `test_chain.py` and `ingest.py` (`solutions/02-making-chains-reliable/`).

## What's in `03-from-requirements-to-test-cases/`

Everything from `02-making-chains-reliable/`, plus:

| File | Kind | Used in |
|---|---|---|
| `chain.py`, `retry.py`, `test_chain.py` | The finished Lecture 02 code | All topics |
| `requirements.py` | Ready-made analyst + enhancer steps (`python requirements.py analyse` runs the analyst only), with **YOUR PART**: rules A1–A3 (Topic 1) and E3 (Topic 2) | Topics 1 and 2 |
| `coverage.py` | Ready-made design step, with **YOUR PART**: how each AC is covered | Topic 3 |
| `analyst.md` | RequirementsAnalyst's instructions (rules A1–A5) | Topic 1 |
| `enhancer.md` | RequirementsEnhancer's instructions (rules E1–E4) | Topic 2 |
| `po_answers.json` | The product owner's answers for US-205 (AC4) and US-311 (AC1) | Topic 2 |
| `agents.py` | Also loads `ANALYST` and `ENHANCER`; adds `numbers_in(text)` | Topics 1 and 2 |
| `saved_replies/analyst/`, `saved_replies/enhancer/` | Saved replies for the two new agents | Topics 1 and 2 |
| `saved_replies/designer/US-205-v2.txt`, `US-311-v2.txt` | Saved designs for the improved stories | Topic 3 |
| `saved_replies_trouble/enhancer/US-311.txt` | An enhancer reply that invents "10,000 products" (instructor demo) | Topic 2 |

Students fill in about 10 lines in the YOUR PART blocks.

## What's in `04-from-test-cases-to-executable-tests/`

Everything from `03-from-requirements-to-test-cases/`, plus:

| File | Kind | Used in |
|---|---|---|
| `requirements.py`, `coverage.py`, `stories_v2/` | The finished Lecture 03 code and its improved stories | — |
| `plan_data.py` | Ready-made data step, with **YOUR PART**: the discount rule (the oracle) | Topic 1 |
| `make_tests.py` | Ready-made script step and test-file writer, with **YOUR PART**: rules PW3, PW5 (Topic 2) and the traceability comment (Topic 3) | Topics 2 and 3 |
| `designs/US-205-v2.json` | US-205's v2 design (five test cases), made by `coverage.py`. Kept outside `runs/`, because `test_chain.py` clears `runs/` | All topics |
| `shop/cart.html` | The demo shop's cart page (opens from disk; `?subtotal=50.00` sets the subtotal) | Topics 2 and 3 |
| `tests/conftest.py` | The `shop_url` fixture | Topic 3 |
| `locators.json` | The locator map | Topic 2 |
| `data_planner.md` | TestDataPlanner's instructions (rules D1–D5) | Topic 1 |
| `script_writer.md` | ScriptWriter's instructions (rules PW1–PW6) | Topic 2 |
| `agents.py` | Also loads `DATA_PLANNER`, `SCRIPT_WRITER`, `LOCATORS`; adds `python_code(reply)` | Topics 1 and 2 |
| `saved_replies/data_planner/`, `saved_replies/script_writer/` | Saved replies for the two new agents | Topics 1 and 2 |
| `saved_replies_trouble/data_planner/`, `saved_replies_trouble/script_writer/` | A wrong total (D4) and a bad script (PW3, PW5), for the demos | Topics 1 and 2 |

Students fill in about 8 lines in the YOUR PART blocks. Needs pytest-playwright and Chromium (`pip install pytest-playwright`, `playwright install chromium`).

## What's in `05-building-an-api-testing-agent/`

Everything from `04-from-test-cases-to-executable-tests/`, plus:

| File | Kind | Used in |
|---|---|---|
| `plan_data.py`, `make_tests.py`, `tests/test_us_205.py` | The finished Lecture 04 code and its generated tests | — |
| `designs/US-205-v2-data.json` | US-205's test data from Lecture 04 | Topic 3 |
| `api_spec.md` | The Coupon API's specification | All topics |
| `mock_api.py` | The mock Coupon API: `start_mock(bug)` runs it on a free local port; bug modes `no_discount`, `second_coupon_allowed` (via `MOCK_BUG`) | Topics 1, 2, 4 |
| `try_mock.py` | Three example requests to the mock (honours `MOCK_BUG`) | Topics 1, 2 |
| `api_run.py` | Ready-made executor (`python api_run.py [plan file]`), with **YOUR PART**: the `ALLOWED` safety check (Topic 2) and RS1/RS2 (Topic 4) | Topics 2 and 4 |
| `api_plan.py` | Ready-made planner step, with **YOUR PART**: rules RQ2 and RQ4 | Topic 3 |
| `plans/sample.json` | A hand-written request plan for TC-205-01 | Topic 2 |
| `api_planner.md` | ApiPlanner's instructions (rules RQ1–RQ5) | Topic 3 |
| `agents.py` | Also loads `API_PLANNER` (instructions plus the API spec) | Topic 3 |
| `saved_replies/api_planner/`, `saved_replies_trouble/api_planner/` | A good plan, and a bad one for the demo | Topic 3 |

Students fill in about 12 lines in the YOUR PART blocks. Needs `requests` (`pip install requests`).

## What's in `06-deeper-validation/`

Everything from `05-building-an-api-testing-agent/`, plus:

| File | Kind | Used in |
|---|---|---|
| `api_run.py` | Lecture 05's code plus the ready-made schema check (RS3), reading the plan from `designs/`, with **YOUR PART**: which schema to use | Topic 1 |
| `verify_contracts.py` | Ready-made contract runner, with **YOUR PART**: CT2's missing-field check | Topic 2 |
| `api_plan.py` | Lecture 05's code plus ready-made `rule_total` and `check_expectations`, with **YOUR PART**: AO1 and AO3 | Topic 3 |
| `designs/US-205-v2-api-plan.json` | The checked API plan from Lecture 05 | Topic 1 |
| `schemas/cart.json`, `schemas/error.json` | JSON Schemas (draft 7) for a cart and an error body | Topic 1 |
| `contracts/checkout-ui.json`, `contracts/email-receipt.json` | Two consumers' contracts | Topic 2 |
| `mock_api.py` | Adds bug modes `missing_coupon` and `total_as_number` | Topics 1 and 2 |
| `saved_replies_trouble/api_planner/US-205-v2.txt` | A plan "copied from a buggy API": passes RQ1–RQ4, fails AO1–AO3 | Topic 3 |

Students fill in about 12 lines in the YOUR PART blocks. Needs `jsonschema` (`pip install jsonschema`).

## What's in `07-running-agents-in-the-pipeline/`

Everything from `06-deeper-validation/`, plus:

| File | Kind | Used in |
|---|---|---|
| `api_run.py`, `api_plan.py`, `verify_contracts.py` | The finished Lecture 06 code | Topic 3 |
| `ci_chain.py` | Ready-made chain job, with **YOUR PART**: `FAILING_STATES` (Topic 1) and `AGENT_FILES` (Topic 2) | Topics 1 and 2 |
| `.gitlab-ci.yml` | Ready-made pipeline: `agent-chain` (stage `agents`), `ui-tests` and `api-tests` (stage `test`) | All topics |
| `tests/test_api.py` | Ready-made fixture and parametrize, with **YOUR PART**: the test body | Topic 3 |
| `ci_local.py` | A **local practice stand-in** for a GitLab runner: reads `.gitlab-ci.yml` and runs its jobs stage by stage (stages, variables, `rules: changes` via `CHANGED_FILES`, retry, allow_failure, timeout). Skips `pip install`, `playwright install` and `export` lines. Not GitLab | All topics |

Students fill in about 5 lines in the YOUR PART blocks. Needs PyYAML for `ci_local.py` (`pip install pyyaml`). In this course the pipeline runs in offline mode (`AI_OFFLINE: "1"`), because CI can't use a student's Claude login.

## What's in `08-pipeline-resilience-and-results/`

Everything from `07-running-agents-in-the-pipeline/`, plus:

| File | Kind | Used in |
|---|---|---|
| `ci_chain.py`, `tests/test_api.py` | The finished Lecture 07 code | All topics |
| `ci/practice.yml` | A practice pipeline with a flaky job and an unimportant check: `python ci_local.py ci/practice.yml`. **YOUR PART**: a `retry` and an `allow_failure` | Topic 1 |
| `.gitlab-ci.yml` | Ready-made full pipeline: Lecture 07's jobs with timeouts and retries, plus `quality-gate` and `team-report` | All topics |
| `consolidate.py` | Ready-made quality gate, with **YOUR PART**: QG2 and QG3 | Topic 2 |
| `report_agent.py` | Ready-made report step and fallback, with **YOUR PART**: RP3 | Topic 3 |
| `ci/flaky_download.py` | Fails its first attempt, then succeeds within a minute (a network hiccup) | Topic 1 |
| `ci/spell_check.py` | Always finds two typos (a check that shouldn't block a release) | Topic 1 |
| `ci_local.py` | The same runner as Lecture 07. Today's topics also use its `when: always`, job `variables`, and a pipeline file name as an argument | All topics |
| `reporter.md` | ReportWriter's instructions (rules REP1–REP4) | Topic 3 |
| `agents.py` | Also loads `REPORTER` | Topic 3 |
| `saved_replies/reporter/pipeline.txt`, `saved_replies_trouble/reporter/pipeline.txt` | A good report for a GO run, and one that invents "98%" | Topic 3 |

Students fill in about 8 lines in the YOUR PART blocks. Topic 3 ends with an optional instructor demo of **API mode** (`ANTHROPIC_API_KEY`, billed separately from Claude Pro; in GitLab a masked, protected CI/CD variable).

## About the saved replies

The replies in `saved_replies/` were written for teaching: they pass every check, so offline runs match the handout's checkpoints exactly. Some exercises ask you to edit a saved reply to break something on purpose: **back it up first**, and if you lose the original, copy it again from this starter folder.

## If something goes wrong

| Problem | What to do |
|---|---|
| `RuntimeError: Claude Code not found` | Install Claude Code and open a new terminal (handout `00-setup.md`) |
| Every story says WAITING | Claude Code mode is off: `$env:AI_CLAUDE_CODE = "1"` |
| `ModuleNotFoundError: No module named 'check_reply'` | The terminal isn't inside the lecture folder, or the starter folder wasn't fully copied |
| `FileNotFoundError: ... saved_replies/...` | A saved reply is missing or was renamed; copy it again from the starter folder |
| Output doesn't match a checkpoint after an exercise | A saved reply is still edited; restore it from your backup or from the starter folder |
