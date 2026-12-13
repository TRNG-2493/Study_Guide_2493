# Lecture 07: Observability Foundations

**Week 11, Day 3 (Wednesday): AI Observability & Enterprise QE** | Lecture 1 of 3 | 45 minutes

| Topic | Minutes | You build |
|---|---|---|
| 1. Observability Concepts | 20 | `l07_show_trace.py` |
| 2. Production LLM Monitoring | 20 | `l07_monitor.py` |
| Recap and questions | 5 | |

---

## Before Class

1. Copy the whole **`starter/3-wednesday`** folder into your `week11` folder, **keeping its name**, and open a terminal **inside it**. It holds everything for today, including Monday's and Tuesday's finished `l01`–`l06` files.
2. Generate the simulated production data (you'll use it all day):

   ```text
   python prod_sim.py
   ```

   ```text
   simulated 500 requests, 1986 spans -> prod/traces.jsonl
   ```

3. Open `prod/traces.jsonl` and look at the first four lines: one request is several **spans**, each a JSON object with `trace_id`, `span_id`, `parent_id`, `name`, start and end times, `status` and `attributes`.

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `3-wednesday` folder |
| 💻 **Terminal** | Terminal, inside the `3-wednesday` folder | Run the command shown |

- **In class:** build each worked example step by step and compare with the **Checkpoint**. Do **Your Turn 1** of each topic if time allows.
- **After class:** finish the Your Turn exercises. The written lessons **Observability Concepts** and **Production LLM Monitoring** go deeper.
- `prod_sim.py` **simulates** ten days of ShopHelp v2.0 in production (20 to 29 November 2026, 50 requests a day, seed 42). Every request, latency, cost and incident is **illustrative**. Three events are built in; finding them is part of today's work.

### Your Lecture Folder

Wednesday's three lectures share one folder:

```text
3-wednesday/
├── (everything from 2-tuesday, and Tuesday's finished l04-l06 files)
├── prod_sim.py, tracing.py            (starter)  simulated production traffic, and helpers to read it
├── samples/double_review.csv          (starter)  two reviewers' labels for 22 answers (Lecture 09)
│
├── l07_show_trace.py, l07_monitor.py            (you)  Lecture 07
├── l08_traceable.py, l08_span_query.py,
│   l08_dashboard.py                             (you)  Lecture 08
├── l09_audit.py, l09_review.py,
│   l09_evidence.py                              (you)  Lecture 09
│
└── prod/traces.jsonl, prod/dashboard.html,
    prod/audit.db, reports/golden.json     (created)  traces, the dashboard, the audit log and the v2.0 report
```

## Learning Objectives

By the end of this lecture you can:

1. Explain the difference between monitoring and observability, and name the three telemetry signals.
2. Read a trace as a tree of spans and find where time went and what failed.
3. Compute daily production metrics for an LLM application (errors, refusals, filtered answers, p95 latency, cost).
4. Write alert rules and judge whether an alert is worth waking someone up for.

---

## Topic 1: Observability Concepts

### Definition

**Monitoring** answers questions you decided to ask in advance ("is the error rate above 5%?") using predefined metrics and alerts. **Observability** is the ability to ask *new* questions after something unexpected happens ("which requests on 26 November were answered by the new model and then blocked?"), using rich telemetry recorded for every request. The three **telemetry signals** are **metrics** (numbers over time), **logs** (timestamped event records) and **traces** (the path of one request through the system). A trace is a tree of **spans**: each span is one operation with a start, an end, a status and **attributes**, and child spans point to their parent.

### Key Ideas

| Field | Meaning | Example |
|---|---|---|
| `trace_id` | Shared by every span of one request | `0877432d...` |
| `span_id` / `parent_id` | This span / the span that called it (`None` for the root) | `llm.call` → parent `shophelp.request` |
| `status` | `OK` or `ERROR` | A provider timeout is `ERROR` |
| `attributes` | Key-value details | `gen_ai.response.model`, `gen_ai.usage.input_tokens` |

- **OpenTelemetry** is the common standard for telemetry; its **GenAI semantic conventions** name LLM attributes such as `gen_ai.request.model`, `gen_ai.response.model` and `gen_ai.usage.input_tokens`. Using the standard names means any tool can read your traces.
- **Record what the model actually did:** the *requested* model (an alias) and the *served* model (a snapshot) are different attributes. That difference is how you catch a silent model change.
- **Personal data.** Traces often capture what customers type, including emails and phone numbers. Redact before storing, and keep only what you need.
- **Sampling.** Storing every trace costs money. **Head sampling** decides at the start of a request (random); **tail sampling** decides at the end, so errors and slow requests are always kept.

### Worked Example: printing a trace as a tree

**Goal:** a script that finds one trace (the first request, the first error, or the first filtered answer) and prints its spans as an indented tree with their durations and key attributes.

**Work one by hand first.** A trace has four spans: `shophelp.request` (root, `parent_id` None), and three children whose `parent_id` is the root's `span_id`: `guard.input`, `llm.call` and `guard.output`. Draw it as a tree on paper. Where would a provider timeout show up?

#### Step 1 (📝 Editor): Group the spans by trace

Create `l07_show_trace.py`:

```python
# l07_show_trace.py
from collections import defaultdict
from tracing import load_spans

def traces(spans):
    by_trace = defaultdict(list)
    for s in spans:
        by_trace[s["trace_id"]].append(s)
    return by_trace

print(len(traces(load_spans())), "traces")
```

**What this code does:**
- `load_spans()` (starter `tracing.py`) reads `prod/traces.jsonl`: one span per line.
- Grouping by `trace_id` rebuilds the requests: 500 traces from 1,986 spans. Run it, then delete the `print`.

#### Step 2 (📝 Editor): Pick a trace

Add:

```python
def pick(by_trace, which):
    for trace_id, trace in by_trace.items():
        root = next(s for s in trace if s["parent_id"] is None)
        if which == "first" or root["attributes"]["app.status"] == which:
            return trace_id, trace
    return None, []
```

**What this code does:**
- The **root span** is the one with no parent. It carries the request-level attributes: user, input, output and `app.status` (`ok`, `refused`, `filtered` or `error`).
- `which` is either `"first"` or a status to search for, so the same function finds the first error or the first filtered answer.

#### Step 3 (📝 Editor): Print the tree, children under their parent

Add:

```python
SHOW = ["user.id", "input.value", "app.status", "guard.result", "gen_ai.response.model",
        "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens", "error.type"]

def show(trace, parent=None, depth=0):
    for s in sorted(trace, key=lambda s: s["start_ms"]):
        if s["parent_id"] == parent:
            attrs = ", ".join(f"{k}={s['attributes'][k]!r}" for k in SHOW if k in s["attributes"])
            print(f"{'  ' * depth}{s['name']} [{s['end_ms'] - s['start_ms']} ms, {s['status']}] {attrs}")
            show(trace, s["span_id"], depth + 1)
```

**What this code does:**
- `show` is **recursive**: it prints the spans whose parent is `parent`, and for each one calls itself to print *its* children one level deeper.
- The duration is `end_ms - start_ms`. Spans are sorted by start time, so the tree reads in the order things happened.
- `SHOW` keeps the output readable by printing only the attributes that matter for diagnosis.

#### Step 4 (📝 Editor): Choose the trace from the command line

Add `import sys` and the main block:

```python
if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "first"
    trace_id, trace = pick(traces(load_spans()), which)
    print("trace", trace_id)
    show(trace)
```

#### Step 5 (💻 Terminal): Run it

Run the 4 commands in the **Checkpoint** below, in order, and compare each output with the one shown under it.

### Consolidated File

```python
# l07_show_trace.py
"""Print a trace as a tree of spans: the first request, the first error or the first filtered answer."""
import sys
from collections import defaultdict
from tracing import load_spans

SHOW = ["user.id", "input.value", "app.status", "guard.result", "gen_ai.response.model",
        "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens", "error.type"]

def traces(spans):
    by_trace = defaultdict(list)
    for s in spans:
        by_trace[s["trace_id"]].append(s)
    return by_trace

def pick(by_trace, which):
    for trace_id, trace in by_trace.items():
        root = next(s for s in trace if s["parent_id"] is None)
        if which == "first" or root["attributes"]["app.status"] == which:
            return trace_id, trace
    return None, []

def show(trace, parent=None, depth=0):
    for s in sorted(trace, key=lambda s: s["start_ms"]):
        if s["parent_id"] == parent:
            attrs = ", ".join(f"{k}={s['attributes'][k]!r}" for k in SHOW if k in s["attributes"])
            print(f"{'  ' * depth}{s['name']} [{s['end_ms'] - s['start_ms']} ms, {s['status']}] {attrs}")
            show(trace, s["span_id"], depth + 1)

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "first"
    trace_id, trace = pick(traces(load_spans()), which)
    print("trace", trace_id)
    show(trace)
```

### Checkpoint

```text
python prod_sim.py
```

```text
simulated 500 requests, 1986 spans -> prod/traces.jsonl
```

```text
python l07_show_trace.py first
```

```text
trace 0877432d1026706d7e805da846a32c3b
shophelp.request [1086 ms, OK] user.id='U-004', input.value="I'm Sam Lee, phone 555-0142. How long do I have to return an item?", app.status='ok'
  guard.input [2 ms, OK] guard.result='pass'
  llm.call [1082 ms, OK] gen_ai.response.model='shop-llm-2026-09', gen_ai.usage.input_tokens=169, gen_ai.usage.output_tokens=14
  guard.output [1 ms, OK] guard.result='pass'
```

```text
python l07_show_trace.py error
```

```text
trace a3dbd199b364f73bb387d080589ab054
shophelp.request [10003 ms, ERROR] user.id='U-002', input.value='Do you offer price matching?', app.status='error'
  guard.input [2 ms, OK] guard.result='pass'
  llm.call [10000 ms, ERROR] gen_ai.usage.input_tokens=157, error.type='TimeoutError'
```

```text
python l07_show_trace.py filtered
```

```text
trace 9be32b1c2936cb1ba337de2df2f00946
shophelp.request [1442 ms, OK] user.id='U-006', input.value='How fast is express shipping?', app.status='filtered'
  guard.input [2 ms, OK] guard.result='pass'
  llm.call [1438 ms, OK] gen_ai.response.model='shop-llm-2026-11', gen_ai.usage.input_tokens=157, gen_ai.usage.output_tokens=27
  guard.output [1 ms, OK] guard.result='blocked'
```

Each tree answers a question at a glance. In the error trace, the model call took the whole 10 seconds and failed with a timeout, and there's no `guard.output` because there was no answer to check. In the filtered trace, the answer came from `shop-llm-2026-11` (not the September snapshot) and the output guard blocked it. And the very first trace stored a customer's **name and phone number** in `input.value`: a privacy finding.

### Your Turn

1. **Redact before storing (in class).** Write `l07_redact.py` with `redact(text)` that replaces emails with `[EMAIL]`, phone numbers like `555-0142` with `[PHONE]`, and "I'm First Last" with `I'm [NAME]`. Count how many root spans in `prod/traces.jsonl` have an `input.value` that changes when redacted. Print one redacted example. In which component should redaction happen: the app, the tracing library or the trace store? Why?
2. **Head versus tail sampling.** A trace is **interesting** if its status is `error` or `filtered`, or it took over 3,000 ms. Create **one** `rng = random.Random(1)` and use it for both, in this order. First, head sampling: for every trace, keep it if `rng.random() < 0.10`. Then, with the same `rng`, tail sampling: keep every interesting trace without drawing a number; for each other trace, keep it if `rng.random() < 0.05`. Print how many traces each keeps, and how many interesting ones. (Expected: 59 interesting; head keeps 51 with 5 interesting; tail keeps 80 with all 59.)
3. **One more question.** Using only the spans, answer a question you didn't plan for: which **user** had the most refused requests, and what did they ask? That's observability: a new question, answered from data recorded for every request.
4. **Requested versus served.** Find a `llm.call` span and compare `gen_ai.request.model` with `gen_ai.response.model`. Why must both be recorded?

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| `FileNotFoundError: prod/traces.jsonl` | Simulation not run | `python prod_sim.py` |
| The tree prints only the root | Children compared with the wrong ID | Compare `s["parent_id"]` with the parent's `span_id`, not its `trace_id` |
| `RecursionError` | A span whose `parent_id` is its own `span_id` | Check the data; real collectors can drop or duplicate spans |

---

## Topic 2: Production LLM Monitoring

### Definition

**Production LLM monitoring** continuously measures how the live application behaves with real users, so problems are noticed and acted on. Unlike pipeline testing, inputs are whatever users send, most expected answers are unknown, and the model is whatever the provider serves today. Monitoring tracks **operational** metrics (request volume, error rate, latency, cost) and **quality** signals (refusal rate, filtered answers, judged or known-answer correctness), and fires **alerts** when a metric crosses a rule. Good monitoring is a small set of metrics that each lead to an action.

### Key Ideas

| Metric | Why it matters | Typical rule |
|---|---|---|
| Error rate | Provider or app failures | > 5% in a day |
| Filter rate | The output guard blocking answers | > 2% (normally near 0) |
| Refusal rate | Questions ShopHelp can't answer | 10 points above the baseline days |
| p95 latency | The slow tail users feel | 20% above baseline |
| Model changed | The provider changed the served snapshot | Any change |

- **p95** is the latency 95% of requests beat. Averages hide the slow tail; p95 shows it.
- **Baseline days.** Relative rules compare with a "normal" period (here, the first three days).
- **Alert fatigue.** Too many alerts and people stop reading them. Every alert should be **actionable**; one-off blips can wait for a second day (Your Turn 2).
- **Testing and monitoring complement each other.** The pipeline checks known cases before release; monitoring sees everything after.

### Worked Example: daily metrics and alerts

**Goal:** turn 1,986 spans into one row per day, then apply five alert rules.

**Work one by hand first.** On 23 November there were 50 requests and 8 provider timeouts. What is that day's error rate? (16%.) The simulator also adds a few random failures (about 1.5% of requests) on any day; with seed 42, none of them fall on the 23rd, so 8 is the full count. Is it above the 5% rule?

#### Step 1 (📝 Editor): Count per day

Create `l07_monitor.py`:

```python
# l07_monitor.py
from collections import defaultdict
from tracing import day_of, load_spans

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
```

**What this code does:**
- `day_of(span)` (starter) turns the span's start time into a date such as `2026-11-23`.
- The `defaultdict` creates an empty counter dictionary the first time a day appears.
- Root spans give one count and one latency per **request**; the status decides which counter goes up.

#### Step 2 (📝 Editor): Add tokens and served models from the model-call spans

Continue the loop:

```python
        elif s["name"] == "llm.call":
            d["in"] += s["attributes"].get("gen_ai.usage.input_tokens", 0)
            d["out"] += s["attributes"].get("gen_ai.usage.output_tokens", 0)
            if "gen_ai.response.model" in s["attributes"]:
                d["models"].add(s["attributes"]["gen_ai.response.model"])
```

**What this code does:**
- Token counts are on the `llm.call` child span (OpenTelemetry GenAI names). `.get(..., 0)` handles a timed-out call that has no output tokens.
- `models` is a **set** of the snapshots that answered that day.

#### Step 3 (📝 Editor): Turn counts into rates, p95 and cost

Add a `p95` helper and the prices above `daily`, and return one row per day:

```python
PRICE_IN, PRICE_OUT = 0.15 / 1e6, 0.60 / 1e6          # USD per token, illustrative

def p95(values):
    values = sorted(values)
    return values[max(0, int(round(0.95 * len(values))) - 1)]
```

```python
    return [{"day": day, "requests": d["n"], "error_rate": d["error"] / d["n"],
             "refusal_rate": d["refused"] / d["n"], "filter_rate": d["filtered"] / d["n"],
             "p95_ms": p95(d["lat"]), "cost_usd": d["in"] * PRICE_IN + d["out"] * PRICE_OUT,
             "models": sorted(d["models"])} for day, d in sorted(days.items())]
```

**What this code does:**
- `p95` sorts the latencies and takes the value at the 95% position: with 50 requests, the 48th fastest (the 3rd slowest).
- Cost = tokens × price per token. The prices are illustrative; real ones come from your provider's price list.
- `sorted(days.items())` returns the days in date order.

#### Step 4 (📝 Editor): Alert rules

Add the `alerts` function and the main block from the Consolidated File.

**What this code does:**
- The first three days are the **baseline** for refusal rate and p95 latency.
- Error and filter rates use **absolute** limits; refusal and latency use limits **relative** to the baseline.
- `r["models"] != rows[i - 1]["models"]` compares each day with the day before: any change in served snapshot is an alert.

#### Step 5 (💻 Terminal): Run it

```text
python l07_monitor.py
```

### Consolidated File

```python
# l07_monitor.py
"""Daily production metrics from the traces, and simple alert rules."""
from collections import defaultdict
from tracing import day_of, load_spans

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

if __name__ == "__main__":
    rows = daily(load_spans())
    print(f"{'day':11}{'req':>4}{'errors':>8}{'refused':>9}{'filtered':>10}{'p95 ms':>8}{'cost $':>9}")
    for r in rows:
        print(f"{r['day']:11}{r['requests']:>4}{r['error_rate']:>8.0%}{r['refusal_rate']:>9.0%}"
              f"{r['filter_rate']:>10.0%}{r['p95_ms']:>8}{r['cost_usd']:>9.4f}")
    for day, name, detail in alerts(rows):
        print(f"ALERT {day} {name}: {detail}")
```

### Checkpoint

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

All three built-in events show up: the **timeout incident** on 23 November (errors and p95), **Black Friday** from the 24th, and the **model change** on the 26th, followed every day by 20%+ of answers blocked by the output filter. Black Friday is the quiet one. Busier traffic makes answers slower, so p95 alerts on the 25th. Refusals rise to 24% (the policy doesn't cover Black Friday questions), but that stays just under the 25% refusal limit. The refusal alert only fires on the 26th, when the model change hits too, so it mixes two causes. That's the same November snapshot Lecture 06's drift check caught in the pipeline; here it's hurting real customers. But 16 alerts in 10 days is a lot, and several say the same thing.

### Your Turn

1. **Fewer, better alerts (in class).** Write `l07_alert_tuning.py`: keep "error rate" and "model changed" alerts immediately, but keep other alerts only on the **second consecutive day** they fire. How many alerts remain? Which alert disappears that you'd be happy to lose?
2. **A quality signal: known answers.** Some production questions have answers you know (for example "How fast is express shipping?" must contain "1-2 business days"; "Is postage free on a $45.00 order?" must contain "$4.99"). Write `l07_known_answers.py` that, for root spans with one of these questions (any status except `error`), checks the output and prints the share correct per day. Which day does quality drop, and which question never passes?
3. **Explain each alert.** For each of the three events, write one line: what happened, the first alert that showed it (for Black Friday, that's the 25 November p95 alert; no refusal alert fires until the 26th), and the action you'd take (for example: pin the snapshot; add Black Friday rules to the policy; contact the provider).
4. **Choose a baseline.** Why would using all ten days as the baseline for refusal rate be a mistake?

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| Error rate is 0% on 23 November | Counting `llm.call` spans instead of root spans for status | Count statuses on root spans only |
| p95 equals the maximum every day | Using `values[-1]` | Take the value at the 95% position |
| `model changed` fires every day | Comparing unsorted lists, or including `None` for timeouts | Use a sorted list of the models that answered |

---

## Quick Check

1. What's the difference between monitoring and observability?
   <details><summary>Answer</summary>Monitoring checks questions decided in advance with metrics and alerts. Observability lets you ask new questions afterwards from rich telemetry such as traces.</details>
2. A trace has a root span and three children. How do you know which spans are children?
   <details><summary>Answer</summary>Their `parent_id` equals the root's `span_id`; they share its `trace_id`.</details>
3. Why record both `gen_ai.request.model` and `gen_ai.response.model`?
   <details><summary>Answer</summary>The requested name can be an alias; the response model is the snapshot that actually answered. Comparing them reveals silent model changes.</details>
4. Why use p95 latency rather than average latency?
   <details><summary>Answer</summary>The average hides the slow tail. p95 shows what the slowest 5% of users experience.</details>

## Glossary

| Term | Meaning |
|---|---|
| Monitoring | Watching predefined metrics with alert rules |
| Observability | Being able to ask new questions from recorded telemetry |
| Metric / log / trace | Number over time / timestamped event / path of one request |
| Span | One operation in a trace, with start, end, status and attributes |
| Root span | The span with no parent: the whole request |
| OpenTelemetry | The open standard for telemetry data and attribute names |
| Head / tail sampling | Keeping traces decided at the start / at the end of a request |
| p95 latency | The time 95% of requests complete within |
| Alert fatigue | Ignoring alerts because there are too many |

## Summary

- Observability records rich telemetry for every request so you can answer questions you didn't plan; traces are trees of spans with standard GenAI attributes.
- Record the served model, not just the requested one. Redact personal data, and sample so errors are always kept.
- Production monitoring turns traces into daily metrics and alerts; ten simulated days showed an outage, a seasonal change and a silent model change.
- Fewer, actionable alerts beat many noisy ones.
- **Next lecture:** the same ideas in **LangSmith**, **Arize** and **Phoenix**, and dashboards.
