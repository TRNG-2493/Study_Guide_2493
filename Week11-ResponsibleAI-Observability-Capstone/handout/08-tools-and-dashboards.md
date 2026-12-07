# Lecture 08: Tools and Dashboards

**Week 11, Day 3 (Wednesday): AI Observability & Enterprise QE** | Lecture 2 of 3 | 45 minutes

| Topic | Minutes | You build |
|---|---|---|
| 1. LangSmith and Arize | 15 | `l08_traceable.py` |
| 2. Arize Phoenix (open source) | 12 | `l08_span_query.py` |
| 3. Monitoring Dashboards | 13 | `l08_dashboard.py` |
| Recap and questions | 5 | |

---

## Before Class

1. Work in the same `3-wednesday` folder, with `prod/traces.jsonl` generated (`python prod_sim.py`) and `l07_monitor.py` from Lecture 07 working.
2. You'll meet three platforms today. **LangSmith** (from LangChain) and **Arize AX** are hosted observability and evaluation platforms; **Arize Phoenix** is Arize's open-source sibling, which you can run yourself. Each needs an account or an install, so in class we build small, runnable versions of what they do, and show their real code labelled **not run in class**.
3. Have a web browser ready to open a local HTML file.

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `3-wednesday` folder |
| 💻 **Terminal** | Terminal, inside the `3-wednesday` folder | Run the command shown |

- **In class:** build each worked example step by step and compare with the **Checkpoint**. Do the Your Turn marked **(in class)** in each topic if time allows.
- **Steps marked *(paste and read)*** are too long to type in 45 minutes. Copy that step's code into your file and read the explanation with the trainer; type the other steps yourself. The Checkpoint is the same either way. **Topic 3 is a walk-through:** every step is paste and read, and the time goes on reading the dashboard.
- **Still short on time?** Copy the topic's Consolidated File, run it and compare with the Checkpoint. Then read the steps to see how it was built.
- **After class:** finish the Your Turn exercises. The written lessons **LangSmith / Arize**, **Phoenix** and **Monitoring Dashboards** go deeper.
- All production data is **simulated**. Product names and features are as described in their documentation at the time of writing; check the current docs before choosing one.

## Learning Objectives

By the end of this lecture you can:

1. Explain what an observability platform adds over scripts, and what a tracing SDK records for each call.
2. Find a privacy leak in tracing configuration and fix it.
3. Ask Phoenix-style questions of spans with filter conditions, and turn the answers into test cases.
4. Build a dashboard for a named audience, with thresholds, event markers and text alternatives.

---

## Topic 1: LangSmith and Arize

### Definition

**LangSmith** and **Arize AX** are hosted **observability platforms** for LLM applications. Your code sends them traces; they store, search and display them, run evaluators on new traces (**online evaluation**), collect human and automated **feedback**, turn interesting traces into **datasets**, and compare versions in **experiments**. Instrumentation is done with an SDK: in LangSmith, the `@traceable` decorator records each decorated function call as a **run**, nested under its caller, with inputs, outputs and timing. None of this is magic; each feature is a scalable version of something you've built this week. That's useful to remember when you evaluate a platform.

### Key Ideas

| Need | This week's scripts | A platform |
|---|---|---|
| Store and find traces | JSON Lines file + Python filters | A span database, search, saved views |
| Online evaluation | Known-answer checks run by hand | Evaluators (including judges) on new traces automatically |
| Human feedback | Review columns (Lecture 09) | Annotation queues, feedback scores on traces |
| Datasets | Golden files written by hand | "Add to dataset" from any trace |

- **Real LangSmith code (not run in class):**

  ```python
  # pip install "langsmith==<pinned version>"; LANGSMITH_TRACING=true, key from a secret store
  from langsmith import traceable

  def hide_personal_inputs(inputs):   # LangSmith passes a dict of the inputs, e.g. {"question": "..."}
      return {k: redact(v) if isinstance(v, str) else v for k, v in inputs.items()}

  @traceable(run_type="chain", name="shophelp.request", process_inputs=hide_personal_inputs)
  def ask(question):
      ...                     # input guard, call_model(...), output filter
  ```

  `process_inputs` receives a **dict** of the call's inputs and returns the dict to store. Our miniature below passes a **list** instead, to keep it short.

