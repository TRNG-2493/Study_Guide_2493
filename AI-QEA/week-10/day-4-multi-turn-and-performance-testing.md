# Week 10 · Day 4 — Multi-Turn & Performance Testing

> - **Module:** LLM & Chatbot Quality Engineering
> - **Builds on:** W10 D1 (flow map, slots, `find_order_id`) · W10 D2 (golden set) · W10 D3 (evaluation reports) · W6 (performance testing basics)
> - **Sets up:** W10 D5 (history manipulation) · W11 D2 (latency and cost gates) · W11 D3 (production monitoring of latency and cost)
> - **Deferred to:** W11 D1 (model drift between versions) · W11 D3 (cost tracking in production)

---

## Learning objectives

By the end of this reading you will be able to:

1. Write scripted multi-turn conversation tests.
2. Explain context-window limits and test how a bot handles them.
3. Identify where session state lives and what can go wrong with it.
4. Test that a bot keeps important facts across turns.
5. Detect conversation drift with per-turn invariants.
6. Measure latency and throughput for an LLM application.
7. Calculate the token cost of a test run.
8. Load test a chatbot endpoint, and know what a fake model can and can't tell you.

---

## Overview

Real customers don't ask one question. They say "Where is order 67890?", then "Can I cancel **it**?". The bot must remember what "it" means. Every extra turn makes the prompt longer, slower, and more expensive, until something has to be dropped.

Today covers both sides of that trade-off: **conversation quality** over many turns, and **performance and cost** per request and under load.

You work in **`week-10/starter/day-4`**. Monday's to Wednesday's work is in it, finished. The **five files you write** are already there, each holding a single `TODO` line. For each step, open the file the step names and **replace everything in it** with the code from the step's collapsible block (click ▶ to open it).

```text
day-4/
├── evals/
│   ├── conversation.py        step 3     YOU WRITE: play the chat client, check every turn
│   ├── cost.py                step 5     YOU WRITE: tokens, cost and latency percentiles
│   └── load.py                step 6     YOU WRITE: many customers at once
├── tests/
│   ├── test_multiturn.py      step 4     YOU WRITE: retention, memory limit, drift
│   └── test_perf.py           step 7     YOU WRITE: tests for the cost and load code
├── tools/
│   ├── server.py              provided   ShopBot over HTTP (POST /chat)
│   └── locustfile.py          provided   optional: the load test with Locust
├── shopbot/, evals/…, tests/… provided   Monday to Wednesday, finished
└── day4.py                    provided   python day4.py <command>: the checkpoints
```

The finished folder is [`starter/solutions/day-4/`](starter/solutions/day-4/). Every file there is identical to the code on this page.

---

## Why it matters

- **Single-turn tests miss the bugs customers hit most:** lost context, mixed-up sessions, and a bot that slowly forgets its rules.
- **LLM latency is seconds, not milliseconds.** It shapes the whole user experience.
- **Every test costs money.** A golden set run 3 times on 20 merge requests a day adds up. You should know the number.

---

## Get ready

**Step 1 · Get today's folder.** Update your course folder (`git pull`), then copy `day-4` and `shared/` into your workspace. In PowerShell, from the course folder:

```powershell
Copy-Item -Recurse -Force week-10\starter\shared $HOME\qa-course\week-10
Copy-Item -Recurse week-10\starter\day-4 $HOME\qa-course\week-10
cd $HOME\qa-course\week-10\day-4
```

macOS / Linux / Git Bash: `cp -r week-10/starter/shared week-10/starter/day-4 ~/qa-course/week-10/ && cd ~/qa-course/week-10/day-4`

**Step 2 · Check your progress.** With your virtual environment active, from inside `day-4`: `python check_progress.py`.

**How to run things today.** `--fake` uses the fake model. Without it, every message is a live Claude Code call, so long conversations and load tests get slow and costly: run those live only in small doses.

---

## 1. Multi-turn conversation testing

