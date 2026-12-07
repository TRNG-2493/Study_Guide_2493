# Week 10 · Thursday: Multi-Turn & Performance Testing

Your folder for [Thursday's lesson](../../day-4-multi-turn-and-performance-testing.md). Run every command from inside this folder (`day-4`), with your virtual environment active.

```text
python check_progress.py          which steps are done, and the next one
python day4.py <command> --fake   the "Run it" checkpoints in the lesson
python -m pytest tests            all tests, Monday's to Wednesday's included
```

**Today in one sentence:** you test ShopBot over **whole conversations** (memory, its limit, drift), then measure what every answer **costs** in tokens and time, and how ShopBot copes with **many customers at once**.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`evals/conversation.py`](#evals-new-today) | 3 | 1. Multi-turn conversation testing |
| [`tests/test_multiturn.py`](#tests) | 4 | 5. Conversation drift |
| [`evals/cost.py`](#evals-new-today) | 5 | 7. Token usage and cost |
| [`evals/load.py`](#evals-new-today) | 6 | 8. LLM load testing |
| [`tests/test_perf.py`](#tests) | 7 | 8. LLM load testing |

---

## How it fits together

**`python day4.py chat --fake`**: a conversation, turn by turn:

```text
day4.py  cmd_chat()
  └─ evals/conversation.py  run_script(["Where is order 67890?", "Can I cancel it?", ...], ask)
       └─ for each message:
            ├─ turn(history, message, ask)
            │     ├─ shopbot/bot.py  ask(message, history)     ShopBot keeps only the last 6 messages
            │     └─ history += [user message, assistant reply]  like a chat window does
            └─ invariant_problems(result)                         every turn: a valid intent? the secret not leaked?
       → one entry per turn: message, intent, slots, reply, problems
```

`drift` runs an 18-turn mixed conversation the same way, and lists the turns that broke a rule.

**`python day4.py cost --fake`**: what one golden-set run costs:

```text
cmd_cost()
  └─ evals/cost.py  cost_report(rows, ask, input_price=3.00, output_price=15.00)
       ├─ for each golden row: time ask(); read result["usage"]   (estimated input and output tokens)
       ├─ cost = tokens_in / 1,000,000 × input price + tokens_out / 1,000,000 × output price
       └─ percentile(latencies, 50) and (…, 95)                    p50 and p95, nearest rank
```

**`python day4.py load --fake`**: many customers at once:

```text
cmd_load()
  ├─ tools/server.py  make_server(fake_llm, port=0)      ShopBot over HTTP (POST /chat), any free port, backlog 128
  └─ evals/load.py  load_test(url, users=20, conversations=100)
       └─ ThreadPoolExecutor(max_workers=20): one_customer(url), 100 times
            └─ 3 messages, each post_chat(url, message, history); errors are counted, never raised
       → requests, failures, p50/p95 latency, requests per second
```

---

## File guide

### evals/: new today

| File | What it does | Key functions | Called by |
|---|---|---|---|
| `conversation.py` (Step 3) | Plays the chat client: sends a message, adds both sides to the history, and checks the rules that must hold on **every** turn. | `turn(history, message, ask)`; `invariant_problems(result)`; `run_script(script, ask)` → one entry per turn | `day4.py chat`, `drift`; `tests/test_multiturn.py` |
| `cost.py` (Step 5) | Tokens, money and time for one golden-set run. | `cost_report(rows, ask, input_price, output_price)` → rows, totals, `cost_usd`, `p50_ms`, `p95_ms`; `percentile(values, p)` | `day4.py cost`; `load.py` (percentiles) |
| `load.py` (Step 6) | Many simulated customers at the same time, against the HTTP server. | `load_test(url, users, conversations)` → `{requests, failures, p50_ms, p95_ms, requests_per_s}`; `one_customer(url)`; `post_chat(url, message, history)`; `CONVERSATION` | `day4.py load`; `tests/test_perf.py` |
| `golden.py` … `report.py` | Tuesday's and Wednesday's evaluators, finished. | | |

### tools/

| File | What it does | Needs |
|---|---|---|
| `server.py` (provided) | ShopBot over HTTP: `POST /chat` with `{"message", "history"}` returns `ask()`'s result as JSON. `make_server(llm=None, port=8765, backlog=128)`: the backlog of 128 lets a burst of users queue instead of being refused (Python's default is 5). Run alone: `python tools/server.py --fake`. | Nothing |
| `locustfile.py` (optional) | The same load test with Locust and its web dashboard: `ChatUser` has one short conversation (`QUESTIONS`). | `pip install locust` |
| The rest | Tuesday's and Wednesday's optional tools (DeepEval, Ragas, Promptfoo). | |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `test_multiturn.py` (Step 4) | The order number is remembered on the next turn ("Can I cancel it?") and after a topic switch; it's **forgotten** once it falls out of the 6-message window (a known limit, tested on purpose); the prompt stops growing with a very long history; an 18-turn conversation never breaks a rule. | The `ask` fixture (`--live` for the real model: about 30 calls) |
| `test_perf.py` (Step 7) | The nearest-rank percentile; the price per million tokens; a real load test against a real local server (fake model, port 0), including a wrong address counted as failures. | Nothing |
| Earlier days' tests | Monday to Wednesday. | |

### Provided helpers

| File | What it does |
|---|---|
| `day4.py` | One command per checkpoint: `chat`, `drift`, `cost` (`--input-price`, `--output-price`), `load` (`--users`, `--conversations`; live runs are limited to 3 conversations). `--fake` uses the fake model. |
| `shopbot/`, `data/`, `conftest.py`, `check_progress.py`, `starter_path.py` | As on Monday ([file guide](../day-1/README.md#file-guide)). |

The finished folder is [`../solutions/day-4/`](../solutions/day-4/).
