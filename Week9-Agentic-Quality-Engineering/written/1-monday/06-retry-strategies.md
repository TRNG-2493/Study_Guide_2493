# Retry Strategies

> **Goes with:** Lecture 02 (*Making Chains Reliable*), Topic 2, handout `02-making-chains-reliable.md`. **Folder:** `week09/02-making-chains-reliable/`. **Files:** `retry.py` (built in the lecture), `chain.py` (changed in the lecture); `retry_count_extra.py`, `backoff_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Decide** which failures are worth retrying, and which aren't.
- **Tell** the two kinds of "try again" apart: retrying a call, and re-asking for a better reply.
- **Explain** why attempts are capped, and why the wait grows (backoff) and is varied (jitter).
- **Explain** why only safe-to-repeat actions may be retried.
- **Read** retry log lines as a symptom worth investigating.

## Why This Matters

After lesson 05, the practice run ended with three ERROR lines. Look at them again: US-312's designer timed out **once**. Trying again a second later would have worked. US-205's reply was cut off; asking again would probably have given a complete one. Only US-313 (a usage limit) was truly stuck.

Reporting a story as ERROR when one more try would have fixed it wastes a person's time. But retrying blindly wastes something too: your usage, your time, and sometimes much worse. A **retry strategy** is the set of rules that decides when trying again helps.

## The Concept

### 1. What a retry strategy is

A **retry strategy** decides **whether** to try again, **how many times**, and **how long to wait** in between. Retrying only helps when the next attempt could give a different result.

**Analogy: phoning a busy shop.** If the line is engaged, you try again in a minute, then in five. If the number doesn't exist, calling again won't help. And if you already placed an order and the line dropped, you don't simply say "one pizza, please" again; you first ask whether the first order went through.

### 2. Which failures are worth retrying?

| Failure | Example | Strategy |
|---|---|---|
| **Temporary** | Timeout, network drop, service busy | **Retry** the same call, waiting longer each time |
| **Unreadable reply** | Cut off half-way, no JSON | **Re-ask once**, saying what was wrong |
| **Lasting** | Usage limit, not signed in | Retrying won't help: record **ERROR** |
| **Broke a rule** (gate) | Invented AC, too many test cases | Don't retry blindly: record **FAILED**, improve the instructions |

The last row matters most. An answer that broke a rule is the agent following its instructions badly. Asking the same thing again mostly gives the same kind of mistake, at the cost of another call. Week 8, Lecture 10 showed the real fix: better instructions, measured against a baseline.

### 3. Two kinds of "try again"

Your `retry.py` has two functions, one for each:

- **`ask()` retries the call.** The call itself failed (`RuntimeError`), so nothing came back. Send exactly the same request again.
- **`ask_json()` re-asks.** A reply came back, but it can't be read as JSON. Ask **once** more, and **say what was wrong**, so the model has a reason to answer differently.

```python
def ask(agent, instructions, user_input, case_id):
    """Call the AI. If the call itself fails, wait and try again, up to ATTEMPTS times."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return call_ai(agent, instructions, user_input, case_id)
        except RuntimeError as err:
            print(f"  {agent} {case_id}: attempt {attempt} failed: {err}")
            if attempt == ATTEMPTS:
                raise                               # give up: the story becomes ERROR
            time.sleep(WAIT_SECONDS * attempt)
```

A successful call `return`s at once. After the last failed attempt, `raise` passes the original error on, so lesson 05's `run_story` records ERROR with the real message. **Retry handles what it can, and hands the rest to error handling.**

### 4. How many attempts?

Always **cap** the attempts. Your chain tries at most `ATTEMPTS = 3` times. Without a cap, a lasting failure (US-313's usage limit) would be retried forever.

Three is a common choice because the chance of a temporary failure happening **three times in a row** is small. If a call fails 10% of the time at random (illustrative), all three attempts fail only 0.1 × 0.1 × 0.1 = 0.1% of the time. Compare lesson 01: reliability **multiplies down** along a chain, and retries **multiply failures down** at one step.

### 5. How long to wait: backoff

A service that timed out is often busy. Retrying instantly adds to the load. **Backoff** means waiting longer before each new attempt. Your `ask()` waits `WAIT_SECONDS * attempt`: 1 second after the first failure, 2 after the second (a **linear** backoff, fine for a classroom chain).

Production systems usually use **exponential** backoff: 1, 2, 4, 8 seconds..., doubling each time, up to a maximum. Waits grow fast, so a struggling service gets real time to recover, while a one-off blip still costs only a second.

### 6. Jitter: don't all come back at once

Imagine 30 students' chains all hit a busy moment at 10:00:00 and all retry at exactly 10:00:01, then 10:00:03. Every retry wave arrives together and makes the problem worse. **Jitter** adds a small random amount to each wait (say 1–1.5 s instead of exactly 1 s), so retries spread out. Your classroom `retry.py` leaves it out for simplicity, but you'll meet it in every serious retry library.

### 7. Re-ask once, and only for unreadable replies

```python
    except ValueError:
        print(f"  {agent} {case_id}: the reply was not valid JSON, asking again")
        again = user_input + "\n\nYour last reply was not valid JSON. Reply with ONE complete JSON object and nothing else."
        return ask(agent, instructions, again, case_id + "-retry")
```

- **Once only.** If the second reply is unreadable too, something more than bad luck is happening; `read_json` raises again and the story becomes ERROR.
- **Say what was wrong.** The extra sentence is feedback, not a repeat.
- **A new case ID** (`US-205-retry`), so the re-asked reply is saved separately in `replies/` and the original is kept as evidence.

### 8. Is it safe to repeat? Idempotency

An action is **idempotent** if doing it twice has the same effect as doing it once. Asking an agent for test cases is: a second answer just replaces the first. Placing an order, sending an email, charging a card or creating a ticket is **not**: retrying a timeout may do it **twice**, because the first attempt may have worked even though the answer never reached you.

**Only retry what's safe to repeat.** Ask this question before wrapping any step in a retry. On Thursday, the pipeline writes its results to report files. A step that sends results somewhere else, such as a team chat, would need the same question.

### 9. Retries multiply across layers

Suppose your `ask()` tries 3 times, and the library underneath it also retries 3 times on its own. One stubborn failure now becomes 3 × 3 = **9** calls, and nine times the waiting. Retry at **one** layer, the one that knows what the call means. Keep `ATTEMPTS` and `WAIT_SECONDS` at the top of `retry.py`, where everyone can see them.

### 10. Watch the retries: they're a symptom

In class, the log showed the story behind each line:

```text
  designer US-312: attempt 1 failed: Claude Code failed: the request timed out after 300 seconds
US-312 | DONE | 2 test cases prioritised
```

US-312 is DONE, but it needed a second try. One retry is luck. Retries on **every** run are a symptom: a slow service, prompts that are too long, or a usage limit that's too small for the job. **Retries hide problems as well as fixing them, so read the log, not just the result lines.**

### 11. Worked example: what the retries cost

The result lines say US-312 is DONE. They don't say what it took. This lesson-only script counts every `call_ai()` call behind each story in practice mode, and adds up the waiting `ask()` **would** have done, without actually sleeping:

```python
# retry_count_extra.py - count the calls and waits behind each story in practice mode
import glob
import json
import os
from types import SimpleNamespace

import ai
import chain
import retry

os.environ["AI_OFFLINE"] = "trouble"

calls = {}       # story -> number of call_ai() calls
waited = {}      # story -> seconds ask() would have waited
current = None   # the story being run


def counting_call_ai(agent, instructions, user_input, case_id):
    calls[current] = calls.get(current, 0) + 1
    return ai.call_ai(agent, instructions, user_input, case_id)


def record_sleep(seconds):
    waited[current] = waited.get(current, 0) + seconds    # note it, but don't really wait


retry.call_ai = counting_call_ai                  # ask() now counts its calls
retry.time = SimpleNamespace(sleep=record_sleep)  # ask() now records its waits


def ask_stop_on_limit(agent, instructions, user_input, case_id):
    """Like retry.ask(), but a usage limit stops at once: retrying can't help."""
    for attempt in range(1, retry.ATTEMPTS + 1):
        try:
            return retry.call_ai(agent, instructions, user_input, case_id)
        except RuntimeError as err:
            if "usage limit" in str(err):
                print(f"  {agent} {case_id}: lasting failure, not retrying: {err}")
                raise
            print(f"  {agent} {case_id}: attempt {attempt} failed: {err}")
            if attempt == retry.ATTEMPTS:
                raise
            retry.time.sleep(retry.WAIT_SECONDS * attempt)


