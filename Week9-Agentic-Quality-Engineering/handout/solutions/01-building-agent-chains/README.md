# Lecture 01 Solution: Building Agent Chains

These are the finished `chain.py` and `ingest.py`, with every `YOUR PART` block filled in. Compare them with yours **after** you've tried the lecture yourself. To run them, copy both files into your `01-building-agent-chains` folder (the rest of the starter folder is needed).

## What We Achieved

At the end of Week 8 one agent designed test cases, and you pasted each prompt into Claude by hand. After Lecture 01:

- **Code runs the agents.** `call_ai()` asks Claude Code with your own login, so a whole sprint of stories runs with one command, and every answer is saved.
- **Two agents work in a chain.** TestCaseDesigner designs the test cases; TestPrioritiser gives each one a priority. Each agent does one job.
- **Nothing unchecked is passed on.** A gate after each agent stops a confidently wrong answer (a hallucinated AC, a made-up priority) before the next step uses it.
- **Bad input never reaches the AI.** Ingestion checks the tracker export in code and rejects bad rows with a reason, before any Claude call is spent.
- **Agents get only what they need, and answers are matched safely.** The prioritiser gets three fields; its answer is joined back on test case IDs, so the order it answers in doesn't matter.
- **Every story ends in a state that says who acts next:** DONE (a tester), WAITING_FOR_PO (the product owner) or FAILED (whoever maintains the agent).

## What Each Part Does

| Topic | Where | What was added | Why (the AI reason) |
|---|---|---|---|
| 1. Sequential chains | `check_priorities()` in `chain.py` | Gate 2: **P3** every test case has exactly one priority; **P2** every priority is high, medium or low | An LLM can be confidently wrong and answers differently each run, so every answer is checked by code |
| 2. Ingestion | `problem_with()` in `ingest.py` | Three rules: ID like `US-123`; at least one AC; `max_cases` is a whole number | An LLM won't say its input is broken; it guesses. Shape is checked in code, for free, before any AI call |
| 3. Handoff | `HANDOFF_FIELDS` in `chain.py` | Only `id`, `title`, `type` go to the prioritiser; the join on IDs puts priorities back | Extra fields cost usage and distract; an LLM doesn't promise order |
| 4. Route | `run_chain()` in `chain.py`, after gate 1 | `needs_clarification` → **WAITING_FOR_PO**, with the open questions | Route on a structured field, not on wording that changes every run; the gate comes first, so `status` can be trusted |

## Expected Output

`python ingest.py` (plain code, so always exactly this):

```text
US-205 | saved | stories/US-205.json
US-311 | saved | stories/US-311.json
US-312 | saved | stories/US-312.json
US-313 | saved | stories/US-313.json
US-315 | saved | stories/US-315.json
US-316 | REJECTED | no acceptance criteria
US-317 | REJECTED | max_cases is not a whole number
US 318 | REJECTED | story_id is not like US-123
```

`python chain.py` in **offline mode** (exactly this). In Claude Code mode the wording and test case counts can differ, but the **states** should be the same:

```text
US-205 | DONE | 4 test cases prioritised
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
US-312 | DONE | 2 test cases prioritised
US-313 | DONE | 2 test cases prioritised
US-315 | DONE | 2 test cases prioritised
```

And in `runs/`: `US-311` holds only `1-design.json` (the route stopped it before the prioritiser); every other story has `1-design.json` and `2-final.json`.

## Every Path, Seen Working

| Path | How you saw it |
|---|---|
| DONE | US-205, 312, 313, 315 |
| WAITING_FOR_PO | US-311 ("fast" isn't testable) |
| FAILED at gate 1 | Instructor demo: US-312 with an invented AC3 |
| FAILED at gate 2 | Topic 1, Step 5: US-313 with priority `urgent` |

## Next

Lecture 02 starts from this code. It makes the chain survive errors (a timeout, a usage limit, a cut-off reply) and retry only when retrying can help.
