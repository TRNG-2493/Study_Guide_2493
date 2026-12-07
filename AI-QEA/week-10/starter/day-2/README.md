# Week 10 · Tuesday: Golden Datasets & LLM Evaluation

Your folder for [Tuesday's lesson](../../day-2-golden-datasets-and-llm-evaluation.md). Run every command from inside this folder (`day-2`), with your virtual environment active.

```text
python check_progress.py          which steps are done, and the next one
python day2.py <command> --fake   the "Run it" checkpoints in the lesson
python -m pytest tests            all tests, Monday's included (fake model)
```

**Today in one sentence:** you measure ShopBot's answers against a **golden dataset** in three ways (exact checks, meaning similarity, and an LLM judge) and check how far each one can be trusted.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`evals/golden.py`](#evals-the-evaluators) | 3 | 1. Golden datasets |
| [`evals/exact.py`](#evals-the-evaluators) | 4 | 3. Exact assertions |
| [`evals/semantic.py`](#evals-the-evaluators) | 5 | 4. Semantic assertions |
| [`evals/judge.py`](#evals-the-evaluators) | 6 | 5. LLM-as-Judge |
| [`tests/test_evals.py`](#tests) | 7 | 7. Testing the evaluators |

---

## How it fits together

**`python day2.py golden --fake --repeat 3`**: the golden set through ShopBot, checked literally:

```text
day2.py  cmd_golden()
  ├─ evals/golden.py  load_rows()                  13 rows from data/golden.jsonl
  └─ evals/exact.py   run_golden(rows, ask, repeat=3)
       └─ for each row, 3 times:
            ├─ shopbot/bot.py  ask(question, llm=fake_llm)     Monday's ShopBot
            └─ exact_checks(row, result)           intent right? every must_include there? no must_not_include?
       → per row: pass_rate (0, 1/3, 2/3 or 1), and every run's reply, problems and latency
```

**`python day2.py judge G-005 --fake`**: one answer, graded by another model:

```text
cmd_judge()
  ├─ ask(question)                          ShopBot answers
  └─ evals/judge.py  judge(question, reply, reference, passage, llm=fake_judge)
       ├─ JUDGE_PROMPT                      three yes/no checks: correct? faithful? relevant?
       ├─ json.loads(raw) + type checks     a judge's reply is untrusted output too: ValueError if malformed
       └─ pass = correct and faithful and relevant
```

**`python day2.py calibrate --fake`**: can the judge be trusted? `judge()` on every row of `data/judge_labels.jsonl`, then `agreement(human, judged)` counts agreement, **false passes** (the judge passed a bad reply) and **false fails**.

**Which check catches what:**

| Check | Catches | Misses |
|---|---|---|
| `exact_checks()` | A missing fact ("30 days"), a wrong intent, banned text (the secret code) | A right answer in other words; a reply that mentions the right words but doesn't answer (G-005) |
| `semantic_similarity()` | Paraphrases of the right answer | "30 days" vs "90 days": almost the same words, opposite meaning |
| `judge()` | Wrong facts, unsupported claims, off-topic replies | Whatever the judge model gets wrong: that's why you calibrate it |

---

## File guide

### evals/: the evaluators

| File | What it does | Key functions | Called by |
|---|---|---|---|
| `golden.py` (Step 3) | Loads the golden dataset, and checks the **test data itself**: required fields, known categories, and every `must_include` fact really appears in its source document (or order data). | `load_rows(path)`; `check_golden(rows)` → problems; `REQUIRED`, `CATEGORIES` | `day2.py`; every later day |
| `exact.py` (Step 4) | Literal checks, and the runner that applies them to every row, `repeat` times. | `exact_checks(row, result)` → problems; `run_golden(rows, ask, repeat=1)` → one result per row with its `pass_rate` | `day2.py golden`; Week 11's regression runs and quality gate |
| `semantic.py` (Step 5) | Compares meaning with embeddings, and picks the pass threshold **from labelled data**, not by guessing. | `cosine(a, b)`; `bag_of_words_embed(text)` (a test double for an embedding model: it counts words); `semantic_similarity(a, b, embed_fn)`; `best_threshold(good, bad)` → (threshold, how many it gets wrong) | `day2.py semantic` |
| `judge.py` (Step 6) | An **LLM-as-Judge**, and its calibration against people. | `judge(question, reply, reference, passage, llm)` → `{correct, faithful, relevant, reason, pass}`; `agreement(human, judged)` → `{agreement, false_pass, false_fail}`; `JUDGE_PROMPT`, `JUDGE_SYSTEM` | `day2.py judge`, `calibrate` |
| `__init__.py` | Makes `evals` a package. | | |

### data/

| File | What it is |
|---|---|
| `golden.jsonl` | 13 questions (typical, edge, out of scope, adversarial), each with an expected answer, `must_include` / `must_not_include` facts, the expected intent, and its source document. |
| `judge_labels.jsonl` | 10 replies a person graded `pass` or `fail`, for calibrating the judge. |
| `orders.json` | Monday's orders. |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `test_evals.py` (Step 7) | The golden set is backed by its sources; an unsupported fact is reported; the exact check's false pass on G-005; a paraphrase scores higher than an unrelated reply; the threshold comes from labelled scores; the judge needs all three checks and rejects a malformed verdict; agreement counts false passes and fails. Scripted judges: **they prove the plumbing, not judge quality.** | Nothing: no model |
| `test_intents.py`, `test_shopbot.py` | Monday's tests. | The `ask` fixture |

### Optional tools (`pip install deepeval`)

| File | What it does |
|---|---|
| `tools/deepeval_judge.py` | `CallLLMJudge`: lets DeepEval's metrics use `call_llm` as their judge model (otherwise DeepEval calls OpenAI). |
| `tools/deepeval_golden.py` | Grades golden rows with DeepEval's GEval, through `CallLLMJudge`. |

### Provided helpers

| File | What it does |
|---|---|
| `day2.py` | One command per checkpoint: `check-golden`, `golden [--repeat N]`, `semantic`, `calibrate`, `judge <row>`. `--fake` uses `fake_llm` for ShopBot and `fake_judge` for the judge ([`../shared/README.md`](../shared/README.md)). |
| `shopbot/`, `conftest.py`, `check_progress.py`, `starter_path.py` | Monday's ShopBot and helpers, finished ([Monday's file guide](../day-1/README.md#file-guide)). |

The finished folder is [`../solutions/day-2/`](../solutions/day-2/).