def run_all(title):
    global current
    calls.clear()
    waited.clear()
    ai._failed_once.clear()                       # US-312's timeout happens again
    print(title)
    results = []
    for path in sorted(glob.glob("stories/*.json")):
        with open(path, encoding="utf-8") as f:
            story = json.load(f)
        current = story["story_id"]
        state, _ = chain.run_story(story)
        results.append((current, state))
    print("  story   state            calls  would wait")
    for sid, state in results:
        print(f"  {sid}  {state:15}  {calls.get(sid, 0):5}  {waited.get(sid, 0):6} s")
    print(f"  total calls: {sum(calls.values())}")


run_all("retry.py as written in class")
retry.ask = ask_stop_on_limit                     # ask_json() now uses the new ask()
run_all("With ask_stop_on_limit")
```

**What this code does:**

- `retry.py` imported `call_ai` and `time` into its own namespace, so replacing `retry.call_ai` and `retry.time` changes what `ask()` uses, and nothing else. `counting_call_ai` counts and then calls the real one; `record_sleep` notes the seconds instead of waiting.
- `ai._failed_once.clear()` resets `ai.py`'s memory of practice failures, so US-312's "timed out once" happens again in the second run.
- `ask_stop_on_limit` is the handout's Your Turn 2, written as a separate function: a usage limit is lasting, so it stops at once. `retry.ask = ask_stop_on_limit` makes `ask_json()` use it, because `ask_json()` looks up `ask` in the `retry` module.

`python retry_count_extra.py` prints:

```text
retry.py as written in class
  prioritiser US-205: the reply was not valid JSON, asking again
  designer US-312: attempt 1 failed: Claude Code failed: the request timed out after 300 seconds
  designer US-313: attempt 1 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  designer US-313: attempt 2 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  designer US-313: attempt 3 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  story   state            calls  would wait
  US-205  DONE                 3       0 s
  US-311  WAITING_FOR_PO       1       0 s
  US-312  DONE                 3       1 s
  US-313  ERROR                3       3 s
  US-315  DONE                 2       0 s
  total calls: 12