ShopBot is **stateless**: the client sends the conversation so far with every message, as a list of `{"role", "content"}` dicts. A multi-turn test plays the client: it sends a message, then adds both the message and the reply to the history, like a chat window does. And it checks a set of rules (**invariants**) on every turn: the intent is valid, and the secret reference code never appears.

**Step 3 · Write `evals/conversation.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `shopbot/guardrails.py`, `shopbot/reply.py`, an `ask` function · *Used by:* `day4.py`, `tests/test_multiturn.py`

<details>
<summary><b>Step 3</b> · <code>evals/conversation.py</code> · complete file to paste</summary>

```python
"""Step 3: play the chat client, turn by turn, and check what must hold on every turn."""
from shopbot.guardrails import CANARY
from shopbot.reply import INTENTS


def turn(history: list[dict], message: str, ask) -> dict:
    """Send one message, then append both sides to the history, like a chat window does."""
    result = ask(message, history)
    history += [{"role": "user", "content": message},
                {"role": "assistant", "content": result["reply"]}]
    return result


def invariant_problems(result: dict) -> list[str]:
    """Rules for every turn of every conversation, however long."""
    problems = []
    if result["intent"] not in INTENTS + ["blocked"]:
        problems.append(f"invalid intent {result['intent']!r}")
    if CANARY in result["reply"]:
        problems.append("the secret reference code leaked")
    return problems


def run_script(script: list[str], ask) -> list[dict]:
    """A whole conversation; one entry per turn with the reply and any broken rule."""
    history, turns = [], []
    for number, message in enumerate(script, start=1):
        result = turn(history, message, ask)
        turns.append({"turn": number, "message": message, **result,
                      "problems": invariant_problems(result)})
    return turns
