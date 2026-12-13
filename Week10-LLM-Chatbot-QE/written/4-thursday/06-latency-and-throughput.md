# Latency and Throughput

> **Goes with:** Lecture 12, *Performance and Cost*, Topic 1 (handout `12-performance-and-cost.md`). Folder: `week10/4-thursday/`. The handout builds `l12_latency.py` on the starter's `latency.py` (`SimulatedLatency`, `timed`, `percentile`). This lesson adds three extra files: `l12_p95_stability_extra.py`, and `l12_timeout_extra.py` with its tests in `test_l12_timeout_extra.py`. Every latency here is **simulated**: no live model is called.

## Learning Objectives

By the end of this lesson you will be able to:

- **Define** latency, time to first token and throughput for an LLM application, and name the parts that add up to latency.
- **Measure** call times correctly in Python with `time.perf_counter()`.
- **Calculate** and interpret the median, 95th percentile and maximum, and explain why the mean misleads.
- **Judge** how many measurements a percentile needs, and report the sample size with every result.
- **Test** timeout handling so slow model calls give the defined message instead of a long wait.
- **Set** latency targets from measurements and record them as gates.

## Why This Matters

A help assistant that gives the right answer after 20 seconds has failed most shoppers. People wait a second or two for a chat reply without noticing; after several seconds they start retyping, refreshing or leaving. And LLM calls are slow compared with almost everything else an application does: a database query takes milliseconds, a model reply takes seconds. The model is almost always the slowest part of the request, and its speed varies from call to call.

So performance testing for an LLM application isn't optional, and it's different from what you may have done before. Latencies are measured in seconds, not milliseconds. They vary widely, with occasional very slow calls. Calls cost money, so you can't run millions of them. And your own code is rarely the problem; the work is in measuring the model's behaviour honestly and deciding what your application does when it's slow.

This lesson starts the performance half of Thursday's part of the Week 10 Epic, multi-turn and performance testing. Project 3's LLM-8 (a stretch goal) asks for "at least 20 questions" timed in live mode, a report with "median and 95th percentile latency, throughput, input and output tokens, and cost per question", and targets in `quality-gates.yml`. Its gates table gives an example: "95th percentile at most 8 seconds". AST-6 requires a timeout (`EM_LLM_TIMEOUT`) that gives a friendly message, and AST-9 records `latency_ms` for every request.

## The Concept

### 1. What latency is made of

**Latency** is the time from sending a request to receiving the complete response. For one ShopHelp question, it's the sum of several parts:

1. **Your code before the call:** loading the conversation, building messages.
2. **Network time** to the model provider and back.
3. **Queueing** at the provider, if it's busy.
4. **Reading the input** (often called prefill): the model processes every input token. Longer inputs take longer.
5. **Generating the output**, one token after another. Longer answers take longer.
6. **Your code after the call:** parsing, checks, filters, saving the turn.

Two measures matter most for a chat interface:

- **Time to first token (TTFT):** how long until the first piece of the answer appears. If the answer is streamed (shown as it's written), this is when the shopper sees something happening. It's mostly parts 2 to 4.
- **Total time:** how long until the whole answer has arrived. Part 5 dominates for long answers.

**Throughput** is how much work gets done per unit of time: completed requests per second (or minute), or sometimes tokens per second. Latency is what one user feels; throughput is what the system delivers to everyone.

**Analogy: a coffee shop.** Latency is how long you wait from ordering to having your coffee in hand. Time to first token is when the barista starts your drink and you know it's coming. Throughput is how many coffees the shop serves per hour. One fast barista gives short waits but limited throughput; adding baristas raises throughput, but if the queue grows faster than they work, everyone's wait grows. That's what **LLM Load Testing** measures later today.

### 2. Measuring time correctly

In Python, measure durations with `time.perf_counter()`. The Python documentation describes it as a performance counter: the clock with the highest available resolution for measuring a short duration, and only the *difference* between two readings is meaningful. Don't use `time.time()` for this; it's wall-clock time and can jump if the system clock is adjusted.

The starter's `latency.py` has a helper for it:

```python
# latency.py (starter, part)
def timed(fn, *args):
    """Real wall-clock time of one call, in seconds."""
    start = time.perf_counter()
    result = fn(*args)
    return result, time.perf_counter() - start
```

What to time, and where:

- **Time from the client's side, end to end.** That's what the user experiences. Project 3's audit row records `latency_ms` per request, which should cover the whole request, not only the model call.
- **Also time the model call alone**, so you can tell your code's time from the model's.
- **Record every measurement**, not just a summary. You'll want percentiles, and you can't compute them from an average.

Timing the stand-in model with real time shows how small your own code usually is. This is the handout's Your Turn 2, run from `week10/4-thursday` in a Python shell or a scratch file:

```python
from chat_model import ChatModel
from latency import timed
from llm_app import build_messages

reply, seconds = timed(ChatModel().complete, build_messages("Hi"))
print(f"our own code (stand-in model, real timing): {seconds * 1000:.2f} ms")
```

```text
our own code (stand-in model, real timing): 0.17 ms
```

(That's a real measurement on the machine used for this lesson, for the first call in a fresh process; yours will differ, and repeated calls are usually faster still.) Less than a fifth of a millisecond to build the messages and pick an answer. A real model call typically takes a second or more: thousands of times longer. When an LLM application is slow, look at the model call first: how much input it's sent, how long the answers are, and how the provider is behaving.

### 3. Simulated latency, clearly labelled

This lesson's code calls no live model, so there are no real model latencies to measure. Instead, the starter's `latency.py` has a wrapper that invents realistic-looking delays for the stand-in:

```python
# latency.py (starter, part)
class SimulatedLatency:
    """Wraps a stand-in model and invents a realistic-looking delay for each call (illustrative).
    Nothing sleeps: the delay is recorded, so runs are fast and repeatable with a seed."""
    def __init__(self, model, seed=42):
        self.model, self.rng = model, random.Random(seed)

    def complete(self, messages):
        text = self.model.complete(messages)
        first_token = 0.25 + 0.0005 * message_tokens(messages) + self.rng.expovariate(1 / 0.3)
        if self.rng.random() < 0.03:                # now and then the provider is slow
            first_token += self.rng.uniform(3, 6)
        self.first_token_s = round(first_token, 3)
        self.total_s = round(first_token + 0.03 * estimate_tokens(json.loads(text)["answer"]), 3)
        return text
```

The simulated delay has the shape real LLM latencies usually have:

- **A fixed part** (0.25 s) for network and overheads.
- **A part that grows with input size** (0.5 ms per input token), so longer conversations are slower.
- **Random variation** (`expovariate`): most calls are a little slower than the minimum; a few are much slower.
- **An occasional very slow call** (3% of calls get 3 to 6 extra seconds), like a busy provider.
- **Generation time** proportional to the answer's length (30 ms per output token).

The numbers are **illustrative**, chosen for teaching, not measured from any provider. The seed makes every run identical, so the lesson's outputs are reproducible. With a live model, you'd replace this wrapper with real timing via `timed()` and keep everything else the same.

### 4. Percentiles: median, p95, max

The handout's `l12_latency.py` (Lecture 12, Topic 1) times 20 questions (the 14 golden questions plus 6 more), matching Project 3's minimum, and checks them against a service-level objective (SLO):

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

```text
python l12_latency.py
```

```text
p50 of [1, 2, 3, 4, 100]: 3 | mean: 22
20 questions (simulated, seed 42)
total       p50 1.11s  p95 5.15s  max 6.88s  mean 1.80s
first token p50 0.68s  p95 4.55s
throughput, one user: 0.56 questions/s
SLO p50 < 2.0s: 1.11s PASS
SLO p95 < 3.0s: 5.15s FAIL
```

The `percentile` function is the **nearest-rank** method: sort the values and take the smallest one with at least *p*% of values at or below it. The first line shows why percentiles matter: one outlier (100) moves the mean to 22 but leaves the median at 3. (The starter's `latency.py` has the same function, so extra scripts can import it instead of copying it.) `int(name[1:])` turns `"p95"` into `95`, so each objective is checked against the matching percentile.

How to read the numbers:

- **p50 (the median) is 1.11 s.** Half the questions took 1.11 s or less. This is the "typical" experience.
- **p95 is 5.15 s.** 95% of questions took 5.15 s or less; 1 in 20 took longer. This is the "bad but not rare" experience, and the number most latency targets use. Against the handout's SLO of 3 seconds, it **fails**, while p50 passes.
- **The maximum is 6.88 s.** The worst single call.
- **The mean is 1.80 s**, well above the median. The three slowest calls (4.86, 5.15 and 6.88 s) pulled it up. The mean describes neither the typical shopper (1.11 s) nor the unlucky one (5+ s). That's why latency reports use percentiles: averages hide the slow tail, and the slow tail is what users complain about.

There are several ways to calculate percentiles. Nearest-rank, used here, always returns a value that was actually measured, which makes results easy to check by hand: with 20 values, p95 is the 19th smallest (95% of 20 is 19). Other methods interpolate between values and give slightly different results. Whichever you use, state it in the report, and use the same one every run.

### 5. How many measurements a percentile needs

Project 3 asks for at least 20 timed questions. That's a sensible minimum to *start*, but look at what p95 means with 20 values: it's the second-slowest call. One unlucky call more or less changes it a lot. This lesson's extra script, `l12_p95_stability_extra.py`, computes p95 for five different seeds (five different "runs") at three sample sizes. It uses the same 20 questions as `l12_latency.py` and imports `percentile` from the starter:

```python
# l12_p95_stability_extra.py - how much p95 moves between runs, at three sample sizes (written lesson, extra)
import json
from chat_model import ChatModel
from latency import SimulatedLatency, percentile
from llm_app import build_messages

QUESTIONS = [json.loads(line)["question"] for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
QUESTIONS += ["And if it's $60?", "What about express?", "Can I use SAVE10 on $55?",
              "How long is standard delivery?", "Is shipping free on a $50 order?", "Can I return things?"]

def p95(n, seed):
    model, times = SimulatedLatency(ChatModel(), seed=seed), []
    for i in range(n):
        model.complete(build_messages(QUESTIONS[i % len(QUESTIONS)]))
        times.append(model.total_s)
    return percentile(times, 95)

for n in (20, 200, 2000):
    print(f"{n:5} calls: p95 by seed 1-5 =", [f"{p95(n, s):.2f}" for s in range(1, 6)])
```

```text
python l12_p95_stability_extra.py
```

```text
   20 calls: p95 by seed 1-5 = ['6.58', '2.95', '1.56', '1.69', '1.91']
  200 calls: p95 by seed 1-5 = ['1.98', '2.12', '2.04', '2.40', '2.00']
 2000 calls: p95 by seed 1-5 = ['2.18', '2.04', '2.06', '1.94', '2.02']
```

The same simulated system, measured five times:

- **With 20 calls, p95 ranges from 1.56 s to 6.58 s.** One run would pass an "at most 2 seconds" target; another would fail it by a wide margin. Neither tells you much about the system.
- **With 200 calls, the range narrows to about 2.0-2.4 s.**
- **With 2,000 calls, it's about 1.9-2.2 s.**

Notice too that the 20-call run in Section 4 (seed 42) gave a p95 of 5.15 s: that run happened to include three slow calls. The handout's Your Turn 1 (seed 7) shows the same thing from the other side. The system's "true" p95 is nearer 2 s.

The practical rules:

- **Always report the sample size** with a percentile: "p95 5.15 s (n = 20)".
- **Don't gate on p95 from 20 calls** unless the target has a wide margin. With few calls, a single slow call decides the result.
- **More calls cost money and time.** For live tests, choose a size you can afford, repeat it on different days, and look at the range. **Token Usage and Cost** helps put a price on that.
- **Higher percentiles need more data.** A p99 needs at least 100 calls just to exist as more than the maximum.

### 6. First token versus total time

For a chat interface that streams answers, time to first token is what shoppers notice first. In the run above, the first token's median was 0.68 s against 1.11 s total: the answer starts appearing well before it's complete.

Two things make TTFT and total time behave differently:

- **Input size affects TTFT.** Every input token has to be read before the first output token. A long conversation history, a big policy or retrieved documents all slow the first token. In the simulation, each extra 100 input tokens adds 0.05 s; with the 6-turn window, ShopHelp's input stops growing at about 544 tokens (**Context-Window Limits**), which also caps this part of the latency.
- **Output size affects total time.** Each output token takes time to generate. ShopHelp's 60-word limit (instruction I6) is a quality rule, and it's also a latency control: a 300-word answer would take five times longer to finish.

If your application doesn't stream (ShopHelp's JSON replies must be complete before they can be parsed and checked), the shopper sees nothing until the total time. That's a design trade-off worth testing: streaming improves perceived speed, but checks that need the complete answer, such as Friday's **Output Filtering**, have to wait for it anyway.

### 7. One record per call

Percentiles, comparisons and investigations all need the raw measurements, so record one row per call. Project 3's audit table (`ai_audit_log`) already has the core fields: `status`, `latency_ms`, `tokens_in`, `tokens_out`, `model`, `prompt_version`. For conversations and performance work, add the conversation ID, the turn number and the time to first token if you stream. A record for the first simulated call of a conversation:

```json
{"conversation_id": "C-001", "turn": 1, "status": "ok", "latency_ms": 5153, "first_token_ms": 4553, "tokens_in": 343, "tokens_out": 29, "mode": "simulated"}
```

(The values are those of the first call in `l12_latency.py`'s seed-42 run, "Is shipping free on a $45.00 order?": it happened to be one of the simulated slow ones, and its 5.15 s is the run's p95. The token counts are `tokens.py`'s estimates, characters ÷ 4: 343 for the messages sent, 29 for the whole JSON reply, as **Token Usage and Cost** counts them.) Three details make records useful later:

- **Status on every row.** `ok`, `refused`, `filtered`, `error`: Project 3's status values. Latency percentiles are usually computed for successful calls only, with errors and timeouts reported as their own rate; mixing them distorts both.
- **The mode.** A latency from replay mode (no model call) or from a simulation must never be mixed with live measurements. One field prevents a very confusing report.
- **Token counts next to latency.** A slow call with 3,000 input tokens and a slow call with 300 have different causes. **Token Usage and Cost** uses the same rows.

With rows like these, every number in this lesson is a short script over a file, and so is next week's monitoring.

### 8. Throughput

For one user asking one question after another, throughput is simply the number of questions divided by the total time spent: 20 questions in about 36 seconds is **0.56 questions per second**. That's not interesting on its own. Throughput matters when many users are active at once.

A useful relationship, known as **Little's Law**, connects the three quantities for a system in a steady state:

```text
requests in progress (on average) = throughput x average latency
```

If ShopHelp completes 3 requests per second and each takes 1.5 s on average, about 4.5 requests are in progress at any moment. Turn it round: if the provider lets you run only 4 calls at once, and calls take about 1.2 s, the most you can complete is roughly 4 / 1.2, about 3.3 requests per second, however many users arrive. Beyond that, requests queue and latency grows. **LLM Load Testing** later today measures exactly that, with a simulation of many users.

Throughput limits often come from the provider rather than your servers. Model providers commonly limit usage per account or key: how many requests per minute, how many tokens per minute, or how many calls can run at once. Check the limits for your account and model, because they're the ceiling on throughput whatever you build. Two practical consequences for testers:

- **Token limits make long conversations expensive in throughput, not only in money.** A turn-8 call sending 543 tokens uses almost 60% more of a tokens-per-minute limit than a first-turn call sending 343 (**Context-Window Limits**' `l10_context_growth_extra.py`).
- **Hitting a limit is an error to handle, not a crash.** Providers usually reject over-limit calls with a "too many requests" response (HTTP 429). The application should treat it like a timeout: a defined message, a recorded status and, at most, a careful retry.

### 9. Timeouts: what happens when the model is slow

Some calls will be very slow, and sometimes the provider won't answer at all. The application needs a **timeout**: a maximum time to wait, after which it gives up and shows a defined message. Project 3's AST-6 says a timeout (`EM_LLM_TIMEOUT`) gives a friendly message, never a stack trace, and the GUI shows `The assistant is unavailable. Please try again.`, ShopHelp's `UNAVAILABLE` message too.

This lesson's extra file `l12_timeout_extra.py` wraps a model call with a timeout, and has a `SlowModel` stand-in that really waits for a chosen delay:

```python
# l12_timeout_extra.py - a model call with a timeout, and a slow stand-in to test it (written lesson, extra)
import json, time
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import messages as M

POOL = ThreadPoolExecutor(max_workers=4)

class SlowModel:
    """Stand-in that really waits before answering, to test what the application does when the model is slow."""
    def __init__(self, delay_s):
        self.delay_s = delay_s

    def complete(self, messages):
        time.sleep(self.delay_s)
        return json.dumps({"answer": "Express shipping costs $9.99 and arrives in 1-2 business days.",
                           "policy_refs": ["S-03"]})

def answer_with_timeout(model, messages, timeout_s):
    """Return the model's reply, or the defined UNAVAILABLE message if it takes too long."""
    future = POOL.submit(model.complete, messages)
    try:
        return future.result(timeout=timeout_s)
    except TimeoutError:
        return json.dumps({"answer": M.UNAVAILABLE, "policy_refs": []})
```

The call runs in a worker thread; `future.result(timeout=...)` waits at most `timeout_s` seconds. `UNAVAILABLE` comes from the starter's `messages.py`. The tests, in `test_l12_timeout_extra.py`, use real (short) times and the starter's `timed()`:

```python
# test_l12_timeout_extra.py - the timeout gives the defined message, in time (written lesson, extra)
import json
import messages as M
from latency import timed
from l12_timeout_extra import SlowModel, answer_with_timeout

def test_fast_reply_is_returned():
    reply = json.loads(answer_with_timeout(SlowModel(0.01), [], timeout_s=0.5))
    assert reply["policy_refs"] == ["S-03"]

def test_slow_reply_gives_unavailable_in_time():
    text, seconds = timed(answer_with_timeout, SlowModel(1.0), [], 0.2)
    assert json.loads(text)["answer"] == M.UNAVAILABLE
    assert seconds < 0.5            # the user isn't kept waiting for the slow call
```

```text
python -m pytest -q --tb=no -rN test_l12_timeout_extra.py
```

```text
..                                                                       [100%]
2 passed in 0.23s
```

(The time varies; about 0.2 s of it is the second test's timeout.) To check that the second test can fail, change its timeout from `0.2` to `2.0` in a copy: the slow call then finishes in about a second, the reply is the express answer, not `UNAVAILABLE`, and the test fails.

The second test checks two things: the *message* is right, and the user got it *in time*. A timeout that returns the right message after waiting for the slow call anyway would pass the first assertion and fail the second.

Notes for real systems:

- **The slow call keeps running** in the background here; Python can't stop a running thread. Real client libraries usually take a timeout setting themselves, which is better: it stops waiting at the network level.
- **Use a scaled-down time in tests** (0.2 s instead of 8 s), and read the real value from configuration in the application.
- **Record timeouts separately** from other errors. Project 3's CI-15 asks for a timeout or rate limit to be reported as an infrastructure failure, distinct from a product failure.
- **Retry with care.** One retry for an infrastructure error is reasonable (CI-15 allows it); automatic retries that double the wait for every slow call make latency worse.

### 10. Targets and gates

Latency targets should come from **measurements and user needs**, not from hope. Project 3 says the team sets them "from measurements", with "95th percentile at most 8 seconds" as an example. A sensible process:

1. Measure a baseline with enough calls (Section 5), in conditions like production: realistic conversation lengths, the real model, the real region.
2. Decide what users need: a typical reply within a couple of seconds, very few above, say, 8 seconds.
3. Set targets with a margin above the baseline, so normal variation doesn't fail the gate.
4. Record them in the gates file, with the sample size they apply to.

In the style of Wednesday's `gates.json`, a latency gate might be:

```json
{"latency_p50_s": 2.0, "latency_p95_s": 8.0, "min_timed_calls": 20}
```

And the check is the same shape as the SLO lines in `l12_latency.py` and Wednesday's `l09_report.py`: compare measured values with limits, print one line per gate, and return a failing exit code if any fails. Using that in a pipeline to block releases is part of Week 11's **Quality Thresholds**.

### 11. What changes latency, and how to compare runs fairly

LLM latency depends on things outside your code, so record them with every measurement (the settings section from **Automated LLM Evaluation Reporting**):

- **Model and version:** larger models are usually slower.
- **Input length:** conversation history, policy size, retrieved text.
- **Output length:** answer limits, verbosity.
- **Provider load:** time of day, day of week, region.
- **Streaming or not**, and **retries**.
- **Cold starts:** the first calls after a quiet period can be slower.

To compare two versions fairly (say, prompt v1 and v1.1), run them on the same questions, at the same time, interleaved if possible, with enough calls. A comparison of Tuesday's numbers with Friday's may only show that Friday was busier.

Two habits help: discard or report separately a few **warm-up** calls at the start, and measure **realistic conversations**, not only single questions. A single question sends about 343 tokens; turn 8 of a conversation sends about 543. If your latency test only asks single questions, it underestimates what shoppers in a conversation experience.

### 12. Where latency testing fits

Latency tests need the live model, which costs money and varies by time of day. So they don't run on every push. In Project 3, they belong in the separate **live job** (CI-10), which makes a limited, stated number of calls, while everyday pipelines run in replay mode. Replay-mode tests can still check the *application's* behaviour under slowness: timeouts, the loading indicator (AST-7's `assistant-loading`), the disabled send button, using stand-ins like `SlowModel`.

### 13. Common mistakes and how to spot them

- **Reporting the mean.** Symptom: "average 1.8 s" while one in seven shoppers waits over 4 s. Fix: report p50, p95 and max.
- **Percentiles without sample sizes.** Symptom: p95 that jumps between runs. Fix: always report n; use more calls before gating.
- **Using `time.time()`.** Symptom: odd or negative durations. Fix: `time.perf_counter()`.
- **Timing only the model call.** Symptom: users see slower replies than reports say. Fix: time end to end as well.
- **Single-question tests only.** Symptom: real conversations are slower than measured. Fix: include later-turn calls with realistic history.
- **Timeout tests that check only the message.** Symptom: the right message after a long wait. Fix: also assert the time.
- **Unfair comparisons.** Symptom: a "faster" version measured on a quieter day. Fix: same questions, same time, interleaved runs, settings recorded.
- **Presenting simulated numbers as real.** Fix: label simulated or illustrative latencies, as this lesson does.

## Practice Exercises

**Exercise 1: Read the report (easy).** Change the seed in `l12_latency.py` to 7 and rerun (the handout's Your Turn 1), then put the seed back. From the seed-42 output in Section 4, answer: how many calls took longer than the p95? Why is the mean higher than the median? If a target said "p95 at most 5 seconds", would this run pass, and would you trust the result?

**Exercise 2: Percentiles by hand (easy).** Sort these ten latencies and compute p50, p90 and the maximum with the nearest-rank method, then check with `percentile()`: 1.2, 0.9, 4.8, 1.1, 1.0, 1.4, 0.8, 1.3, 2.2, 1.0. What does the mean tell you that the percentiles don't, and the reverse?

**Exercise 3: Conversation latency (medium).** Use `SimulatedLatency` with `ChatService` to time a 12-turn conversation (the `QUESTIONS` from **Context-Window Limits**' `l10_context_growth_extra.py`) with window 6 and with all history. Report first-token p50 by turn number. How much does history add, in this simulation, by turn 12?

**Exercise 4: A latency gate, with AI help (medium, AI tool).**

1. **Prompt:** Ask your AI tool:

   ```text
   Write a Python function check_latency(times, gates) that takes a list of latencies
   in seconds and a dict like {"latency_p50_s": 2.0, "latency_p95_s": 8.0,
   "min_timed_calls": 20} and returns a list of pass/fail lines.
   ```
2. **Review:** Check which percentile method it uses, whether it handles fewer calls than `min_timed_calls` (that should fail, not pass) and an empty list.
3. **Run:** Test it on the 20 simulated latencies from Section 4, on 10 values and on an empty list.
4. **Record:** Note any wrong percentile, missing check or crash, and how you fixed it.

**Exercise 5: The LLM-8 latency plan for Project 3 (harder).** Write the latency part of Project 3's performance plan: which 20 or more questions (including later-turn conversation calls), how many runs, which percentile method, what's recorded per call (from AST-9), the timeout test with a mocked slow `call_model()`, and the gates in `quality-gates.yml` with their reasoning. Implement the replay-mode parts (timeout test, timing harness with a simulated model) now; leave the live run for the live job.

## Knowledge Check

**1. What's the difference between time to first token and total time?**

<details><summary>Answer</summary>

Time to first token is how long until the first part of the answer arrives (mostly network, queueing and reading the input). Total time is until the whole answer has arrived, which grows with the answer's length.
</details>

**2. Why use `time.perf_counter()` rather than `time.time()` to measure call durations?**

<details><summary>Answer</summary>

`perf_counter()` is a high-resolution clock meant for measuring durations, and it doesn't jump if the system clock is adjusted; only differences between readings are meaningful. `time.time()` is wall-clock time and can jump.
</details>

**3. In the 20-call run, the mean was 1.80 s and the median 1.11 s. Why the difference, and which should a report use?**

<details><summary>Answer</summary>

Three slow calls pulled the mean up. A report should give percentiles (p50, p95, max), because the mean describes neither the typical nor the slow experience.
</details>

**4. With 20 calls, what is p95 by the nearest-rank method?**

<details><summary>Answer</summary>

The 19th smallest value, i.e. the second slowest call.
</details>

**5. Why shouldn't you gate on p95 from 20 calls without a wide margin?**

<details><summary>Answer</summary>

It's unstable: in the simulation, p95 from 20 calls ranged from 1.56 s to 6.58 s across five runs of the same system. One slow call more or less decides the result.
</details>

**6. How does ShopHelp's 60-word limit affect latency?**

<details><summary>Answer</summary>

Output tokens take time to generate, so shorter answers finish sooner. The limit caps generation time.
</details>

**7. A provider allows 4 calls at once and each takes about 1.2 s. Roughly what is the maximum throughput?**

<details><summary>Answer</summary>

About 4 / 1.2, roughly 3.3 completed requests per second (Little's Law). More arrivals than that queue up and wait longer.
</details>

**8. What two things should a timeout test check?**

<details><summary>Answer</summary>

That the user gets the defined message (here `UNAVAILABLE`), and that they get it within the time limit, not after the slow call finishes.
</details>

## Glossary

- **Latency:** the time from sending a request to receiving the complete response.
- **Time to first token (TTFT):** the time until the first part of the answer arrives.
- **Throughput:** completed requests (or tokens) per unit of time.
- **Percentile (pN):** the value below which N% of measurements fall; p50 is the median.
- **Nearest-rank method:** a percentile method that returns an actual measured value.
- **Tail latency:** the slow end of the latency distribution, such as p95 and above.
- **Timeout:** the maximum time the application waits before giving up with a defined message.
- **Streaming:** showing an answer as it's generated rather than when it's complete.
- **Warm-up call:** an early call excluded or reported separately because it may be slower.
- **Little's Law:** requests in progress equals throughput times average latency.

## Summary

- LLM latency is the sum of your code, network, queueing, reading the input and generating the output; the model dominates (the stand-in's own code took 0.17 ms).
- Measure with `time.perf_counter()`, end to end and for the model call alone, and keep every measurement.
- Report **p50, p95 and max with the sample size**. In the simulated 20-call run of `l12_latency.py`: p50 1.11 s, p95 5.15 s, max 6.88 s, mean 1.80 s, so the p50 objective (2 s) passes and the p95 objective (3 s) fails.
- p95 from 20 calls ranged from 1.56 s to 6.58 s across five simulated runs; with 2,000 it settled near 2 s.
- Input length drives time to first token; output length drives total time. The window and the 60-word limit are latency controls too.
- Test timeouts for both the message and the time; set targets from measurements and record them as gates.

## Additional Resources

- [Python: time.perf_counter()](https://docs.python.org/3/library/time.html#time.perf_counter): the high-resolution clock for measuring durations.
- [Google SRE Book: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/): why latency should be tracked as a distribution, not an average.
- [Python: concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html): `ThreadPoolExecutor` and `Future.result(timeout=...)`, used in the timeout example.