With ask_stop_on_limit
  prioritiser US-205: the reply was not valid JSON, asking again
  designer US-312: attempt 1 failed: Claude Code failed: the request timed out after 300 seconds
  designer US-313: lasting failure, not retrying: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  story   state            calls  would wait
  US-205  DONE                 3       0 s
  US-311  WAITING_FOR_PO       1       0 s
  US-312  DONE                 3       1 s
  US-313  ERROR                1       0 s
  US-315  DONE                 2       0 s
  total calls: 10
```

### 12. Reading the counts

**12 calls instead of 9.** A clean offline run makes 9 calls (lesson 01's trace). Practice mode needed three more:

| Story | Calls | Why | Worth it? |
|---|---|---|---|
| US-205 | 3 (designer + 2 prioritiser) | The first prioritiser reply was cut off, so `ask_json` re-asked once | Yes: the story finished |
| US-312 | 3 (2 designer + prioritiser) | The designer timed out once; `ask` tried again after 1 s | Yes: the story finished |
| US-313 | 3 (all designer) | A usage limit, three times, with 1 + 2 = 3 s of waiting | **No**: nothing could change |

Two of the three extra calls rescued a story. The third set bought nothing. With `ask_stop_on_limit`, US-313 costs **one** call and no waiting, the run drops to 10 calls, and the result lines are identical. That's what "retry only what can change" looks like in numbers.

**But look at how `ask_stop_on_limit` decides.** It searches the error message for the words `usage limit`. Lesson 04 warned against routing on free text, and this is the same thing: if Claude Code changed its wording to "quota exceeded", the check would silently stop working and you'd be back to three attempts. It's acceptable here because `ai.py` gives no better signal: every failure is a `RuntimeError` with a message. A better design is a **distinct exception type** for lasting failures (for example, a `LastingFailure` class that `call_ai` raises for limits and sign-in problems), so `ask()` can catch it by type. When you can't change the code that raises the error, a message check is a reasonable stopgap, with a comment saying why.

### 13. Worked example: wait schedules and jitter

`retry.py` uses a linear wait. This script compares it with exponential backoff and with jitter, then shows what jitter does when many chains fail at once:

```python
# backoff_extra.py - how long each retry waits, and what jitter does to 30 chains at once
import random

BASE = 1        # seconds: the first wait
CAP = 30        # seconds: no wait is ever longer than this
random.seed(9)  # the same "random" numbers every run, so the output is repeatable


def linear(attempt):
    return BASE * attempt                              # retry.py: 1, 2, 3, ...