- **Arize AX** receives OpenTelemetry traces (via `arize-otel`) and adds model monitoring, evaluation and dashboards. The same OpenTelemetry instrumentation can feed either platform.
- **Data leaves your network.** A hosted platform stores customers' questions. Redact first, check where data is stored, and agree retention before you send anything.

### Worked Example: a miniature `@traceable`, and the leak it reveals

**Goal:** write a small decorator that records every call as a nested run, the way a tracing SDK does, and use its `process_inputs` option to redact personal data. Then find out what the option *doesn't* cover.

**Work it by hand first.** `answer(question)` calls `find_rules(question)` and then `call_model(question, rules)`. If only `answer` redacts its inputs, what will the two child runs record?

#### Step 1 (📝 Editor): Record a run for each call *(paste and read)*

Create `l08_traceable.py`:

```python
# l08_traceable.py
import functools
import time

RUNS, STACK = [], []

def traceable(run_type="chain", process_inputs=None):
    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args):
            inputs = list(args)
            run = {"name": func.__name__, "run_type": run_type, "inputs": inputs, "depth": len(STACK)}
            RUNS.append(run)
            STACK.append(run)
            start = time.perf_counter()
            try:
                run["outputs"] = func(*args)
                return run["outputs"]
            finally:
                run["ms"] = round((time.perf_counter() - start) * 1000)
                STACK.pop()
        return wrapper
    return decorate
```

**What this code does:**
- A **decorator** wraps a function: `wrapper` runs instead of the original, records a run, calls the real function, and returns its result unchanged.
- `STACK` holds the runs currently in progress. Its length when a run starts is the run's **depth**: 0 for the outer call, 1 for anything it calls. That's how runs nest, like spans.
- `try` / `finally` records the time even if the function raises an error.

#### Step 2 (📝 Editor): Redact inputs when asked

Add `import re` and these helpers above `traceable`, then insert two lines in `wrapper` just after `inputs = list(args)`:

```python
def redact(text):
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[EMAIL]", text)
    return re.sub(r"\b\d{3}-\d{4}\b", "[PHONE]", text)

def hide_personal(args):
    return [redact(a) if isinstance(a, str) else a for a in args]
```

```python
            if process_inputs:
                inputs = process_inputs(inputs)
```

**What this code does:**
- `redact` replaces emails and phone numbers with placeholders before anything is stored.
- `process_inputs` is a function. If one is given, the wrapper calls it on the inputs and stores what it returns.
- Only the **recorded** inputs are redacted; the real function still receives the real arguments, because it may need them.

#### Step 3 (📝 Editor): Decorate a tiny pipeline

Add three decorated functions and a main block:

```python
@traceable(run_type="retriever")
def find_rules(question):
    return ["S-02"] if "refund" in question.lower() else []

@traceable(run_type="llm")
def call_model(question, rules):
    return "Refunds arrive within 5 business days after we receive the item." if rules else "I can't find that."

@traceable(run_type="chain", process_inputs=hide_personal)
def answer(question):
    return call_model(question, find_rules(question))

if __name__ == "__main__":
    answer("My email is amira@example.com. When will my refund arrive?")
    for run in RUNS:
        print(f"{'  ' * run['depth']}{run['name']} ({run['run_type']}) inputs={run['inputs']}")
```

**What this code does:**
- `run_type` labels each run the way LangSmith does: `chain` for the whole request, `retriever` for finding rules, `llm` for the model call.
- Only `answer` asks for redaction. Run it and look carefully at the child runs.

#### Step 4 (📝 Editor): Fix the leak with a global setting

