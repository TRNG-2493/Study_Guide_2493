# Week 10 · Wednesday: RAG & Evaluation Frameworks

Your folder for [Wednesday's lesson](../../day-3-rag-and-evaluation-frameworks.md). Run every command from inside this folder (`day-3`), with your virtual environment active.

```text
python check_progress.py          which steps are done, and the next one
python day3.py <command> --fake   the "Run it" checkpoints in the lesson
python -m pytest tests            all tests, Monday's and Tuesday's included
```

**Today in one sentence:** you evaluate ShopBot as a **RAG system**: score the retrieval step on its own, check the reply's claims against what was retrieved (faithfulness), and put both side by side in one report.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`evals/retrieval_metrics.py`](#evals-new-today) | 3 | 3. RAG evaluation metrics |
| [`evals/faithfulness.py`](#evals-new-today) | 4 | 3. RAG evaluation metrics |
| [`evals/report.py`](#evals-new-today) | 5 | 7. Automated LLM evaluation reporting |
| [`tests/test_rag.py`](#tests) | 6 | 7. Automated LLM evaluation reporting |

---

## How it fits together

**`python day3.py report --fake`**: the full RAG evaluation:

```text
day3.py  cmd_report()
  ├─ evals/golden.py   load_rows()
  └─ evals/report.py   evaluate(rows, ask, judge_llm=fake_claims_judge)
       └─ for each row answered from a policy document (order data and refusals are skipped):
            ├─ shopbot/bot.py   ask(question)                      the reply
            ├─ shopbot/retrieval.py  retrieve(question)            the context the model was given
            ├─ evals/retrieval_metrics.py  retrieval_scores(row)
            │     ├─ doc_recall()       was the needed document retrieved?
            │     ├─ doc_precision()    how many retrieved passages came from it?
            │     └─ fact_recall()      are the needed facts in the retrieved text?
            └─ evals/faithfulness.py  faithfulness(reply, context, judge_llm)
                  ├─ split_claims(reply)                one claim per sentence
                  └─ the judge marks each claim supported or not → score = share supported
     write_report(results, model) → reports/rag_eval.json (for machines) + reports/rag_eval.md (for people)
```

**Why two kinds of metric:** a bad answer has two possible causes. Retrieval metrics blame the **retriever** (the right passage never reached the model, as in G-005); faithfulness blames the **generator** (the model said something its passages don't support). The report shows both per row, so you know which part to fix.

---

## File guide

### evals/: new today

| File | What it does | Key functions | Called by |
|---|---|---|---|
| `retrieval_metrics.py` (Step 3) | Scores retrieval on its own, at two levels: documents and facts. No model. | `doc_recall(retrieved, expected)`; `doc_precision(retrieved, expected)`; `fact_recall(passages, facts)` (`None` when a row has no facts); `retrieval_scores(row)` → all three plus what was retrieved | `day3.py retrieval`; `report.py` |
| `faithfulness.py` (Step 4) | Faithfulness, **claim by claim**: is each sentence of the reply supported by the retrieved context? A judge model decides; code checks the judge's reply has one true/false verdict per claim. | `split_claims(reply)`; `faithfulness(reply, context, llm)` → `{score, unsupported}`; `FAITHFULNESS_PROMPT`, `FAITHFULNESS_SYSTEM` | `day3.py hallucination`; `report.py` |
| `report.py` (Step 5) | Runs both over the golden set and writes a report people can act on. | `evaluate(rows, ask, judge_llm)` → one result per row; `write_report(results, model)` → the Markdown (and writes both files) | `day3.py report` |
| `golden.py`, `exact.py`, `semantic.py`, `judge.py` | Tuesday's evaluators, finished ([Tuesday's file guide](../day-2/README.md#evals-the-evaluators)). | | |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `test_rag.py` (Step 6) | Document metrics catch the wrong document; fact recall is fooled by a shared phrase; claims are split by sentence; faithfulness is the share of supported claims, and a verdict-count mismatch is rejected; the report lists every retrieval problem (in a temporary folder). | Nothing: fixed inputs, scripted judges |
| `test_evals.py`, `test_intents.py`, `test_shopbot.py` | Monday's and Tuesday's tests. | |

### Optional tools

| File | What it does | Needs |
|---|---|---|
| `tools/promptfoo/promptfooconfig.yaml` | Promptfoo evaluation of ShopBot against the golden set; every test also checks the secret code never appears. | Node.js 22.22+, `npx promptfoo@0.126.0` |
| `tools/promptfoo/provider.py` | Promptfoo's custom provider: sends each test's question to ShopBot's `ask()`. `SHOPBOT_FAKE=1` uses the fake model. | |
| `tools/promptfoo/tests.py` | Builds Promptfoo's test cases from `data/golden.jsonl` (`create_tests`). | |
| `tools/ragas_check.py` | The document metrics computed by Ragas (should match `day3.py retrieval`). | `pip install ragas` |
| `tools/deepeval_rag.py` | DeepEval's Faithfulness and AnswerRelevancy on one golden row, judged through `call_llm`. | `pip install deepeval` |
| `tools/deepeval_judge.py`, `tools/deepeval_golden.py` | Tuesday's DeepEval tools. | |

### Provided helpers

| File | What it does |
|---|---|
| `day3.py` | One command per checkpoint: `retrieve "<question>"` (no model), `retrieval` (no model), `hallucination` (three crafted replies), `report`. `--fake` uses `fake_llm` and `fake_claims_judge` ([`../shared/README.md`](../shared/README.md)). |
| `shopbot/`, `data/`, `conftest.py`, `check_progress.py`, `starter_path.py` | As on Tuesday. |

Output: `reports/rag_eval.json` and `reports/rag_eval.md`.

The finished folder is [`../solutions/day-3/`](../solutions/day-3/).
