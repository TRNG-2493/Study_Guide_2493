# Week 10 · Monday: LLM & Chatbot Testing Fundamentals

Your folder for [Monday's lesson](../../day-1-llm-and-chatbot-testing-fundamentals.md). Run every command from inside this folder (`day-1`), with your virtual environment active.

**Today in one sentence:** ShopBot, the QA Shop's support chatbot, is provided and working. You talk to it, then write five small test files that catch the most common chatbot bugs.

## Commands

| Command | What it does |
|---|---|
| `python ../shopbot/chat.py` | Chat with ShopBot. Press Enter on an empty line to stop |
| `python ../shopbot/chat.py "Do you ship to Canada?"` | One question, one answer (also your setup check) |
| `python -m pytest tests` | Run your tests |

Everything uses the **fake model**: offline, instant, the same answer every time. Add **`--live`** to any command to use the real model (Claude Code) instead.

## What you write

| File | Step | It catches |
|---|---|---|
| `tests/test_intents.py` | 3 | The bot misunderstands what the customer wants |
| `tests/test_orders.py` | 4 | The bot makes up an order status |
| `tests/test_phrasing.py` | 5 | One way of asking works, another doesn't |
| `tests/test_same_answer.py` | 6 | The answer changes when it shouldn't |
| `tests/test_bot_code.py` | 7 | A broken model reply crashes the bot |

Each file starts with a single `TODO` line. Replace it with the code from that step of the lesson.

## What's provided

| File | What it is |
|---|---|
| `conftest.py` | The `ask` fixture your tests use, and the `--live` option |
| `starter_path.py` | Lets Python find `../shopbot/` and `../shared/` |

ShopBot itself is in [`../shopbot/`](../shopbot/README.md), shared by every day.

Stuck? The finished folder is [`../solutions/day-1/`](../solutions/day-1/).
