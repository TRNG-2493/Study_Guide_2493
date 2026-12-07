# LLM Load Testing

> **Goes with:** Lecture 12, *Performance and Cost*, Topic 3 (handout `12-performance-and-cost.md`). Folder: `week10/4-thursday/`. The handout builds `l12_load.py` on the starter's `load_sim.py` (`load_test(users)`). This lesson adds four extra files: `l12_soak_extra.py` (a quick soak check of the conversation store), `l12_threads_extra.py` (a small real concurrent run), `l12_load_extra.py` (the stepped test with five seeds) and `locustfile_extra.py` (a Locust user, **not run**). Load-test timings are **simulated**: no live model is called.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what load testing shows about an LLM application, and how it differs from load testing an ordinary web service.
- **Choose** between load, stress, spike and soak tests, and model users realistically with think time.
- **Run** a small real concurrent test and a simulated load test, and read latency, error rate and throughput at each load level.
- **Find** the knee in code: the last load level that still meets an SLO, and explain the ceiling with Little's Law.
- **Check** whether a finding holds across seeds before reporting it.
- **Decide** what to test with stand-ins and what needs a small live run, including its cost.
- **Write** a Locust user that treats a "successful" response containing an error message as a failure.

## Why This Matters

**Latency and Throughput** measured one user at a time. Real assistants serve many shoppers at once, and LLM applications behave very differently under load from most web services. A web page might render in 50 milliseconds and serve thousands of requests a second from one server. An LLM call takes a second or more, and the provider limits how many calls you can make at once and per minute. When more shoppers arrive than those limits allow, requests queue, waits grow, and eventually requests time out or are rejected.

Load testing finds where that happens and what the application does when it does. Does it slow down gracefully, or does every shopper suddenly wait 8 seconds and get `The assistant is unavailable. Please try again.`? Do rejected requests come back as friendly messages or as crashes? Do conversations stay separate when 20 users are talking at once?

This is the last lesson of Thursday's part of the Week 10 Epic, multi-turn and performance testing. Project 3's LLM-8 (a stretch goal) asks for "a small load test (for example 5 concurrent users for 1 minute)" that "records error rate and latency under load", with targets in `quality-gates.yml`. CI-15 asks for timeouts and rate limits to be reported as infrastructure failures, separate from product failures. AST-6 defines what users see when the model fails or times out.

## The Concept

### 1. What's different about load testing an LLM application

Load testing an LLM application uses the same ideas as any load test (simulated users, rising load, latency and error measurements), with four important differences:

- **Every request costs money.** A load test that sends 10,000 requests to a live model pays for 10,000 calls. Classic load tests are free per request; LLM ones aren't.
- **The bottleneck is usually outside your system.** Model providers limit requests per minute, tokens per minute and calls in progress. Your servers may be idle while requests queue for the provider.
- **Latencies are long and variable.** With calls of 1 to 7 seconds, a modest number of users is enough to fill the available capacity.
- **Errors can look like successes.** A request that times out may return HTTP 200 with the `UNAVAILABLE` message. A load tool that counts status codes alone reports 0% errors.