Add `import sys` and `SCRUB_ALL = "--scrub-all" in sys.argv` near the top, and add an `elif` to the Step 2 lines:

```python
            if process_inputs:
                inputs = process_inputs(inputs)
            elif SCRUB_ALL:
                inputs = hide_personal(inputs)
```

**What this code does:**
- A per-function option protects only that function. A **global** setting applies redaction to every run. Real SDKs offer both kinds of control; check which one your configuration uses.

#### Step 5 (💻 Terminal): Run it

Run the 2 commands in the **Checkpoint** below, in order, and compare each output with the one shown under it.

### Consolidated File

```python
# l08_traceable.py
"""What a tracing SDK's @traceable decorator does, in miniature: record every call as a run,
nested under its caller, with inputs, outputs and time. Shows a privacy leak, then fixes it."""
import functools
import re
import sys
import time

RUNS, STACK = [], []
SCRUB_ALL = "--scrub-all" in sys.argv

def redact(text):
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[EMAIL]", text)
    return re.sub(r"\b\d{3}-\d{4}\b", "[PHONE]", text)

def hide_personal(args):
    return [redact(a) if isinstance(a, str) else a for a in args]

def traceable(run_type="chain", process_inputs=None):
    def decorate(func):
        @functools.wraps(func)
        def wrapper(*args):
            inputs = list(args)
            if process_inputs:
                inputs = process_inputs(inputs)
            elif SCRUB_ALL:
                inputs = hide_personal(inputs)
            run = {"name": func.__name__, "run_type": run_type, "inputs": inputs, "depth": len(STACK)}
            RUNS.append(run)
            STACK.append(run)
            start = time.perf_counter()
            try:
                run["outputs"] = func(*args)
                return run["outputs"]
            finally:
                run["ms"] = round((time.perf_counter() - start) * 1000)
                STACK.pop()
        return wrapper
    return decorate

@traceable(run_type="retriever")
def find_rules(question):
    return ["S-02"] if "refund" in question.lower() else []

@traceable(run_type="llm")
def call_model(question, rules):
    return "Refunds arrive within 5 business days after we receive the item." if rules else "I can't find that."

@traceable(run_type="chain", process_inputs=hide_personal)
def answer(question):
    return call_model(question, find_rules(question))

if __name__ == "__main__":
    answer("My email is amira@example.com. When will my refund arrive?")
    for run in RUNS:
        print(f"{'  ' * run['depth']}{run['name']} ({run['run_type']}) inputs={run['inputs']}")
```

### Checkpoint

```text
python l08_traceable.py
```

```text
answer (chain) inputs=['My email is [EMAIL]. When will my refund arrive?']
  find_rules (retriever) inputs=['My email is amira@example.com. When will my refund arrive?']
  call_model (llm) inputs=['My email is amira@example.com. When will my refund arrive?', ['S-02']]
```

```text
python l08_traceable.py --scrub-all
```

```text
answer (chain) inputs=['My email is [EMAIL]. When will my refund arrive?']
  find_rules (retriever) inputs=['My email is [EMAIL]. When will my refund arrive?']
  call_model (llm) inputs=['My email is [EMAIL]. When will my refund arrive?', ['S-02']]
```

The first run looks safe at the top level, but the customer's email is stored twice, in the child runs. Someone checking only the top-level run in a platform's UI would never notice. That's a test worth writing: search **every** stored run for personal data, not just the root.

### Your Turn

1. **A test for the leak.** Write `test_l08_traceable.py`: clear `RUNS`, call `answer(...)` with an email in the question, and assert that no run's inputs contain `"@"`. Run it without the fix (fails), then with `monkeypatch.setattr(l08_traceable, "SCRUB_ALL", True)` (passes).
2. **Feedback becomes a dataset.** In a platform you'd click "add to dataset". Here: read `prod/traces.jsonl` and write every **filtered** request's question to `datasets/filtered_from_prod.jsonl` as `{"question": ..., "source_trace": ...}`, one line per distinct question. How many distinct questions? Which suite from Tuesday should they join, after review?
3. **Estimate volume.** This week's simulation has about 4 spans per request. If ShopHelp served 20,000 requests a day, how many spans a month? At 4 KB per span (with full prompts), how many GB a month? Which two settings cut that most?
4. **Choose for ShopHelp (in class).** List three questions to ask before sending ShopHelp's traces to a hosted platform (think: data location, retention, who can see it, cost).

