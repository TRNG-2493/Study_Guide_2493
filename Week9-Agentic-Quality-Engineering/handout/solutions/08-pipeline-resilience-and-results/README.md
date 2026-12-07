# Lecture 08 Solution: Pipeline Resilience and Results

These are the finished `ci/practice.yml`, `consolidate.py` and `report_agent.py`, with every `YOUR PART` block filled in, plus the final `.gitlab-ci.yml` (unchanged from the starter). Compare them with yours **after** you've tried the lecture yourself. To run them, copy them into your `08-pipeline-resilience-and-results` folder (`practice.yml` goes in `ci/`).

## What We Achieved

Lecture 07's pipeline ran the agents and the tests. After Lecture 08 it's ready for a real team:

- **It's resilient.** A one-off hiccup is retried, a check that matters less can fail without blocking, a hung job is stopped, and the verdict and report always run. AI calls count as infrastructure, but a rule-breaking answer is never retried until it passes.
- **It ends with one verdict.** The quality gate reads every job's results and says GO or NO-GO, with reasons, by written rules. "No results" is never a pass. The verdict is made by code, never by an agent.
- **An agent writes the team's report, and code checks every fact.** Invented numbers, left-out bad news and a stale verdict are all caught; when the report can't be trusted, a plain one built by code is used instead.
- **The pipeline can call Claude without anyone's login**, through an API key stored as a masked, protected CI/CD variable.

## What Each Part Does

| Topic | Where | What was added | Why (the AI reason) |
|---|---|---|---|
| 1. Pipeline error handling | `ci/practice.yml` | `retry: 2` on the flaky job; `allow_failure: true` on the spelling check | AI calls are infrastructure: retry the hiccup, never the wrong answer |
| 2. Consolidated results | `quality_gate()` in `consolidate.py` | QG2 no results → NO-GO; QG3 failed tests → NO-GO, named | A release decision must follow written rules and give the same answer every time: code, not an agent |
| 3. Agent-generated reporting | `check_summary()` in `report_agent.py` | RP3: every story that isn't DONE and every failed test is named | LLMs write smooth, positive text and drop bad news; omission is caught like invention (RP2) |

## Expected Output

`python ci_local.py ci/practice.yml`:

```text
=== Pipeline summary
build    download-data  passed on attempt 2
build    spell-check    failed, allowed (exit 1)
test     unit-tests     passed
Pipeline passed
```

`python ci_local.py`: all five jobs pass, `Verdict: GO`, and a checked report. With `MOCK_BUG=no_discount`:

```text
Verdict: NO-GO
Stories: 5 checked, 4 DONE
UI tests: 5 run, 0 failed
API tests: 5 run, 2 failed
 - QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]
```

and the team report names both failed tests (a saved "GO" report fails RP1 and RP3, so the plain report is used).

`python report_agent.py` in practice mode:

```text
GO: the pipeline results. US-311 is WAITING_FOR_PO. UI tests: 5 run, 0 failed. API tests: 5 run, 0 failed.
(written by: plain report, because the agent's report failed: RP2: the number 98 isn't in the results; RP3: it doesn't mention US-311)
```

## The Week in One Line

Agents plan, write and explain; **code checks every answer**; and people decide.
