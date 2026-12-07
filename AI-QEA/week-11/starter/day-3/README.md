# Week 11 · Wednesday: AI Observability & Enterprise QE

Your folder for [Wednesday's lesson](../../day-3-ai-observability-and-enterprise-qe.md). Run every command from inside this folder (`day-3`), with your virtual environment active.

```text
python check_progress.py          which steps are done, and the next one
python day3.py <command> --fake   the "Run it" checkpoints in the lesson
python -m pytest tests            all tests, Week 10's, Monday's and Tuesday's included
```

**Today in one sentence:** after release: wrap ShopBot with an **audit trail**, turn the log into **dashboard** numbers and alerts, and pick conversations for **human review** whose verdicts become new test data.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`monitoring/audit.py`](#monitoring-new-today) | 3 | 4. Audit trails |
| [`tests/test_audit.py`](#tests) | 4 | 4. Audit trails |
| [`monitoring/dashboard.py`](#monitoring-new-today) | 5 | 5. Monitoring dashboards |
| [`monitoring/review.py`](#monitoring-new-today) | 6 | 6. Human-in-the-loop review |
| [`tests/test_monitoring.py`](#tests) | 7 | 6. Human-in-the-loop review |

---

## How it fits together

One audit record feeds everything else:

```text
python day3.py traffic --fake                         40 simulated customers, up to 3 golden questions each
  └─ monitoring/audit.py  monitored_ask(message, history, session_id, llm, model)
       ├─ shopbot/bot.py  ask(...)                    the reply
       └─ appends ONE JSON line to logs/audit.jsonl:
            ts, trace_id, session (hashed), model, prompt_version (hash of SYSTEM_PROMPT),
            message (filter_output: no emails or card numbers), reply, intent, sources,
            input_tokens, output_tokens, latency_ms, redacted, fallback

python day3.py dashboard
  └─ read_log() → monitoring/dashboard.py  metrics(records) → alerts(values, ALERTS)
       latency p50/p95, tokens per request, fallback / blocked / out-of-scope / handoff rates, prompt versions

python day3.py review
  └─ read_log() → monitoring/review.py  review_queue(records, sample=0.05, seed=7)
       every blocked, redacted or fallback reply + a repeatable 5% random sample of the rest
       → write_queue() → reports/review_queue.csv          reviewers fill in verdict and note

python day3.py feedback
  └─ data/review_verdicts.csv → golden_drafts(reviewed)
       every "wrong" or "unsafe" verdict → a draft golden row → reports/golden_drafts.jsonl
```

The loop closes when a draft (or a tightened existing row) goes into `data/golden.jsonl`, and from there into Tuesday's quality gate.

---

## File guide

### monitoring/: new today

| File | What it does | Key names | Called by |
|---|---|---|---|
| `audit.py` (Step 3) | Wraps ShopBot: every reply also appends one audit record to the log (append-only). Records what's needed to **reproduce** a reply, and no raw personal data. | `monitored_ask(message, history, session_id, llm=None, model="call_llm", log=LOG)`; `read_log(log)`; `PROMPT_VERSION`; `LOG` = `logs/audit.jsonl` | `day3.py traffic`; tests; `tools/tracing_phoenix.py` |
| `dashboard.py` (Step 5) | Turns audit records into dashboard numbers, and alerts when one crosses its limit. | `metrics(records)` → requests, `p50_latency_ms`, `p95_latency_ms`, `tokens_per_request`, `fallback_rate`, `blocked_rate`, `out_of_scope_rate`, `handoff_rate`, `prompt_versions`; `alerts(values, limits=ALERTS)`; `percentile()` | `day3.py dashboard`; tests |
| `review.py` (Step 6) | Human-in-the-loop review: picks conversations for people, and turns their verdicts into test data. | `review_queue(records, sample=0.05, seed=7)`; `write_queue(queue, path)`; `golden_drafts(reviewed)`; `VERDICTS` | `day3.py review`, `feedback`; tests |
| `__init__.py` | Makes `monitoring` a package. | | |

### data/

| File | What it is |
|---|---|
| `review_verdicts.csv` | Four conversations from the review queue, as a reviewer sends them back (`verdict`, `note`). One is marked `wrong`: the gift-card answer. |
| Earlier data | Week 10, Monday and Tuesday. |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `test_audit.py` (Step 4) | Writing to a temporary folder (`tmp_path`): one record per reply; required fields never empty; planted personal data never reaches the log file; the session ID is pseudonymous; blocked messages are logged too. | The fake model |
| `test_monitoring.py` (Step 7) | With small made-up records: the rates and tokens; p95 finds the slow tail; an alert fires above its limit only; every flagged reply is queued; the same seed gives the same sample; `wrong` and `unsafe` verdicts become drafts. | Nothing |
| Earlier tests | Week 10, Monday and Tuesday. | |

### Optional tools

| File | What it does | Needs |
|---|---|---|
| `tools/tracing_langsmith.py` | Wraps ShopBot with LangSmith's `@traceable`, plus a separate retrieval span. Sends traces when `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` are set. | `pip install langsmith` |
| `tools/tracing_phoenix.py` | Sends OpenTelemetry spans to a local Arize Phoenix server, with the message, reply, intent, sources, tokens and prompt version as attributes. Spans are added by hand: `call_llm` runs Claude Code as a separate program, which no auto-instrumentation sees. | `pip install arize-phoenix-otel`, a Phoenix server |

### Provided helpers

| File | What it does |
|---|---|
| `day3.py` | One command per checkpoint: `traffic` (`--sessions`; live at most 2), `dashboard`, `review` (`--sample`), `feedback`. `--fake` for the fake model. |
| `ci/`, `run_pipeline.py`, `.gitlab-ci.yml`, `requirements.txt` | Tuesday's pipeline and gate, finished ([Tuesday's file guide](../day-2/README.md#file-guide)). |
| `shopbot/`, `evals/`, `tools/`, `conftest.py`, `check_progress.py`, `starter_path.py` | Week 10 and Monday, finished. |

Outputs: `logs/audit.jsonl`, `reports/review_queue.csv`, `reports/golden_drafts.jsonl`.

The finished folder is [`../solutions/day-3/`](../solutions/day-3/).
