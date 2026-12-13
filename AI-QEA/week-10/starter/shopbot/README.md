# ShopBot

The QA Shop's customer-support chatbot: the system you test all week. **Provided: you never edit it.** Every day's folder uses this one copy.

## Talk to it

From any day folder:

```powershell
python ../shopbot/chat.py
```

Type a question and press Enter; press Enter on an empty line to stop. Under each answer you see what a tester checks: the intent, the order number, and the documents it answered from.

| Command | What it does |
|---|---|
| `python ../shopbot/chat.py` | A chat with the fake model: offline, instant, the same answer every time |
| `python ../shopbot/chat.py "Where is order 67890?"` | One question, one answer |
| `python ../shopbot/chat.py --live` | The same with the real model (Claude Code) |
| `python server.py` (from this folder) | ShopBot over HTTP, for Thursday's load test. Ctrl+C stops it. `--live` for the real model |

## What's inside

| File | What it does |
|---|---|
| `bot.py` | `ask(message, history=None, llm=None)`: answers one message and returns `intent`, `slots`, `reply`, `sources`, `usage`. Every test and evaluation calls it |
| `retrieval.py` | Finds the two policy paragraphs that share the most words with the question |
| `orders.py` | Finds the 5-digit order number and looks its status up |
| `reply.py` | The model's instructions and the JSON format its reply must have, with a safe fallback |
| `guardrails.py` | Blocks known attacks before the model, and removes secrets from replies (Friday) |
| `docs/` | The four policy documents: the only things ShopBot may answer from |
| `data/orders.json` | The four orders: 12345 shipped, 67890 processing, 24680 delivered, 13579 cancelled |
| `chat.py`, `server.py` | Talk to ShopBot; serve it over HTTP |

How one message flows through these files: [Monday's lesson, "Where a chatbot can go wrong"](../../day-1-llm-and-chatbot-testing-fundamentals.md#where-a-chatbot-can-go-wrong).
