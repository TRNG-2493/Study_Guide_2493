# ShopBot

The QA Shop's customer-support chatbot, exactly as you tested it in Week 10. **Provided: you never edit it.** Every Week 11 day folder uses this one copy.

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

## What's inside

| File | What it does |
|---|---|
| `bot.py` | `ask(message, history=None, llm=None)`: answers one message and returns `intent`, `slots`, `reply`, `sources`, `usage`. Every test and evaluation calls it |
| `retrieval.py` | Finds the two policy paragraphs that share the most words with the question |
| `orders.py` | Finds the 5-digit order number and looks its status up |
| `reply.py` | The model's instructions (`SYSTEM_PROMPT`) and the JSON format its reply must have, with a safe fallback |
| `guardrails.py` | Blocks known attacks before the model, and removes secrets from replies |
| `docs/` | The four policy documents: the only things ShopBot may answer from |
| `data/orders.json` | The four orders: 12345 shipped, 67890 processing, 24680 delivered, 13579 cancelled |
| `chat.py` | Talk to ShopBot |

How one message flows through these files: [Week 10 Monday, "Where a chatbot can go wrong"](../../../week-10/day-1-llm-and-chatbot-testing-fundamentals.md#where-a-chatbot-can-go-wrong).