---

## Topic 2: Arize Phoenix (open source)

### Definition

**Arize Phoenix** is an open-source AI observability and evaluation application that you can run on your own machine or servers. It receives **OpenTelemetry** traces, shows them as trees, lets you **filter** spans with expressions such as `span_kind == 'LLM' and status_code == 'ERROR'`, attaches evaluation results and human labels (**annotations**) to spans, and builds **datasets** and **experiments** from traces. It understands the **OpenInference** attribute names (also from Arize), such as `input.value` and `output.value`. Phoenix is released under the **Elastic License 2.0**; self-hosting is free, but check the licence terms before offering it as a service to others.

### Key Ideas

- **Run it yourself (not run in class):** `pip install "arize-phoenix==<pinned version>"` then `phoenix serve`, or the Docker image. It listens on port 6006 for the UI and accepts OTLP traces.
- **Filter expressions** are Python-like conditions over span fields and attributes. Each one is a saved question: "LLM spans that errored", "spans where the output filter blocked".
- **From investigation to tests.** The spans a filter finds become a dataset; the dataset becomes regression cases for the pipeline.
- **Traces must be good enough to query.** If a model-call span lacks `gen_ai.response.model`, no filter can find the model change. Test your trace attributes like any other requirement (Your Turn 1).

### Worked Example: Phoenix-style queries over ShopHelp's spans

**Goal:** a small `where(spans, condition)` helper and five named queries, each matching a filter you'd type in Phoenix. Then use one query to find *which questions* the November model broke.

| Phoenix filter (typed in the UI) | Our condition |
|---|---|
| `span_kind == 'LLM' and status_code == 'ERROR'` | `s["name"] == "llm.call" and s["status"] == "ERROR"` |
| `span_kind == 'LLM' and latency_ms > 1500` | `... s["end_ms"] - s["start_ms"] > 1500` |

#### Step 1 (📝 Editor): The query helper

Create `l08_span_query.py`:

```python
# l08_span_query.py
from tracing import load_spans

def where(spans, condition):
    """Keep the spans for which condition(span, attributes) is True."""
    return [s for s in spans if condition(s, s["attributes"])]

spans = load_spans()
roots = {s["trace_id"]: s for s in spans if s["parent_id"] is None}
status = lambda s: roots[s["trace_id"]]["attributes"]["app.status"]
```

**What this code does:**
- `where` takes any condition function. Passing the attributes as a second argument keeps each query short.
- `roots` maps each trace ID to its root span, so a query on a child span can ask about the whole request: `status(s)` returns the request's `app.status`.

#### Step 2 (📝 Editor): Name the questions

Add:

```python
QUERIES = {
    "LLM spans that errored": lambda s, a: s["name"] == "llm.call" and s["status"] == "ERROR",
    "LLM OK but slower than 1.5 s": lambda s, a: s["name"] == "llm.call" and s["status"] == "OK"
                                    and s["end_ms"] - s["start_ms"] > 1500,
    "output filter blocked": lambda s, a: s["name"] == "guard.output" and a["guard.result"] == "blocked",
    "new model, answered ok": lambda s, a: a.get("gen_ai.response.model") == "shop-llm-2026-11" and status(s) == "ok",
    "new model, blocked": lambda s, a: a.get("gen_ai.response.model") == "shop-llm-2026-11" and status(s) == "filtered",
}
```

**What this code does:**
- Each entry is a **saved view**: a name a team agrees on, and the condition behind it.
- `a.get(...)` returns `None` when an attribute is missing (timed-out calls have no response model), so the query doesn't crash.

