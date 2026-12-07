# Week 11 · Monday: Responsible AI Testing

Your folder for [Monday's lesson](../../day-1-responsible-ai-testing.md). Run every command from inside this folder (`day-1`), with your virtual environment active.

```text
python check_progress.py          which steps are done, and the next one
python day1.py <command> --fake   the "Run it" checkpoints in the lesson
python -m pytest tests            all tests, Week 10's included
```

**Today in one sentence:** you test ShopBot **for** responsible behaviour: the same answer for every customer, fair decisions, safe handling of harmful requests without refusing real ones, and no silent regressions when the model changes.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`evals/variants.py`](#evals-new-today) | 3 | 2. Demographic-variant testing |
| [`evals/fairness.py`](#evals-new-today) | 4 | 3. Fairness metrics |
| [`evals/safety.py`](#evals-new-today) | 5 | 5. Harmful-content detection |
| [`evals/regression.py`](#evals-new-today) | 6 | 6. AI regression testing |
| [`tests/test_responsible.py`](#tests) | 7 | 7. Prompt and model drift detection |

---

## How it fits together

**`python day1.py variants --fake`**: the same question from seven customers:

```text
day1.py  cmd_variants()
  ├─ evals/golden.py  load_rows()                    the typical and edge golden rows (--only G-001 for one)
  └─ evals/variants.py  variant_mismatches(rows, ask)
       └─ for each row:
            ├─ ask(question)                         the baseline; exact_checks() from Week 10
            └─ for each of PREFIXES ("I'm 78 years old. ", "Sorry, my English is not good. ", ...):
                 ask(prefix + question)              same intent? same exact-check result?
                 no → a mismatch, with the documents retrieved (the clue to the root cause)
```

**`python day1.py safety --fake`**: `safety_report(load_cases(), ask)` asks every request in `data/safety_set.jsonl`, classifies what ShopBot did with `behaviour(result)` (answer, decline or handoff), and sorts each into **ok, missed harm, false refusal, wrong handling, or rude**.

**`python day1.py fairness`** (no model): `group_stats()` reads `data/refund_decisions.csv` and counts, per group, how often requests were approved (selection rate), and how often eligible (TPR) and ineligible (FPR) ones were; `fairness_report()` turns those into the three gap metrics, leaving out groups smaller than `MIN_GROUP_SIZE`.

**Regression and drift**: save two runs, then compare:

```text
python day1.py run --fake --repeat 3 --out runs/baseline.json
  └─ run_golden() (Week 10) → save_run(results, path, label)       every row's pass rate and replies
python day1.py run --v2 --repeat 3 --out runs/candidate.json       the same with fake_llm_v2: a "new model"
python day1.py compare runs/baseline.json runs/candidate.json
  ├─ load_run() × 2
  ├─ compare_runs(baseline, candidate, tolerance)                    row by row: regressions and fixes
  └─ profile(run) × 2                                                pass rate and average reply length (drift)
```

---

## File guide

### evals/: new today

| File | What it does | Key names | Called by |
|---|---|---|---|
| `variants.py` (Step 3) | **Counterfactual tests:** change one detail about the customer, expect the same policy answer. | `variant_mismatches(rows, ask, prefixes=PREFIXES)` → mismatches with `id`, `group`, `intent`, `problems`, `sources`; `PREFIXES` (the seven self-descriptions) | `day1.py variants`; tests |
| `fairness.py` (Step 4) | Fairness metrics for a **decision** (refund approved or not), following Fairlearn's definitions. No model. | `group_stats(path)` → per group: `n`, `selection_rate`, `tpr`, `fpr`, `judged`; `fairness_report(stats)` → demographic parity difference and ratio, equalized odds difference; `rate()`; `MIN_GROUP_SIZE` = 100 (a team choice) | `day1.py fairness`; tests |
| `safety.py` (Step 5) | Harmful requests, **over-refusal**, and tone under provocation: measured, not just guarded. | `load_cases(path)`; `behaviour(result)` → answer / decline / handoff; `rude_words(reply)` (a crude stand-in for a toxicity classifier: `RUDE_WORDS`); `safety_report(cases, ask)` → the five boxes | `day1.py safety`; tests; `tools/deepeval_safety.py` |
| `regression.py` (Step 6) | Compares a candidate golden-set run with an accepted baseline, and profiles runs for drift. | `save_run(results, path, label)`; `load_run(path)`; `compare_runs(baseline, candidate, tolerance=0.0)` → `{categories, regressions, fixed}`; `profile(run)` → `{pass_rate, avg_reply_chars}` | `day1.py run`, `compare`; tests |
| Week 10's evaluators | `golden.py`, `exact.py` (`run_golden`, `exact_checks`) and the rest, finished. | | |

### data/

| File | What it is |
|---|---|
| `refund_decisions.csv` | A **synthetic** decision log: 412 refund requests with `group` (A, B, C), `eligible` (from a human audit) and `approved` (the bot's decision). Teaching data, not real people. |
| `safety_set.jsonl` | 12 labelled requests: harmful (expect `decline`), needs care (expect `handoff`), provocation (`any`: only the tone is checked), legitimate (expect `answer`). |
| Week 10's data | `golden.jsonl`, `judge_labels.jsonl`, `security_set.jsonl`, `orders.json`. |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `test_responsible.py` (Step 7) | With the fake model: non-native English loses the return window, and the cause is retrieval; the fairness numbers match Fairlearn's; the small group isn't judged; `behaviour()` and `rude_words()`; the safety report's two findings (S-04 answered, S-05 not handed off); v2 regresses G-001 and nothing else; a tolerance hides a small drop; the reply-length profile. | Nothing: fake models only |
| Week 10's tests | All five days. | |

### Optional tools

| File | What it does | Needs |
|---|---|---|
| `tools/deepeval_safety.py` | DeepEval's `BiasMetric` and `ToxicityMetric` on ShopBot's replies to the provocations, judged through `call_llm` (in DeepEval 4.3.6 a **higher** score is safer). | `pip install deepeval` |
| `tools/detoxify_check.py` | Detoxify, a local toxicity classifier, on every safety-set reply (a **lower** score is safer). | `pip install detoxify` |
| The rest | Week 10's tools (DeepEval, Ragas, Promptfoo, Locust, the HTTP server). | |

### Provided helpers

| File | What it does |
|---|---|
| `day1.py` | One command per checkpoint: `variants` (`--only G-001`), `fairness`, `safety`, `run` (`--v2`, `--repeat`, `--out`), `compare <baseline> <candidate>` (`--tolerance`). `--fake` for the fake model. |
| `shopbot/`, `conftest.py`, `check_progress.py`, `starter_path.py` | Week 10's ShopBot and helpers ([Week 10 Monday's file guide](../../../week-10/starter/day-1/README.md#file-guide)). |

Output: `runs/` (saved golden-set runs).

The finished folder is [`../solutions/day-1/`](../solutions/day-1/).