**Analogy: a restaurant with one oven.** The dining room can seat 100, the waiters are fast, but the oven fits four pizzas and each takes a minute or so. With five tables, nobody notices. With fifteen, orders queue for the oven and waits grow. With forty, the kitchen starts turning orders away. Testing the waiters (your code) tells you little; the oven (the model's capacity) decides what happens, and the test that matters is how the restaurant behaves when the oven is full.

### 2. Kinds of load test

- **Load test:** the expected number of users, for a realistic time. Do latency and errors stay within targets? LLM-8's "5 concurrent users for 1 minute" is a small load test.
- **Stress test:** more users than expected, increasing until something breaks. Where is the limit, and how does the application fail?
- **Spike test:** a sudden jump in users (a promotion email goes out). Does it recover when the spike passes?
- **Soak test:** normal load for a long time (hours). Do memory, stored conversations or costs keep growing? ShopHelp's in-memory conversation store from **Memory and Session State** would grow for ever; a soak test would show it.

A soak test doesn't need a live model to find that kind of growth. `l12_soak_extra.py` plays 3,000 four-turn conversations through the starter's `ChatService` and measures the stored conversations as JSON every thousand:

```python
# l12_soak_extra.py
"""A quick soak check: play 3,000 four-turn conversations through ChatService and
measure the stored conversations as JSON every thousand. No live model is called."""
import json
from chat_model import ChatModel
from chat_service import ChatService

service = ChatService(ChatModel())
for n in range(1, 3001):
    cid = service.chat(f"user{n}", "How much is shipping on a $45 order?")["conversation_id"]
    for q in ["And if it's $60?", "What about express?", "Can I use SAVE10?"]:
        service.chat(f"user{n}", q, cid)
    if n % 1000 == 0:
        size = len(json.dumps(service.conversations))
        print(f"{n:5} conversations stored: {size / 1_000_000:.1f} MB as JSON")
```

```text
python l12_soak_extra.py
```

```text
 1000 conversations stored: 0.6 MB as JSON
 2000 conversations stored: 1.3 MB as JSON
 3000 conversations stored: 1.9 MB as JSON
```

The store grows by about 0.6 MB per thousand short conversations and never shrinks, because nothing expires. At that rate, a busy shop with 10,000 conversations a day would hold about 6 MB more every day, in one process's memory. That's not a crash today; it's a crash in a few months, or a slow restart, and a growing pile of personal data with no retention rule. The finding is a missing requirement (expiry, from **Memory and Session State**), discovered by a test that ran in a second.

### 3. Modelling users

A load test is only as realistic as its users. Two choices matter most:

- **Closed or open model.** In a *closed* model, each simulated user asks a question, waits for the answer, thinks, then asks again, so a slow system automatically receives fewer requests. In an *open* model, requests arrive at a fixed rate whatever the system does, like new shoppers landing on the site. Chat users are mostly closed (they wait for answers), but new conversations arrive openly. This lesson's simulation uses a closed model.
- **Think time.** Real shoppers read the answer and type the next question. Without think time, 5 simulated users behave like 50 real ones. A pause of a few seconds between questions is a reasonable start; measure real behaviour when you can.

And send realistic **conversations**, not just one repeated question. Later turns carry more history, so they're slower and use more tokens (**Context-Window Limits**, **Token Usage and Cost**).

### 4. A small real concurrent run

Before simulating, here's what concurrency does with real time. `l12_threads_extra.py` runs 6 users at once, each asking 3 questions, against a stand-in that takes 0.1 s per call and allows only 2 calls at a time:

```python
# l12_threads_extra.py
"""A real (small) concurrent run: 6 users at once against a stand-in that takes 0.1 s per call
and allows 2 calls at a time. Timings are real, so they vary slightly between machines."""
import threading, time
from concurrent.futures import ThreadPoolExecutor
from latency import percentile, timed

slots = threading.Semaphore(2)

def slow_model(question):
    with slots:                     # at most 2 calls in progress
        time.sleep(0.1)
        return "answer to " + question

def user(n):
    return [timed(slow_model, f"question {n}.{i}")[1] for i in range(3)]

start = time.perf_counter()
with ThreadPoolExecutor(max_workers=6) as pool:
    times = [t for user_times in pool.map(user, range(6)) for t in user_times]
elapsed = time.perf_counter() - start
print(f"{len(times)} calls in {elapsed:.2f}s -> {len(times) / elapsed:.1f} calls/s")
print(f"p50 {percentile(times, 50):.2f}s  p95 {percentile(times, 95):.2f}s  (one call alone: 0.10s)")
```

- **`threading.Semaphore(2)`** allows two threads inside the `with slots:` block at a time, like a provider limit of 2 concurrent calls.
- **`ThreadPoolExecutor(max_workers=6)`** runs the 6 users at the same time.

```text
python l12_threads_extra.py
```

```text
18 calls in 0.90s -> 19.9 calls/s
p50 0.10s  p95 0.70s  (one call alone: 0.10s)
```

(Real timings, the same on two runs on the machine used for this lesson; yours may differ by a few hundredths.) `timed` and `percentile` come from the starter's `latency.py`, as in **Latency and Throughput**. The throughput is exactly the limit: 2 slots, 0.1 s each, gives 20 calls per second. The *median* call still took 0.10 s, but p95 was **0.70 s**, seven times longer than a call alone. Some unlucky calls waited behind six others for a free slot. That's queueing, and it's the shape of every LLM load test: once demand exceeds capacity, throughput stops rising and the extra demand turns into waiting.

### 5. A simulated load test

Running real load at real LLM latencies takes minutes per test and, against a live model, costs money. To explore how an application behaves across many load levels, the starter's `load_sim.py` **simulates** it. Nothing sleeps: it calculates when each request would start and finish. The setup is **illustrative**:

```python
# load_sim.py (starter, part)
SLOTS, QUEUE_LIMIT, TIMEOUT, DURATION = 4, 12, 8.0, 60.0

def model_time(rng):
    t = 0.6 + rng.expovariate(1 / 0.6)
    return t + rng.uniform(3, 6) if rng.random() < 0.03 else t
```

- **4 slots:** the provider allows 4 calls at once.
- **A queue of 12:** if 12 requests are already waiting, a new one is rejected immediately, like an HTTP 429 "too many requests".
- **An 8-second timeout:** a user who has waited 8 seconds gets the `UNAVAILABLE` message (Project 3's example p95 target is also 8 seconds).
- **60 seconds** per load level.
- **Model time:** about 1.2 s on average, with 3% of calls 3-6 s slower, the same shape as **Latency and Throughput**.

The heart of the simulation decides what happens to each arriving request:

```python
# load_sim.py (starter, part: inside load_test(users, seed=1))
        waiting = sum(1 for s in starts if s > t)
        if waiting >= QUEUE_LIMIT:                                   # like an HTTP 429
            rejected += 1
            heapq.heappush(arrivals, (t + rng.uniform(1, 3), user))
            continue
        slot = min(range(SLOTS), key=slot_free.__getitem__)
        start = max(t, slot_free[slot])
        finish = start + model_time(rng)
        slot_free[slot] = finish
        starts.append(start)
        if finish - t > TIMEOUT:                                     # the user gives up at 8 s
            timeouts += 1
            done = t + TIMEOUT
        else:
            ok.append(finish - t)
            done = finish
        heapq.heappush(arrivals, (done + rng.uniform(1, 3), user))
```

- **Rejected** if the queue is full; the user tries again after thinking for 1-3 seconds.
- Otherwise the request takes the **earliest free slot**, waiting if none is free. Its response time is the wait plus the model time.
- **Timed out** if that's over 8 seconds. Note that the slot stays busy for the full model time even after the user has given up: the provider still does (and bills) the work.
- Either way, the user **thinks for 1-3 seconds** and asks again.

`heapq` keeps the upcoming arrivals in time order. `load_test(users, seed=1)` returns a dictionary (`users`, `requests`, `ok`, `timeouts`, `rejected`, `error_rate`, `p50`, `p95`, `throughput`), and the seed makes every run identical. The starter file also runs on its own, stepping from one user up to forty:

```text
python load_sim.py
```

```text
users  requests  errors (timeout/429)  error rate   p50    p95   answers/s
    1        18        0 / 0               0.0%   1.01s  5.24s       0.30
    5        89        0 / 0               0.0%   1.08s  3.26s       1.48
   10       166        0 / 0               0.0%   1.46s  3.43s       2.77
   15       186        2 / 0               1.1%   2.76s  4.75s       3.07
   20       205        4 / 8               5.9%   4.09s  5.97s       3.22
   40       740        3 / 539            73.2%   4.69s  6.30s       3.30
```

### 6. The stepped test in code: finding the knee

A table is only half a test. The handout's `l12_load.py` (Lecture 12, Topic 3) turns it into a check against an **SLO**: p95 of successful answers at most 6 seconds, and at most 1% errors (timeouts plus rejections). It uses only `load_test` from the starter:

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

- **`results = [load_test(users) for users in ...]`** runs the six levels with the default seed, so the numbers match the starter's own table above.
- **`meets_slo(r)`** needs **both** conditions: a level with fast answers and 5% errors fails, and so does one with no errors and a slow tail.
- **`next(r for r in results if not meets_slo(r))`** finds the first failing level. If every level passes, `next` raises `StopIteration`; the handout's Common Problems table suggests `next(..., None)` for that case.
- **`capacity`** is the highest level below the first failure: the **knee**.

```text
python l12_load.py
```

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

Same simulation, same seed, so the requests, error rates, p95 and throughput are those of the starter's table; this view drops p50 and splits errors into two columns. The verdict is now a sentence a gate could act on: **the SLO holds up to 10 users and fails from 15**, where two timeouts push the error rate to 1.1%. Note what failed first: errors, not latency. At 15 users p95 is still 4.75 s, well inside 6 s.

**Is the knee a property of the system, or of seed 1?** `l12_load_extra.py` reruns the same levels with five seeds and reports, for each, the first failing level, the reason and the ceiling:

```python
# l12_load_extra.py
"""Is the knee a property of the system or of one seed? Rerun the stepped test from
l12_load.py with five seeds and report the knee and the ceiling for each."""
from load_sim import load_test

SLO_P95, MAX_ERROR_RATE = 6.0, 0.01
LEVELS = (1, 5, 10, 15, 20, 40)

def meets_slo(r):
    return r["p95"] <= SLO_P95 and r["error_rate"] <= MAX_ERROR_RATE

print("seed  first failing level  why                      ceiling")
for seed in range(1, 6):
    results = [load_test(users, seed=seed) for users in LEVELS]
    bad = next((r for r in results if not meets_slo(r)), None)
    if bad is None:
        why, level = "none fail", "-"
    else:
        level = bad["users"]
        why = (f"errors {bad['error_rate']:.1%}" if bad["error_rate"] > MAX_ERROR_RATE
               else f"p95 {bad['p95']:.2f}s")
    ceiling = max(r["throughput"] for r in results)
    print(f"{seed:4}  {level!s:>19}  {why:<23}  {ceiling:.2f} answers/s")
```

```text
python l12_load_extra.py
```

```text
seed  first failing level  why                      ceiling
   1                   15  errors 1.1%              3.30 answers/s
   2                   15  errors 1.1%              3.35 answers/s
   3                   20  errors 5.8%              3.52 answers/s
   4                   15  errors 2.2%              3.20 answers/s
   5                    1  p95 6.30s                3.28 answers/s
```

Three findings, all real:

- **The ceiling is stable:** 3.20 to 3.52 answers/s across seeds, close to the 3.3 that Little's Law predicts (Section 7). A ceiling set by 4 slots doesn't depend on luck.
- **The knee moves a little:** seeds 1, 2 and 4 first fail at 15 users; seed 3 holds until 20. "Between 10 and 15 users" is a fair summary of seed 1; "around 15, sometimes 20" is the honest summary of five seeds.
- **Seed 5 "fails" at one user.** One user for 60 seconds makes only 16 requests, and one slow call (6.30 s) becomes the p95. That isn't a capacity problem; it's the small-sample p95 from Section 5 of **Latency and Throughput**. `next(...)` takes the first failure it finds, so with seed 5 the handout's `l12_load.py` has no level below the first failure, and its `capacity = max(...)` line stops with `ValueError: max() iterable argument is empty` (checked by running it with `seed=5`). A gate built this way needs a minimum number of answers per level before its p95 counts, or longer runs at low load.

### 7. Reading the results

Read the table level by level:

- **1 to 5 users:** no errors, median about 1 s. Answers per second rise in proportion to users. Capacity is plentiful. (The single user's p95 of 5.24 s is one slow call among only 18; Section 5 of **Latency and Throughput** explains why so few calls give an unstable p95.)
- **10 users:** still no errors, but the median rises to 1.46 s: requests are starting to wait for slots.
- **15 users:** the median nearly doubles to 2.76 s and the first timeouts appear. Throughput (3.07 answers/s) has almost stopped rising.
- **20 users:** median 4.09 s, 5.9% errors, including the first rejections. Throughput 3.22 answers/s.
- **40 users:** 73% of requests fail, almost all rejected because the queue is full. Throughput is **3.30 answers/s, no more than at 20 users**.

The ceiling is about 3.3 answers per second, and **Little's Law** from **Latency and Throughput** (Section 8) predicts it: 4 calls at once, each taking about 1.2 s on average, gives roughly 4 / 1.2 = 3.3 completions per second. No number of extra users can push throughput past that. Extra users only add waiting, timeouts and rejections.

Two details are easy to misread:

- **"Requests" jumps to 740 at 40 users.** That's not more work done. Rejected users retry after a short think, so failed attempts multiply. Count *answers* (throughput), not requests, when judging capacity.
- **Latency percentiles are for successful answers only.** At 40 users, the p50 of 4.69 s describes the lucky 27%. The other 73% got an error. Always read latency and error rate together.

The **knee** of the curve, where the median starts climbing steeply, is between 10 and 15 users here. That's the useful finding: with this provider limit, ShopHelp comfortably serves about 10 simultaneously active shoppers, and degrades quickly beyond 15. Whether that's enough is a product question; the test makes it answerable.

### 8. What to test with stand-ins, and what needs a live run

Most of what load testing reveals is about **your application's behaviour**, and that can be tested without paying for model calls:

- **Queueing, timeouts and rejections** behave as designed: the `UNAVAILABLE` message within the timeout, never a stack trace (AST-6).
- **Rate-limit responses are handled**: a 429 from the provider becomes a defined message and an `error` status, recorded as an infrastructure failure (CI-15).
- **Conversations stay isolated under concurrency**: many users talking at once, each follow-up using their own context, the interleaving test from **Memory and Session State** at scale.
- **Resources don't grow without limit**: memory, stored conversations, open connections, in a soak test.
- **Your own code's capacity**: with a fast stand-in model, how many requests per second your service can handle before *it* becomes the bottleneck.

A stand-in with a configurable delay and a slot limit, like `slow_model` in `l12_threads_extra.py`, is enough for all of these.

What a stand-in **can't** tell you is how the real provider behaves: its actual latency under your load, its real limits for your account, its error patterns. For that, run a **small, planned live test**, like LLM-8's 5 users for 1 minute. Estimate its cost first. In the simulation, 5 users for a minute made 89 requests; at ShopHelp's illustrative $0.000447 per question (**Token Usage and Cost**) that's about **$0.04**. Twenty users would make about 205 requests, about $0.09. With real prices and longer conversations, multiply accordingly, and agree the budget before starting.

🤖 **Real model: not load-tested.** This lesson sent no load to the real model, on purpose. As the handout notes, a single real call through Claude Code takes several seconds, partly because it starts the `claude` program each time; twenty of those at once would measure your laptop's ability to start programs as much as the provider's capacity, and would spend real money and rate limit. The stand-in results above are the default for this course; a live run belongs in a planned, budgeted step like LLM-8's.

Don't stress-test a provider at large scale without checking its terms and your account's limits. Heavy test traffic can exhaust your rate limits and disrupt production traffic using the same account. Use a separate key or project for testing where possible.

### 9. Locust: load testing over HTTP

For a real service behind an HTTP endpoint, a load-testing tool runs simulated users for you and reports latency percentiles, request rates and failures. **Locust** is a Python tool in which each simulated user is a class. Here's a ShopHelp user, in `locustfile_extra.py`. It's **not run in this session** (Locust isn't installed here), and it assumes ShopHelp runs behind a `POST /api/v1/assistant` endpoint, which our stand-in doesn't have:

```python
# locustfile_extra.py  (NOT RUN in this session: Locust is not installed here)
# Assumes ShopHelp runs behind an HTTP endpoint POST /api/v1/assistant (an assumption for illustration).
from locust import HttpUser, task, between

UNAVAILABLE = "The assistant is unavailable. Please try again."   # same text as messages.py

class ShopHelpUser(HttpUser):
    wait_time = between(1, 3)                 # think time between questions

    @task
    def ask_about_shipping(self):
        with self.client.post("/api/v1/assistant", json={"question": "Is shipping free on a $50 order?"},
                              name="ask", catch_response=True) as response:
            if response.status_code != 200:
                response.failure(f"status {response.status_code}")
            elif response.json().get("answer") == UNAVAILABLE:
                response.failure("assistant unavailable")   # a 200 that is really an error
            else:
                response.success()
```

- **`HttpUser`** is a simulated user with an HTTP client (`self.client`).
- **`wait_time = between(1, 3)`** gives each user 1-3 seconds of think time after each task.
- **`@task`** marks what the user does repeatedly.
- **`catch_response=True`** lets the test decide whether the response counts as a success. Here, a 200 response whose answer is the `UNAVAILABLE` message is marked as a **failure**. Without this, a timed-out assistant would show as 0% errors in Locust's statistics.
- **`name="ask"`** groups requests under one name in the report.

The only check run on this file was that Python can parse it (`ast.parse`, as in Exercise 4); it was never run against a server. A headless run (no web interface) for LLM-8's example, as Locust's documentation describes headless runs:

```text
locust -f locustfile_extra.py --headless -u 5 -r 1 --run-time 1m -H http://localhost:8000
```

`-u 5` is five users, `-r 1` starts one user per second, `--run-time 1m` stops after a minute, and `-H` sets the host. For a realistic test, give each user a short scripted conversation (keeping the `conversation_id` between tasks) instead of one repeated question, so later turns carry history.

### 10. Handling overload well

Load tests often reveal that an application handles overload badly. Patterns to test for, and to recommend:

- **Fail fast, with a clear message.** Rejecting a request immediately ("The assistant is busy. Please try again in a moment.") is kinder than an 8-second wait ending in failure. In the simulation, rejections at 40 users happened instantly; timeouts kept users waiting 8 seconds.
- **Retry carefully.** Automatic retries on every timeout double the load exactly when the system is overloaded, a **retry storm**. Use at most one retry, with a delay that grows and includes some randomness (backoff with jitter). Google's SRE book chapter on handling overload discusses limited retries and client-side throttling for this reason.
- **Protect the most important traffic.** If capacity is short, a shopper mid-conversation might take priority over a new conversation, or a background evaluation job over neither.
- **Shed work that isn't needed.** Under heavy load, skipping an optional extra step (a second model call to rephrase, say) can free capacity.

Each pattern is testable with the simulation or with stand-ins: change `QUEUE_LIMIT` or add retries in a copy of `load_sim.py` and watch the error rate and latency change (Exercise 3).

### 11. Correctness under load

Speed isn't the only thing that can break under load. Check answers too:

- **Sample answers during the load test** and run the usual checks on them (expected facts, rule IDs, every-turn policy checks from **Conversation Drift**).
- **Check isolation**: give each simulated user a different cart amount and confirm every follow-up uses the right one. Mix-ups that never happen with one user can appear when requests overlap.
- **Check the error messages**: every failure must be one of the defined messages, never a stack trace or a half-written answer.
- **Check the records**: every request has an audit row with status, latency and tokens (AST-9), including failed ones.

A load test that reports good latency while returning other shoppers' carts has measured the wrong thing. Correctness checks under load can be cheap: with a stand-in model, every answer can be checked exactly, so a whole simulated hour of traffic can be verified, not just a sample. With a live model, check a sample, and choose it across load levels so you can see whether quality changes as load rises.

### 12. Reporting a load test

Report load tests like any evaluation: settings first, then results, then limits.

```text
Settings: simulated (load_sim.py, seed 1); closed model, think time 1-3 s; 60 s per level;
          4 model slots, queue limit 12, timeout 8 s; model time ~1.2 s average
SLO:      p95 <= 6 s and errors <= 1% (l12_load.py)
Results:  see tables, Sections 5-6. Meets the SLO up to 10 users, fails from 15;
          ceiling ~3.3 answers/s (3.20-3.52 over seeds 1-5)
          5 users (LLM-8 example): 0% errors, p50 1.08 s, p95 3.26 s
Errors:   timeouts first appear at 15 users; 429 rejections from 20 users
Cost:     a live 5-user, 1-minute run is ~89 requests, ~$0.04 at illustrative prices
Limits:   simulated latencies and limits; one question type; no history growth;
          knee varies with seed (15 or 20); 1-user p95 rests on 16-18 answers
```

With a live run, add the real provider's limits, the date and time (provider load varies), the model, and reported token counts. Gates for load, in the style of Wednesday's `gates.json`, might be `"load_5_users_error_rate": 0.01` and `"load_5_users_p95_s": 8.0`, set from measurements.

### 13. Common mistakes and how to spot them

- **No think time.** Symptom: 5 simulated users overwhelm a system real users don't. Fix: realistic pauses between questions.
- **Counting status codes only.** Symptom: 0% errors while users see `UNAVAILABLE`. Fix: check the answer content (`catch_response`).
- **Reading latency without error rate.** Symptom: "p50 4.7 s at 40 users" while 73% failed. Fix: always report both, per level.
- **Counting requests as throughput.** Symptom: "740 requests" mistaken for more work. Fix: count completed answers per second.
- **Load-testing the provider at scale.** Symptom: large bills, exhausted rate limits, disrupted production. Fix: stand-ins for your behaviour; small, budgeted live runs.
- **One repeated question.** Symptom: results that ignore history growth. Fix: scripted conversations per user.
- **Retrying everything.** Symptom: errors climb faster as load rises. Fix: limited retries with backoff and jitter; test it.
- **Ignoring correctness.** Symptom: fast, wrong answers under load. Fix: sample and check answers and isolation during the test.
- **Trusting one seed, or a tiny sample.** Symptom: a knee that moves when the seed changes, or a "failure" at one user (seed 5 in Section 6). Fix: rerun with several seeds, and require a minimum number of answers before a level's p95 counts.

## Practice Exercises

**Exercise 1: Read the table (easy).** From the starter's table in Section 5: at which load level does the median first exceed 2 seconds? Why do "requests" rise sharply at 40 users while answers per second barely change? Using Little's Law, what ceiling would you expect if the provider allowed 8 slots?

**Exercise 2: More slots (easy).** Set `SLOTS` to 8 and rerun `l12_load.py`. Either edit `load_sim.py` and change it back afterwards, as the handout's Your Turn 2 says, or leave the file alone: add `import load_sim` and `load_sim.SLOTS = 8` at the top of a copy of `l12_load.py`, because `load_test` reads `SLOTS` each time it runs. Where is the knee now, and what is the ceiling? Compare with your prediction from Exercise 1.

**Exercise 3: Retries and fail-fast (medium).** In a copy of `load_sim.py` (say `load_sim_mine.py`), make two changes and compare each with the original at 15, 20 and 40 users: (a) a user who times out retries immediately once; (b) `QUEUE_LIMIT` lowered to 4, so requests are rejected sooner. Which change makes the shoppers' experience better or worse? Explain using the error types and p95.

**Exercise 4: Review an AI-written Locust file (medium, AI tool).** Work in pairs: one drives, one navigates, swapping halfway.

1. **Prompt:** Ask your AI tool:

   ```text
   Write a Locust file that load tests a chatbot endpoint POST /api/v1/assistant with
   a 3-turn conversation per user (keeping conversation_id between turns).
   ```
2. **Review:** The navigator checks for think time, for `catch_response` treating error messages in 200 responses as failures, for the conversation ID being kept per user, and for any hard-coded secrets.
3. **Run:** Locust isn't installed in this session, so check the file parses (`python -c "import ast; ast.parse(open('locustfile.py').read())"`) and compare it line by line with Section 9 and Locust's documentation.
4. **Record:** Note what was missing or wrong, and the fixes you made.

**Exercise 5: A gate that ignores noise (medium).** Change a copy of `l12_load_extra.py` so a level only counts as failing on p95 if it has at least 30 successful answers (`r["ok"]`). Predict seed 5's result first, then run it. What does each seed's first failing level become?

**Exercise 6: LLM-8's load test for Project 3 (harder).** Plan and build the load test for the Expense Policy Assistant: a Locust user (or a threaded Python script) running short conversations, think time, and checks that treat the defined error messages as failures. First run it against a stand-in `call_model()` with a delay and a concurrency limit to test your application's behaviour (timeouts, 429 handling, isolation). Then estimate the cost of a live 5-user, 1-minute run, record it in your plan, and write the gates for `quality-gates.yml` with their reasoning.

## Knowledge Check

**1. Name three ways load testing an LLM application differs from load testing an ordinary web service.**

<details><summary>Answer</summary>

Any three of: every request costs money; the bottleneck is usually the provider's limits, not your servers; latencies are long and variable; errors can look like successes (200 with an error message).
</details>

**2. What's the difference between a load test, a stress test and a soak test?**

<details><summary>Answer</summary>

A load test runs the expected number of users; a stress test increases users until something breaks; a soak test runs normal load for a long time to find growth problems such as memory or stored data.
</details>

**3. Why does think time matter?**

<details><summary>Answer</summary>

Real users pause to read and type. Without think time, a few simulated users send far more requests than real ones, so the test overstates the load.
</details>

**4. In the small real run, why was p95 seven times the time of a single call?**

<details><summary>Answer</summary>

Only 2 calls could run at once and 6 users were asking, so some calls queued behind others before getting a slot.
</details>

**5. In the simulation, throughput stopped at about 3.3 answers per second. Why?**

<details><summary>Answer</summary>

Little's Law: 4 slots with calls of about 1.2 s give roughly 4 / 1.2 completions per second. Extra users only add waiting, timeouts and rejections.
</details>

**6. At 40 users, the p50 was 4.69 s. Why is that number misleading on its own?**

<details><summary>Answer</summary>

It's the latency of successful answers only; 73% of requests failed. Latency must always be read with the error rate.
</details>

**7. Why does the Locust user use `catch_response=True`?**

<details><summary>Answer</summary>

So a 200 response whose answer is the `UNAVAILABLE` message is counted as a failure. Counting status codes alone would report 0% errors.
</details>

**8. What can you test under load with a stand-in, and what needs a small live run?**

<details><summary>Answer</summary>

With a stand-in: your application's queueing, timeouts, rate-limit handling, isolation and resource growth. A live run is needed for the real provider's latency, limits and error patterns, budgeted in advance.
</details>

**9. With seed 5, `l12_load_extra.py` reports the first failing level as 1 user. Is ShopHelp unable to serve one shopper?**

<details><summary>Answer</summary>

No. One user makes only 16 requests in 60 seconds, so one slow call (6.30 s) becomes the p95. It's sampling noise, not capacity; the other levels and seeds show the real limit around 15 users. A gate needs a minimum sample per level, or longer runs.
</details>

**10. In `l12_load.py`, what makes 15 users fail the SLO: latency or errors?**

<details><summary>Answer</summary>

Errors. Two timeouts give 1.1%, over the 1% limit, while p95 is 4.75 s, inside 6 s. That's why the SLO checks both.
</details>

## Glossary

- **Load test:** a test with the expected number of users, checking latency and errors against targets.
- **Stress test:** increasing load until the system fails, to find its limit and failure behaviour.
- **Spike test:** a sudden jump in load, checking recovery.
- **Soak test:** normal load for a long time, checking for growth problems.
- **Closed model:** simulated users wait for each answer before asking again.
- **Think time:** the pause a simulated user takes between requests.
- **Soak test finding:** growth (memory, stored data, cost) that only appears over long runs.
- **Concurrency limit (slots):** how many calls can run at the same time.
- **Knee:** the load level where performance starts to fall apart; in code, the last level that still meets the SLO.
- **Stepped load test:** a test that raises the number of users in steps and measures each level.
- **SLO:** service-level objective, a measurable target such as p95 <= 6 s and errors <= 1%.
- **Rate limit (HTTP 429):** a provider's rejection of requests over its limits.
- **Retry storm:** retries adding load to an already overloaded system.
- **Backoff with jitter:** retrying after a growing, partly random delay.

## Summary

- LLM load tests differ from classic ones: requests cost money, the provider's limits are the usual bottleneck, latencies are long and errors can arrive as 200 responses.
- Model users realistically: think time, conversations rather than one repeated question, the right kind of test (load, stress, spike, soak).
- A small real run with 2 slots kept throughput at the limit (20 calls/s) and pushed p95 to 0.70 s against 0.10 s for one call: queueing.
- The handout's `l12_load.py` found that the simulated service **meets the SLO up to 10 users and fails from 15** (on errors, not latency), with a **ceiling of about 3.3 answers/s**, as Little's Law predicts; beyond that, only waits, timeouts and rejections grow.
- Five seeds agree on the ceiling (3.20-3.52) but not exactly on the knee (15 or 20), and one seed "fails" at a single user from p95 noise: check findings across seeds before reporting them.
- Test your application's overload behaviour with stand-ins; budget small live runs (5 users for 1 minute is about 89 requests). Treat error messages in 200 responses as failures, as the Locust user does (not run here).
- Check correctness and isolation under load, and report settings, latency with error rate, cost and limits.

## Additional Resources

- [Locust: Writing a locustfile](https://docs.locust.io/en/stable/writing-a-locustfile.html): `HttpUser`, `wait_time`, tasks, `catch_response` and request names.
- [Locust: Running without the web UI](https://docs.locust.io/en/stable/running-without-web-ui.html): headless runs with users, spawn rate and run time.
- [Google SRE Book: Handling Overload](https://sre.google/sre-book/handling-overload/): rejecting excess load gracefully, client-side throttling and limiting retries.
