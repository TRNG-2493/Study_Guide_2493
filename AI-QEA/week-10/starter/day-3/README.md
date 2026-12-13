# Week 10 · Wednesday: RAG & Evaluation Frameworks

Your folder for [Wednesday's lesson](../../day-3-rag-and-evaluation-frameworks.md). Run every command from inside this folder (`day-3`), with your virtual environment active.

**Today in one sentence:** when ShopBot answers wrong, you measure whether the retriever found the wrong text or the model misused the right text, then see how Promptfoo, DeepEval and Ragas measure the same things.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `python day3.py retrieve "Can I return a gift card?"` | What the retriever finds for a question (also your setup check) | Nothing |
| `python day3.py retrieval` | Your retrieval metrics on every golden question | Step 3 |
| `python day3.py hallucination` | Your faithfulness check on three made-up replies | Step 4 |
| `python day3.py report` | The full evaluation, written to `reports/` | Steps 3–4 |
| `python -m pytest tests` | Your tests | Step 5 |

Everything uses the **fake model** and a **fake judge**. Add **`--live`** to any `day3.py` command to use the real model (Claude Code) instead. The tests never call a model.

## What you write

| File | Step | It answers |
|---|---|---|
| `evals/retrieval_metrics.py` | 3 | Did the retriever find the right text? |
| `evals/faithfulness.py` | 4 | Did the model stick to the text it was given? |
| `tests/test_rag.py` | 5 | Do your two measurements work? |

Each file starts with a single `TODO` line. Replace it with the code from that step of the lesson.

## What's provided

| File | What it is |
|---|---|
| `data/golden.jsonl`, `evals/golden.py` | Tuesday's golden set and its loader |
| `evals/report.py` | Runs your metrics on every row; writes `reports/rag_eval.json` and `reports/rag_eval.md` |
| `day3.py` | The commands above |
| `tools/promptfoo/` | Optional: Promptfoo (Node.js). The fake model by default; `$env:SHOPBOT_LIVE = "1"` for the real one |
| `tools/deepeval_rag.py`, `tools/deepeval_judge.py` | Optional: DeepEval's faithfulness and relevancy (install: [Week 10 setup](../../../00-setup/week-10.md)) |
| `tools/ragas_check.py` | Optional: Ragas' document metrics, to compare with yours (install: [Week 10 setup](../../../00-setup/week-10.md)) |
| `conftest.py`, `starter_path.py` | Let Python find `../shopbot/` and `../shared/` |

ShopBot itself is in [`../shopbot/`](../shopbot/README.md), shared by every day.

Stuck? The finished folder is [`../solutions/day-3/`](../solutions/day-3/).