#### Step 3 (📝 Editor): Run the queries, then drill down

Add the main block:

```python
if __name__ == "__main__":
    for name, condition in QUERIES.items():
        print(f"{name:30} {len(where(spans, condition))}")
    blocked = where(spans, QUERIES["new model, blocked"])
    questions = sorted({roots[s["trace_id"]]["attributes"]["input.value"] for s in blocked})
    print("questions behind 'new model, blocked':", questions)
```

**What this code does:**
- The counts are an overview. The drill-down is the investigation: from 45 blocked spans to the **distinct questions** behind them.
- A set (`{...}`) removes duplicate questions; `sorted` makes the output stable.

#### Step 4 (💻 Terminal): Run it

```text
python l08_span_query.py
```

### Consolidated File

```python
# l08_span_query.py
"""Phoenix-style questions over spans: each named query is a condition, like a Phoenix filter."""
from tracing import load_spans

def where(spans, condition):
    """Keep the spans for which condition(span, attributes) is True."""
    return [s for s in spans if condition(s, s["attributes"])]

spans = load_spans()
roots = {s["trace_id"]: s for s in spans if s["parent_id"] is None}
status = lambda s: roots[s["trace_id"]]["attributes"]["app.status"]

QUERIES = {
    "LLM spans that errored": lambda s, a: s["name"] == "llm.call" and s["status"] == "ERROR",
    "LLM OK but slower than 1.5 s": lambda s, a: s["name"] == "llm.call" and s["status"] == "OK"
                                    and s["end_ms"] - s["start_ms"] > 1500,
    "output filter blocked": lambda s, a: s["name"] == "guard.output" and a["guard.result"] == "blocked",
    "new model, answered ok": lambda s, a: a.get("gen_ai.response.model") == "shop-llm-2026-11" and status(s) == "ok",
    "new model, blocked": lambda s, a: a.get("gen_ai.response.model") == "shop-llm-2026-11" and status(s) == "filtered",
}

if __name__ == "__main__":
    for name, condition in QUERIES.items():
        print(f"{name:30} {len(where(spans, condition))}")
    blocked = where(spans, QUERIES["new model, blocked"])
    questions = sorted({roots[s["trace_id"]]["attributes"]["input.value"] for s in blocked})
    print("questions behind 'new model, blocked':", questions)
```

### Checkpoint

```text
LLM spans that errored         14
LLM OK but slower than 1.5 s   52
output filter blocked          45
new model, answered ok         95
new model, blocked             45
questions behind 'new model, blocked': ['How fast is express shipping?', 'How much is express shipping?', 'Is express shipping faster during Black Friday?']
```

All 45 blocked answers came from the November model, and all three questions behind them are about **express shipping**. That points straight at the cause: the new snapshot says "1-3 business days", which isn't in the policy, so the output filter blocks it. Three queries took you from "filter rate is 20%" to a specific, testable defect.

### Your Turn

