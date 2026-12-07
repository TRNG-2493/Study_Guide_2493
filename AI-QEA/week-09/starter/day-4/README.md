# Week 9 · Thursday: Multi-Agent CI/CD

Your folder for [Thursday's lesson](../../day-4-multi-agent-ci-cd.md). Run every command from inside this folder (`day-4`), with your virtual environment active.

```text
python check_progress.py          which steps are done, and the next one
python run_pipeline.py --fake     the whole pipeline on your laptop (after Step 6)
python -m pytest tests/unit       your unit tests (Step 7)
```

**Today in one sentence:** the whole week's chain becomes a **pipeline** with four stages (validate → generate → test → report) that decides what to regenerate from what changed, reports what happened with exit codes, and runs the same way on your laptop (`run_pipeline.py`) and in GitLab (`.gitlab-ci.yml`).

| You write (TODO now) | Step | Section |
|---|---|---|
| [`pipeline/changes.py`](#pipeline-the-code-you-write-today) | 3 | 2. Run agents only when something changed |
| [`pipeline/generate.py`](#pipeline-the-code-you-write-today) | 4 | 4. Pipeline error handling |
| [`pipeline/consolidate.py`](#pipeline-the-code-you-write-today) | 5 | 5. Consolidated validation results |
| [`pipeline/report.py`](#pipeline-the-code-you-write-today) | 6 | 6. Agent-generated reporting |
| [`tests/unit/test_pipeline.py`](#tests) | 7 | 6. Agent-generated reporting |
| [`.gitlab-ci.yml`](#gitlab-ciyml-the-same-stages-on-gitlab) | 8 | 7. Run it on GitLab |

---

## How it fits together

**`python run_pipeline.py --fake`**: the four stages, each a separate process, exactly like the GitLab jobs:

```text
run_pipeline.py
 1 validate  agent-unit-tests   pytest tests/unit → reports/unit.xml
             failed? → stop: no model calls with broken code
 2 generate  generate-tests     python -m pipeline.generate --fake
             ├─ pipeline/changes.py  plan_for_this_run()        what changed? → which stories, and the API plan?
             ├─ for each story: generate_story()                Monday's analyze/design + Tuesday's data or script agent
             ├─ generate_api_plan()                             Wednesday's API agent, from the shop's /api/spec
             └─ reports/agent_run.json + exit code              0 ok · 2 model unreachable (stop) · 3 an agent stayed invalid (allowed)
 3 test      pipeline/shop.py running_shop()                    a QA Shop: the test environment
             ui-tests    pytest tests/ui tests/generated → reports/ui.xml
             api-tests   pytest tests/api               → reports/api.xml
 4 report    (always runs, even after failures)
             qa-report   python -m pipeline.consolidate  every *.xml + agent_run.json → reports/summary.json
                         python -m pipeline.report       summary.json → reports/summary.md (table by code, narrative by model)
 result      from exit codes only, never from the model
```

**What `pipeline/changes.py` decides** (try `python -m pipeline.changes --demo`):

| Changed in the merge request | What runs | Why |
|---|---|---|
| Only `README.md` (or app code) | Nothing is regenerated | No story or agent changed |
| `data/jira_export.csv` | Only the stories whose rows changed | `changed_stories()` compares old and new CSV rows |
| `data/api.json` | The API plan | The API story changed |
| Anything in `agents/`, or `data/pages.json` | **Every** story and the API plan | A prompt or context change can affect every output: a regression run |
| Not a merge request (your laptop, "Run pipeline") | Everything | There's no diff to compare |

---

## File guide

### pipeline/: the code you write today

| File | What it does | Key functions | Called by |
|---|---|---|---|
| `changes.py` (Step 3) | Decides what the generate job runs, from the files a merge request changed. | `plan_for_this_run()` → `{"stories", "api", "why"}`: in GitLab it reads `CI_MERGE_REQUEST_DIFF_BASE_SHA`; anywhere else it runs everything. `what_to_run(changed, old_csv, new_csv)`: the rules in the table above. `changed_stories()`, `changed_files()` (`git diff`), `old_version()` (`git show`), `inside()` | `generate.py`; `--demo` |
| `generate.py` (Step 4) | **The generate job.** Runs Tuesday's and Wednesday's agents on what `changes.py` picked, records each story's outcome, and ends with an exit code CI can act on. One bad story never stops the others. | `run(llm)` → exit code; `generate_story(story, llm, pages)`; `generate_api_plan(llm)`; `wrap(module, llm)` (handoff + retries, as Monday); exit codes `EXIT_OK` 0, `EXIT_MODEL_UNREACHABLE` 2, `EXIT_AGENT_INVALID` 3 | `run_pipeline.py`; the `generate-tests` job |
| `consolidate.py` (Step 5) | Merges every JUnit XML report and `agent_run.json` into one summary. Plain code, no model. | `summarize(reports)` → `{"tests": {report: {passed, failed, skipped}}, "failures": [...], "agents": {status: [ids]}}` | `run_pipeline.py`; the `qa-report` job |
| `report.py` (Step 6) | Writes the QA summary. **Code computes every number**; the model may only narrate them, and its text is published only if it names every failing test. | `build_report(summary, llm)`; `table(summary)` (the facts, by code); `narrative_problems(text, summary)` (the check on the model); `SYSTEM` (the narrator's instructions) | `run_pipeline.py`; the `qa-report` job |
| `shop.py` (provided) | The QA Shop as the pipeline's test environment. | `running_shop(bugs)`: a quiet shop on a free port for a `with` block (your laptop); `wait_for(url)`: waits for `/api/health` (GitLab starts the shop with `&`) | `run_pipeline.py`, `generate.py`; the test jobs in GitLab |
| `__init__.py` | Empty: makes `pipeline` a package (so `python -m pipeline.generate` works). | | |

**How an error becomes an exit code** (`generate.py` `run()`):

| What went wrong | Recorded as | Exit code | What the pipeline does |
|---|---|---|---|
| Nothing | `ready` / `needs_review` / `blocked` | 0 | Continues |
| Bad input (`ValueError`, e.g. SHOP-21 with no criteria) | `rejected` | 0 | Continues: not the model's fault, and retrying can't fix it |
| A reply stayed invalid after retries (`AgentOutputError`) | `failed` | 3 | Continues: GitLab allows exit code 3 ("allowed to fail"); the report lists the story |
| The model stayed unreachable (`LLMError`) | `failed` | 2 | **Stops**: every later story would fail the same way |

### .gitlab-ci.yml: the same stages on GitLab

Step 8. Four stages, one job per command in `run_pipeline.py`:

| Job | Stage | Runs | Notes |
|---|---|---|---|
| `agent-unit-tests` | validate | `pytest tests/unit` | Every pipeline |
| `generate-tests` | generate | `python -m pipeline.generate` | Only when stories or agents changed (`rules: changes:`), or from "Run pipeline". Retries on runner failures only. `allow_failure: exit_codes: 3` |
| `ui-tests`, `api-tests` | test | Start the shop in the background, `pipeline.shop --wait`, then pytest | `needs` the unit tests, and the generated files if `generate-tests` ran |
| `qa-report` | report | `pipeline.consolidate`, `pipeline.report` | `when: always`; the summary is exposed on the merge request |

`LLM_PROVIDER: gemini` makes `call_llm()` use Gemini on the runner (see [`shared/README.md`](../shared/README.md#llmpy-the-model-call)); the key is the masked variable `GEMINI_API_KEY`. `SHOP_BUGS` is `"on"`; set it to `off` in the "Run pipeline" form to test the fixed shop. Every job starts with `cd day-4`, because your repository holds the whole `week-09` folder.

### tests/

| File | What it tests | Needs |
|---|---|---|
| `unit/test_pipeline.py` (Step 7) | `what_to_run()` (only changed stories; an agent change reruns everything; an app-only change generates nothing), `summarize()` on the sample reports, and `build_report()` with a fake narrator: a narrative that skips a failure isn't published; one that names every failure is published and labelled as AI-written. | Nothing: no git, no model, no shop |
| `unit/fixtures/sample_reports/` (provided) | A small `ui.xml`, `api.xml` and `agent_run.json`, for the consolidation test. | |
| `unit/test_chain.py`, `unit/test_agents.py`, `unit/test_api.py`, `ui/`, `api/`, `generated/` | Monday to Wednesday's tests. | |

### Provided helpers

| File | What it does |
|---|---|
| `run_pipeline.py` | The four stages on your laptop, each as a separate process with the same command as its GitLab job. Stops or carries on the way GitLab would. Options: `--fake`, `--no-bugs` (test the fixed shop), `--skip-generate` (reuse the files already in `generated/`). |
| `requirements.txt` | The packages the GitLab jobs install (the same as 00-setup). |
| `day2.py`, `day3.py` | Tuesday's and Wednesday's runners, still working. |
| `conftest.py`, `pytest.ini`, `check_progress.py`, `starter_path.py` | As on Tuesday. |
| Everything else | Finished: `chain/`, all six agents, `api/`. See [Monday](../day-1/README.md#file-guide), [Tuesday](../day-2/README.md#file-guide) and [Wednesday](../day-3/README.md#file-guide). |

Outputs (empty now): `reports/` (`unit.xml`, `agent_run.json`, `ui.xml`, `api.xml`, `summary.json`, `summary.md`), `generated/`, `tests/generated/`.

The finished folder is [`../solutions/day-4/`](../solutions/day-4/).
