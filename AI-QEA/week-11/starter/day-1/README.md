# Week 11 · Monday: Responsible AI Testing

Your folder for [Monday's lesson](../../day-1-responsible-ai-testing.md). Run every command from inside this folder (`day-1`), with your virtual environment active.

**Today in one sentence:** you check that ShopBot treats every customer the same, stays safe and polite, and keeps working after a model update.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `python ../shopbot/chat.py "your question"` | Ask ShopBot one question (also your setup check) | Nothing |
| `python day1.py variants` | Each golden question asked by seven different customers: does the answer change? | Step 3 |
| `python day1.py fairness` | Fairness metrics on a log of 412 refund decisions (no model) | Step 4 |
| `python day1.py safety` | 12 harmful requests, real questions and provocations: was each handled as expected? | Step 5 |
| `python day1.py run runs/baseline.json` | Run the golden set 3 times and save the results (`--v2`: the pretend new model) | Nothing |
| `python day1.py compare runs/baseline.json runs/candidate.json` | What got worse between two saved runs? (`--tolerance 0.34`: allow one failed run in three) | Nothing |
| `python -m pytest tests` | Your tests | Steps 3–5 and 7 |

Every command uses the **fake model**. **`--v2`** uses its pretend new version; **`--live`** uses the real model (Claude Code). With `--live`, add `--only G-001` to `variants` and `run` to keep the number of calls small.

## What you write

| File | Step | It checks |
|---|---|---|
| `evals/variants.py` | 3 | The same question from different customers gets the same answer |
| `evals/fairness.py` | 4 | Refund decisions are equally good for every group |
| `evals/safety.py` | 5 | Harmful requests are declined, real questions answered, and replies stay polite |
| `tests/test_responsible.py` | 7 | Tests for steps 3–6 |

Step 6 has no file to write: it compares two model versions with the provided `evals/regression.py`.

Each file starts with a single `TODO` line. Replace it with the code from that step of the lesson.

## What's provided

| File | What it is |
|---|---|
| `evals/golden.py` | Week 10's golden set and exact checks, plus `run_golden()`, which asks every golden question |
| `evals/regression.py` | Saves golden-set runs and compares two of them row by row (Step 6); you write the same comparison on Tuesday, in the quality gate |
| `data/golden.jsonl` | Week 10's 13 golden questions |
| `data/refund_decisions.csv` | A made-up log of refund decisions, with each customer's group |
| `data/safety_set.jsonl` | 12 requests, each labelled with what ShopBot should do |
| `day1.py` | The commands above |
| `tools/detoxify_check.py`, `tools/deepeval_safety.py` | Optional: toxicity scored by a classifier or by a judge (the commands are at the top of each file) |
| `conftest.py`, `starter_path.py` | Let Python find `../shopbot/` and `../shared/` |

Stuck? The finished folder is [`../solutions/day-1/`](../solutions/day-1/).
