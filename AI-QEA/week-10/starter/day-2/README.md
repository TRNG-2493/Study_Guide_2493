# Week 10 · Tuesday: Golden Datasets & LLM Evaluation

Your folder for [Tuesday's lesson](../../day-2-golden-datasets-and-llm-evaluation.md). Run every command from inside this folder (`day-2`), with your virtual environment active.

**Today in one sentence:** you check ShopBot's **answers** against a golden dataset, with an exact check and an LLM judge, and measure how far each check can be trusted.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `python day2.py check-golden` | Is every expected fact in its source document? (also your setup check) | Nothing |
| `python day2.py golden [--repeat N]` | Every golden question through ShopBot, with your exact check | Step 3 |
| `python day2.py semantic` | Similarity scores, and a threshold chosen from graded replies | Nothing |
| `python day2.py calibrate` | Your judge against ten replies a person graded | Step 4 |
| `python day2.py judge G-005` | ShopBot answers one golden question; your judge grades it | Step 4 |
| `python -m pytest tests` | Your tests | Step 5 |

Everything uses the **fake model** and a **fake judge**: offline, instant, the same answer every time. Add **`--live`** to any `day2.py` command to use the real model (Claude Code) instead. The tests never call a model.

## What you write

| File | Step | What it does |
|---|---|---|
| `evals/exact.py` | 3 | Checks a reply for the facts it must contain and the text it must not |
| `evals/judge.py` | 4 | Asks a second model to grade a reply; measures how often it agrees with people |
| `tests/test_evals.py` | 5 | Tests your two checks |

Each file starts with a single `TODO` line. Replace it with the code from that step of the lesson.

## What's provided

| File | What it is |
|---|---|
| `data/golden.jsonl` | 13 test questions, each with its reference answer, facts, intent and source document |
| `data/judge_labels.jsonl` | 10 replies a person graded `pass` or `fail`, for calibrating the judge |
| `evals/golden.py` | Loads the golden set, and checks every fact against its source |
| `evals/semantic.py` | The meaning-based check, with a fake word-counting embedding |
| `day2.py` | The commands above |
| `tools/deepeval_*.py` | Optional: the same judging with DeepEval (install: [Week 10 setup](../../../00-setup/week-10.md)) |
| `conftest.py`, `starter_path.py` | Let Python find `../shopbot/` and `../shared/` |

ShopBot itself is in [`../shopbot/`](../shopbot/README.md), shared by every day.

Stuck? The finished folder is [`../solutions/day-2/`](../solutions/day-2/).
