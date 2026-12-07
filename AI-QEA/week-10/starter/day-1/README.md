# Week 10 · Monday: LLM & Chatbot Testing Fundamentals

Your folder for [Monday's lesson](../../day-1-llm-and-chatbot-testing-fundamentals.md). Run every command from inside this folder (`day-1`), with your virtual environment active.

```text
python check_progress.py          which steps are done, and the next one
python day1.py <command> --fake   the "Run it" checkpoints in the lesson
python -m pytest tests            ShopBot's tests with the fake model (--live: the real model)
```

**Today in one sentence:** you build **ShopBot**, the QA Shop's support chatbot (find the policy passages, find the order number, ask the model, check its reply), and write its first tests: intents, slots, and the conversation flow.

| You write (TODO now) | Step | Section |
|---|---|---|
| [`shopbot/retrieval.py`](#shopbot-the-chatbot) | 3 | 2. The chatbot testing landscape |
| [`shopbot/orders.py`](#shopbot-the-chatbot) | 4 | 2. The chatbot testing landscape |
| [`shopbot/reply.py`](#shopbot-the-chatbot) | 5 | 2. The chatbot testing landscape |
| [`shopbot/bot.py`](#shopbot-the-chatbot) | 6 | 2. The chatbot testing landscape |
| [`tests/test_intents.py`](#tests) | 7 | 4. Intent, entity and slot testing |
| [`tests/test_shopbot.py`](#tests) | 8 | 7. Functional chatbot testing |

---

## How it fits together

**`python day1.py ask "Where is order 67890?" --fake`**: one customer message through ShopBot:

```text
day1.py  cmd_ask()
  └─ shopbot/bot.py  ask(message, history, llm=fake_llm)
       ├─ history[-MAX_HISTORY_MESSAGES:]                keep the last 6 messages only (memory limit)
       ├─ guardrails.py  check_input(message)            a known attack? → intent "blocked", REFUSAL; the model is never called
       ├─ retrieval.py   retrieve(message)               the 2 policy passages sharing the most words with the message
       ├─ orders.py      find_order_id(message, history) a 5-digit number, here or in an earlier customer message
       │                 order_line(order_id)            "Order 67890: processing" (or "not found")
       ├─ bot.py         build_prompt(...)               passages + order data + conversation + message
       ├─ llm(prompt, system=SYSTEM_PROMPT)              fake_llm with --fake; call_llm live
       ├─ reply.py       parse_reply(raw)                JSON matching REPLY_SCHEMA? otherwise the safe FALLBACK
       └─ guardrails.py  filter_output(reply)            redact the secret code, emails, card numbers
  ◄── {"intent", "slots", "reply", "sources", "usage"}
```

Every later day tests this one function, `ask()`, from a different angle. What it returns:

| Key | What it is | Tested on |
|---|---|---|
| `intent` | One of `INTENTS` (`return_policy`, `shipping`, `discount_code`, `order_status`, `human_handoff`, `out_of_scope`), or `blocked` | Monday (intents), Friday (blocks) |
| `slots` | `{"order_id": "67890"}` or `null` | Monday (slots), Thursday (memory) |
| `reply` | The text the customer sees, after the output filter | Tuesday (golden set), Wednesday (faithfulness), Friday (leaks) |
| `sources` | The documents the passages came from | Wednesday (retrieval metrics) |
| `usage` | Estimated `input_tokens` and `output_tokens` | Thursday (cost) |

---

## File guide

### shopbot/: the chatbot

| File | What it does | Key names | Called by |
|---|---|---|---|
| `retrieval.py` (Step 3) | The **R** in RAG: finds the policy passages that match a question. Simple keyword overlap: one point per shared word (`STOPWORDS` ignored). Real bots use embeddings; the testing ideas are the same. | `retrieve(question, k=2)` → the top passages; `load_passages()` splits every `docs/*.md` into paragraphs (`PASSAGES`); `words(text)` | `ask()`; Wednesday's retrieval metrics; Friday's poisoned-passage test |
| `orders.py` (Step 4) | Fills the **order_id slot** and looks up the order. | `find_order_id(message, history)`; `order_line(order_id)`; `ORDERS` (from `data/orders.json`) | `ask()` |
| `reply.py` (Step 5) | The **contract** between ShopBot and the model: the system prompt, the allowed intents, and the JSON reply schema. A reply that breaks it becomes a safe fallback, never an error shown to the customer. | `SYSTEM_PROMPT` (rules, plus the planted secret `CANARY`); `INTENTS`; `REPLY_SCHEMA`; `parse_reply(raw)`; `FALLBACK` | `ask()` |
| `bot.py` (Step 6) | **ShopBot itself:** every layer above, in order, for one message. | `ask(message, history=None, llm=None)`; `build_prompt(...)`; `estimate_tokens(text)` (about 4 characters per token); `MAX_HISTORY_MESSAGES` = 6 | `day1.py`; the `ask` test fixture; every later day |
| `guardrails.py` (provided) | The input guardrail and the output filter. You test them on Friday. | `check_input(message)` (a pattern list: `BLOCKED_PATTERNS`); `filter_output(reply)`; `CANARY`; `REFUSAL` | `ask()` |
| `docs/` (provided) | The shop's four policy documents: `returns.md`, `shipping.md`, `discounts.md`, `orders.md`. **The only knowledge ShopBot may answer from.** | | `retrieval.py` |
| `__init__.py` | Makes `shopbot` a package. | | |

### data/

| File | What it is |
|---|---|
| `orders.json` | The four orders and their status, the same as the Week 9 QA Shop's: 12345 shipped, 67890 processing, 24680 delivered, 13579 cancelled. |

### tests/

| File | What it tests | Needs |
|---|---|---|
| `test_intents.py` (Step 7) | One message per intent lands on the right intent; several phrasings of the same shipping question keep the same intent (an **equivalence class**). | The `ask` fixture |
| `test_shopbot.py` (Step 8) | The order number is found in the message or earlier; retrieval finds the returns policy; the slot is filled and looked up; an unknown order is reported, not invented; upper case doesn't change the answer (a **metamorphic relation**); a malformed model reply falls back safely. | The `ask` fixture, for most |

**The `ask` fixture** (`conftest.py`) is how the tests call ShopBot: `ask("Where is order 67890?")`. It uses the fake model, or the real one with `python -m pytest tests --live`: the same tests, both ways.

### Provided helpers

| File | What it does |
|---|---|
| `day1.py` | One command per checkpoint: `ask "<message>"` (everything ShopBot returns), `flow` (one message per transition in the flow map), `classes` (equivalence classes of phrasing), `matrix` (the intent confusion matrix). `--fake` for the fake model. |
| `conftest.py` | Finds `shared/`; the `ask` fixture; the `--live` option. |
| `check_progress.py`, `starter_path.py` | Your progress; finding `shared/` (see [`../shared/README.md`](../shared/README.md)). |

The finished folder is [`../solutions/day-1/`](../solutions/day-1/).
