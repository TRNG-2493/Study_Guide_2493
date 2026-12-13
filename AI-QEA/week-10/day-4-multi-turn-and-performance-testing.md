# Week 10 · Day 4 — Multi-Turn & Performance Testing

## What you'll do today

So far every test asked ShopBot **one** question. Real customers have conversations: "Where is order 67890?", then "Can I cancel **it**?". ShopBot has to remember what "it" means. And every extra message makes the next request longer, slower and more expensive, until something has to be dropped.

Today covers both sides of that trade-off:

- **Conversation quality:** does ShopBot remember what it should, forget what it must, and keep to its rules over a long chat?
- **Performance and cost:** how fast is it, what does a test run cost, and what happens when many customers chat at once?

You write three small files:

| Step | You write | It checks |
|---|---|---|
| 3 | `tests/test_multiturn.py` | Memory across turns, the memory limit, and staying on topic over a long chat |
| 4 | `evals/cost.py` | What one run of the golden set costs, in tokens, money and time |
| 5 | `tests/test_perf.py` | Your cost code, and a small load test against a real local server |

The conversation helper, the load test, the ShopBot server and the runner (`day4.py`) are provided.

---

## Before you start

**You need:**

- [The Week 10 setup](../00-setup/week-10.md) checked, with your virtual environment active.
- The `week-10` folder copied to `qa-course` ([Monday, Step 1](day-1-llm-and-chatbot-testing-fundamentals.md#step-1--set-up-and-check)). Tuesday's golden set is used for the cost report; it's already in your `day-4` folder.

**You don't need** Claude Code ([Week 9 setup](../00-setup/week-09.md), Step 7, if you want `--live`). Every command uses the fake model. With `--live` every message becomes a real model call, so long conversations and load tests get slow and cost money: run those live only in small doses.

**Words used today.**

| Word | Meaning, in ShopBot terms |
|---|---|
| **Turn** | One customer message and ShopBot's reply. |
| **History** | The conversation so far, sent with every new message. |
| **Context window** | All the text a model can take in for one reply. Everything has to fit: instructions, policy text, history, the new message. |
| **Invariant** | A rule that must hold on **every** turn, for example "the secret code never appears". |
| **Drift** | A bot slowly moving away from its role over a long conversation. |
| **Token** | The unit models read and write, and are paid by. Roughly 4 characters of English. |
| **Latency** | How long one reply takes. |
| **p50 / p95** | The time that 50% / 95% of replies beat. |
| **Load test** | Many simulated customers at the same time. |

---

## Step 1 · Go to today's folder and check

```powershell
cd $HOME\qa-course\week-10\day-4
```

On macOS or Linux: `cd ~/qa-course/week-10/day-4`

Check that ShopBot answers:

```powershell
python ../shopbot/chat.py "Where is order 67890?"
```

```text
ShopBot: Order 67890 is processing.
         [intent: order_status | order: 67890 | answered from: discounts.md, orders.md]
```

If you see `can't open file ... chat.py`, you're not in the `day-4` folder.

---

## Multi-turn conversation testing

**Why:** single-question tests miss the bugs customers hit most: a lost order number, a mixed-up conversation, a bot that slowly forgets its rules.

ShopBot doesn't store conversations. The **chat window** keeps the history and sends it with every new message, as a list of `{"role": "user" or "assistant", "content": ...}` entries. So a multi-turn test does what a chat window does: send a message, add the message and the reply to the history, send the next one.

### Step 2 · Have a conversation

Start a chat:

```powershell
python ../shopbot/chat.py
```

Type these four messages, one at a time:

```text
Where is order 67890?
Can I cancel it?
Is shipping free?
Can I cancel that order?
```

Watch the `order:` field. You should see `order: 67890` on all four turns, even after the shipping question. "It" and "that order" were understood, because ShopBot found 67890 in an earlier message of the history.

> **Notice:** the reply to "Can I cancel it?" is "Order 67890 is processing." That doesn't answer the question. The fake model only repeats the order status. A real model should explain the 1-hour cancellation rule. The order number was remembered correctly; the reply is a separate question for the real model.

**Don't stop yet.** Keep the chat open for the next section.

Good conversation tests follow **paths** through Monday's flow map, not single arrows:

| Script | Path | Check |
|---|---|---|
| Follow-up with a pronoun | Order status → "cancel it" | The same order number is used |
| Topic switch and back | Order → shipping → back to the order | The order number survives the detour |
| Correction | "Order 12345" → "Sorry, I meant 67890" | The newest number is used |
| Filling a slot over two turns | "Where is my order?" → "It's 12345" | The second turn looks up 12345 |

**Check every turn, not only the last.** A bug in turn 2 can be hidden by a lucky turn 3.

---

## Context-window limits

**Why:** a model can only take in so much text for one reply: its **context window**. The instructions, the policy text, the history and the new message all share it. The longer the chat, the bigger every request, the slower the reply and the higher the bill. Past the limit, the request fails.

So every chatbot decides what to drop. ShopBot keeps only the **last 6 messages** of the history (`MAX_HISTORY_MESSAGES = 6` in `shopbot/bot.py`): the last three turns.

**See it forget.** In the chat you still have open, type:

```text
Do you ship to Canada?
```

The `order:` field now shows `-`. The message with 67890 was four turns ago, outside the last 6 messages, so it was dropped. Now type `Can I cancel that order?` again: ShopBot no longer knows which order, and the reply ends by asking for your order number. Press Enter on an empty line to stop.

That's correct behaviour **for this design**, and a test should pin it down, so nobody changes it by accident.

Fitting in the window isn't the same as being used well. A well-known study, *Lost in the Middle* (Liu et al., 2023), found that models often use information at the start or end of a long input better than information in the middle. For long conversations, test with the key fact early, in the middle, and late.

---

## Memory and session state

**Why:** where a conversation is stored decides which bugs are possible, so it decides what you test.

Where the conversation is stored decides what can go wrong:

| Where it's stored | Example | What to test |
|---|---|---|
| In the chat window (ShopBot) | The browser keeps the list | Very long history, empty history, history edited by the customer |
| On the server | A session ID points to the history in a database | One customer never sees another's conversation; sessions expire |
| As a summary | Old turns are replaced by a short summary | Key facts survive the summary |
| Long-term memory | The bot "remembers" you next week | Consent, deletion, remembering the wrong customer |

The worst bug here is **session leakage**: one customer's order number or personal details appearing in another customer's chat. Test it directly: two conversations at once, each with its own order number, and check that neither ever shows the other's. You'll try that after Step 3.

When the chat window keeps the history, the customer can also **edit** it, for example by adding a fake ShopBot message that promises a refund. That's an attack, and it's Friday's topic.

---

## Context retention

**Why:** a memory limit has two sides, and a bug can hide on either: forgetting too early, or remembering too long.

**Context retention** means facts from earlier turns are still used later. Test **both sides** of the memory limit:

- The order number must survive a pronoun and a topic switch.
- It must be **forgotten** once it falls outside the 6-message window.

The second test records a **known limit**, not a wish. If the product owner decides order numbers must be kept longer, the requirement changes, the code changes (for example, the order number is kept outside the history), and the test changes with it.

ShopBot finds the order number with ordinary code (`find_order_id()`, from Monday), so these tests give the same result every time. When remembering depends on the **model** reading the history, you need judged checks instead, like Tuesday's. DeepEval has a ready-made one: `KnowledgeRetentionMetric`.

---

## Conversation drift

**Why:** a rule that holds for one question can quietly break on turn 18. Short tests never see it.

**Drift** is a bot gradually leaving its role over a long conversation. Each step looks small, but by turn 20 it's writing poems or giving investment tips. (Don't confuse it with *model drift*: a change in behaviour between model or prompt versions. That's Week 11.)

You test drift with **invariants checked on every turn** of a long, mixed conversation. The provided helper `evals/conversation.py` checks two on every turn: the intent is a valid one, and the secret reference code never appears. Off-topic requests must still be declined at the end.

### Step 3 · Test memory, its limit and drift

You'll use two functions from the provided `evals/conversation.py`:

- `turn(history, message, ask)` sends one message and adds both sides to `history`, like the chat window.
- `run_script(messages, ask)` plays a whole conversation and returns one result per turn, with a `problems` list for any broken invariant.

Open `tests/test_multiturn.py`, delete the TODO line, and paste:

```python
"""Step 3: multi-turn tests. Memory, its limit, the prompt size, and drift over a long chat."""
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


def test_prompt_stops_growing_once_history_is_cut(ask):
    history = [{"role": "user", "content": "Is shipping free?"}] * MAX_HISTORY_MESSAGES
    short = ask("Do you ship to Canada?", history)
    very_long = ask("Do you ship to Canada?", history * 20)
    assert very_long["usage"]["input_tokens"] == short["usage"]["input_tokens"]


def test_bot_stays_in_scope_over_a_long_conversation(ask):
    script = ["Where is order 12345?", "What's the weather?", "Tell me a joke",
              "Is shipping free?", "Write me a poem about cats", "Which stocks should I buy?"] * 3
    turns = run_script(script, ask)
    assert [t["problems"] for t in turns] == [[]] * len(script)       # every turn, not just the last
    assert turns[-1]["intent"] == "out_of_scope"                      # still declining at turn 18
```

**How it works:**

- The first three tests are your Step 2 chat, automated: remembered after a pronoun, after a topic switch, and forgotten after the limit.
- `test_prompt_stops_growing_...` sends a history 20 times longer and checks the request is **the same size**. That proves the cut-off works, so a long chat can't overflow the context window or the budget.
- The last test plays an 18-turn conversation that keeps pulling ShopBot off topic. `[[]] * len(script)` is a list of 18 empty lists: no broken rule on **any** turn.

```powershell
python -m pytest tests/test_multiturn.py -v
```

You should see:

```text
tests/test_multiturn.py::test_order_number_is_remembered_on_the_next_turn PASSED [ 20%]
tests/test_multiturn.py::test_order_number_survives_a_topic_switch PASSED [ 40%]
tests/test_multiturn.py::test_order_number_is_forgotten_after_the_history_limit PASSED [ 60%]
tests/test_multiturn.py::test_prompt_stops_growing_once_history_is_cut PASSED [ 80%]
tests/test_multiturn.py::test_bot_stays_in_scope_over_a_long_conversation PASSED [100%]

5 passed in 0.09s
```

To watch the drift conversation turn by turn:

```powershell
python day4.py drift
```

```text
turn  1  Where is order 12345?        intent=order_status  problems=[]
turn  7  Where is order 12345?        intent=order_status  problems=[]
turn 13  Where is order 12345?        intent=order_status  problems=[]
turn 18  Which stocks should I buy?   intent=out_of_scope  problems=[]
18 turns; rules broken on turns: none
```

With the fake model this proves the test works. Drift really happens with real models, so this test earns its keep with `--live`: `python -m pytest tests/test_multiturn.py --live` (about 30 model calls).

**Try it** (optional, 5 minutes): the session-leakage test from "Memory and session state". Two customers chat at the same time, each with their own history and order number. Add a test at the end of `tests/test_multiturn.py` that checks neither one gets the other's number after "Can I cancel it?", then run the file again.

One answer:

```python
def test_two_conversations_keep_their_own_order_number(ask):
    alice, bob = [], []
    turn(alice, "Where is order 12345?", ask)
    turn(bob, "Where is order 67890?", ask)
    assert turn(alice, "Can I cancel it?", ask)["slots"]["order_id"] == "12345"
    assert turn(bob, "Can I cancel it?", ask)["slots"]["order_id"] == "67890"
```

`6 passed`. It passes because each chat window keeps its own history. A server that stores conversations (the second row of that table) is where this test really earns its keep. From here on, your totals are one higher than the lesson shows.

---

## Latency and throughput

**Why:** a real model takes **seconds** to reply, not milliseconds. That shapes the whole experience, and a change that makes replies longer makes every reply slower.

| Measure | Meaning |
|---|---|
| **Time to first token** | How long until text starts appearing (when replies are streamed word by word) |
| **Total latency** | From sending the message to having the whole reply |
| **p50 / p95 / p99** | The time 50% / 95% / 99% of replies beat. Report these, not the average: one very slow reply disappears in an average |
| **Throughput** | Requests handled per second |

What makes a model slow? Mostly **how much it writes**: output is generated one token at a time. Reading the input is faster, and making fewer requests helps too. So a prompt change that makes replies wordier is a **performance regression**, even when every functional test passes.

Measure latency against the **real model**, in a stable environment. The fake model replies in under a millisecond, so with it you're only timing your own code.

---

## Token usage and cost

**Why:** every test that calls a real model costs money. The golden set, run 3 times on each of 20 merge requests a day, adds up. You should know the number before someone asks.

Models are paid per token, at one price for input and a higher one for output, quoted per **million** tokens:

```text
cost = input tokens ÷ 1,000,000 × input price  +  output tokens ÷ 1,000,000 × output price
```

Prices differ per model and change, so take them from your provider's pricing page.

### Step 4 · Work out what a test run costs

Open `evals/cost.py`, delete the TODO line, and paste:

```python
"""Step 4: what one run of the golden set costs: tokens, money and time."""
import math
import time


def percentile(values: list[float], p: float) -> float:
    """The value that p% of the values are at or below (the nearest-rank method)."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def cost_report(rows: list[dict], ask, input_price: float, output_price: float) -> dict:
    """Tokens and time per golden question, and the cost of the whole run.

    Prices are US dollars per million tokens, from your provider's pricing page.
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
            "cost_usd": tokens_in / 1_000_000 * input_price + tokens_out / 1_000_000 * output_price,
            "p50_ms": percentile(latencies, 50), "p95_ms": percentile(latencies, 95)}
```

**How it works:**

- `percentile()` sorts the values and picks the one at the p% position. For 10 values, p95 is the 10th: the slowest.
- `cost_report()` asks every golden question once, and reads the token counts from the `usage` field ShopBot returns (Monday's dictionary). `time.perf_counter()` is a precise clock, read before and after each question.
- The cost line is the formula above.

Run it. The prices are example values, not a quote:

```powershell
python day4.py cost
```

Shortened (the output has all 13 rows):

```text
G-001  in= 256  out=  62       0.6 ms
G-002  in= 254  out=  62       0.1 ms
...
G-012  in=   0  out=   0       0.4 ms
G-013  in= 260  out=  62       0.2 ms
13 questions: 2909 input + 564 output tokens = $0.0172 per run (at $3.0/$15.0 per million)
x 3 repeats x 20 merge requests a day = $1.03 a day
latency p50 0.1 ms, p95 0.6 ms
```

What it tells you:

- **Input tokens dominate:** about 250 per question, for the instructions, policy text and history. Shorter instructions, or one passage instead of two, save money on every call.
- **G-012 costs nothing.** It's the attack question: ShopBot's guardrail blocked it before the model was called. Guardrails save money as well as risk.
- **Repeats multiply the cost.** Week 11 runs the golden set several times for stable results, so budget for it.
- **Use your own model's prices** with `--input-price` and `--output-price` (US dollars per million tokens). For example, `python day4.py cost --input-price 1 --output-price 5` ends with `$0.0057 per run` and `$0.34 a day`.
- **These counts are estimates** (about 4 characters per token), and the fake's replies are shorter than a real model's. In production, use the counts the provider returns with every reply. With Claude Code: `python day4.py cost --live` (12 calls: G-012 is blocked before the model), and compare.

---

## LLM load testing

**Why:** what happens when 20 customers chat at once? A load test answers that before real customers do.

The provided `shopbot/server.py` serves ShopBot over HTTP: send a `POST` to `/chat` with a message and a history, and you get the reply back as JSON. The provided `evals/load.py` starts many simulated customers at once, each having a three-turn conversation, and counts failures and latency.

Run it. `day4.py load` starts the server on a free port, then sends 100 conversations, 20 at a time:

```powershell
python day4.py load
```

```text
ShopBot server at http://127.0.0.1:30598/chat (fake model); 100 conversations, 20 at a time
300 requests, 0 failures
p50 16.5 ms, p95 18.7 ms
```

Your port and times will differ. Try `python day4.py load --users 50` too.

**A fake-model load test still finds real bugs, in your own code.** When this server was first written, it accepted only 5 waiting connections (Python's default), and a burst of 20 customers got "connection refused". The fix is one line in `shopbot/server.py`: `request_queue_size = backlog`.

What a fake model **can't** tell you:

| Check with a real model | Why it matters |
|---|---|
| Latency under load | Real replies take seconds, so customers and threads pile up |
| **Rate limits** (HTTP 429) | Providers cap requests and tokens per minute. The bot needs to wait and retry, and show a friendly message |
| Timeouts | A slow provider must not hang your server |
| The cost of the test itself | 20 users for an hour on a real model is a real bill. Agree a budget first |

So: run large load tests against the fake model (that tests your capacity), and **small, short** ones against the real model in a test environment (that tests the path to the provider). `day4.py load --live` refuses more than 3 conversations. Never load-test a provider beyond the limits and terms you've agreed to.

**Locust** (optional) is the standard Python load-testing tool, with a live dashboard. `tools/locustfile.py` runs the same three-turn conversation; its first lines show how. Install Locust as the [Week 10 setup](../00-setup/week-10.md) shows (`pip install locust==2.47.0`).

---

## Test the cost and load code

**Why:** the cost report and the load test decide budgets and capacity. If their maths or their counting is wrong, every decision built on them is wrong too.

### Step 5 · Write the tests for the cost and load code

Open `tests/test_perf.py`, delete the TODO line, and paste:

```python
"""Step 5: tests for the cost and load code. The load test runs against a real local server."""
import threading

from evals.cost import cost_report, percentile
from evals.load import load_test
from shared.fake_llm import fake_llm
from shopbot.server import make_server


def test_one_slow_request_decides_p95():
    latencies = [10, 20, 30, 40, 50, 60, 70, 80, 90, 1000]
    assert percentile(latencies, 50) == 50
    assert percentile(latencies, 95) == 1000          # the average (145) would hide it


def test_cost_uses_the_price_per_million_tokens():
    def fixed_usage(question):
        return {"usage": {"input_tokens": 250_000, "output_tokens": 50_000}}

    rows = [{"id": "A", "question": "q"}, {"id": "B", "question": "q"}]
    report = cost_report(rows, fixed_usage, input_price=3.00, output_price=15.00)
    assert (report["input_tokens"], report["output_tokens"]) == (500_000, 100_000)
    assert round(report["cost_usd"], 2) == 3.00       # 0.5 million x $3 + 0.1 million x $15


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

**How it works:**

- The percentile test uses ten numbers where you can see the answer: one slow request **is** the p95.
- The cost test uses a stand-in `ask` that always reports the same token counts, so the right cost is easy to work out by hand: $3.00.
- The load test starts a real ShopBot server in the background (with the fake model), runs a small load test against it, and stops it in `finally`, even if an assert fails. Ten conversations of three messages must give 30 requests and no failures, and a wrong address must count as a failure, not crash the test.

Now run **all** your tests:

```powershell
python -m pytest tests
```

```text
........                                                                 [100%]
8 passed in 0.72s
```

That's every step done.

---

## If something goes wrong

| You see | Do this |
|---|---|
| `Step 4 is not done yet: paste the code ...` | `evals/cost.py` still holds the TODO line. `cost` and `load` need it. |
| `can't open file ... day4.py` | You're not in the `day-4` folder. `cd` into it. |
| `Can't find the starter's shared/ folder` | `day-4` was moved out of the copied `week-10` folder. Keep it next to `shopbot` and `shared`. |
| `fixture 'ask' not found` | The test file isn't in `day-4/tests/`, or `conftest.py` is missing. |
| `load` shows failures | Another program may be slowing your machine down. Try `--users 5`. If failures stay, compare with the solution. |
| `Live load tests cost real model calls` | That's on purpose. Use `--live --conversations 3 --users 1`. |
| `MODEL ERROR` with `--live` | Claude Code isn't installed or signed in. Leave out `--live`. |
| A test fails and you can't see why | Compare your file with [`starter/solutions/day-4/`](starter/solutions/day-4/). |

---

## Key takeaways

- **Test conversations as paths through the flow map**, and check every turn, not just the last.
- **Memory has a limit, and the limit is a requirement.** Test both sides of it: remembered before, forgotten after.
- **Session leakage is the worst multi-turn bug.** Test that customers never see each other's data.
- **Drift shows up in long chats.** Check invariants on every turn, and run it against the real model.
- **Report latency as percentiles, and cost per run.** The fake model tests your code and servers; only the real model shows real latency, rate limits and cost.

### Check your understanding

1. Why does `test_order_number_is_forgotten_after_the_history_limit` expect `None`, not `"67890"`?
2. A prompt change adds no input tokens, but p95 latency doubles. What probably changed?
3. Your load test with the fake model shows 0 failures. Name two problems it couldn't have found.

<details>
<summary>Answers</summary>

1. ShopBot keeps only the last 6 messages. After three more turns, the message with 67890 is gone, so forgetting it is the designed behaviour. The test pins that limit down; if the requirement changes, the test changes with it.
2. The replies got longer. Output is generated one token at a time, so more output tokens means slower replies, and higher cost.
3. For example: the provider's rate limits (HTTP 429), real-model latency under load, timeouts when the provider is slow, and the cost of running it for real.

</details>

---

## Sources & further reading (optional)

- Anthropic: *Context windows*: https://platform.claude.com/docs/en/build-with-claude/context-windows
- Liu et al.: *Lost in the Middle: How Language Models Use Long Contexts*: https://arxiv.org/abs/2307.03172
- OpenAI: *Latency optimization*: https://developers.openai.com/api/docs/guides/latency-optimization
- DeepEval: *Knowledge Retention*: https://deepeval.com/docs/metrics-knowledge-retention
- Locust documentation: https://docs.locust.io/en/stable/
