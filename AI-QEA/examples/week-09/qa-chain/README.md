# Week 9 agent chain

The agents, chain and pipeline from Week 9 as one runnable project. It grows
the Week 8 agent ([`../../week-08/qa-agent/`](../../week-08/qa-agent/)) into a
family of agents. Code shown in the lessons matches these files; the shared
pipeline in `agents/base.py`, the instructions, templates, schemas and tests
are additions, so the lessons stay short.

Run everything from this folder:

```bash
pip install -r requirements.txt
python -m pytest tests/unit                  # offline: fake models, mocked API (32 tests)
python run_chain.py --all --fake             # whole chain offline with the scripted fake_llm
python consolidate.py tests/unit/fixtures/reports   # the W9 D4 example summary
python run_chain.py requirements/SHOP-12-discount.json   # one story, live with Claude Code
python run_chain.py --all                    # every story, live (about 16 model calls: a few minutes)
```

| File | What it is | Lesson |
|---|---|---|
| `data/jira_export.csv`, `chain.py` | Ingestion, sequential and conditional chains, handoffs, error classes, retries with backoff and feedback, end-to-end invariants | D1 |
| `agents/base.py` | The Week 8 pipeline (validate, render, call, parse, validate) shared by every agent, plus retry feedback | W8 D5, D1 §6 |
| `agents/requirements_analysis/` | Reports issues; checks quotes are real and status agrees with the issues | D2 §1 |
| `agents/requirements_enhancement/` | Rewrites criteria; checks `derived_from`. Behind a human gate, so `run_chain.py` does not call it | D2 §2 |
| `agents/test_case_designer/` | The Week 8 agent plus `source_id`, `layer`, and the named-element rule for ui cases | D2 §3 |
| `agents/test_data/` | Boundary and partition data; code re-checks every accept/reject label | D2 §4 |
| `agents/playwright_script/` | Generates a test file; `ast` checks before anything is written | D2 §5–6 |
| `tests/ui/test_quantity.py`, `generated/quantity.data.json` | Pattern A: a human-written test fed by generated data | D2 §6 |
| `agents/api_request/`, `api/executor.py` | Request plan checked against the spec; deterministic executor and response validation | D3 |
| `tests/api/test_api_plans.py` | Runs generated plans against `API_BASE_URL` | D3, D4 |
| `requirements/`, `requirements/reference/` | Stories (one per route: ready, blocked, rejected, UI, data, API) and the fixed reference set | D1, D4 §2 |
| `run_chain.py` | Changed-file detection, routing to automation agents, `reports/agent_run.json`, exit codes 0 / 1 / 2 / 3 | D4 §2, §4 |
| `consolidate.py`, `tests/unit/fixtures/reports/` | Merges JUnit XML and agent results | D4 §6 |
| `.gitlab-ci.yml` | The full D4 pipeline | D4 |
| `fake_llm.py` | Scripted model for `--fake` runs | — |
| `shared/llm.py` | Re-exports `call_llm` (Claude Code) from the repo's [`shared/llm.py`](../../../shared/llm.py) | — |

Expected offline run:

```text
$ python run_chain.py --all --fake
ready         SHOP-12
ready         SHOP-15
rejected      SHOP-21
blocked       SHOP-9
ready         SHOP-30
ready         REF-1
ready         REF-2
```

The run writes `generated/`, `tests/generated/` and `reports/`. In your own
project, commit `generated/` and `tests/generated/` so changes show up in review
(D2 §6). In this example folder, only `generated/quantity.data.json` is kept (it
feeds `tests/ui/test_quantity.py`; it came from `fake_llm`, and the agent's rules
re-checked every label). Delete anything else a fake run writes here: it is fake output.

**What was verified:** `python -m pytest tests/unit` passes (32 tests), `run_chain.py --all --fake`
gives the output above with exit code 0 (3 when an agent's output stays invalid, 2 when the model stays unreachable), and
`consolidate.py` reproduces the D4 example summary. The CI YAML was parsed.
`tests/unit/test_api_executor.py` uses `responses`, which was not installed where this was
checked; it ran against a small stand-in with the same calls.
**Not run:** a live run with Claude Code (do one dry run before class), `tests/ui` and `tests/generated` (need Playwright and a
test environment), `tests/api` against a real API, and the pipeline on a GitLab runner.
A fake model proves the plumbing, not the quality of the generated tests.
