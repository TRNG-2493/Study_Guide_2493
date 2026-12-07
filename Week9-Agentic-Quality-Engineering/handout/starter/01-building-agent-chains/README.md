# Lecture 01 Starter: Building Agent Chains

This folder is everything you need for Lecture 01. Copy the whole folder into your `week09` folder, **keeping its name**, and open it in VS Code. Do `00-setup.md` first, so Claude Code is installed and signed in.

**You change 2 files:** `chain.py` and `ingest.py`. Each has blocks marked `YOUR PART`; the handout tells you what to write in each one. Every other file is ready-made: read it, don't change it.

## The Chain You Build

```text
story ──► TestCaseDesigner ──► gate 1 ──► TestPrioritiser ──► gate 2 ──► DONE
           (agent 1)        check_reply     (agent 2)     check_priorities
```

## Files You Change

| File | What it does | Your part | Topic |
|---|---|---|---|
| `chain.py` | Runs the chain for every story in `stories/` and prints one line per story: `US-205 \| DONE \| ...` | 1. Gate 2 rules P3 and P2 in `check_priorities()` | Topic 1 |
| | | 3. `HANDOFF_FIELDS`: which fields the prioritiser gets | Topic 3 |
| | | 4. The route: `needs_clarification` → `WAITING_FOR_PO` | Topic 4 |
| `ingest.py` | Turns the tracker export `inbox/stories.csv` into story files in `stories/`, and rejects bad rows with a reason | The three ingestion rules in `problem_with()` | Topic 2 |

Both files run before you fill anything in. Until you do, every story says `DONE` (even a bad one) and every CSV row is rejected with `no rules yet`.

## Ready-Made Files

| File / folder | What it is | Used in |
|---|---|---|
| `ai.py` | `call_ai()`: gets each agent's answer in one of five ways: Claude Code, a reply already saved in `replies/`, offline (`saved_replies/`), API key, or a prompt saved in `prompts/` for you to paste. Also `read_json()`, which reads the JSON in a reply. Used all week | All topics |
| `agents.py` | Loads both agents' instructions (`DESIGNER`, `PRIORITISER`); `designer_input()` fills the Week 8 template with a story; `save()` writes a step's checked output to `runs/` | All topics |
| `prioritiser.md` | Agent 2, **TestPrioritiser**: its instructions and rules P1–P3 | Topics 1, 3 |
| `instructions_v1.1.md`, `examples.txt` | Agent 1, **TestCaseDesigner**: your finished Week 8 agent's instructions and example answers | All topics |
| `input_template.txt` | The Week 8 shape every story is sent to the designer in | All topics |
| `check_reply.py` | Gate 1: your Week 8 checker (rules R1–R5) | All topics |
| `stories/` | The stories the chain runs on: US-205, 311, 312, 313. Topic 2 adds US-315 | All topics |
| `inbox/stories.csv` | This sprint's export from the tracker, with three bad rows on purpose | Topic 2 |
| `saved_replies/` | Ready-made answers from both agents, for **offline mode**: same answer every time, matching the handout exactly. Use them to compare, and for the "break it on purpose" exercises (back up a file before you change it) | All topics |

## Folders That Appear When You Run

| Folder | What's in it |
|---|---|
| `replies/` | Every real answer from Claude, e.g. `replies/designer/US-205.txt`. Kept, so the next run is instant. Delete a file to ask Claude again |
| `runs/` | Each story's checked outputs: `1-design.json` (after gate 1) and `2-final.json` (after gate 2, with priorities joined on) |
| `prompts/` | Copy-paste mode only: prompts waiting for you to paste into Claude |

## Running It

```bash
python ingest.py     # Topic 2 onwards
python chain.py
```

| Mode | PowerShell (Windows) | Git Bash / macOS / Linux |
|---|---|---|
| Claude Code **on** (the main way) | `$env:AI_CLAUDE_CODE = "1"` | `export AI_CLAUDE_CODE=1` |
| Offline **on** | `$env:AI_OFFLINE = "1"` | `export AI_OFFLINE=1` |
| Turn either off | `Remove-Item Env:AI_CLAUDE_CODE` / `Remove-Item Env:AI_OFFLINE` | `unset AI_CLAUDE_CODE` / `unset AI_OFFLINE` |

Stuck? The finished files are in `solutions/01-building-agent-chains/`, with a README on what they achieve.
