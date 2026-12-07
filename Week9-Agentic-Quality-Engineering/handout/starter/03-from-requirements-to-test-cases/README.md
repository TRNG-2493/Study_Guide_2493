# Lecture 03 Starter: From Requirements to Test Cases

This folder is everything you need for Lecture 03. Copy the whole folder into your `week09` folder, **keeping its name**, and open it in VS Code. It starts from the finished Lecture 02 code, so it works even if you missed a lecture.

**You change 2 files:** `requirements.py` and `coverage.py`. Each has blocks marked `YOUR PART`; the handout tells you what to write. Every other file is ready-made: read it, don't change it.

## What Today Adds

```text
story ──► RequirementsAnalyst ──► gate ──► PO answers ──► RequirementsEnhancer ──► gate ──► story v2 ──► TestCaseDesigner ──► coverage
            (finds problems)      A1–A3     (a person)      (rewrites the ACs)      E1–E3                  (Week 8 agent)        AC by AC
```

## Files You Change

| File | What it does | Your part | Topic |
|---|---|---|---|
| `requirements.py` | Sends each story to the analyst and checks its findings. If the PO has answered, sends the story and answers to the enhancer, checks the rewrite and saves it as `stories_v2/<story>.json`. `python requirements.py analyse` runs the analyst only | `check_findings()`: rules A1–A3 (A1 given) | Topic 1 |
| | | `check_rewrite()`: rule E3, "a criterion the PO didn't answer about is unchanged" | Topic 2 |
| `coverage.py` | Designs test cases for each improved story (the Week 8 designer, gate `check_reply`) and prints which test cases cover each AC | How each AC is covered: test case ids, `question only` or `NOT COVERED` | Topic 3 |

Until you fill them in: the analyst's gate passes everything, E3 isn't checked, and every AC in the coverage table shows `?`.

## Ready-Made Files

| File / folder | What it is | Used in |
|---|---|---|
| `analyst.md` | RequirementsAnalyst's instructions: rules A1–A5 and the four finding types | Topic 1 |
| `enhancer.md` | RequirementsEnhancer's instructions: rules E1–E4 | Topic 2 |
| `po_answers.json` | The product owner's answers: US-205 AC4 and US-311 AC1 (US-313 is not answered yet, on purpose) | Topic 2 |
| `agents.py` | Loads every agent's instructions (now also `ANALYST`, `ENHANCER`); `designer_input()`, `save()`, and `numbers_in(text)`, which collects every number in a text (used by rule E2) | All topics |
| `saved_replies/analyst/`, `saved_replies/enhancer/`, `saved_replies/designer/*-v2.txt` | Offline answers for today's agents | All topics |
| `saved_replies_trouble/enhancer/US-311.txt` | Practice mode: an enhancer reply that invents "up to 10,000 products" | Topic 2 demo |
| `chain.py`, `retry.py`, `test_chain.py`, `ingest.py` | The finished Lectures 01–02 code. Today's code uses `ask_json()` from `retry.py` | All topics |
| `ai.py`, `check_reply.py`, `instructions_v1.1.md`, `examples.txt`, `input_template.txt`, `prioritiser.md`, `stories/`, `inbox/` | As in Lectures 01–02 | All topics |

## Folders That Appear When You Run

| Folder | What's in it |
|---|---|
| `stories_v2/` | Improved stories (`"version": "v2"`). The originals in `stories/` are never changed |
| `runs/` | `0-findings.json` (the analyst's checked findings) and `1-design-v2.json` (the design, with `"story_version"`) per story |
| `replies/`, `prompts/` | As before. A v2 design's reply is `replies/designer/US-205-v2.txt` |

## Running It

```bash
python requirements.py analyse   # Topic 1: the analyst only
python requirements.py           # Topic 2: analyst, then enhancer for answered stories
python coverage.py               # Topic 3
```

Modes are as before: Claude Code (`AI_CLAUDE_CODE`) is the main way; offline (`AI_OFFLINE=1`) matches the handout exactly; practice (`AI_OFFLINE=trouble`) for the Topic 2 demo.

Stuck? The finished files are in `solutions/03-from-requirements-to-test-cases/`, with a README on what they achieve.
