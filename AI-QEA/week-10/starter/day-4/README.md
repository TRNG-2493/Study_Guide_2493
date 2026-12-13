# Week 10 · Thursday: Multi-Turn & Performance Testing

Your folder for [Thursday's lesson](../../day-4-multi-turn-and-performance-testing.md). Run every command from inside this folder (`day-4`), with your virtual environment active.

**Today in one sentence:** you test ShopBot over whole conversations (memory, its limit, drift), then measure what it costs and how it holds up with many customers at once.

## Commands

| Command | What it does | Needs |
|---|---|---|
| `python ../shopbot/chat.py` | Chat with ShopBot; watch the `order:` field across turns (also your setup check) | Nothing |
| `python day4.py drift` | An 18-turn conversation, with the rules checked on every turn | Nothing |
| `python day4.py cost` | Tokens, cost and time of one golden-set run | Step 4 |
| `python day4.py load` | 100 conversations, 20 at a time, against a local ShopBot server | Step 4 |
| `python -m pytest tests` | Your tests | Steps 3 and 5 |

Everything uses the **fake model**. Add **`--live`** to use the real model (Claude Code); `load --live` allows at most `--conversations 3 --users 1`.

## What you write

| File | Step | It checks |
|---|---|---|
| `tests/test_multiturn.py` | 3 | Memory across turns, the memory limit, staying on topic over a long chat |
| `evals/cost.py` | 4 | What one golden-set run costs, in tokens, money and time |
| `tests/test_perf.py` | 5 | Your cost code, and a small load test against a real local server |

Each file starts with a single `TODO` line. Replace it with the code from that step of the lesson.

## What's provided

| File | What it is |
|---|---|
| `evals/conversation.py` | `turn()` and `run_script()`: play the chat window, and check the rules on every turn |
| `evals/load.py` | `load_test()`: many simulated customers against the ShopBot server |
| `data/golden.jsonl`, `evals/golden.py` | Tuesday's golden set and its loader, for the cost report |
| `day4.py` | The commands above |
| `tools/locustfile.py` | Optional: the same load test with Locust (install: [Week 10 setup](../../../00-setup/week-10.md)) |
| `conftest.py`, `starter_path.py` | The `ask` fixture and `--live`; let Python find `../shopbot/` and `../shared/` |

ShopBot itself, and `server.py` (ShopBot over HTTP), are in [`../shopbot/`](../shopbot/README.md).

Stuck? The finished folder is [`../solutions/day-4/`](../solutions/day-4/).