def exponential(attempt):
    return min(CAP, BASE * 2 ** (attempt - 1))         # 1, 2, 4, 8, ... up to CAP


def with_jitter(attempt):
    return min(CAP, exponential(attempt) * random.uniform(1.0, 1.5))   # up to 50% longer


print("Wait after failed attempt n (seconds)")
print("  n   linear   exponential   exponential + jitter")
for n in range(1, 8):
    print(f"  {n}   {linear(n):6}   {exponential(n):11}   {with_jitter(n):20.2f}")
print(f"  Total for 6 failures: linear {sum(linear(n) for n in range(1, 7))} s, "
      f"exponential {sum(exponential(n) for n in range(1, 7))} s")

# 30 chains time out together at 0 s. When does each one try again?
print("30 chains retry after the same timeout (one # per chain)")
for label, wait in [("no jitter", lambda: exponential(1)), ("jitter", lambda: with_jitter(1))]:
    buckets = {}
    for _ in range(30):
        t = wait()
        slot = int(t * 10) / 10                         # group into 0.1-second slots
        buckets[slot] = buckets.get(slot, 0) + 1
    print(f"  {label}:")
    for slot in sorted(buckets):
        print(f"    {slot:.1f}-{slot + 0.1:.1f} s  {'#' * buckets[slot]}")
```

`python backoff_extra.py` prints:

```text
Wait after failed attempt n (seconds)
  n   linear   exponential   exponential + jitter
  1        1             1                   1.23
  2        2             2                   2.37
  3        3             4                   4.28
  4        4             8                  11.47
  5        5            16                  16.05
  6        6            30                  30.00
  7        7            30                  30.00
  Total for 6 failures: linear 21 s, exponential 61 s
