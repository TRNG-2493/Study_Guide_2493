# Week 11 · Wednesday: AI Observability & Enterprise QE

Your folder for [Wednesday's lesson](../../day-3-ai-observability-and-enterprise-qe.md). Run every command from inside this folder (`day-3`), with your virtual environment active.

**Today in one sentence:** you record every ShopBot reply in an audit log, turn the log into a monitoring dashboard, and send a sample of replies to people, whose verdicts become new tests.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `python ../shopbot/chat.py "your question"` | Ask ShopBot one question (also your setup check) | Nothing |
| `python day3.py traffic` | 40 pretend customers talk to ShopBot; every reply is written to `logs/audit.jsonl` | Step 3 |
| `python day3.py dashboard` | Monitoring numbers and alerts, computed from the audit log | Steps 3–4 |
| `python day3.py review` | The replies a person should review, in `reports/review_queue.csv` | Steps 3 and 5 |
| `python day3.py feedback` | A reviewer's verdicts (`data/review_verdicts.csv`) become draft golden questions. Add a file name to use your own: `reports/review_queue.csv` | Step 5 |
| `python day3.py golden` | The golden set through ShopBot, with exact checks: PASS or FAIL per question | Nothing |
| `python -m pytest tests` | Your tests | Steps 3–6 |

Every command uses the **fake model**. `python day3.py traffic --live` uses the real model (Claude Code) for 2 customers (6 calls).

## What you write

| File | Step | What it is |
|---|---|---|
| `monitoring/audit.py` | 3 | The audit trail: one record per reply, with no raw personal data |
| `monitoring/dashboard.py` | 4 | The numbers a dashboard shows, and alerts when one crosses its limit |
| `monitoring/review.py` | 5 | The review queue, and verdicts turned into test data |
| `tests/test_monitoring.py` | 6 | Tests for steps 3–5 |

Each file starts with a single `TODO` line. Replace it with the code from that step of the lesson.

## What's provided

| File | What it is |
|---|---|
| `evals/golden.py`, `data/golden.jsonl` | The golden questions: `traffic` uses them as customer messages, and `golden` checks them (you tighten G-005 in Step 5) |
| `data/review_verdicts.csv` | What a reviewer sent back for four replies |
| `day3.py` | The commands above |
| `tools/tracing_langsmith.py`, `tools/tracing_phoenix.py` | Optional: ShopBot traces in LangSmith or Arize Phoenix (install: [Week 11 setup](../../../00-setup/week-11.md); the commands are at the top of each file) |
| `conftest.py`, `starter_path.py` | Let Python find `../shopbot/` and `../shared/` |

Stuck? The finished folder is [`../solutions/day-3/`](../solutions/day-3/).
