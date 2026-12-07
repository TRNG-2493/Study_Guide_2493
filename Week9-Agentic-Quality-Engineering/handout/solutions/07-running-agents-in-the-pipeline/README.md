# Lecture 07 Solution: Running Agents in the Pipeline

These are the finished `ci_chain.py` and `tests/test_api.py`, with every `YOUR PART` block filled in. Compare them with yours **after** you've tried the lecture yourself. To run them, copy them into your `07-running-agents-in-the-pipeline` folder (`test_api.py` goes in `tests/`). `.gitlab-ci.yml` is unchanged from the starter.

## What We Achieved

Until Lecture 06 every script was run by hand. After Lecture 07 everything runs **automatically on every change**:

- **The agent chain is a CI job.** Its exit code fails the pipeline when any story is FAILED, ERROR or WAITING, and its report is always kept. In a pipeline nobody watches, so the gates are the only reviewers.
- **The pipeline never uses a personal login.** It runs on saved replies here (an API key in Lecture 08). On your own computer the same job runs with real agents in Claude Code mode.
- **Only what a change affects is re-checked**, except that a change to an **agent file** re-checks every story, because an agent's instructions are its code.
- **The tests the agents produced run in a later stage**: Playwright UI tests and API tests, each with a JUnit report GitLab can show test by test.
- **A bug in the API fails the pipeline**, and the report says which test case and why.

## What Each Part Does

| Topic | Where | What was added | Why (the AI reason) |
|---|---|---|---|
| 1. Agents in CI/CD | `FAILING_STATES` in `ci_chain.py` | `["FAILED", "ERROR", "WAITING"]` | Unattended runs rely on the gates; WAITING means no answer, and in CI nobody can paste one |
| 2. Run on changes | `AGENT_FILES` in `ci_chain.py` | The agents' instructions, examples, template and the code around them | A one-word change to a prompt can change any story's answer, so prompts are tested like code |
| 3. UI + API tests | `test_api()` in `tests/test_api.py` | Send, check, `assert not problems` | A test with no assertion passes against a broken API, whoever wrote it |

## Expected Output

`python ci_local.py` (saved replies, as GitLab would):

```text
=== Pipeline summary
agents   agent-chain    passed
test     ui-tests       passed
test     api-tests      passed
Pipeline passed
```

| Run | Result |
|---|---|
| `CHANGED_FILES = "stories/US-312.json"` | `US-312 | DONE | ...` and `The chain job passes (1 checked)` |
| `CHANGED_FILES = "prioritiser.md"` | `The chain job passes (5 checked)` |
| `CHANGED_FILES = "README.md"` | `agent-chain skipped` |
| A copy of the pipeline with no `AI_OFFLINE` | Every story WAITING; `agent-chain FAILED (exit 1)`; `Pipeline FAILED` |
| `MOCK_BUG = "no_discount"` | `test_api[TC-205-01]` and `[TC-205-05]` fail (RS2); `api-tests FAILED (exit 1)`; UI tests still pass |

## Next

Lecture 08 makes the pipeline **resilient** (retries, timeouts, jobs allowed to fail), combines every job's results into **one verdict**, adds an **agent-written report** whose every fact is checked by code, and shows how an **API key** lets the pipeline call Claude itself.
