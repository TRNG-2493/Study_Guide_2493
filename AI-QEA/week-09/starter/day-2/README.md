# Week 9 · Tuesday: Test Design & Automation Agents

Your folder for [Tuesday's lesson](../../day-2-test-design-and-automation-agents.md). Run every command from inside this folder (`day-2`), with your virtual environment active.

```text
python check_progress.py        which steps are done, and the next one
python day2.py <command>        the "Run it" checkpoints in the lesson
python day2.py test-shop        your browser tests against the QA Shop (Section 6)
python -m pytest tests/unit     your unit tests (Step 11)
```

**Today in one sentence:** Monday's chain gets three more agents (enhance a vague story, generate test data, write a Playwright script), and `chain/mapping.py` turns their checked output into files that pytest runs against the QA Shop.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`agents/requirements_enhancement/instructions.md`](#agents-five-now-three-of-them-yours) | 3 | 2. Requirements enhancement agent |
| [`agents/requirements_enhancement/agent.py`](#agents-five-now-three-of-them-yours) | 4 | 2. Requirements enhancement agent |
| [`agents/test_data/instructions.md`](#agents-five-now-three-of-them-yours) | 5 | 4. Test data generation agent |
| [`agents/test_data/agent.py`](#agents-five-now-three-of-them-yours) | 6 | 4. Test data generation agent |
| [`agents/playwright_script/instructions.md`](#agents-five-now-three-of-them-yours) | 7 | 5. Playwright script generation agent |
| [`agents/playwright_script/agent.py`](#agents-five-now-three-of-them-yours) | 8 | 5. Playwright script generation agent |
| [`chain/mapping.py`](#chain-mondays-chain-plus-mappingpy) | 9 | 6. Mapping to executable tests |
| [`tests/ui/test_quantity.py`](#tests) | 10 | 6. Mapping to executable tests |
| [`tests/unit/test_agents.py`](#tests) | 11 | 6. Mapping to executable tests |

---

## How it fits together

**`python day2.py build --fake`**: every story, from Jira to runnable test files:

```text
day2.py  cmd_build()
  ├─ chain/ingest.py   load_stories()                  the five Jira stories (Monday)
  ├─ chain/agents.py   make_agents(fake_llm)           analyze(), design() with handoffs and retries (Monday)
  └─ for each story:
       ├─ approved in data/approved/?  yes → skip analysis (a person already approved it)
       │                               no  → analyze(story); "needs_clarification"? → blocked, next story
       ├─ design(story_for(id))         test cases, each with a ui or api layer
       └─ data/pages.json says what to automate for this story:
            "data"   → test_data agent   → chain/mapping.py save_test_data()       → generated/quantity.data.json
            "script" → playwright_script agent (ui cases only)
                                         → chain/mapping.py write_generated_test() → tests/generated/test_shop_12.py
            nothing  → test cases only
```

Each new agent is called the same way as Monday's: `day2.py agent()` checks the handoff against the agent's input schema, then `call_with_retry()` runs it, then `run_agent()` in [`shared/agent_base.py`](../shared/README.md#agent_basepy-the-agent-pipeline) does the pipeline.

**`python day2.py enhance SHOP-9 --fake`**: a vague story, with a person in the loop:

```text
cmd_enhance()
  ├─ requirements_analysis agent      finds the vague words ("fast", "easily")
  ├─ requirements_enhancement agent   rewrites the criteria; each says which original it came from
  ├─ prints old and new criteria, assumptions, changes
  └─ asks you: approve? [y/N]
       y → approved_story() → data/approved/SHOP-9.json   build and design use this from now on
       n → nothing saved: the story stays blocked
```

**`python day2.py test-shop`**: run the tests:

```text
cmd_test_shop()
  ├─ shared/shop_app/server.py  make_server(free port, bugs=on, quiet=True), in a background thread
  ├─ pytest tests/ui tests/generated --base-url http://127.0.0.1:<port>
  │    └─ conftest.py  fresh_shop()   POST /api/reset before every browser test
  │         ├─ tests/ui/test_quantity.py          your test, one run per record in generated/quantity.data.json
  │         └─ tests/generated/test_shop_*.py      the scripts the agent wrote
  └─ stops the shop; exits with pytest's exit code
```

Failures here are good news: they're the planted bugs. `--no-bugs` runs the same tests against a fixed shop, to tell a real bug from a wrong test.

---

## File guide

### agents/: five now, three of them yours

Every agent has the same five files (Monday's README explains them: [agent folders](../day-1/README.md#agents-the-two-agents-provided-finished)). New today:

| Agent | What it does | Key functions in `agent.py` | Its check (`rules`) |
|---|---|---|---|
| `requirements_enhancement/` (Steps 3–4) | Rewrites a vague story's criteria into testable ones, listing its assumptions and changes. Its output changes what "correct" means, so **a person approves it** before it's used. | `run(data, llm, feedback)`; `render()` adds the analysis issues to the prompt; `approved_story(original, output)` turns approved output into a normal story | `check_enhancement()`: every refined criterion names a real original (`derived_from`), and no original is dropped |
| `test_data/` (Steps 5–6) | Designs test data for a field (boundaries, partitions), each record labelled `accept` or `reject`. | `run()`; `check_record(record, field)` re-checks one label against the field's rules | `rules()`: every label matches the rules (plain code is the oracle), and the four boundary values (min−1, min, max, max+1) are all there |
| `playwright_script/` (Steps 7–8) | Writes a complete pytest + Playwright file for a story's ui test cases. | `run()`; `check_playwright_script(code, expected_ids)`: static analysis with Python's `ast` | It parses, every test case has a `test_<id>…` function, no hard waits (`sleep`, `wait_for_timeout`), no hard-coded URLs |
| `requirements_analysis/`, `test_case_designer/` | Monday's agents, unchanged. You read their files in sections 1 and 3. | | |

### chain/: Monday's chain, plus mapping.py

| File | What it does | Key functions | Called by |
|---|---|---|---|
| `mapping.py` (Step 9) | Turns checked agent output into files pytest can run. Plain code, no model. | `save_test_data(output, name)` → `generated/<name>.data.json` (**pattern A**: data for a hand-written test); `write_generated_test(output)` → `tests/generated/<file_name>` (**pattern B**: a generated test file, written only if it still passes `check_playwright_script()`) | `day2.py build` |
| `ingest.py`, `sequential.py`, `router.py`, `handoff.py`, `batch.py`, `retry.py`, `agents.py`, `invariants.py` | Monday's chain, finished. See [Monday's file guide](../day-1/README.md#chain-the-code-you-write-today). | `load_stories()`, `make_agents()`, `handoff()`, `call_with_retry()` are the ones used today | `day2.py` |

### data/

| File | What it is |
|---|---|
| `jira_export.csv` | Monday's five shop stories. |
| `pages.json` | What the agents know about the QA Shop, per story. `"automation"` decides what `build` makes: `"script"` (SHOP-12, SHOP-7: the page path, labels, buttons, messages and test data the script agent may use) or `"data"` (SHOP-15: the quantity field's type, min and max). Agents only know what's written here: they never see the shop. |
| `approved/` | Empty at first. `day2.py enhance <id>` saves a story here when you approve it; `build` and `design` then use it instead of the Jira version (`story_for()`). |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `ui/test_quantity.py` (Step 10) | **Pattern A.** One hand-written test, run once per record in `generated/quantity.data.json`: types the value in "Quantity", clicks "Update", expects the alert for `reject` and no alert for `accept`. Skips itself if the data file doesn't exist yet. | The shop (`day2.py test-shop`), and `build` run first |
| `generated/test_shop_*.py` | **Pattern B.** Written by the Playwright agent during `build`. Read them before you trust them. | The shop |
| `unit/test_agents.py` (Step 11) | Each new agent's checks, with fake replies: dropped or invented criteria, a wrong label, text as a quantity, missing boundaries, missing tests and hard waits, URLs and syntax errors; and that `mapping.py` writes only checked scripts (in a temporary folder). | Nothing: no model, no browser |
| `unit/test_chain.py` | Monday's tests. | Nothing |
| `unit/fixtures/bad_generated_script.txt` | A deliberately bad script (hard wait, hard-coded URL) for `day2.py check-script`. | — |

### Provided helpers

| File | What it does |
|---|---|
| `day2.py` | One command per checkpoint: `analyze`, `enhance <id>` (with `--yes` to approve without asking), `design <id>`, `check-data`, `data <id>`, `check-script <file>` (`--ids` lists the test case IDs it must cover), `script <id>`, `build`, `test-shop` (`--no-bugs`, `--headed` to watch the browser). Its `agent()` helper wraps any agent like Monday's chain (handoff + retries). |
| `conftest.py` | Finds `shared/`, and `fresh_shop()` resets the shop (`POST /api/reset`) before every browser test, so tests can't affect each other. |
| `pytest.ini` | The shop's default address (`base_url = http://localhost:8000`) for when you run pytest against a shop you started yourself. `test-shop` passes its own address instead. |
| `check_progress.py`, `starter_path.py` | As on Monday: your progress; finding `shared/`. |

Outputs (empty now): `data/approved/` (stories you approve), `generated/` (test data), `tests/generated/` (generated Playwright tests). The `.gitkeep` files only keep the empty folders in Git.

The finished folder is [`../solutions/day-2/`](../solutions/day-2/).
