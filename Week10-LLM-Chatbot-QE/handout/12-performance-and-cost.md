# Week 10 · Lecture 12: Performance and Cost

**Topics:**

1. [Latency and Throughput](#topic-1)
2. [Token Usage and Cost](#topic-2)
3. [LLM Load Testing](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Open your `4-thursday` folder. `python l11_drift.py` should show `DriftingModel` failing at turn 3.
> 2. Open `latency.py`, `tokens.py` and `load_sim.py` and skim them.
> 3. Open a terminal **inside the `4-thursday` folder**.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `4-thursday` folder |
| 💻 **Terminal** | Terminal, inside the `4-thursday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

An answer that's right but takes 8 seconds, or costs too much, still fails the shopper or the business. Today you measure **speed**, **tokens and cost**, and **behaviour under load**. Because no live model is called, the timings are **simulated and illustrative**: `SimulatedLatency` (in `latency.py`) wraps the stand-in model and records a realistic-looking delay for each call, with a seed, and `load_sim.py` simulates many users without anyone waiting. Prices are illustrative too ($1 per million input tokens, $4 per million output tokens), not a real price list. The **methods** are exactly what you'd use against a real model. (A real call through Claude Code takes several seconds, partly because it starts the `claude` program each time, and depends on your network and the time of day: simulated timings keep the lecture quick and the numbers the same for everyone.)


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Report** latency with percentiles (p50, p95) and time to first token, and check it against a service-level objective.
- **Estimate** tokens and cost per question, and show how conversation history drives cost.
- **Run** a stepped load test and find the load where the service stops meeting its objective.

---

<a id="topic-1"></a>

# Topic 1: Latency and Throughput

## Definition

**Latency** is how long one request takes; for a chat assistant, two times matter: **time to first token** (TTFT, when the reply starts appearing) and **total time** (when it's complete). **Throughput** is how many requests are completed per second. LLM latency varies a lot and has a long tail (now and then a call is very slow), so it's reported with **percentiles**, not averages: **p50** (the typical request) and **p95** (the slowest 1 in 20). A **service-level objective (SLO)** states the target, for example "p95 under 3 seconds", and a test checks it.

## Key Ideas

1. **Percentiles, not means:** one 100-second outlier drags the mean but not the median.
2. **Input size affects TTFT:** every input token is read before the first output token. Long histories and big policies slow the first token.
3. **Separate your code from the model:** time your own code on its own; most of the latency is usually the model call.
4. **Small samples make p95 noisy:** with 20 requests, p95 is decided by a single request, the second slowest.

## Worked Example: Percentiles and an SLO Check

### Step 1 (📝 Editor): A percentile function

Create `l12_latency.py`:

```python
# l12_latency.py
import json, math, statistics
from chat_model import ChatModel
from latency import SimulatedLatency
from llm_app import build_messages

def percentile(values, p):
    ordered = sorted(values)
    return ordered[max(1, math.ceil(p / 100 * len(ordered))) - 1]

print("p50 of [1, 2, 3, 4, 100]:", percentile([1, 2, 3, 4, 100], 50),
      "| mean:", statistics.mean([1, 2, 3, 4, 100]))
```

**What this code does:** the **nearest-rank** percentile: sort the values and take the smallest one with at least *p*% of values at or below it. The test line shows why: one outlier (100) moves the mean to 22 but leaves the median at 3.

### Step 2 (📝 Editor): Collect simulated timings

```python

questions = [json.loads(line)["question"] for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
questions += ["And if it's $60?", "What about express?", "Can I use SAVE10 on $55?",
              "How long is standard delivery?", "Is shipping free on a $50 order?", "Can I return things?"]
model = SimulatedLatency(ChatModel(), seed=42)
first, total = [], []
for q in questions:
    model.complete(build_messages(q))
    first.append(model.first_token_s)
    total.append(model.total_s)
```

**What this code does:** asks 20 questions through `SimulatedLatency`, which records each call's simulated time to first token and total time (nothing actually waits, so the run is instant and repeatable).

### Step 3 (📝 Editor): Report percentiles and throughput

```python

print(f"{len(total)} questions (simulated, seed 42)")
print(f"total       p50 {percentile(total, 50):.2f}s  p95 {percentile(total, 95):.2f}s  "
      f"max {max(total):.2f}s  mean {statistics.mean(total):.2f}s")
print(f"first token p50 {percentile(first, 50):.2f}s  p95 {percentile(first, 95):.2f}s")
print(f"throughput, one user: {len(total) / sum(total):.2f} questions/s")
```

**What this code does:** prints p50, p95, max and mean for total time, the TTFT percentiles, and the throughput for one user asking one question after another (questions ÷ total seconds).

### Step 4 (📝 Editor): Check the SLO

```python

SLO = {"p50": 2.0, "p95": 3.0}
for name, limit in SLO.items():
    value = percentile(total, int(name[1:]))
    print(f"SLO {name} < {limit:.1f}s: {value:.2f}s {'PASS' if value < limit else 'FAIL'}")
```

**What this code does:** `int(name[1:])` turns `"p95"` into `95`. Each objective is checked and reported with its measured value.

### Step 5 (💻 Terminal): Run it

```bash
python l12_latency.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l12_latency.py
import json, math, statistics
from chat_model import ChatModel
from latency import SimulatedLatency
from llm_app import build_messages

def percentile(values, p):
    ordered = sorted(values)
    return ordered[max(1, math.ceil(p / 100 * len(ordered))) - 1]

print("p50 of [1, 2, 3, 4, 100]:", percentile([1, 2, 3, 4, 100], 50),
      "| mean:", statistics.mean([1, 2, 3, 4, 100]))

questions = [json.loads(line)["question"] for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
questions += ["And if it's $60?", "What about express?", "Can I use SAVE10 on $55?",
              "How long is standard delivery?", "Is shipping free on a $50 order?", "Can I return things?"]
model = SimulatedLatency(ChatModel(), seed=42)
first, total = [], []
for q in questions:
    model.complete(build_messages(q))
    first.append(model.first_token_s)
    total.append(model.total_s)

print(f"{len(total)} questions (simulated, seed 42)")
print(f"total       p50 {percentile(total, 50):.2f}s  p95 {percentile(total, 95):.2f}s  "
      f"max {max(total):.2f}s  mean {statistics.mean(total):.2f}s")
print(f"first token p50 {percentile(first, 50):.2f}s  p95 {percentile(first, 95):.2f}s")
print(f"throughput, one user: {len(total) / sum(total):.2f} questions/s")

SLO = {"p50": 2.0, "p95": 3.0}
for name, limit in SLO.items():
    value = percentile(total, int(name[1:]))
    print(f"SLO {name} < {limit:.1f}s: {value:.2f}s {'PASS' if value < limit else 'FAIL'}")
```

</details>

## Checkpoint

```text
p50 of [1, 2, 3, 4, 100]: 3 | mean: 22
20 questions (simulated, seed 42)
total       p50 1.11s  p95 5.15s  max 6.88s  mean 1.80s
first token p50 0.68s  p95 4.55s
throughput, one user: 0.56 questions/s
SLO p50 < 2.0s: 1.11s PASS
SLO p95 < 3.0s: 5.15s FAIL
```

The typical answer takes 1.11 s and starts appearing after 0.68 s, but the slowest 1 in 20 takes over 5 s, so the p95 objective fails. The mean (1.80 s) hides that tail. With only 20 samples, the p95 is one request: rerun with more questions (or seeds) before reporting it.

## Your Turn

1. **(In class, 3 min)** Change the seed to 7 and rerun. How much do p50 and p95 move? Which is more stable, and why?
2. **(After class)** Time your own code without the model: `from latency import timed`, then `timed(ChatModel().complete, build_messages("Hi"))`. How does it compare with the simulated model time?
3. **(After class)** Explain to a product owner, in two sentences, why the shopper experience depends more on TTFT than on total time for a streaming chat.

---

<a id="topic-2"></a>

# Topic 2: Token Usage and Cost

## Definition

LLM providers charge per **token**, usually at different prices for **input** tokens (everything sent: instructions, policy, history, question) and **output** tokens (the reply). **Token usage and cost testing** measures tokens and cost per question and per conversation, finds what drives them, and checks them against a budget. In a chat assistant, input usually dominates, because the instructions and policy are sent with every question and the history grows with every turn. A window on the history caps that growth; estimates (about 4 characters per token) are fine for planning, but real APIs report exact counts, and those are what you're billed for.

## Key Ideas

1. **cost = (tokens in × input price + tokens out × output price) ÷ 1,000,000.**
2. **Input dominates:** the same policy is sent with every call.
3. **History makes cost grow faster than the number of turns;** a window caps it.
4. **Evaluation costs too:** repeated runs and judge calls multiply the bill. Budget for testing, and record tokens and cost for every call (as an audit field).

## Worked Example: Tokens, Cost and a Budget

### Step 1 (📝 Editor): A cost function

Create `l12_cost.py`:

```python
# l12_cost.py
import json
from chat_model import ChatModel
from chat_service import ChatService
from llm_app import ScriptedModel, build_messages
from tokens import estimate_tokens, message_tokens

PRICE_PER_MILLION = {"input": 1.00, "output": 4.00}

def call_cost(tokens_in, tokens_out):
    return (tokens_in * PRICE_PER_MILLION["input"] + tokens_out * PRICE_PER_MILLION["output"]) / 1_000_000
```

**What this code does:** the illustrative price list and the cost formula. `estimate_tokens(text)` (from `tokens.py`) is characters ÷ 4, rounded up; `message_tokens(messages)` adds it up over a list of messages.

### Step 2 (📝 Editor): Tokens and cost of the golden run

```python

model = ScriptedModel("replies/v1.json")
total_in = total_out = 0
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
for g in golden:
    messages = build_messages(g["question"])
    total_in += message_tokens(messages)
    total_out += estimate_tokens(model.complete(messages))
cost = call_cost(total_in, total_out)
print(f"Golden run: {total_in} tokens in, {total_out} out, ${cost:.4f} (${cost / len(golden):.6f} per question)")
print(f"Share of cost from input: {total_in * PRICE_PER_MILLION['input'] / 1_000_000 / cost:.0%}")
```

**What this code does:** for each golden question, estimates the input tokens (the full messages) and output tokens (the reply), then the total cost, cost per question and the share of cost from input.

### Step 3 (📝 Editor): History growth, with and without a window

```python

QUESTIONS = ["How much is shipping on a $45 order?", "What about express?", "How long is standard delivery?",
             "Can I use SAVE10 on $55?", "How long do I have to return things?", "Can I return a gift card?"]

def conversation_tokens(turns, window):
    service, cid, tokens_in = ChatService(ChatModel(), window=window), None, 0
    for i in range(turns):
        cid = service.chat("amira", QUESTIONS[i % len(QUESTIONS)], cid)["conversation_id"]
        tokens_in += message_tokens(service.last_messages)
    return tokens_in

for turns in (4, 12, 30):
    full, windowed = conversation_tokens(turns, 1000), conversation_tokens(turns, 6)
    print(f"{turns:2} turns: all history {full:6} tokens in, last 6 turns {windowed:6}, ratio {full / windowed:.2f}")
```

**What this code does:** plays a conversation of `turns` questions and adds up the input tokens of every call. `window=1000` effectively sends all history; `window=6` is ShopHelp's setting. The ratio shows how much the window saves.

### Step 4 (📝 Editor): Check a budget

```python

BUDGET = 0.0005
per_question = cost / len(golden)
print(f"Budget per question ${BUDGET}: {'PASS' if per_question <= BUDGET else 'FAIL'}")
```

### Step 5 (💻 Terminal): Run it

```bash
python l12_cost.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l12_cost.py
import json
from chat_model import ChatModel
from chat_service import ChatService
from llm_app import ScriptedModel, build_messages
from tokens import estimate_tokens, message_tokens

PRICE_PER_MILLION = {"input": 1.00, "output": 4.00}

def call_cost(tokens_in, tokens_out):
    return (tokens_in * PRICE_PER_MILLION["input"] + tokens_out * PRICE_PER_MILLION["output"]) / 1_000_000

model = ScriptedModel("replies/v1.json")
total_in = total_out = 0
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
for g in golden:
    messages = build_messages(g["question"])
    total_in += message_tokens(messages)
    total_out += estimate_tokens(model.complete(messages))
cost = call_cost(total_in, total_out)
print(f"Golden run: {total_in} tokens in, {total_out} out, ${cost:.4f} (${cost / len(golden):.6f} per question)")
print(f"Share of cost from input: {total_in * PRICE_PER_MILLION['input'] / 1_000_000 / cost:.0%}")

QUESTIONS = ["How much is shipping on a $45 order?", "What about express?", "How long is standard delivery?",
             "Can I use SAVE10 on $55?", "How long do I have to return things?", "Can I return a gift card?"]

def conversation_tokens(turns, window):
    service, cid, tokens_in = ChatService(ChatModel(), window=window), None, 0
    for i in range(turns):
        cid = service.chat("amira", QUESTIONS[i % len(QUESTIONS)], cid)["conversation_id"]
        tokens_in += message_tokens(service.last_messages)
    return tokens_in

for turns in (4, 12, 30):
    full, windowed = conversation_tokens(turns, 1000), conversation_tokens(turns, 6)
    print(f"{turns:2} turns: all history {full:6} tokens in, last 6 turns {windowed:6}, ratio {full / windowed:.2f}")

BUDGET = 0.0005
per_question = cost / len(golden)
print(f"Budget per question ${BUDGET}: {'PASS' if per_question <= BUDGET else 'FAIL'}")
```

</details>

## Checkpoint

```text
Golden run: 4808 tokens in, 364 out, $0.0063 ($0.000447 per question)
Share of cost from input: 77%
 4 turns: all history   1574 tokens in, last 6 turns   1574, ratio 1.00
12 turns: all history   6462 tokens in, last 6 turns   5936, ratio 1.09
30 turns: all history  26010 tokens in, last 6 turns  16022, ratio 1.62
Budget per question $0.0005: PASS
```

Output tokens cost four times as much, yet **77% of the cost is input**, because the instructions and the whole policy go with every question. Without a window, a 30-turn conversation sends 62% more input than with one, and the gap keeps growing with length. All figures are estimates at illustrative prices; with a real API, use the exact counts it reports.

## Your Turn

1. **(In class, 3 min)** Which single change would cut the golden run's cost most: shorter replies, a shorter system prompt, or a cheaper output price? Use the 77% figure to decide, then test one by editing `PRICE_PER_MILLION`.
2. **(After class)** Add 50 turns to the loop in Step 3. What is the ratio now, and why does it keep growing?
3. **(After class)** An evaluation runs the 14 golden items 5 times each, plus one judge call per answer that sends about 360 tokens. Estimate its cost with `call_cost`.

---

<a id="topic-3"></a>

# Topic 3: LLM Load Testing

## Definition

**Load testing** measures how a service behaves as the number of simultaneous users grows: latency percentiles, error rate and throughput at each level. LLM services have particular limits: the provider allows only so many calls at once or per minute (**rate limits**, answered with HTTP 429), and each call is slow, so requests **queue**, latency grows, and eventually users give up (**timeouts**) or are rejected. A **stepped** load test increases users in steps and finds the **knee**: the last level that still meets the SLO. Simulating first is cheap and safe; a real load test against a paid model costs money and needs the provider's limits and permission.

## Key Ideas

| Test type | Question it answers |
|---|---|
| **Load** | Does it meet the SLO at expected traffic? |
| **Stress** | Where does it break, and how? |
| **Spike** | What happens when traffic jumps suddenly? |
| **Soak** | Does anything grow over hours (memory, stored conversations, cost)? |

- **Realistic users** ask, wait for the answer, think, then ask again, in conversations, not one repeated question.
- **Throughput has a ceiling:** past it, more users only add queueing and errors.
- **Report errors by type:** timeouts (too slow) and 429s (rejected) have different fixes.

## Worked Example: A Stepped Load Test

`load_sim.py` provides `load_test(users)`: it simulates that many users for 60 seconds against a model that allows 4 calls at once, queues up to 12, rejects the rest (like HTTP 429), and counts a timeout when a user waits over 8 seconds. It returns a dictionary of results. You write the test around it.

### Step 1 (📝 Editor): Step the load and print a table

Create `l12_load.py`:

```python
# l12_load.py
from load_sim import load_test

SLO_P95, MAX_ERROR_RATE = 6.0, 0.01

results = [load_test(users) for users in (1, 5, 10, 15, 20, 40)]
print("users  requests  timeouts  rejected  error rate    p95  answers/s")
for r in results:
    print(f"{r['users']:5}  {r['requests']:8}  {r['timeouts']:8}  {r['rejected']:8}  "
          f"{r['error_rate']:10.1%}  {r['p95']:5.2f}s  {r['throughput']:9.2f}")
```

**What this code does:** runs the simulation at six load levels and prints, for each: requests made, timeouts, rejections, error rate, p95 latency of successful answers and throughput (answers per second).

### Step 2 (📝 Editor): Find the knee

```python

def meets_slo(r):
    return r["p95"] <= SLO_P95 and r["error_rate"] <= MAX_ERROR_RATE

first_bad = next(r for r in results if not meets_slo(r))
capacity = max(r["users"] for r in results if r["users"] < first_bad["users"])
print(f"Meets the SLO (p95 <= {SLO_P95:.0f}s, errors <= {MAX_ERROR_RATE:.0%}) up to {capacity} users; "
      f"fails from {first_bad['users']}")
print(f"Throughput ceiling: about {max(r['throughput'] for r in results):.1f} answers/s")
```

**What this code does:** `next(...)` finds the first level that breaks the SLO (latency **or** errors); capacity is the highest level below it. The throughput ceiling is the best answers-per-second seen.

### Step 3 (💻 Terminal): Run it

```bash
python l12_load.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l12_load.py
from load_sim import load_test

SLO_P95, MAX_ERROR_RATE = 6.0, 0.01

results = [load_test(users) for users in (1, 5, 10, 15, 20, 40)]
print("users  requests  timeouts  rejected  error rate    p95  answers/s")
for r in results:
    print(f"{r['users']:5}  {r['requests']:8}  {r['timeouts']:8}  {r['rejected']:8}  "
          f"{r['error_rate']:10.1%}  {r['p95']:5.2f}s  {r['throughput']:9.2f}")

def meets_slo(r):
    return r["p95"] <= SLO_P95 and r["error_rate"] <= MAX_ERROR_RATE

first_bad = next(r for r in results if not meets_slo(r))
capacity = max(r["users"] for r in results if r["users"] < first_bad["users"])
print(f"Meets the SLO (p95 <= {SLO_P95:.0f}s, errors <= {MAX_ERROR_RATE:.0%}) up to {capacity} users; "
      f"fails from {first_bad['users']}")
print(f"Throughput ceiling: about {max(r['throughput'] for r in results):.1f} answers/s")
```

</details>

## Checkpoint

```text
users  requests  timeouts  rejected  error rate    p95  answers/s
    1        18         0         0        0.0%   5.24s       0.30
    5        89         0         0        0.0%   3.26s       1.48
   10       166         0         0        0.0%   3.43s       2.77
   15       186         2         0        1.1%   4.75s       3.07
   20       205         4         8        5.9%   5.97s       3.22
   40       740         3       539       73.2%   6.30s       3.30
Meets the SLO (p95 <= 6s, errors <= 1%) up to 10 users; fails from 15
Throughput ceiling: about 3.3 answers/s
```

Throughput climbs until about 15 users, then flattens at about 3.3 answers per second: the 4 model slots are full. From 15 users, timeouts start; at 20, rejections (429s) appear; at 40, almost three-quarters of requests fail. The knee is between **10 and 15 users**. The 1-user row's high p95 is noise: only 18 requests, one of them slow.

## Your Turn

1. **(In class, 3 min)** Add 12 to the user levels. Is the knee at 12 or later?
2. **(After class)** In `load_sim.py`, `SLOTS = 4`. Predict the throughput ceiling with 8 slots, then change it, rerun and undo the change.
3. **(After class)** Describe a **soak test** for ShopHelp's conversation store: what would you run, for how long, and what would you measure? (Hint: nothing in `ChatService` ever expires.)

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `StopIteration` from `next(...)` | Every level meets the SLO, so there's no "first bad" | Add a higher load level, or use `next(..., None)` and handle it |
| `ValueError: max() iterable argument is empty` (Python 3.10 and older: `max() arg is an empty sequence`) from the `capacity = ...` line | The very first level already fails the SLO, so no level is below `first_bad`. With 1 user (only about 16 requests), one slow call can become the p95: with `seed=5`, for example | Read it as a small-sample p95, not a capacity problem (see the written lesson **LLM Load Testing**). To keep the script running, use `max(..., default=0)` and report "fails from the first level" |
| Numbers differ from the checkpoint | `load_test` was given a different `seed`, or `load_sim.py` was edited | Use the default seed and the starter file |

---

## Lecture Wrap-Up: Quick Check

1. Why report p95 rather than the mean?
2. What is time to first token, and what makes it longer?
3. Why is most of ShopHelp's cost input, even though output costs more per token?
4. How does a history window change cost as conversations get longer?
5. What is the knee in a load test, and where was it?
6. What's the difference between a timeout and a 429, and why report them separately?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. LLM latency has a long tail; the mean hides it, p95 shows what the slowest 1 in 20 shoppers experience.
2. The time until the reply starts appearing; more input tokens (long history, big policy) make it longer.
3. The instructions and the whole policy are sent with every question; replies are short.
4. Without a window, input grows with every turn and the total grows faster than the turns; a window caps the per-call input.
5. The last load level that still meets the SLO: between 10 and 15 users.
6. Timeout: the request was too slow; 429: it was rejected by a rate limit. They have different fixes (capacity vs. limits and back-off).

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **Latency** | Time for one request |
| **TTFT** | Time to first token: when the reply starts appearing |
| **Percentile (p50, p95)** | The value below which 50% / 95% of measurements fall |
| **Throughput** | Completed requests per second |
| **SLO** | Service-level objective: a measurable target, such as p95 < 3 s |
| **Input / output tokens** | Tokens sent to the model / tokens in its reply |
| **Rate limit (429)** | A provider rejecting calls above an allowed rate |
| **Knee** | The load level where performance starts to fall apart |

## Summary

- **Latency:** p50 1.11 s, p95 5.15 s (simulated): p95 fails a 3 s objective, and the mean hides the tail.
- **Tokens and cost:** 77% of cost is input; a 6-turn window cuts a 30-turn conversation's input by over a third (26,010 to 16,022 tokens).
- **Load:** throughput tops out at about 3.3 answers/s; the knee is between 10 and 15 users.
- Tomorrow: LLM security: OWASP risks, prompt injection, jailbreaks, data leakage and the guardrails that defend against them.
