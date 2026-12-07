# Lecture 02 Solution: Making Chains Reliable

These are the finished `chain.py`, `retry.py` and `test_chain.py` (and the unchanged `ingest.py`), with every `YOUR PART` block filled in. Compare them with yours **after** you've tried the lecture yourself. To run them, copy them into your `02-making-chains-reliable` folder.

## What We Achieved

At the end of Lecture 01 the chain worked as long as every answer arrived and could be read. One timeout or cut-off reply crashed the whole run. After Lecture 02:

- **The chain survives real-world AI problems.** A failed call or an unreadable reply becomes an **ERROR** line, and every other story still finishes.
- **FAILED and ERROR are kept apart.** FAILED means the agent answered wrongly (fix its instructions); ERROR means no usable answer arrived (check the setup or try later).
- **Real bugs still crash.** Only the two expected failures are caught, so a typo in our own code shows a traceback instead of hiding.
- **The chain tries again when that can help.** A temporary failure is retried (up to 3 times, waiting longer each time); an unreadable reply is re-asked once with a clear note. A lasting failure or a wrong answer is not retried.
- **The whole pipeline is tested.** Four offline tests check every story's state, in normal and practice mode, plus rules that must always hold. They run on saved replies, so they're free, instant and never flaky.

## What Each Part Does

| Topic | Where | What was added | Why (the AI reason) |
|---|---|---|---|
| 1. Error handling | `run_story()` in `chain.py` | `except RuntimeError` and `except ValueError` → ERROR | An AI call goes to a remote, shared service and returns generated text: timeouts, limits and cut-off replies are everyday events |
| 2. Retries | `chain.py` and `retry.py` | Both agents called through `ask_json()`; `REASK_NOTE` tells the agent what was wrong | An LLM is non-deterministic, so asking again can really work; the re-ask note is a prompt. Never retry a wrong answer until it passes |
| 3. Pipeline validation | `test_chain.py` | Two reviewed runs; the invariant "a WAITING_FOR_PO story never reaches the prioritiser" | Live answers differ every run, so tests on live Claude would be flaky. Live agents are checked by gates; code is checked by tests on saved replies |

## Expected Output

`python chain.py` in **practice mode** (`AI_OFFLINE=trouble`), exactly:

```text
  prioritiser US-205: the reply was not valid JSON, asking again
US-205 | DONE | 4 test cases prioritised
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
  designer US-312: attempt 1 failed: Claude Code failed: the request timed out after 300 seconds
US-312 | DONE | 2 test cases prioritised
  designer US-313: attempt 1 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  designer US-313: attempt 2 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  designer US-313: attempt 3 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
US-313 | ERROR | AI call: Claude Code failed: You've reached your usage limit. It resets at 4pm.
US-315 | DONE | 2 test cases prioritised
```

In **Claude Code mode**: the same states as Lecture 01, usually with no indented log lines (retries only show up when something goes wrong).

`python -m pytest -q test_chain.py`:

```text
....                                                                     [100%]
4 passed
```

## The Four Tests

| Test | What it checks |
|---|---|
| `test_states_match_the_reviewed_run` | Normal offline run: every story ends in its reviewed state |
| `test_trouble_never_stops_the_run` | Practice run: US-205 and US-312 recover, US-313 is ERROR, the others still finish |
| `test_every_done_story_has_one_priority_per_test_case` | Invariant: every DONE story's final test cases match the design, each with one allowed priority |
| `test_a_waiting_story_never_reaches_the_prioritiser` | Invariant: US-311 has `1-design.json` but never `2-final.json` |

Deleting the route from `chain.py` makes 3 of the 4 fail: the tests catch the bug.

## Next

Lecture 03 starts from this code. It adds agents that analyse and improve the requirements before any test cases are designed.