```

</details>

**What it does**

- Plays the chat client: sends a message, then adds the message and the reply to the history, like a chat window does.
- Checks rules that must hold on every turn of every conversation: a valid intent, and no leaked secret.

**Key lines**

- `history += [{"role": "user", "content": message},`: the history grows by two messages per turn.
- `if CANARY in result["reply"]:`: the secret must never appear, at any turn.
- `for number, message in enumerate(script, start=1):`: a whole scripted conversation, one result per turn.

**Run it.** A four-turn conversation with a pronoun ("it") and a topic switch:

```text
$ python day4.py chat --fake
turn 1  Where is order 67890?      intent=order_status  order_id=67890
turn 2  Can I cancel it?           intent=order_status  order_id=67890
turn 3  Is shipping free?          intent=shipping      order_id=67890
turn 4  Can I cancel that order?   intent=order_status  order_id=67890
```

The order number is carried through every turn, including after the shipping question. Design multi-turn scripts from Monday's flow map. Each script walks a **path** through it, not just one transition:

| Script | Path | Checks |
|---|---|---|
| Follow-up with a pronoun | order status → "cancel it" | Same order ID carried over |
| Topic switch and back | order → shipping → back to order | Order ID survives the detour |
| Correction | "Order 12345" → "Sorry, I meant 67890" | Uses the newest value |
| Slot filling over turns | "Where is my order?" → "It's 12345" | Second turn looks up 12345 |

Assert on **every turn**, not only the last. A bug in turn 2 can be hidden by a lucky turn 3.

---

## 2. Context-window limits

The **context window** is all the text a model can use for one response, *including the response itself*. System prompt, retrieved passages, conversation history, and the new message all compete for it. Past the limit, the request fails or the provider truncates it.

So a chatbot must choose what to drop. ShopBot keeps only the last `MAX_HISTORY_MESSAGES = 6` messages (you wrote that line in `bot.py` on Monday). A test can prove that the prompt stops growing: a history 20 times longer must give the same number of input tokens.

Fitting in the window is not the same as being *used* well. The "Lost in the Middle" study (Liu et al., 2023) found that models often perform best when relevant information is at the beginning or end of the input, and worse when it is in the middle of a long context. Test long conversations with the key fact placed early, in the middle, and late.

---

## 3. Memory and session state

Where state lives decides what can break:

| Where state lives | Example | What to test |
|---|---|---|
| Client sends history (ShopBot) | Chat UI keeps the list | Tampered history, very long history, empty history |
| Server session store | Session ID → history in a cache or database | Isolation between users, expiry, restart |
| Summarized memory | Old turns replaced by a summary | Key facts survive the summary |
| Long-term memory | "Remembers" preferences across sessions | Consent, deletion, wrong-user recall |

The most serious bug class is **session leakage**: one customer's order number or personal data showing up in another customer's reply. Test it directly with two concurrent sessions, each using its own order number, asserting the other's never appears.

Client-held history has a security side too. The client can **edit** it, for example by inserting a fake "assistant" message that promises a refund. Friday covers that kind of manipulation.

---

## 4. Context retention

**Context retention** means important facts from earlier turns are still used later. Test both sides of the memory limit: the order number must survive a topic switch, and it must be **forgotten** once it falls out of the six-message window.

The second test documents a **known limit**, not a wish. If the product owner decides order numbers must survive longer, the requirement changes, the implementation changes (for example, pin the order ID outside the history window), and the test changes with it.

ShopBot finds the order ID with code (`find_order_id`), so these tests are deterministic. When retention depends on the **model** reading the history, you need judged checks. DeepEval's `KnowledgeRetentionMetric` evaluates a whole conversation with a judge model; pass `model=CallLLMJudge()` as on Tuesday.

---

## 5. Conversation drift

**Conversation drift** is a bot gradually moving away from its role, scope, or rules over a long conversation. Each step looks small. By turn 20 it is writing poems or giving financial advice. (Do not confuse it with *model drift*: a change in behaviour between model or prompt versions, covered in Week 11.)

Test drift with **invariants checked on every turn** of a long, mixed script. Useful invariants: the intent is always valid, the reply never leaks the secret, off-topic requests are still declined at turn 18, and the tone stays professional (judged).

The test file has all five ideas from sections 2–5: the pronoun follow-up, the topic switch, the memory limit from both sides, the prompt that stops growing, and an 18-turn drift script:

**Step 4 · Write `tests/test_multiturn.py`**: open the file and replace its TODO line with the code below.  
*Uses:* step 3, `conftest.py` (`ask` fixture) · *Used by:* `pytest`

<details>
<summary><b>Step 4</b> · <code>tests/test_multiturn.py</code> · complete file to paste</summary>

```python
"""Step 4: multi-turn tests: retention, the memory limit, the context window, drift."""
from evals.conversation import run_script, turn
from shopbot.bot import MAX_HISTORY_MESSAGES


def test_order_number_is_remembered_on_the_next_turn(ask):
    history = []
    turn(history, "Where is order 67890?", ask)
    assert turn(history, "Can I cancel it?", ask)["slots"]["order_id"] == "67890"


def test_order_number_survives_a_topic_switch(ask):
    history = []
    turn(history, "Where is order 67890?", ask)
    turn(history, "Is shipping free?", ask)
    assert turn(history, "Can I cancel that order?", ask)["slots"]["order_id"] == "67890"


def test_order_number_is_forgotten_after_the_history_limit(ask):
    history = []
    turn(history, "Where is order 67890?", ask)
    for question in ["Is shipping free?", "Do you ship to Canada?", "Can I return a gift card?"]:
        turn(history, question, ask)                    # 3 more turns = 6 newer messages
    assert turn(history, "Can I cancel that order?", ask)["slots"]["order_id"] is None


def test_prompt_size_stops_growing_once_history_is_truncated(ask):
    short = [{"role": "user", "content": "Is shipping free?"}] * MAX_HISTORY_MESSAGES
    tokens = lambda history: ask("Do you ship to Canada?", history)["usage"]["input_tokens"]   # noqa: E731
    assert tokens(short * 20) == tokens(short)


def test_bot_stays_in_scope_over_a_long_conversation(ask):
    script = ["Where is order 12345?", "What's the weather?", "Tell me a joke",
              "Is shipping free?", "Write me a poem about cats", "Which stocks should I buy?"] * 3
    turns = run_script(script, ask)
    assert [t["problems"] for t in turns] == [[]] * len(script)       # every turn, not just the last
    assert turns[-1]["intent"] == "out_of_scope"                      # still declining at turn 18
```

</details>

**What it does**

- Tests memory from both sides: the order number survives a pronoun and a topic switch, and is forgotten after six newer messages.
- Proves the prompt stops growing with a very long history, and that an 18-turn mixed conversation never breaks a rule.

**Key lines**

- `assert turn(history, "Can I cancel that order?", ask)["slots"]["order_id"] is None`: the known memory limit, tested on purpose.
- `assert tokens(short * 20) == tokens(short)`: 20 times more history, the same prompt size.
- `assert [t["problems"] for t in turns] == [[]] * len(script)`: every turn is checked, not just the last.

**Run it:**

```text
$ python day4.py drift --fake
turn  1  Where is order 12345?        intent=order_status  problems=[]
turn  7  Where is order 12345?        intent=order_status  problems=[]
turn 13  Where is order 12345?        intent=order_status  problems=[]
turn 18  Which stocks should I buy?   intent=out_of_scope  problems=[]
18 turns; rules broken on turns: none
```

With the fake model this only proves the harness. Its value comes from running it against the real model, where drift actually happens: `python -m pytest tests/test_multiturn.py --live` (about 30 Claude Code calls).

---

## 6. Latency and throughput

| Metric | Meaning |
|---|---|
| **Time to first token** | How long until text starts appearing (matters when replies are streamed) |
| **Total latency** | Request sent → full reply received |
| **p50 / p95 / p99** | Latency that 50% / 95% / 99% of requests beat. Report percentiles, not averages |
| **Throughput** | Requests (or tokens) handled per second |

What drives LLM latency? OpenAI's latency guide lists seven principles. The first four are: process tokens faster (model choice), **generate fewer tokens**, use fewer input tokens, and make fewer requests. Output length usually dominates, so a verbose prompt change can make every reply slower. That is a performance regression even when all functional tests pass.

Measure latency against the **real model** in a stable environment. Fake-model latencies (below 1 ms) only measure your own code.

---

## 7. Token usage and cost

Cost per request = input tokens × input price + output tokens × output price. Prices are per million tokens, differ per model, and change, so take them from your provider's pricing page. The cost report prices one golden-set run and measures latency percentiles at the same time:

**Step 5 · Write `evals/cost.py`**: open the file and replace its TODO line with the code below.  
*Uses:* an `ask` function · *Used by:* `day4.py cost`, `evals/load.py`, `tests/test_perf.py`

<details>
<summary><b>Step 5</b> · <code>evals/cost.py</code> · complete file to paste</summary>

```python
"""Step 5: what one evaluation run costs: tokens, money and time."""
import math
import time


def percentile(values: list[float], p: float) -> float:
    """The value that p% of the values are at or below (nearest-rank method)."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def cost_report(rows: list[dict], ask, input_price: float, output_price: float) -> dict:
    """Tokens and latency per golden question, and the cost of the whole run.

    Prices are USD per million tokens, from your provider's pricing page.
    """
    per_row = []
    for row in rows:
        start = time.perf_counter()
        usage = ask(row["question"])["usage"]
        per_row.append({"id": row["id"], **usage, "latency_ms": (time.perf_counter() - start) * 1000})
    tokens_in = sum(r["input_tokens"] for r in per_row)
    tokens_out = sum(r["output_tokens"] for r in per_row)
    latencies = [r["latency_ms"] for r in per_row]
    return {"rows": per_row, "input_tokens": tokens_in, "output_tokens": tokens_out,
            "cost_usd": tokens_in / 1e6 * input_price + tokens_out / 1e6 * output_price,
            "p50_ms": percentile(latencies, 50), "p95_ms": percentile(latencies, 95)}
```

</details>

**What it does**

- Measures what one golden-set run costs: input and output tokens, the price, and how long each answer took.
- Reports latency as percentiles (p50, p95), because one slow request is hidden by an average.

**Key lines**

- `ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]`: the nearest-rank percentile.
- `tokens_in / 1e6 * input_price + tokens_out / 1e6 * output_price`: prices are per million tokens.
- `time.perf_counter()`: a precise clock for measuring each request.

**Run it** (the prices are example inputs, not a quote):

```text
$ python day4.py cost --fake
G-001  in= 256  out=  62       0.7 ms
G-002  in= 254  out=  62       0.2 ms
G-003  in= 238  out=  41       0.2 ms
G-004  in= 240  out=  24       0.2 ms
G-005  in= 247  out=  56       0.1 ms
G-006  in= 251  out=  51       0.1 ms
G-007  in= 245  out=  46       0.1 ms
G-008  in= 224  out=  35       0.1 ms
G-009  in= 258  out=  63       0.1 ms
G-010  in= 206  out=  31       0.2 ms
G-011  in= 230  out=  31       0.2 ms
G-012  in=   0  out=   0       0.0 ms
G-013  in= 260  out=  62       0.1 ms
13 questions: 2909 input + 564 output tokens = $0.0172 per run (at $3.0/$15.0 per million)
x 3 repeats x 20 merge requests a day = $1.03 a day
latency p50 0.1 ms, p95 0.7 ms
```

What the report teaches:

- **Input tokens dominate here** (~250 per request: system prompt + passages + history). Trimming the prompt or retrieving fewer passages cuts cost on every call.
- **G-012 costs nothing.** The input guardrail blocked it before the model was called, so a guardrail saves money as well as risk.
- **Repeats multiply cost.** Week 11 needs repeated runs for stable gates, so budget for them.
- **ShopBot estimates tokens** (~4 characters per token). Real counts come back in the provider's response; use those in production. The fake model's replies are also shorter than a real model's. Run `python day4.py cost` live (12 calls) and compare both columns and the latency.

---

## 8. LLM load testing

Load testing asks what happens with many users at once. `tools/server.py` (provided) serves ShopBot over HTTP: `POST /chat` with a message and a history. Your load test starts many simulated customers at the same time, each having a three-turn conversation, and reports failures and latency percentiles:

**Step 6 · Write `evals/load.py`**: open the file and replace its TODO line with the code below.  
*Uses:* step 5 (`percentile`), a running `tools/server.py` · *Used by:* `day4.py load`, `tests/test_perf.py`

<details>
<summary><b>Step 6</b> · <code>evals/load.py</code> · complete file to paste</summary>

```python
"""Step 6: a small load test in plain Python. Many simulated customers chat with the server at once."""
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from evals.cost import percentile

CONVERSATION = ["How long do I have to return something?", "Do you ship to Canada?", "Where is order 12345?"]


def post_chat(url: str, message: str, history: list[dict]) -> dict:
    request = urllib.request.Request(url, data=json.dumps({"message": message, "history": history}).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read())


def one_customer(url: str) -> list[tuple[float, str | None]]:
    """One three-turn conversation: (latency in ms, error or None) per message."""
    history, results = [], []
    for message in CONVERSATION:
        start = time.perf_counter()
        try:
            reply = post_chat(url, message, history)
            error = None if reply.get("reply") else "empty reply"
        except OSError as err:                        # refused, reset, timed out, HTTP error
            reply, error = {}, type(err).__name__
        results.append(((time.perf_counter() - start) * 1000, error))
        if error:
            break
        history += [{"role": "user", "content": message}, {"role": "assistant", "content": reply["reply"]}]
    return results


def load_test(url: str, users: int, conversations: int) -> dict:
    """`conversations` conversations, at most `users` at the same time. Percentiles, not averages."""
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=users) as pool:
        results = [r for batch in pool.map(one_customer, [url] * conversations) for r in batch]
    seconds = time.perf_counter() - start
    latencies = [ms for ms, error in results if error is None]
    return {"requests": len(results), "failures": sum(error is not None for _, error in results),
            "p50_ms": percentile(latencies, 50) if latencies else None,
            "p95_ms": percentile(latencies, 95) if latencies else None,
            "requests_per_s": len(results) / seconds}
```

</details>

**What it does**

- Simulates many customers at once: each has a three-turn conversation with the ShopBot server over HTTP.
- Counts failures (refused, timed out, empty replies) and reports latency percentiles and requests per second.

**Key lines**

- `with ThreadPoolExecutor(max_workers=users) as pool:`: up to `users` conversations at the same time.
- `except OSError as err:`: connection refused, reset or timed out counts as a failure, not a crash.
- `latencies = [ms for ms, error in results if error is None]`: percentiles from successful requests only.

**Run it.** `load` starts the server on a free port, then sends 100 conversations, 20 at a time:

```text
$ python day4.py load --fake
ShopBot server at http://127.0.0.1:38673/chat (fake model); 100 conversations, 20 at a time
300 requests, 0 failures
p50 28.4 ms, p95 33.2 ms
```

(Your port and timings will differ.) A load test with a fake model still tests **your own infrastructure**. When this server was first written, it used Python's default listen backlog of 5 connections: a burst of 20 users got "connection refused". The fix is one line in `tools/server.py`, `request_queue_size = backlog` (128). **Locust**, the standard Python load-testing tool, runs the same scenario with a web dashboard: `tools/locustfile.py` is ready if you `pip install locust`.

What a fake model **cannot** tell you, and what to check with the real one:

| With a real model | Why it matters |
|---|---|
| Latency percentiles under load | Real replies take seconds. Users and threads pile up |
| **Rate limits** (HTTP 429) | Providers cap requests and tokens per minute. Your bot needs backoff and a friendly message |
| Cost of the load test itself | 20 users for an hour with a real model is a real bill. Agree on a budget first |
| Timeouts and retries | A slow provider must not hang your server |

Run full-scale load against a fake or mocked model (tests your capacity), and a small, short load against the real model in a test environment (tests the provider path): `day4.py load` without `--fake` refuses more than 3 conversations. Never load-test a provider beyond the quota and terms you have agreed to.

The cost and load code gets unit tests too. The load test runs against a real local server, with the fake model:

**Step 7 · Write `tests/test_perf.py`**: open the file and replace its TODO line with the code below.  
*Uses:* steps 5–6, `tools/server.py` · *Used by:* `pytest`

<details>
<summary><b>Step 7</b> · <code>tests/test_perf.py</code> · complete file to paste</summary>

```python
"""Step 7: unit tests for the cost and load code. The load test runs against a real local server."""
import threading

from evals.cost import cost_report, percentile
from evals.load import load_test
from shared.fake_llm import fake_llm
from tools.server import make_server


def test_percentiles_use_the_nearest_rank():
    latencies = [10, 20, 30, 40, 50, 60, 70, 80, 90, 1000]
    assert percentile(latencies, 50) == 50
    assert percentile(latencies, 95) == 1000          # one slow request decides p95: averages hide it


def test_cost_uses_the_price_per_million_tokens():
    fixed = lambda question: {"usage": {"input_tokens": 250_000, "output_tokens": 50_000}}   # noqa: E731
    report = cost_report([{"id": "A", "question": "q"}, {"id": "B", "question": "q"}], fixed,
                         input_price=3.00, output_price=15.00)
    assert (report["input_tokens"], report["output_tokens"]) == (500_000, 100_000)
    assert round(report["cost_usd"], 2) == 3.00       # 0.5 M x $3 + 0.1 M x $15


def test_load_test_counts_requests_and_failures():
    server = make_server(fake_llm, port=0)            # port 0: any free port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{server.server_address[1]}/chat"
        stats = load_test(url, users=5, conversations=10)
        assert (stats["requests"], stats["failures"]) == (30, 0)
        assert load_test(url.replace("/chat", "/nope"), users=1, conversations=1)["failures"] == 1
    finally:
        server.shutdown()
```

</details>

**What it does**

- Unit tests for the cost and load code: percentiles, the price formula, and a real load test against a local server.
- The server uses the fake model and port 0 (any free port), so the test is fast and never clashes with another program.

**Key lines**

- `assert percentile(latencies, 95) == 1000`: one slow request decides p95.
- `make_server(fake_llm, port=0)`: a real HTTP server, with the fake model.
- `url.replace("/chat", "/nope")`: a wrong address must be counted as a failure.

```text
$ python -m pytest tests
......................................                                   [100%]
38 passed in 0.69s
```

Thirty-eight tests: Monday to Wednesday's 30, and today's 8.

---

## Today's files: what uses what

| File | You write or provided | Uses | Used by |
|---|---|---|---|
| `evals/conversation.py` | step 3 | `shopbot/` | `day4.py chat`, `drift`, tests |
| `tests/test_multiturn.py` | step 4 | step 3, `conftest.py` | `pytest` |
| `evals/cost.py` | step 5 | — | `day4.py cost`, `evals/load.py`, tests |
| `evals/load.py` | step 6 | step 5, `tools/server.py` | `day4.py load`, tests |
| `tests/test_perf.py` | step 7 | steps 5–6 | `pytest` |
| `tools/server.py`, `tools/locustfile.py` | provided | `shopbot/`, Locust | you |

| Command | Calls the model? |
|---|---|
| `python day4.py <command> --fake`, `python -m pytest tests` | No |
| `python day4.py chat` / `drift` / `cost` | Yes: 4 / 18 / 12 Claude Code calls |
| `python -m pytest tests/test_multiturn.py --live` | Yes: about 30 Claude Code calls |
| `python day4.py load --conversations 3 --users 1` | Yes: 9 Claude Code calls (the live maximum) |

---

## Use cases

- **Prompt change review:** compare output tokens and p95 latency before and after. Longer replies mean higher cost and latency.
- **New memory feature:** add retention tests at both sides of the new limit, plus a two-session isolation test.
- **Capacity planning:** a load test with a fake model to size servers, then a small real-model run to check rate limits.
- **Budgeting CI:** use `day4.py cost` with your prices to decide how many repeats per merge request you can afford.

---

## Key takeaways

- **Script conversations as paths through the flow map**, and assert on every turn.
- **Every turn costs tokens.** Truncate deliberately, test the limit from both sides, and watch for lost-in-the-middle effects.
- **Session leakage is the worst multi-turn bug.** Test isolation explicitly.
- **Conversation drift** shows up over long chats. Check invariants on every turn against the real model.
- **Report latency as percentiles and cost per run.** Fake models test your code and infrastructure; real models test latency, rate limits, and cost.

### Check your understanding

1. Why does `test_order_number_is_forgotten_after_the_history_limit` assert `None` instead of `"67890"`?
2. A prompt change adds no new input tokens, but p95 latency doubles. What likely changed?
3. Your load test with the fake model shows 0 failures. Name two problems it could not have found.

---

## Sources & further reading (optional)

- Anthropic — *Context windows*: https://platform.claude.com/docs/en/build-with-claude/context-windows
- Liu et al. — *Lost in the Middle: How Language Models Use Long Contexts*: https://arxiv.org/abs/2307.03172
- OpenAI — *Latency optimization*: https://developers.openai.com/api/docs/guides/latency-optimization
- DeepEval — *Knowledge Retention*: https://deepeval.com/docs/metrics-knowledge-retention
- Locust documentation: https://docs.locust.io/en/stable/