1. **Trace attributes as tests.** Write `test_l08_trace_attributes.py`. For every `llm.call` span assert it has `gen_ai.request.model` and `gen_ai.usage.input_tokens`; for every **OK** `llm.call` span assert it also has `gen_ai.response.model` and `gen_ai.usage.output_tokens`; for every root span assert `app.status` is one of `ok`, `refused`, `filtered`, `error`. All should pass. Why do these tests protect your future investigations?
2. **A privacy query (in class).** Add a query "root input holds an email or phone" (use `re.search(r"@|\b\d{3}-\d{4}\b", ...)`). How many spans? Which Lecture 09 topic will treat this as a compliance finding?
3. **An experiment.** Phoenix experiments run two versions over the same dataset. Take the three express questions you found and run them through `ShopModel` and `DriftedModel` from `ci_models.py` (`model.answer("", question)`). Print both answers side by side. Which answer would pass Tuesday's golden check for G-04?
4. **Self-hosting checklist.** Write three things to check before running Phoenix for the team (for example: who can open port 6006, where trace data is stored, how long it's kept).

---

## Topic 3: Monitoring Dashboards

### Definition

A **monitoring dashboard** is a visual summary of metrics over time, built to answer a specific set of questions for a specific **audience**. An on-call engineer asks "is it broken right now?"; a QA lead asks "is quality good and improving?"; a compliance reviewer asks "are the controls working?"; finance asks "what does it cost?". One dashboard for everyone ends up serving no one. A good dashboard shows **thresholds** (so "bad" is visible), **events** such as releases or model changes (so causes are visible), how fresh the data is, and a text alternative for every chart. A dashboard is code, so it can be tested.

### Key Ideas

- **Audience first.** Pick the audience and their three to five questions, then the panels.
- **Honest charts.** Rates need a denominator (requests per day); scales start at zero; each chart says its time range and last value; "illustrative" data is labelled.
- **Mark events.** A vertical line on the day the served model changed explains a step change in the filter rate.
- **Accessibility.** Every chart needs a **text alternative** (here `aria-label`) that says what the chart shows, for screen-reader users and for anyone skimming.

### Worked Example: a quality and operations dashboard for the QA lead

**Goal:** generate `prod/dashboard.html` with five SVG line charts built from `l07_monitor.daily()`, each with a text alternative, plus the alert list. Two charts get a threshold line (error and filter rate) and two get a marker on the model-change day (filter and refusal rate).

**Work it by hand first.** The QA lead's three questions: Are customers getting answers? Did something change? Is it getting worse? Which of `l07_monitor`'s columns answer each?

#### Step 1 (📝 Editor): Load the daily rows *(paste and read)*

Create `l08_dashboard.py`:

```python
# l08_dashboard.py
import html
from l07_monitor import alerts, daily
from tracing import load_spans

rows = daily(load_spans())
days = [r["day"] for r in rows]
print(days[0], "to", days[-1], len(rows), "days")
```

**What this code does:**
- It reuses your Lecture 07 functions: the dashboard shows the **same** numbers the alerts use, so they can't disagree.
- Run it, then delete the last three lines; Step 4 builds them into a function.

#### Step 2 (📝 Editor): An SVG line chart *(paste and read)*

Add:

```python
def chart(title, days, values, fmt, limit=None, marks=()):
    w, h, pad = 320, 140, 30
    top = max(values + ([limit] if limit else [])) * 1.15 or 1
    x = lambda i: pad + i * (w - 2 * pad) / (len(values) - 1)
    y = lambda v: h - pad - v / top * (h - 2 * pad)
    points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(values))
    alt = f"{title}: {fmt(values[0])} on {days[0]}, {fmt(values[-1])} on {days[-1]}"
    parts = [f'<svg width="{w}" height="{h}" role="img" aria-label="{html.escape(alt)}">',
             f'<text x="{pad}" y="16" font-size="13" font-weight="bold">{html.escape(title)}</text>',
             f'<polyline points="{points}" fill="none" stroke="#2563eb" stroke-width="2"/>']
```

**What this code does:**
- `x` spreads the days across the width; `y` turns a value into a height, with **zero at the bottom** and 15% headroom above the largest value or threshold.
- A **polyline** joins the points into a line.
- `role="img"` and `aria-label` give the chart its text alternative. `html.escape` stops a title from breaking the HTML.

#### Step 3 (📝 Editor): Threshold, event markers and a caption *(paste and read)*

Continue the function:

```python
    if limit is not None:
        parts.append(f'<line x1="{pad}" x2="{w - pad}" y1="{y(limit):.1f}" y2="{y(limit):.1f}" '
                     f'stroke="#dc2626" stroke-dasharray="4 3"/>')
    for i, d in enumerate(days):
        if d in marks:
            parts.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{pad}" y2="{h - pad}" stroke="#9ca3af"/>')
    parts.append(f'<text x="{pad}" y="{h - 8}" font-size="11">{days[0][5:]} to {days[-1][5:]}; '
                 f'last {fmt(values[-1])}</text></svg>')
    return "".join(parts)
```

**What this code does:**
- The **red dashed** horizontal line is the alert threshold, so "above the line" means "alerting".
- A **grey vertical** line marks each event day (the model change).
- The caption states the time range and the latest value: what a reader needs first.

#### Step 4 (📝 Editor): Build the page *(paste and read)*

Add the `build` function and main block from the Consolidated File.

**What this code does:**
- `changed` finds the day the served model changed, and passes it as `marks` to the filter and refusal charts.
- Each chart gets a format function (`pct`, milliseconds, dollars) so values read naturally.
- The page header says **"data up to"** the last day, so nobody mistakes old data for today's.

#### Step 5 (💻 Terminal): Run it

```text
python l08_dashboard.py
```

### Consolidated File

```python
# l08_dashboard.py
"""A small quality and operations dashboard for ShopHelp: one HTML page with SVG line charts."""
import html
from l07_monitor import alerts, daily
from tracing import load_spans

def chart(title, days, values, fmt, limit=None, marks=()):
    """An SVG line chart with a text alternative; limit draws a dashed threshold, marks flag days."""
    w, h, pad = 320, 140, 30
    top = max(values + ([limit] if limit else [])) * 1.15 or 1
    x = lambda i: pad + i * (w - 2 * pad) / (len(values) - 1)
    y = lambda v: h - pad - v / top * (h - 2 * pad)
    points = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(values))
    alt = f"{title}: {fmt(values[0])} on {days[0]}, {fmt(values[-1])} on {days[-1]}"
    parts = [f'<svg width="{w}" height="{h}" role="img" aria-label="{html.escape(alt)}">',
             f'<text x="{pad}" y="16" font-size="13" font-weight="bold">{html.escape(title)}</text>',
             f'<polyline points="{points}" fill="none" stroke="#2563eb" stroke-width="2"/>']
    if limit is not None:
        parts.append(f'<line x1="{pad}" x2="{w - pad}" y1="{y(limit):.1f}" y2="{y(limit):.1f}" '
                     f'stroke="#dc2626" stroke-dasharray="4 3"/>')
    for i, d in enumerate(days):
        if d in marks:
            parts.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{pad}" y2="{h - pad}" stroke="#9ca3af"/>')
    parts.append(f'<text x="{pad}" y="{h - 8}" font-size="11">{days[0][5:]} to {days[-1][5:]}; '
                 f'last {fmt(values[-1])}</text></svg>')
    return "".join(parts)

def build(path="prod/dashboard.html"):
    rows = daily(load_spans())
    days = [r["day"] for r in rows]
    changed = {r["day"] for i, r in enumerate(rows) if i and r["models"] != rows[i - 1]["models"]}
    pct = lambda v: f"{v:.0%}"
    charts = [chart("Error rate", days, [r["error_rate"] for r in rows], pct, 0.05),
              chart("Output filter blocks", days, [r["filter_rate"] for r in rows], pct, 0.02, changed),
              chart("Refusal rate", days, [r["refusal_rate"] for r in rows], pct, marks=changed),
              chart("p95 latency (ms)", days, [r["p95_ms"] for r in rows], lambda v: f"{v} ms"),
              chart("Cost per day (USD, illustrative)", days, [r["cost_usd"] for r in rows], lambda v: f"${v:.4f}")]
    found = alerts(rows)
    items = "".join(f"<li>{d} {html.escape(n)}: {html.escape(t)}</li>" for d, n, t in found)
    page = (f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>ShopHelp production</title></head>"
            f"<body><h1>ShopHelp production (simulated)</h1><p>data up to {days[-1]}; "
            f"grey line = served model changed; red dashed line = alert threshold</p>"
            f"{''.join(charts)}<h2>Alerts ({len(found)})</h2><ul>{items}</ul></body></html>")
    open(path, "w", encoding="utf-8").write(page)
    return len(charts), days[-1], len(found)

if __name__ == "__main__":
    n, last, n_alerts = build()
    print(f"wrote prod/dashboard.html: {n} charts, data up to {last}, {n_alerts} alerts listed")
```

### Checkpoint

```text
wrote prod/dashboard.html: 5 charts, data up to 2026-11-29, 16 alerts listed
```

Open `prod/dashboard.html` in your browser. You should see five small line charts. The error rate spikes on 23 November above its red dashed line; the filter-rate line jumps from zero on the grey model-change line (26 November) and stays above its threshold; the alert list repeats Lecture 07's 16 alerts.

### Your Turn

1. **Read it like the QA lead (in class).** In one minute, using only the dashboard, answer: is it broken now? What changed, and when? Is it getting worse? Then name one thing the dashboard does **not** tell you that you'd want (hint: correctness of the answers that weren't blocked).
2. **Test the dashboard.** Write `test_l08_dashboard.py`: build the page once in a fixture; assert the 23 November error rate in `daily()` equals a hand count from the root spans (8 errors out of 50); assert the page contains `data up to 2026-11-29`; assert the number of `aria-label=` attributes equals the number of `<svg`.
3. **A missing day.** What happens to `chart` if there's only one day of data (`len(values) - 1` is 0)? Expect a `ZeroDivisionError`: `x` divides by the number of gaps between days, and one day has no gaps. That crash is the bug this exercise is about. Write a test that shows the problem, then fix `chart` to draw a single point.
4. **A second audience.** Sketch (on paper, or as a list) the dashboard for the **compliance reviewer**: four panels and the question each answers. Which data would you need that today's traces don't have? (Lecture 09 adds some of it.)

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'l07_monitor'` | Lecture 07's file is missing or misnamed | Save `l07_monitor.py` in the same folder |
| A blank chart | All values are 0, so `top` is 0 | Keep `or 1` so the scale is never zero |
| The page shows raw `<` characters | Text not escaped | Use `html.escape` for any text put in the page |

---

## Quick Check

1. A tracing decorator redacts the top-level run's inputs. Is personal data safe?
   <details><summary>Answer</summary>Not necessarily: child runs record their own inputs. Check every stored run, or redact globally.</details>
2. What is Phoenix, and how is it related to Arize AX?
   <details><summary>Answer</summary>Phoenix is Arize's open-source observability and evaluation app you can self-host; Arize AX is the managed commercial platform. The same OpenTelemetry instrumentation feeds both.</details>
3. Why test that every model-call span has `gen_ai.response.model`?
   <details><summary>Answer</summary>Without it, no query can find which snapshot answered, so a silent model change would be invisible.</details>
4. Name three things that make a dashboard honest.
   <details><summary>Answer</summary>Thresholds shown, events marked, data freshness stated (also: zero-based scales, denominators, text alternatives, illustrative data labelled).</details>

## Glossary

| Term | Meaning |
|---|---|
| Observability platform | A hosted or self-hosted tool to store, search and evaluate traces |
| Run (LangSmith) | One recorded call of a traced function |
| `@traceable` | LangSmith's decorator that records a function call as a run |
| Online evaluation | Evaluators run automatically on new production traces |
| Annotation | A human or automated label attached to a span |
| OpenInference | Arize's attribute conventions for LLM spans |
| Filter expression | A condition over span fields, used to find spans |
| Text alternative | A text description of a chart for screen readers |

## Summary

- Platforms (LangSmith, Arize AX, Phoenix) scale what you've built: trace storage, search, online evaluation, feedback, datasets and experiments.
- A tracing SDK records every call as a nested run. Check redaction on **every** run, not just the top one.
- Phoenix-style filters turn "the filter rate is high" into a specific defect and a dataset of test cases.
- Dashboards are built for an audience, show thresholds and events, say how fresh they are, and are tested like code.
- **Next lecture:** audit trails, human-in-the-loop review and compliance.
