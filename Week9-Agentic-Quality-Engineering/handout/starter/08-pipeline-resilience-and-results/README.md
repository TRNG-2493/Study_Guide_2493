# Lecture 08 Starter: Pipeline Resilience and Results

This folder is everything you need for Lecture 08. Copy the whole folder into your `week09` folder, **keeping its name**, and open it in VS Code. It starts from the finished Lecture 07 pipeline. (It includes `.gitlab-ci.yml`: some file browsers hide names that start with a dot, so copy the whole folder.)

**You change 3 files**, each with one block marked `YOUR PART`: `ci/practice.yml`, `consolidate.py` and `report_agent.py`. The full pipeline, `.gitlab-ci.yml`, is ready-made: you read it in each topic.

## What Today Adds

```text
agents ──► test ──► verdict: quality-gate ──► report: team-report
                    (consolidate.py: GO/NO-GO)   (ReportWriter agent, checked; plain report if not)
```

## Files You Change

| File | What it does | Your part | Topic |
|---|---|---|---|
| `ci/practice.yml` | A small practice pipeline: a flaky download, a spelling check that always fails, and a unit-test job. Run it with `python ci_local.py ci/practice.yml` | `retry: 2` on `download-data`; `allow_failure: true` on `spell-check` | Topic 1 |
| `consolidate.py` | The quality gate: reads `reports/chain.json`, `ui.xml` and `api.xml`, saves everything in `reports/summary.json`, and prints GO or NO-GO with reasons (exit 1 on NO-GO) | QG2 (a test job left no results) and QG3 (a test failed) | Topic 2 |
| `report_agent.py` | Asks ReportWriter for a short summary of `summary.json`, checks every fact, and saves `reports/summary.txt`, falling back to a plain report built by code | RP3: every story that isn't DONE, and every failed test, must be named | Topic 3 |

Until you fill them in: the practice pipeline fails on a hiccup and a typo; a run with failed tests gets the verdict GO; a report that leaves out US-311 is accepted.

## Ready-Made Files

| File / folder | What it is | Used in |
|---|---|---|
| `.gitlab-ci.yml` | The full pipeline: Lecture 07's jobs with `timeout` and `retry` on `agent-chain` and `ui-tests`, plus `quality-gate` (stage `verdict`, `when: always`) and `team-report` (stage `report`, `when: always`, `allow_failure: true`, and `AI_OFFLINE: ""` so it can use an AI) | All topics |
| `ci/flaky_download.py`, `ci/spell_check.py` | The two practice jobs: one fails once, then works for a minute; one always finds two typos | Topic 1 |
| `reporter.md` | ReportWriter's instructions: rules REP1–REP4 | Topic 3 |
| `saved_replies/reporter/pipeline.txt`, `saved_replies_trouble/reporter/pipeline.txt` | A good report offline, and a "98%" report for practice mode | Topic 3 |
| `ci_local.py`, `ci_chain.py`, `tests/`, `api_run.py`, `chain.py`, ... | The finished Lectures 01–07 code | All topics |

## Files That Appear When You Run

| File | What's in it |
|---|---|
| `reports/summary.json` | Every job's facts in one place, plus the verdict and its reasons |
| `reports/summary.txt` | The team's report, and who wrote it (the agent, checked; or the plain report, and why) |

## Running It

```bash
python ci_local.py ci/practice.yml   # Topic 1
python ci_local.py                   # the whole pipeline (Topics 2 and 3)
python consolidate.py                # the quality gate by itself
python report_agent.py               # the report by itself (try Claude Code mode, then AI_OFFLINE=trouble)
```

The optional last step of Topic 3 uses an **API key** (`ANTHROPIC_API_KEY`), the fifth way `call_ai()` gets an answer: see the handout.

Stuck? The finished files are in `solutions/08-pipeline-resilience-and-results/`, with a README on what they achieve.