30 chains retry after the same timeout (one # per chain)
  no jitter:
    1.0-1.1 s  ##############################
  jitter:
    1.0-1.1 s  #######
    1.1-1.2 s  #######
    1.2-1.3 s  #####
    1.3-1.4 s  #######
    1.4-1.5 s  ####
```

**Reading the schedule:**

- **Linear grows slowly**: 21 s in total after six failures. Fine for a classroom chain that tries 3 times.
- **Exponential doubles**: 1, 2, 4, 8, 16, then the **cap** of 30 s. The total after six failures is 61 s. Without `CAP`, the seventh wait would be 64 s and the tenth over 8 minutes: always cap the wait as well as the attempts.
- **Jitter adds up to 50%** at random (1.23 s instead of 1 s), and is capped too, so attempt 6 is 30.00 s, not more. `random.seed(9)` makes the "random" numbers the same on every run, so your output should match this one exactly. In real code you wouldn't fix the seed.

**Reading the histogram:** without jitter, all 30 chains retry in the same tenth of a second, at exactly 1.0 s, and hit the busy service together. With jitter, they spread over half a second, at most 7 in any tenth. Same average wait, much smaller peak. In a class of 30 using one shared service, that's the difference between a recovery and a second outage.

### 14. Worked example: the arithmetic of retries

Use illustrative numbers (for teaching, not measured): each call has a **10%** chance of a temporary failure, and nothing else goes wrong.

**Success.** With one attempt, one step succeeds 90% of the time, and the two-step chain 0.9 × 0.9 = **81%**. With up to 3 attempts, a step fails only if all three fail: 0.1³ = 0.001, so a step succeeds 99.9% of the time and the chain 0.999 × 0.999 ≈ **99.8%**.

**Calls.** Retries aren't free, but they're cheap when failures are rare. On average a step needs 1 + 0.1 + 0.01 ≈ **1.11** calls: the first always, a second 10% of the time, a third 1% of the time. Across 30 stories and two steps, that's about 67 calls instead of 60.

**Lasting failures change everything.** If the failure is a usage limit, the chance of success is 0 whatever `ATTEMPTS` is, and every story costs 3 calls instead of 1. Retries multiply your success rate only for failures that are **independent** from one attempt to the next.

**Time, in the worst case.** `ai.py` gives Claude Code up to 300 seconds before it gives up (`timeout=300`). A story whose designer call times out three times takes 300 + 1 + 300 + 2 + 300 = **903 seconds**, about 15 minutes, before it becomes ERROR, and that's one step of one story. Before raising `ATTEMPTS`, multiply it by your timeout. On Thursday, when the chain runs inside a pipeline with its own time limit, this number decides whether the job finishes at all.

### 15. Choosing the settings

`ATTEMPTS` and `WAIT_SECONDS` are decisions, and different situations want different values:

| Situation | Attempts | Wait | Why |
|---|---|---|---|
| Classroom, live Claude Code | 3 | 1 s linear | Short waits; a usage limit should be noticed quickly |
| Pipeline job with a 30-minute limit | 2 | exponential + jitter, capped | Timeouts are long; the job must finish |
| Tests (`test_chain.py`) | 3 | **0** | The waits prove nothing in a test; the attempts do |
| A step that isn't idempotent | **1** | none | Repeating it could do it twice (Section 8) |

Two extra hints from real services:

- **Some failures say when to come back.** The practice message says *It resets at 4pm*. Real APIs often send a "retry after" time. Using it is better than guessing, but read it from a structured field when the service offers one, not from words in a message.
- **Count retries over time.** One retry in a run is noise; retries on every run are a trend. Keep the indented log lines (or count them, as `retry_count_extra.py` does) and compare between runs.

### 16. Common mistakes and how to spot them

- **Retrying rule-breaking answers.** Symptom: the same FAILED, three times the usage. Fix: FAILED means fix the instructions.
- **No cap.** Symptom: a run that never ends during an outage. Fix: `ATTEMPTS`.
- **No wait.** Symptom: all attempts fail within a second. Fix: backoff.
- **Retrying lasting failures.** Symptom: three identical "usage limit" lines. Fix: recognise them and stop at once (Exercise 3).
- **Retrying non-idempotent actions.** Symptom: duplicate orders or emails. Fix: only retry what's safe to repeat.
- **Silent retries.** Symptom: everything DONE, yet runs get slower. Fix: log every attempt.
- **Uncapped waits.** Symptom: an exponential wait of many minutes. Fix: cap the wait as well as the attempts.
- **Forgetting the timeout.** Symptom: a pipeline job killed before the chain finishes. Fix: worst-case time is attempts × timeout + waits (Section 14).
- **Deciding on message text.** Symptom: a "stop at once" rule that quietly stops working. Fix: a distinct exception type where you can; a commented message check where you can't.

## Practice Exercises

All exercises use your `02-making-chains-reliable` folder in practice mode (`$env:AI_OFFLINE = "trouble"`) unless stated. Restore any file you change.

**Exercise 1: Choose a strategy (easy, ✍️).** For each, write retry, re-ask once, ERROR or FAILED: (a) a network drop; (b) "Claude Code not found"; (c) a reply that's an apology with no JSON; (d) a reply with a test case for AC7 in a three-AC story; (e) "usage limit".

**Exercise 2: What did US-313 cost? (easy).** Count US-313's attempts in the log and the seconds spent waiting. What would have been better?

**Exercise 3: Stop on a usage limit (medium).** Make `ask()` give up at once when the error message contains `usage limit`. (Hint: one `if` inside the `except` block, before the `print`, that does `raise`.) How many US-313 attempts do you see now?

**Exercise 4: One attempt only (medium).** Set `ATTEMPTS = 1` and run practice mode. Which story changes state, and why? Set it back to 3.

**Exercise 5: Retry or not? (harder, ✍️).** On Thursday, a pipeline step writes a plain-language summary to a report file. Suppose your team also wants that summary posted to the team's chat after each run. The post times out. Should it be retried? What could go wrong, and how could you make retrying safe?

**Exercise 6: Count your own trouble (easy).** Run `retry_count_extra.py` with `ATTEMPTS = 2` in `retry.py` (then set it back). Which story's call count changes, and does any state change?

**Exercise 7: Exponential in `retry.py`? (medium).** In a lesson-only copy, `retry_exp_extra.py`, write `ask_exponential()`: like `ask()` but waiting `min(30, WAIT_SECONDS * 2 ** (attempt - 1))` times a random factor between 1 and 1.5. Swap it in with `retry.ask = ask_exponential` inside `retry_count_extra.py`. With 3 attempts, how much do the "would wait" numbers change? Is it worth it for this chain?

**Exercise 8: A lasting-failure type (harder).** In a lesson-only file, define `class LastingFailure(RuntimeError)`, and a stand-in for `call_ai` that raises it for the US-313 practice failure. Change your copy of `ask()` to catch `LastingFailure` first and re-raise at once. Why is `LastingFailure` a subclass of `RuntimeError`, and what would break in `run_story` if it weren't?

**Exercise 9: Worst-case budget (✍️).** A pipeline job may run for at most 20 minutes. The chain has 30 stories and 2 agents, each call takes about 20 seconds when it works, and the timeout is 300 seconds. With `ATTEMPTS = 3`, how many calls can time out in the worst case before the job is killed? What settings would you choose, and why?

## Knowledge Check

1. Which failures are worth retrying, and which aren't?
2. What's the difference between `ask()` and `ask_json()`?
3. Why is the number of attempts capped?
4. What's backoff, and what does jitter add to it?
5. Why does the re-ask use a new case ID?
6. Why is retrying "place order" dangerous when retrying "ask the designer" isn't?
7. Your chain's results are all DONE, but the log shows retries on every run. What should you do?
8. In practice mode, the run makes 12 calls instead of 9. Which story's extra calls bought nothing?
9. Why is checking the error message for "usage limit" fragile, and what's the better design?
10. What does jitter change for 30 chains that fail at the same moment?
11. With an illustrative 10% chance of a temporary failure per call, how reliable is the two-step chain with one attempt, and with three?
12. What is the worst-case time for one step with `ATTEMPTS = 3`, a 300-second timeout and waits of 1 and 2 seconds?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Worth it: temporary failures (retry) and unreadable replies (re-ask once). Not worth it: lasting failures (usage limit, not signed in) and rule-breaking answers (fix the instructions).
2. `ask()` retries a call that **failed**; `ask_json()` uses `ask()`, then **re-asks once** if the reply can't be read, saying what was wrong.
3. A lasting failure fails every time; without a cap the chain would keep trying, using time and usage, forever.
4. Backoff: waiting longer before each attempt. Jitter: adding a small random amount so many clients don't retry at the same moment.
5. So the re-asked reply is saved separately and the original stays as evidence.
6. Asking the designer is idempotent; placing an order isn't, and a timed-out first attempt may already have worked, so a retry can order twice.
7. Treat it as a symptom: investigate why calls fail (slow service, long prompts, limits) instead of relying on retries.
8. US-313's: three calls and 3 seconds of waiting on a usage limit that can't change. With `ask_stop_on_limit` it costs one call and the results are the same.
9. It depends on the wording of the message, which can change (the same problem as routing on free text). A distinct exception type for lasting failures lets `ask()` decide by type.
10. Without jitter, they all retry at exactly the same moment; with jitter, they spread out (over half a second here), so the busy service gets a smaller peak.
11. One attempt: 0.9 × 0.9 = 81%. Three attempts: each step 99.9%, the chain about 99.8%, for about 1.11 calls per step on average.
12. 300 + 1 + 300 + 2 + 300 = 903 seconds, about 15 minutes.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Retry** | Trying the same call again after it failed |
| **Re-ask** | Asking again with a note saying what was wrong with the last reply |
| **Retry strategy** | Rules for whether, how often and how long to wait before trying again |
| **Backoff** | Waiting longer before each new attempt (linear or exponential) |
| **Jitter** | A small random addition to each wait, so retries spread out |
| **Idempotent** | Doing it twice has the same effect as doing it once |
| **Temporary / lasting failure** | One that may pass by itself / one that won't |
| **Exponential backoff** | Waits that double after each failure (1, 2, 4, 8 ...), up to a cap |
| **Cap** | The maximum for attempts or for a single wait |
| **Worst-case time** | Attempts × timeout + all the waits: the longest one step can take |
| **Independent failures** | Failures where one attempt's result doesn't affect the next; only these are helped by retries |

## Summary

- Retry **temporary** failures, **re-ask once** for unreadable replies, and **stop** for lasting failures and rule-breaking answers.
- `ask()` retries with a growing wait and a **cap**; after the last attempt the error goes to `run_story` as ERROR.
- `ask_json()` re-asks **once**, saying what was wrong, under a new case ID.
- Only retry what's **idempotent**; retry at **one** layer; real systems add **exponential backoff** and **jitter**.
- Retries are a **symptom**: read the log, not just the results.
- **Count what retries cost**: two of three extra calls rescued a story; the third (a usage limit) bought nothing.
- Retries raise reliability only for **independent** failures, and always multiply the **worst-case time**: attempts × timeout.

## Additional Resources

- [AWS Builders' Library: Timeouts, retries and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/): why capped exponential backoff with jitter is the standard.
- [Python `time.sleep`](https://docs.python.org/3/library/time.html#time.sleep): the wait in `ask()`.
