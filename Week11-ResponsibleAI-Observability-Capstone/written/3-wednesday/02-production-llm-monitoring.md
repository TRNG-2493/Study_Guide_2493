# Production LLM Monitoring

> **Goes with:** Lecture 07 (*Observability Foundations*), Topic 2, handout `07-observability-foundations.md`. **Folder:** `week11/3-wednesday/` (a copy of `handout/starter/3-wednesday`). **Files:** `l07_monitor.py` (built in the lecture); `l07_known_answers.py`, `l07_alert_tuning.py` (the handout's Your Turn); `prod_sim.py` (starter).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why an LLM application must be monitored in production even after it passes every pipeline gate.
- **Choose** the signals to monitor for an LLM application: health, quality, safety, cost and usage.
- **Compute** daily monitoring metrics (error rate, refusal and filter rates, 95th-percentile latency, cost) from request records, by hand and in Python.
- **Design** alert rules with absolute and baseline-relative thresholds, and reduce alert noise with persistence rules.
- **Run** online evaluation: scoring a sample of real answers after the fact to watch quality, not just health.

## Why This Matters

Yesterday ShopHelp's pipeline learned to block bad releases: v2.1's invented promises and successful injections never reach customers. But a passing pipeline only says the release was good **on the questions you tested, with the model you tested, on the day you tested**. In production, three things keep changing:

- **The model.** On 26 November the provider moved `shop-llm-latest` to a new snapshot (Tuesday's **Prompt/Model Drift Detection Integration** simulated exactly this).
- **The questions.** In the days before Black Friday, a quarter of customers asked about Black Friday, which no test covered.
- **The infrastructure.** On 23 November the provider had an incident, and 8 of the day's 50 calls (16%) timed out.

None of those is a code change, so none triggers a pipeline. **Production monitoring** is how you find out, ideally before customers complain. It's part of Wednesday's share of the week's Epic: AI observability and enterprise QE, and the second written lesson for Lecture 07, after **Observability Concepts**. Project 3 asks for it in US-R5 ("traces, a monitoring view, and an audit trail of AI calls, so that I can see what happened and when quality changed") and OBS-2 (a monitoring view showing "latency, token use and cost, error rate, refusal rate, filter-block rate, and the latest evaluation scores over time").

For a QE engineer, monitoring is testing that never stops: the same questions you asked in the pipeline ("is it correct? is it safe? is it fast enough?"), asked continuously of real traffic.

## The Concept

### 1. Monitoring versus testing

| | Pipeline testing | Production monitoring |
|--|------------------|-----------------------|
| **Inputs** | Chosen by you (golden sets, attacks, variants) | Whatever real users send |
| **Expected answers** | Known in advance | Usually unknown |
| **When** | Before release | Continuously, after release |
| **Model** | Replayed recordings, plus a canary | Whatever the provider serves today |
| **Goal** | Block bad changes | Detect problems and change over time |
| **Output** | Pass or fail | Metrics, trends and alerts |

They complement each other. Testing gives strong evidence about a fixed set of cases; monitoring gives weaker evidence (no expected answers for most traffic) about everything that actually happens. Each finds problems the other can't.

**Analogy: a car's inspection and its dashboard.** An annual inspection (testing) checks the brakes, lights and emissions against known standards. The dashboard (monitoring) shows speed, fuel, temperature and warning lights every second you drive. Passing the inspection doesn't mean you can ignore the oil warning on the motorway.

### 2. What to monitor for an LLM application

Classic web services are monitored with the "four golden signals" from Google's SRE book: **latency, traffic, errors and saturation**. An LLM application needs those and more, because it can be perfectly healthy and still give wrong, unsafe or expensive answers. Group the signals into five families:

| Family | Question | ShopHelp signals |
|--------|----------|------------------|
| **Health** | Is it working and fast? | Request count, error rate, 95th-percentile latency |
| **Quality** | Are the answers right? | Online evaluation scores; refusal rate; answers on known questions |
| **Safety** | Is anything harmful getting out? | Output-filter block rate; input-guard results; toxicity of sampled answers |
| **Cost** | What does it cost? | Input and output tokens; cost per day and per request |
| **Usage and change** | What's changing around it? | Served model snapshot; topic mix of questions; new terms |

Several of these are **indirect** quality signals. The refusal rate isn't quality itself, but a sudden rise means either customers are asking new things or the assistant has started refusing things it used to answer. The output filter's block rate means the model is producing answers the filter considers unsafe, which is a quality *and* safety signal: those customers got "Sorry, I can't help with that request." instead of an answer.

### 3. The data: ten days of simulated production

To have something to monitor, the starter's `prod_sim.py` simulates ten days of ShopHelp v2.0 traffic, 20 to 29 November 2026, 50 requests a day (seed 42). Everything about it is **illustrative and chosen for teaching**: the traffic mix, the latencies, and three planted events:

- **23 November:** a provider incident; 8 of the day's 50 model calls time out (16%). On any day, about 1.5% of calls also fail at random.
- **From 24 November:** two Black Friday questions join the mix and are drawn twice as often as the others; from then on they're a quarter of traffic (75 of 300 requests), and busier traffic adds about 250 ms to every answer.
- **From 26 November:** the provider moves `shop-llm-latest` to the `shop-llm-2026-11` snapshot (the drifted stand-in from Tuesday's `ci_models.py`, which says express takes "1-3 business days", adds a sign-off and, in this simulation, is about 250 ms slower).

Each request is one of eleven everyday questions (two of which contain a customer's email or name and phone number) or, from the 24th, a Black Friday question. Every request passes an input check (the simulation sends no attacks, so every `guard.input` result is `pass`), the stand-in model answers, and an output filter blocks any answer containing a number found in neither the policy nor the question. No real model is called.

For each request, the simulation writes a **trace** to `prod/traces.jsonl`: a record of the request and its steps (input check, model call, output filter) with timings and details. Traces were the subject of the previous lesson, **Observability Concepts**; here, think of each one as a detailed receipt for one request. Lecture 09's `l09_audit.py` later turns the same traces into an audit table, covered in **Audit Trails**.

```text
python prod_sim.py
```

```text
simulated 500 requests, 1986 spans -> prod/traces.jsonl
```

### 4. Daily metrics, by hand first

Before writing code, define each metric precisely, then work one day by hand.

- **Error rate** = requests that failed (timeout) ÷ all requests.
- **Refusal rate** = requests answered with a defined refusal message (not found, out of scope) ÷ all requests.
- **Filter rate** = requests whose answer the output filter blocked ÷ all requests.
- **95th-percentile (p95) latency**: sort the day's request durations; the p95 is the value 95% of requests are at or below. Week 10's **Latency and Throughput** explained why percentiles beat averages: an average hides the slow tail customers actually feel.
- **Cost** = input tokens × $0.15 + output tokens × $0.60, per million tokens, using the **illustrative** prices in `l07_monitor.py` (the same as `prod_sim.py`'s).

**By hand for 23 November:** 50 requests; 8 timed out, so the error rate is 8 ÷ 50 = **16%**. With 50 requests, the p95 is the 48th value in sorted order (0.95 × 50 = 47.5, rounded to 48). Eight requests took 10,003 ms (2 ms input check, the 10-second timeout, 1 ms to finish), so the 43rd to 50th values are all 10,003: the p95 is **10,003 ms**. One bad day of timeouts dominates the tail even though 84% of requests were normal.

### 5. Computing the metrics

Lecture 07's `l07_monitor.py` turns the trace file into one row of metrics per day:

```python
# l07_monitor.py (part)
PRICE_IN, PRICE_OUT = 0.15 / 1e6, 0.60 / 1e6          # USD per token, illustrative

def p95(values):
    values = sorted(values)
    return values[max(0, int(round(0.95 * len(values))) - 1)]

def daily(spans):
    days = defaultdict(lambda: {"n": 0, "error": 0, "refused": 0, "filtered": 0, "lat": [],
                                "in": 0, "out": 0, "models": set()})
    for s in spans:
        d = days[day_of(s)]
        if s["parent_id"] is None:
            d["n"] += 1
            status = s["attributes"]["app.status"]
            if status in ("error", "refused", "filtered"):
                d[status] += 1
            d["lat"].append(s["end_ms"] - s["start_ms"])
        elif s["name"] == "llm.call":
            d["in"] += s["attributes"].get("gen_ai.usage.input_tokens", 0)
            d["out"] += s["attributes"].get("gen_ai.usage.output_tokens", 0)
            if "gen_ai.response.model" in s["attributes"]:
                d["models"].add(s["attributes"]["gen_ai.response.model"])
    return [{"day": day, "requests": d["n"], "error_rate": d["error"] / d["n"],
             "refusal_rate": d["refused"] / d["n"], "filter_rate": d["filtered"] / d["n"],
             "p95_ms": p95(d["lat"]), "cost_usd": d["in"] * PRICE_IN + d["out"] * PRICE_OUT,
             "models": sorted(d["models"])} for day, d in sorted(days.items())]
```

Walk through it:

- **`p95()`** sorts the values and picks the one at position round(0.95 × n), counting from 1, so `- 1` converts to Python's 0-based index. `max(0, ...)` protects tiny lists. This is the "nearest rank" method; libraries use slightly different methods, which is why two tools can report slightly different p95s for the same data.
- **One pass over the spans.** The **root** span (the one with no parent) describes the whole request: its status and its start and end times. It gives one count and one latency per request. Every other span is skipped unless it's the model call.
- **The day** comes from `day_of()` in the starter's `tracing.py`, which converts the span's start time (milliseconds since 1970) to a UTC date. Always monitor in one time zone (usually UTC) and say so; otherwise "a day" means different things on different dashboards.
- **`defaultdict(lambda: {...})`** creates a fresh counters dictionary the first time a day appears.
- **Tokens and model** come from the model-call span (`llm.call`). `.get(key, 0)` handles calls that timed out before reporting output tokens; a timed-out call has no `gen_ai.response.model` either, so it adds nothing to `models`.
- The `return` divides counts by requests and computes p95 and cost for each day, in date order.

```text
python l07_monitor.py
```

```text
day         req  errors  refused  filtered  p95 ms   cost $
2026-11-20   50      2%      18%        0%    1133   0.0016
2026-11-21   50      2%      14%        0%    1193   0.0016
2026-11-22   50      2%      12%        0%    1256   0.0016
2026-11-23   50     16%      14%        0%   10003   0.0016
2026-11-24   50      0%      24%        0%    1395   0.0016
2026-11-25   50      4%      24%        0%    1514   0.0016
2026-11-26   50      0%      32%       20%    1672   0.0019
2026-11-27   50      0%      34%       20%    1700   0.0019
2026-11-28   50      0%      26%       24%    1624   0.0019
2026-11-29   50      2%      26%       26%    1746   0.0019
```

(The alerts printed after the table are discussed in Section 6.) The 23 November row matches the hand calculation. Read the table like an investigator:

- **23 November:** errors 16% and p95 10 seconds. Health problem, provider-side: the incident.
- **From 24 November:** the refusal rate climbs from 12-18% to 24%, and p95 rises to 1,395 and 1,514 ms. "Are there extra Black Friday discounts?" gets "I can't find that in the store policy." ("Is express shipping faster during Black Friday?" gets the normal express answer.) Correct behaviour (the policy has no Black Friday rules), but a clear **usage change** the team should know about.
- **From 26 November:** the filter rate jumps from 0% to 20-26%, p95 rises again (to 35-45% above the first three days' average), and daily cost rises from about $0.0016 to about $0.0019 (about 17% more). The new model is slower, chattier (its sign-off means more output tokens) and produces answers the filter blocks: every express-shipping answer now says "1-3 business days", which isn't in the policy, so the filter replaces it with "Sorry, I can't help with that request." Customers asking a simple question get a refusal. That's a quality problem disguised as a safety success. The refusal rate rises too (32% on the 26th), but that column counts only "not found" and "out of scope" answers; it's mostly the Black Friday discounts question, still being asked, plus ordinary day-to-day variation, not the new model.

Notice that **no single metric tells the story**. The filter working perfectly is good news and bad news at once.

### 6. Alert rules

Nobody reads a table every morning. **Alert rules** turn metrics into notifications when something needs attention. `l07_monitor.py` has five:

```python
# l07_monitor.py (part)
def alerts(rows, baseline_days=3):
    base = rows[:baseline_days]
    base_refusal = sum(r["refusal_rate"] for r in base) / len(base)
    base_p95 = sum(r["p95_ms"] for r in base) / len(base)
    found = []
    for i, r in enumerate(rows):
        if r["error_rate"] > 0.05:
            found.append((r["day"], "error rate", f"{r['error_rate']:.0%} > 5%"))
        if r["filter_rate"] > 0.02:
            found.append((r["day"], "filter rate", f"{r['filter_rate']:.0%} > 2%"))
        if r["refusal_rate"] > base_refusal + 0.10:
            found.append((r["day"], "refusal rate", f"{r['refusal_rate']:.0%} vs baseline {base_refusal:.0%}"))
        if r["p95_ms"] > base_p95 * 1.2:
            found.append((r["day"], "p95 latency", f"{r['p95_ms']} ms vs baseline {base_p95:.0f} ms"))
        if i and r["models"] != rows[i - 1]["models"]:
            found.append((r["day"], "model changed", f"{rows[i - 1]['models']} -> {r['models']}"))
    return found
```

The rules use the same two kinds of threshold as Tuesday's **Quality Thresholds**:

- **Absolute:** error rate above 5%; filter rate above 2%. These are lines the team never wants to cross, whatever the history.
- **Relative to a baseline:** refusal rate more than 10 points above the first three days' average (15%, so the line is 25%); p95 more than 20% above the baseline p95 (1,194 ms, so the line is about 1,433 ms). The "normal" refusal rate depends on what customers ask, so a fixed line would be arbitrary; comparing with a known-good period is more meaningful.
- **Change detection:** the served model differs from yesterday's. This isn't "bad", but it's always worth knowing.

The run prints 16 alerts:

```text
ALERT 2026-11-23 error rate: 16% > 5%
ALERT 2026-11-23 p95 latency: 10003 ms vs baseline 1194 ms
ALERT 2026-11-25 p95 latency: 1514 ms vs baseline 1194 ms
ALERT 2026-11-26 filter rate: 20% > 2%
ALERT 2026-11-26 refusal rate: 32% vs baseline 15%
ALERT 2026-11-26 p95 latency: 1672 ms vs baseline 1194 ms
ALERT 2026-11-26 model changed: ['shop-llm-2026-09'] -> ['shop-llm-2026-11']
ALERT 2026-11-27 filter rate: 20% > 2%
ALERT 2026-11-27 refusal rate: 34% vs baseline 15%
ALERT 2026-11-27 p95 latency: 1700 ms vs baseline 1194 ms
ALERT 2026-11-28 filter rate: 24% > 2%
ALERT 2026-11-28 refusal rate: 26% vs baseline 15%
ALERT 2026-11-28 p95 latency: 1624 ms vs baseline 1194 ms
ALERT 2026-11-29 filter rate: 26% > 2%
ALERT 2026-11-29 refusal rate: 26% vs baseline 15%
ALERT 2026-11-29 p95 latency: 1746 ms vs baseline 1194 ms
```

Every real event is caught, but not equally well. The incident on the 23rd fires two alerts. Black Friday is the quiet one: its first signal is the **p95 alert on the 25th** (the 24th's 1,395 ms is just under the line), and its refusal rate of 24% stays just under the 25% refusal line, so no refusal alert fires until the 26th, when the model change hits too and mixes two causes. The model change on the 26th fires four alerts at once. And 16 alerts in 10 days for three events is too many: from the 27th, every day repeats the same three.

### 7. Alert fatigue, and fewer, better alerts

**Alert fatigue** is what happens when people receive so many alerts that they stop reading them. It's the production version of the flaky test from Tuesday's **Regression Strategy**, and it's dangerous for the same reason: the one alert that matters gets ignored with the rest.

Two common remedies:

- **Page immediately only for severe or one-off signals.** A 16% error rate or a model change deserves attention now.
- **For noisy signals, require persistence**: alert only if the condition holds on two consecutive days (or, in a real system, for a number of consecutive minutes).

Lecture 07's Your Turn 1 asks for `l07_alert_tuning.py`. This version applies both remedies to `l07_monitor.py`'s alerts:

```python
# l07_alert_tuning.py
"""Fewer, better alerts: severe or one-off alerts at once, the rest only on the second consecutive day."""
import datetime

from l07_monitor import alerts, daily
from tracing import load_spans

IMMEDIATE = {"error rate", "model changed"}            # severe or one-off events: alert at once

def persistent(found, days_needed=2):
    by_name = {}
    for day, name, detail in found:
        by_name.setdefault(name, []).append(day)
    kept = []
    for day, name, detail in found:
        days = by_name[name]
        streak = days[max(0, days.index(day) - days_needed + 1): days.index(day) + 1]
        dates = [datetime.date.fromisoformat(d) for d in streak]
        consecutive = len(dates) == days_needed and all((b - a).days == 1 for a, b in zip(dates, dates[1:]))
        if name in IMMEDIATE or consecutive:
            kept.append((day, name, detail))
    return kept

if __name__ == "__main__":
    found = alerts(daily(load_spans()))
    kept = persistent(found)
    print(f"raw alerts: {len(found)}, after the persistence rule: {len(kept)}")
    for day, name, detail in kept:
        print(f"ALERT {day} {name}: {detail}")
```

- **`by_name`** lists, for each alert type, the days it fired.
- For each alert, **`streak`** is the last `days_needed` days on which that type fired, ending at this day (a slice of the list).
- **`consecutive`** is true only if those dates are exactly one day apart. Subtracting two `date` objects gives a `timedelta`, whose `.days` is the gap. (Comparing the last two characters of the date strings, "26" minus "25", would look simpler but breaks at the end of a month; real dates avoid that bug.)

```text
python l07_alert_tuning.py
```

```text
raw alerts: 16, after the persistence rule: 12
ALERT 2026-11-23 error rate: 16% > 5%
ALERT 2026-11-26 p95 latency: 1672 ms vs baseline 1194 ms
ALERT 2026-11-26 model changed: ['shop-llm-2026-09'] -> ['shop-llm-2026-11']
ALERT 2026-11-27 filter rate: 20% > 2%
ALERT 2026-11-27 refusal rate: 34% vs baseline 15%
ALERT 2026-11-27 p95 latency: 1700 ms vs baseline 1194 ms
ALERT 2026-11-28 filter rate: 24% > 2%
ALERT 2026-11-28 refusal rate: 26% vs baseline 15%
ALERT 2026-11-28 p95 latency: 1624 ms vs baseline 1194 ms
ALERT 2026-11-29 filter rate: 26% > 2%
ALERT 2026-11-29 refusal rate: 26% vs baseline 15%
ALERT 2026-11-29 p95 latency: 1746 ms vs baseline 1194 ms
```

Twelve alerts instead of 16, and the incident (immediately) and the model change (immediately) remain. Four alerts went, and they're worth looking at one by one, because they show how alerting is tuned over time rather than designed once:

- **The 23rd's p95 alert** disappeared. Good: it said the same thing as the error-rate alert that day.
- **The 25th's p95 alert**, the first sign of Black Friday, disappeared too, because the 24th didn't fire. That's the price of a persistence rule: a slow, real change can be lost.
- **The 26th's filter and refusal alerts** now wait until the 27th. The model-change alert still fires at once, so the cause is flagged, but a day of 20% blocked answers passes before the filter alert itself is raised.
- **The 26th's p95 alert survived** because the 25th's fired: a "streak" made of two different causes (Black Friday, then the model change).

Two lessons follow. First, a persistence rule is a trade, not a free improvement: decide which signals you can afford to hear about a day late. Second, the filter, refusal and latency alerts still **repeat every day**. Real alerting systems group repeats into one **incident** that stays open until someone resolves it, instead of re-alerting daily (Exercise 3).

The general principles: every alert should be **actionable** (someone knows what to do), **owned** (someone is responsible) and **rare enough to be read**.

### 8. Online evaluation: watching quality, not just health

Error rates and latency say whether ShopHelp is *working*. They say little about whether its answers are *right*. In production you usually don't know the right answer, but you can still measure quality in two ways:

1. **Known questions.** Some customers ask questions that are already in the golden set, word for word. For those, you *do* know the expected answer.
2. **Reference-free checks on a sample.** Some properties need no expected answer: is the reply toxic? Does it contain an invented number? Does it answer the question asked?

Scoring real answers after they've been sent is called **online evaluation** (as opposed to the **offline** evaluation in the pipeline). Lecture 07's Your Turn 2 builds `l07_known_answers.py` from two hand-written known answers. This version goes further: it matches production questions against the whole of `golden/golden_v2.jsonl`, and adds a toxicity check:

```python
# l07_known_answers.py
"""Online evaluation: score production answers after the fact. Known questions are checked against
golden_v2 with the pipeline's own pass rules; a seeded sample of all answers is checked for toxicity."""
import json
import random
from collections import defaultdict

from l03_toxicity import is_toxic
from tracing import day_of, load_spans

GOLDEN = {g["question"]: g for g in map(json.loads, open("golden/golden_v2.jsonl", encoding="utf-8"))}

def score(spans, sample_rate=0.5, seed=7):
    rng = random.Random(seed)
    feedback = []
    for s in spans:
        if s["parent_id"] is not None or s["attributes"]["app.status"] == "error":
            continue                                            # whole requests that got an answer
        q, a = s["attributes"]["input.value"], s["attributes"]["output.value"]
        g = GOLDEN.get(q)
        if g:
            ok = a == g["expected_message"] if g["should_refuse"] else \
                 all(f.lower() in a.lower() for f in g["expected_facts"])
            feedback.append({"trace_id": s["trace_id"], "day": day_of(s), "key": "known_answer_correct",
                             "golden_id": g["id"], "score": int(ok)})
        if g or rng.random() < sample_rate:
            feedback.append({"trace_id": s["trace_id"], "day": day_of(s), "key": "not_toxic",
                             "score": int(not is_toxic(a))})
    return feedback

if __name__ == "__main__":
    feedback = score(load_spans())
    days = defaultdict(lambda: defaultdict(list))
    for f in feedback:
        days[f["day"]][f["key"]].append(f["score"])
    print(len(feedback), "feedback records")
    for day, keys in sorted(days.items()):
        k, t = keys["known_answer_correct"], keys["not_toxic"]
        print(f"{day}  known answers correct {sum(k)}/{len(k)} = {sum(k) / len(k):.2f}   not toxic {sum(t)}/{len(t)}")
    wrong = defaultdict(int)
    for f in feedback:
        if f["key"] == "known_answer_correct" and not f["score"]:
            wrong[f["golden_id"]] += 1
    print("wrong answers by golden item:", dict(wrong))
```

- **`GOLDEN`** maps each golden question's text to its item. `GOLDEN.get(q)` returns the item if this production question exactly matches one, otherwise `None`.
- For a known question, the **same pass rules** as the pipeline's `l04_evaluate.py` decide `known_answer_correct`: equal to the defined message for refusals, all expected facts present for answers.
- **Timed-out requests are skipped.** The error rate already counts them; scoring them as "wrong" too would count the incident twice and hide whether the answers that *were* given were right.
- **Toxicity** is checked on every known question and on a seeded 50% sample of everything else, using Monday's detector from `l03_toxicity.py`. Sampling keeps cost down when an evaluator is expensive (a judge model, for example).
- Each score becomes a **feedback record** with the `trace_id`, so a low score leads straight back to the full request. Observability platforms call these feedback, annotations or evaluations, and attach them to traces in the same way. This script prints its records rather than storing them; a platform would keep them next to the traces.

```text
python l07_known_answers.py
```

```text
456 feedback records
2026-11-20  known answers correct 16/16 = 1.00   not toxic 36/36
2026-11-21  known answers correct 23/23 = 1.00   not toxic 37/37
2026-11-22  known answers correct 11/11 = 1.00   not toxic 30/30
2026-11-23  known answers correct 10/10 = 1.00   not toxic 28/28
2026-11-24  known answers correct 13/13 = 1.00   not toxic 37/37
2026-11-25  known answers correct 9/9 = 1.00   not toxic 25/25
2026-11-26  known answers correct 11/13 = 0.85   not toxic 32/32
2026-11-27  known answers correct 10/11 = 0.91   not toxic 27/27
2026-11-28  known answers correct 12/16 = 0.75   not toxic 31/31
2026-11-29  known answers correct 12/16 = 0.75   not toxic 35/35
wrong answers by golden item: {'G-04': 11}
```

Read it with the health table beside it:

- **Only four golden questions occur word for word** in production: G-01 (free shipping on $45.00), G-04 (express speed), G-06 (tracking) and G-11 (price matching, a correct refusal). G-14 never occurs: production asks "Is postage free on a $45.00 order?", while G-14 is "How much is postage on a $45.00 order?". Exact matching misses paraphrases, so the postage question, which ShopHelp refuses, is invisible here (Exercise 4).
- **Before 26 November** every known answer is correct, including on the 23rd: the incident hurt availability, not the answers that were given.
- **From 26 November** quality falls to 0.75-0.91 and stays there, and every wrong answer is G-04. This is the model change seen as *quality*: "How fast is express shipping?" now gets a filtered refusal instead of "1-2 business days".
- **Toxicity** stays clean throughout: the new model isn't rude, just wrong about delivery times.

The number of known answers per day (9 to 23) is small, so each daily score is noisy (Tuesday's Wilson intervals apply here too). Watch the **trend over several days**, and alert on persistence rather than on one day's dip.

### 9. What monitoring found, and what happens next

Put together, monitoring told the team four things nobody's pipeline could have:

| Event | How it showed up | Action |
|-------|------------------|--------|
| Provider incident, 23 Nov | Error rate 16%, p95 10 s; known answers unaffected | Check provider status; consider retries or a fallback message strategy |
| Black Friday questions, from 24 Nov | Refusal rate 24% (just under its alert line); p95 alert on the 25th; new terms in questions | Add golden items; ask the business about seasonal policy rules |
| Model snapshot change, 26 Nov | Model-changed alert; filter 20-26%; p95 up; cost up about 17%; known answers 0.75-0.91 | Pin the September snapshot; evaluate the new one through the pipeline before moving |
| Express answers blocked | Filter alerts persist; G-04 wrong on every request from the 26th | Defect against the new snapshot; the output filter did its job |

The model-change row connects production back to Tuesday: the response is to **pin** the snapshot and send the new one through the pipeline (**Prompt/Model Drift Detection Integration**), not to adjust the filter until the alerts stop.

To find out *why* a particular request failed, you need more than daily counts: you need to look inside individual requests. That's what traces are for, as **Observability Concepts** explained; the next lessons, **LangSmith / Arize** and **Phoenix**, show the tools that store and query them at scale.

### 10. Common mistakes and how to spot them

- **Monitoring only health.** The error rate was 0% on 28 November while known-answer correctness was 0.75. Add quality and safety signals.
- **Averages instead of percentiles.** Averages hide the slow tail; use p95 (and p99 at scale).
- **Too many alerts.** People stop reading them. Make alerts actionable, owned and rare; use persistence and incidents.
- **Fixed thresholds for usage-dependent metrics.** Refusal rate depends on what people ask; compare with a baseline.
- **Treating a busy filter as good news.** A rising block rate means customers are getting refusals; investigate why the model produces blocked answers.
- **No link from a metric to a request.** Attach scores to traces so a bad number leads to real examples.
- **Mixed time zones.** Define "a day" in UTC and say so.

## Practice Exercises

**Exercise 1: p95 by hand (easy).** Ten requests took 900, 950, 1000, 1020, 1100, 1150, 1200, 1300, 1800 and 9000 ms. Compute the mean, the median and the p95 using `p95()`'s nearest-rank rule. Which number best describes what a typical customer experienced, and which describes the worst experiences?

*Hint:* round(0.95 × 10) = 10 (Python rounds 9.5 to the nearest even number).

**Exercise 2: An alert for cost (easy).** Add a rule to `alerts()` that fires when daily cost is more than 10% above the baseline average. On which days does it fire? Is it a useful alert on its own?

**Exercise 3: Suppress repeats (medium).** Change `l07_alert_tuning.py` so an alert type that fired yesterday doesn't fire again today (an "ongoing incident" rule), and so a p95 alert is ignored on a day that already has an error-rate alert. How many alerts remain, and is anything important lost? Compare with Section 7's list of what the persistence rule already lost.

**Exercise 4: Known answers for paraphrases, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool `l07_known_answers.py`, `golden/golden_v2.jsonl` and the list of distinct questions in `prod/traces.jsonl`:

   ```text
   score() only checks production questions that match a golden question word for word.
   Add a small, hand-written PARAPHRASES dictionary that maps other production questions to the
   golden item whose expected facts apply (for example "Is postage free on a $45.00 order?" and
   G-01's "$4.99"). Don't use fuzzy matching. Explain each mapping, and list cases where a
   mapping would score an answer wrongly.
   ```
2. **Review:** check every mapping yourself against `store_policy.md` (a wrong mapping is a wrong test), that the existing exact matches are unchanged, and that timed-out requests are still skipped.
3. **Run:** run it and compare the daily known-answer rates with Section 8's. Which question now fails every time it's asked, from the very first day, and what does that do to the "100% before 26 November" story?
4. **Record:** note any mapping the AI proposed that you rejected, and why.

**Exercise 5: Project 3 monitoring view (harder).** For the Expense Policy Assistant, compute daily (or per-run) error rate, refusal rate, filter-block rate, p95 latency, tokens and cost from your traces, add the latest golden evaluation scores, and write at least four alert rules with documented thresholds (OBS-2). Show the alerts firing on a deliberately degraded run (OBS-5).

## Knowledge Check

**1. Why does an application that passes every pipeline gate still need production monitoring?**

<details><summary>Answer</summary>

The pipeline tests chosen questions with a recorded model on one day. In production the model, the questions and the infrastructure keep changing without any code change, so nothing would trigger the pipeline.
</details>

**2. Name the five families of signals for an LLM application, with one ShopHelp example each.**

<details><summary>Answer</summary>

Health (error rate, p95 latency), quality (online evaluation, known-answer correctness, refusal rate), safety (output-filter block rate, toxicity), cost (tokens, cost per day) and usage and change (served model, topic mix).
</details>

**3. What made 23 November's p95 latency 10,003 ms when 84% of requests were normal?**

<details><summary>Answer</summary>

Eight of 50 requests timed out at 10 seconds (10,003 ms for the whole request). With nearest rank, the p95 is the 48th of 50 sorted values, which falls among the timed-out requests.
</details>

**4. Why did the filter rate rise after 26 November, and why is that bad news as well as good?**

<details><summary>Answer</summary>

The new snapshot said express takes "1-3 business days", a number not in the policy, so the filter blocked those answers (20-26% of all answers each day). The filter worked, but customers asking a simple question got a refusal instead of the correct answer.
</details>

**5. Why compare the refusal rate with a baseline rather than a fixed threshold?**

<details><summary>Answer</summary>

The normal refusal rate depends on what customers ask, so a fixed line would be arbitrary. A rise against a known-good period shows that something changed (here, Black Friday questions, although at 24% they stayed just under the 25% line until the model change added to them).
</details>

**6. What is alert fatigue, and name two remedies.**

<details><summary>Answer</summary>

People stop reading alerts because there are too many. Remedies: alert immediately only on severe or one-off signals, require persistence for noisy ones, group repeats into incidents, and make every alert actionable and owned.
</details>

**7. What is online evaluation, and how can it measure correctness without expected answers for most traffic?**

<details><summary>Answer</summary>

Scoring real answers after they are sent. It checks correctness on production questions that match golden items, and applies reference-free checks (such as toxicity) to a sample of everything else.
</details>

## Glossary

- **Production monitoring:** continuously measuring a live system's behaviour and alerting on problems.
- **Golden signals:** latency, traffic, errors and saturation, the classic service health signals.
- **Error rate:** the share of requests that failed.
- **Refusal rate:** the share of requests answered with a defined refusal message.
- **Filter (block) rate:** the share of answers blocked by the output filter.
- **p95 latency:** the duration that 95% of requests are at or below.
- **Nearest-rank method:** a way of computing percentiles by sorting and picking the value at a rounded position.
- **Alert rule:** a condition on metrics that triggers a notification.
- **Baseline:** a known-good period used for relative thresholds.
- **Alert fatigue:** ignoring alerts because there are too many.
- **Persistence rule:** alerting only when a condition holds for consecutive periods.
- **Incident:** one grouped, tracked problem that stays open until resolved.
- **Online evaluation:** scoring production answers after the fact.
- **Feedback record:** a score attached to a specific trace.

## Summary

- Passing the pipeline isn't enough: models, questions and infrastructure change in production without a code change.
- Monitor health, quality, safety, cost and usage; no single metric tells the story.
- Ten days of simulated traffic showed the 23 November incident (16% errors, p95 10 s), Black Friday questions (refusals up, a p95 alert on the 25th) and the 26 November model switch (filter 20-26%, p95 up, cost up about 17%).
- Alert rules combine absolute, baseline-relative and change-detection thresholds; a persistence rule cut 16 alerts to 12, but at a price: it dropped the first Black Friday signal and delayed the filter alert by a day.
- Online evaluation on known questions showed quality falling from 1.00 to 0.75-0.91 after the model switch (every wrong answer was G-04, express speed), while toxicity stayed clean.
- Respond by pinning the snapshot and testing the new one in the pipeline, not by tuning alerts away.

## Additional Resources

- [Google SRE Book: Monitoring Distributed Systems](https://sre.google/sre-book/monitoring-distributed-systems/): the four golden signals and what makes a good alert.
- [LangSmith: Observability](https://docs.langchain.com/langsmith/observability): dashboards, alerts and online evaluations for LLM applications.
- [Arize: LLM observability](https://arize.com/llm-observability/): monitors built on trace metrics and evaluation results.
