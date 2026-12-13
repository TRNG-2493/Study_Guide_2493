# Week 11 · Tuesday: AI CI/CD & Quality Gates

Your folder for [Tuesday's lesson](../../day-2-ai-ci-cd-and-quality-gates.md). Run every command from inside this folder (`day-2`), with your virtual environment active.

**Today in one sentence:** you build a pipeline that tests ShopBot on every change, and a quality gate that decides, from the test reports, whether the change may merge.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `python -m ci.evaluate` | The golden-eval job: every golden question 3 times, written to `reports/golden.json` (also your setup check) | Nothing |
| `python -m ci.gate` | The quality gate: reads the reports, prints PASS or FAIL per rule, exits 0 or 4 | Steps 3–4, and a report from `ci.evaluate` |
| `python run_pipeline.py` | All three jobs in order, as GitLab runs them (`--model v2`: the pretend new model) | Steps 3–4 |
| `python -m pytest tests` | Your tests | Steps 3–5 |

Every command uses the **fake model**. Add `--model v2` for its pretend new version, or `--model live` for the real model (Claude Code here, Gemini in GitLab). Both `ci.evaluate` and `run_pipeline.py` take the same option.

## What you write

| File | Step | What it is |
|---|---|---|
| `ci/quality_gates.json` | 3 | The gate's limits, in a file that is reviewed like code |
| `ci/gate.py` | 4 | The quality gate: every rule becomes one PASS or FAIL, and one exit code |
| `tests/test_gate.py` | 5 | Tests for each gate rule, with small made-up reports |
| `.gitlab-ci.yml` | 6 | The pipeline on GitLab |

Each file starts with a single `TODO` line. Replace it with the code from that step of the lesson.

## What's provided

| File | What it is |
|---|---|
| `ci/evaluate.py` | The golden-eval job: runs the golden set, writes a report, never decides |
| `ci/baseline_golden.json` | The accepted run that new runs are compared with (made with the fake model) |
| `run_pipeline.py` | The pipeline's three jobs, on your laptop |
| `requirements.txt` | What the GitLab runner installs |
| `evals/golden.py`, `data/golden.jsonl` | Monday's golden set, exact checks and `run_golden()` |
| `tools/promptfoo/` | Promptfoo's golden-set evaluation and red team, for the nightly job (optional locally; needs Node.js) |
| `conftest.py`, `starter_path.py` | Let Python find `../shopbot/` and `../shared/` |

Stuck? The finished folder is [`../solutions/day-2/`](../solutions/day-2/).
