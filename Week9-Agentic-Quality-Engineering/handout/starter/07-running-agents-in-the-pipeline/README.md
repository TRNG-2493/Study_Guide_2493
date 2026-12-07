# Lecture 07 Starter: Running Agents in the Pipeline

This folder is everything you need for Lecture 07. Copy the whole folder into your `week09` folder, **keeping its name**, and open it in VS Code. It starts from the finished Lecture 06 code. (It includes a file called `.gitlab-ci.yml`: some file browsers hide names that start with a dot, so copy the whole folder.)

**You change 2 files:** `ci_chain.py` and `tests/test_api.py`, each with small blocks marked `YOUR PART`. The pipeline file, `.gitlab-ci.yml`, is ready-made: you read it in each topic.

You also need PyYAML for the local runner: `pip install pyyaml`.

## What Today Adds

```text
push a change ──► stage "agents": agent-chain ──► stage "test": ui-tests + api-tests ──► reports
                  (checks the stories)              (Playwright)   (mock API)
```

## Files You Change

| File | What it does | Your part | Topic |
|---|---|---|---|
| `ci_chain.py` | The agent chain as a CI job: runs the chosen stories through `run_story`, saves `reports/chain.json`, and exits 1 if any story needs attention | `FAILING_STATES`: which states fail the job | Topic 1 |
| | | `AGENT_FILES`: which files change how the agents behave (a change to one re-checks every story) | Topic 2 |
| `tests/test_api.py` | The API plan as pytest tests, one per test case (`test_api[TC-205-01]` ...), with one mock for the whole file | The test body: send, check, assert no problems | Topic 3 |

Until you fill them in: the job passes even with no AI replies; a change to an agent checks no stories; the API tests pass even against a buggy API.

## Ready-Made Files

| File | What it is | Used in |
|---|---|---|
| `.gitlab-ci.yml` | The GitLab pipeline: `variables` (`AI_OFFLINE: "1"`), the `agent-chain` job (stage `agents`, `rules: changes`, artifacts) and the `ui-tests` and `api-tests` jobs (stage `test`, JUnit reports) | All topics |
| `ci_local.py` | A **practice stand-in** for a GitLab runner: runs `.gitlab-ci.yml` (or a file you name) stage by stage on your computer. Understands stages, variables, `rules: changes`, retry, allow_failure and timeout; skips install lines. Not GitLab | All topics |
| `tests/test_us_205.py`, `api_run.py`, `mock_api.py`, `chain.py`, `verify_contracts.py`, ... | The finished Lectures 01–06 code that the pipeline runs | All topics |

## Files That Appear When You Run

| Folder | What's in it |
|---|---|
| `reports/` | `chain.json` (every story's state), `ui.xml` and `api.xml` (JUnit test reports) |

## Running It

```bash
python ci_chain.py                       # the chain job by itself (try Claude Code mode)
python ci_local.py                       # the whole pipeline (uses saved replies, as GitLab would)
python -m pytest -v tests/test_api.py    # the API tests by themselves
```

| Variable | What it does |
|---|---|
| `AI_CLAUDE_CODE` | Run `ci_chain.py` with real agents on your computer. The pipeline file sets `AI_OFFLINE` instead |
| `CHANGED_FILES` | Pretend only these files changed, e.g. `"stories/US-312.json"` (space-separated) |
| `MOCK_BUG` | Make the mock API break a rule, as in Lectures 05–06 |

Stuck? The finished files are in `solutions/07-running-agents-in-the-pipeline/`, with a README on what they achieve.
