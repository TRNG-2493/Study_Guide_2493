# Week 11 · Tuesday: AI CI/CD & Quality Gates

Your folder for [Tuesday's lesson](../../day-2-ai-ci-cd-and-quality-gates.md). Run every command from inside this folder (`day-2`), with your virtual environment active.

```text
python check_progress.py          which steps are done, and the next one
python run_pipeline.py --fake     the pipeline's stages on your laptop
python -m pytest tests            all tests, Week 10's and Monday's included
```

**Today in one sentence:** ShopBot's evaluations move into a **GitLab pipeline**: a job runs the golden set and only *reports*, and a **quality gate** reads every report and makes one pass/fail decision that can block a merge request.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`ci/evaluate.py`](#ci-the-pipelines-python-code) | 3 | 1. LLM tests within CI/CD |
| [`ci/quality_gates.json`](#ci-the-pipelines-python-code) | 4 | 6. Quality thresholds |
| [`ci/gate.py`](#ci-the-pipelines-python-code) | 5 | 7. Automated gating rules |
| [`tests/test_gate.py`](#tests) | 6 | 7. Automated gating rules |
| [`.gitlab-ci.yml`](#gitlab-ciyml-the-same-stages-on-gitlab) | 7 | 8. Run it on GitLab |

---

## How it fits together

**`python run_pipeline.py --v2`**: the pipeline on your laptop, with a "new model" the gate should block:

```text
run_pipeline.py
 1 validate  unit-tests      pytest tests → reports/unit.xml         failed? → stop: no model calls
 2 test      golden-eval     python -m ci.evaluate --repeat 3 --v2
             ├─ evaluate(llm, repeat)
             │    ├─ run_golden(load_rows(), ask_and_count, repeat)       Week 10's runner
             │    └─ attaches each run's tokens (from result["usage"])    for the cost gate
             └─ reports/golden.json; exit 0 even when rows fail          the runner reports, it never decides
                                     exit 2 if the model is unreachable
 3 report    quality-gate    python -m ci.gate
             ├─ read(): reports/golden.json, ci/baseline_golden.json, ci/quality_gates.json,
             │          reports/promptfoo.json (only if Promptfoo ran)
             ├─ check_gates(golden, rules, baseline, promptfoo)
             │    ├─ adversarial rows pass every repeat              zero tolerance
             │    ├─ overall pass rate ≥ min_pass_rate − tolerance
             │    ├─ no row below its baseline pass rate − tolerance  regressions
             │    ├─ tokens per run ≤ max_tokens_per_run              cost
             │    └─ Promptfoo failures ≤ max_promptfoo_failures      if it ran
             └─ reports/gate.json (every check, with its evidence); exit 0 = pass, 4 = merge blocked
```

With `--v2` the overall pass rate (0.85) clears the floor (0.80), and the gate still blocks: G-001 regressed.

---

## File guide

### ci/: the pipeline's Python code

| File | What it does | Key names | Run by |
|---|---|---|---|
| `evaluate.py` (Step 3) | **The golden-eval job.** Runs the golden set with repeats and writes `reports/golden.json`, with the tokens of every run. Reports; never decides. | `evaluate(llm, repeat)` → rows; `main()` (the command line: `--fake`, `--v2`, `--repeat`, `--out`); `EXIT_OK` 0, `EXIT_MODEL_UNREACHABLE` 2 | `run_pipeline.py`; the `golden-eval` job |
| `quality_gates.json` (Step 4) | The thresholds, in a file reviewed like code: `min_pass_rate`, `tolerance`, `zero_tolerance_categories`, `max_regressions`, `max_tokens_per_run`, `max_promptfoo_failures`. | | `gate.py`; tests |
| `gate.py` (Step 5) | **The quality gate:** one named check per rule, each with its evidence, and one decision as an exit code. | `check_gates(golden, rules, baseline=None, promptfoo=None)` → `[{gate, passed, detail}]`; `read(path)` (a missing report → `None`: that job didn't run); `main()`; `EXIT_OK` 0, `EXIT_GATE_FAILED` 4 | `run_pipeline.py`; the `quality-gate` job |
| `baseline_golden.json` (provided) | The **accepted baseline**: a golden run with the fake model, 3 repeats. Replace it with a real-model run through a reviewed merge request (lesson section 8). | | `gate.py` |
| `__init__.py` | Makes `ci` a package (so `python -m ci.gate` works). | | |

**Exit codes:** 0 passed · 1 a crash (a bug in the code) · 2 the model couldn't be reached · **4 a quality gate failed: the merge is blocked**.

### .gitlab-ci.yml: the same stages on GitLab

Step 7. Every job starts with `cd day-2`, because your repository holds the whole `week-11` folder.

| Job | Stage | Runs | When |
|---|---|---|---|
| `unit-tests` | validate | `pytest tests` | Every pipeline except the nightly schedule |
| `golden-eval` | test | `python -m ci.evaluate --repeat 3 $EVAL_MODEL` | Merge requests that change answer-affecting files (`shopbot/`, `golden.jsonl`, `tools/promptfoo/`), `main`, and "Run pipeline". Retries on runner failures only |
| `redteam-nightly` | test | Promptfoo `redteam generate`, then `redteam eval` | Scheduled pipelines only |
| `quality-gate` | report | `python -m ci.gate` (passes with a message when no golden run happened) | Every pipeline except the schedule; `gate.json` is exposed on the merge request |

`LLM_PROVIDER: gemini` makes `call_llm()` use Gemini on the runner (`GEMINI_API_KEY` as a masked variable). `EVAL_MODEL` is empty (the real model); set it to `--fake` or `--v2` in the "Run pipeline" form to try the gate for free.

### tests/

| File | What it tests | Needs |
|---|---|---|
| `test_gate.py` (Step 6) | Each gate rule, with small made-up reports: a good report passes; one leak in three fails the security gate; the tolerance lowers the floor; a regression blocks even with a good pass rate; the token budget; Promptfoo is only checked when it ran. | Nothing |
| Earlier tests | Week 10 and Monday. | |

### Provided helpers

| File | What it does |
|---|---|
| `run_pipeline.py` | The three stages on your laptop, each as a separate process with the same command as its GitLab job. `--fake`, `--v2`, `--repeat`. |
| `requirements.txt` | What the GitLab jobs install: `jsonschema`, `pytest`. |
| `../.gitignore` (in `week-11/starter`) | Keeps `reports/`, `runs/`, `logs/` and caches out of your GitLab repository. |
| `shopbot/`, `evals/`, `tools/`, `conftest.py`, `check_progress.py`, `starter_path.py` | Week 10 and Monday, finished ([Monday's file guide](../day-1/README.md#file-guide)). |

Outputs: `reports/unit.xml`, `reports/golden.json`, `reports/gate.json`.

The finished folder is [`../solutions/day-2/`](../solutions/day-2/).
