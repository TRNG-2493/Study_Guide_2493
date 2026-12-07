# Lecture 02 Starter: Making Chains Reliable

This folder is everything you need for Lecture 02. Copy the whole folder into your `week09` folder, **keeping its name**, and open it in VS Code. It starts from the finished Lecture 01 chain, so it works even if you missed Lecture 01.

**You change 3 files:** `chain.py`, `retry.py` and `test_chain.py`. Each has blocks marked `YOUR PART`; the handout tells you what to write in each one. Every other file is ready-made: read it, don't change it.

## What Today Adds

```text
            ┌──── retry.py: try again / re-ask ────┐
story ──► agent ──► gate ──► agent ──► gate ──► DONE / WAITING_FOR_PO / FAILED
            └── run_story(): anything expected goes wrong ──► ERROR (and carry on)

test_chain.py: run the whole chain on saved replies and check every story's state
```

## Files You Change

| File | What it does | Your part | Topic |
|---|---|---|---|
| `chain.py` | Your Lecture 01 chain. `run_story()` runs it for one story; the bottom block calls it for every story | Catch the two failures we expect in `run_story()` (`RuntimeError`, `ValueError`) → ERROR | Topic 1 |
| | | Call both agents through `ask_json()` instead of `call_ai()` | Topic 2 |
| `retry.py` | `ask()` retries a failed call up to 3 times, waiting longer each time; `ask_json()` re-asks once if the reply can't be read | `REASK_NOTE`: what you tell the agent when its reply couldn't be read | Topic 2 |
| `test_chain.py` | pytest tests for the whole chain, on saved replies | `REVIEWED_RUN` and `REVIEWED_TROUBLE_RUN` (the expected states); the test "a WAITING_FOR_PO story never reaches the prioritiser" | Topic 3 |

Until you fill them in: practice mode crashes the whole run; retries aren't used; 2 of the 3 tests fail.

## Ready-Made Files

| File / folder | What it is | Used in |
|---|---|---|
| `ai.py` | Same as Lecture 01 (`call_ai()`, the five ways to get an answer), plus **practice mode**: `AI_OFFLINE=trouble` reads `saved_replies_trouble/` first. A file starting `!FAIL` pretends the call failed (`!FAIL_ONCE` fails only the first time) | All topics |
| `saved_replies_trouble/` | The three practice failures: US-205's prioritiser reply is cut off; US-312's designer times out once; US-313's designer hits the usage limit every time | All topics |
| `saved_replies/prioritiser/US-205-retry.txt` | The good answer to the re-ask for US-205 | Topic 2 |
| `ingest.py` | Lecture 01: tracker export → story files | Not changed today |
| `agents.py`, `prioritiser.md`, `check_reply.py`, `instructions_v1.1.md`, `examples.txt`, `input_template.txt` | The two agents and gate 1, as in Lecture 01 | All topics |
| `stories/` | US-205, 311, 312, 313 and 315 (ingested in Lecture 01) | All topics |
| `inbox/`, `saved_replies/` | As in Lecture 01 | All topics |

## Folders That Appear When You Run

| Folder | What's in it |
|---|---|
| `replies/` | Every real answer from Claude. Kept, so the next run is instant; a re-ask is saved as e.g. `replies/prioritiser/US-205-retry.txt` |
| `runs/` | Each story's checked outputs. The tests delete it before every test |
| `prompts/` | Copy-paste mode only: prompts waiting to be pasted into Claude |

## Running It

```bash
python chain.py
python -m pytest -q test_chain.py      # Topic 3 (pip install pytest if needed)
```

| Mode | PowerShell (Windows) | Git Bash / macOS / Linux |
|---|---|---|
| Claude Code (the main way) | `$env:AI_CLAUDE_CODE = "1"` | `export AI_CLAUDE_CODE=1` |
| Practice failures | `$env:AI_OFFLINE = "trouble"` | `export AI_OFFLINE=trouble` |
| Offline (normal saved replies) | `$env:AI_OFFLINE = "1"` | `export AI_OFFLINE=1` |
| Offline off | `Remove-Item Env:AI_OFFLINE` | `unset AI_OFFLINE` |

The tests always run on saved replies, whatever mode your terminal is in.

Stuck? The finished files are in `solutions/02-making-chains-reliable/`, with a README on what they achieve.
