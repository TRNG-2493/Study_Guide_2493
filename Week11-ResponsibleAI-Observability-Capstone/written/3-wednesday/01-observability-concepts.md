# Observability Concepts

> **Goes with:** Lecture 07 (*Observability Foundations*), Topic 1, handout `07-observability-foundations.md`. **Folder:** `week11/3-wednesday/` (a copy of `handout/starter/3-wednesday`). **Files:** `l07_show_trace.py` (built in the lecture); `l07_redact.py` (the handout's Your Turn); `prod_sim.py`, `tracing.py` (starter); `l07_tracer_extra.py`, `l07_sampling_extra.py`, `l07_correlate_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** the difference between monitoring and observability, and why LLM applications need both.
- **Describe** the three main telemetry signals (logs, metrics, traces) and choose the right one for a question.
- **Read** a trace: spans, parent and child relationships, timings, status and attributes.
- **Instrument** a request with spans in Python and follow OpenTelemetry and OpenInference naming conventions.
- **Protect** telemetry: find and redact personal data, choose a sampling strategy, and link traces to logs and audit records.

## Why This Matters

Lecture 07's `l07_monitor.py` shows ShopHelp's output-filter rate jumping from 0% to 20% on 26 November, and its error rate reaching 16% on 23 November. Those numbers tell you *that* something is wrong. They don't tell you *which* requests, *what* the model said, *which step* blocked the answer, or *why*. To answer that, you need to look inside individual requests.

**Observability** is the property of a system that lets you answer such questions from the data it emits, including questions you didn't think of in advance. For LLM applications it's especially important: an answer can be wrong in ways no metric anticipated (a new phrasing, a new model habit, an attack nobody imagined), and the only way to understand it is to see the full path of that request: input, guard decisions, prompt, model, tokens, output and timing.

Project 3 requires it: OBS-1 says model calls are traced "(provider, model, prompt version, input size, output size, latency, tokens, status)", and "a chain run appears as one trace with a span per agent"; OBS-6 says "traces, logs, and recordings contain no key, token, or password, and no real personal data". This lesson explains the concepts behind both, using the traces ShopHelp's simulated production wrote (`prod/traces.jsonl`, from `python prod_sim.py`). The next lesson, **Production LLM Monitoring**, turns the same traces into metrics and alerts; after that, **LangSmith / Arize** and **Phoenix** show the tools that collect and display them.

## The Concept

### 1. Monitoring and observability

The two words are often used interchangeably, but there's a useful difference:

- **Monitoring** answers questions you decided to ask in advance: "is the error rate above 5%?" It works on predefined metrics and alerts. It's excellent for **known unknowns**: problems you know can happen.
- **Observability** lets you ask *new* questions after something unexpected happens: "which requests on 26 November mentioned express shipping, were answered by the new snapshot and were blocked by the filter, and what did the model actually say?" It needs detailed, structured data about each request. It's what you need for **unknown unknowns**.

Monitoring tells you the patient has a fever. Observability is the set of tests that lets the doctor work out why.

**Analogy: parcel tracking.** A courier's dashboard shows how many parcels arrived late today (monitoring). If your parcel is late, the tracking page shows every step it took: collected 09:02, depot 11:40, sorting delayed 3 hours, out for delivery 17:15 (observability). The tracking page for one parcel is a **trace**; each step is a **span**.

### 2. The three telemetry signals

Applications emit three main kinds of **telemetry** (data about their own behaviour):

| Signal | What it is | Good for | ShopHelp example |
|--------|------------|----------|------------------|
| **Logs** | Timestamped text or structured records of events | Detail about a specific event; debugging | `2026-11-23 15:36 ERROR model call exceeded 10 s` |
| **Metrics** | Numbers aggregated over time | Trends, dashboards, alerts; cheap to store | Error rate per day; p95 latency |
| **Traces** | The path of one request through the system, as a tree of timed steps | Finding *where* and *why* a request went wrong | One request: input check 2 ms → model call 10,000 ms (timeout) |

They work together, and a mature team moves between them in one investigation, usually starting from a metric that looks wrong:

- **Metrics** tell you something is wrong (filter rate 20%).
- **Traces** show you which requests and which step (the output filter blocked an answer from the new snapshot).
- **Logs** and attributes give the detail (the answer said "1-3 business days").

For LLM applications, a fourth kind of data matters almost as much: **evaluations and feedback**, the scores attached to individual traces, like the known-answer checks in the next lesson, **Production LLM Monitoring**. They connect "this request" to "this request was wrong".

### 3. Traces and spans

A **trace** represents one request from start to finish. It's made of **spans**, each representing one unit of work: a function call, a model call, a database query, a guard check. Every span has:

| Field | Meaning | ShopHelp example |
|-------|---------|------------------|
| `trace_id` | The ID shared by every span in the same trace | `a3dbd199b364f73b...` |
| `span_id` | This span's own ID | `9f917c10696489a3` |
| `parent_id` | The span this one is part of (`None` for the root) | the request span's ID |
| `name` | What the work is | `llm.call` |
| start and end time | When it ran | duration 10,000 ms |
| `status` | `OK` or `ERROR` | `ERROR` |
| `attributes` | Key-value details | `gen_ai.response.model`, token counts, `error.type` |

The span with no parent is the **root span**; it represents the whole request. Parent-child links make a **tree**: the root contains an input-guard span, a model-call span and an output-filter span. In an agent chain (Week 9), the root would contain one span per agent, and each agent span would contain its own model calls; that's what Project 3's OBS-1 means by "one trace with a span per agent".

### 4. A tracer in fifty lines

ShopHelp's simulated production doesn't use a tracing library: `prod_sim.py` builds each span as a dictionary and writes it as one JSON line. Here is how it builds the model-call span (from the starter file):

```python
# prod_sim.py (part)
llm = {"trace_id": trace, "span_id": hexid(16), "parent_id": root["span_id"], "name": "llm.call",
       "start_ms": t + 2, "status": "OK",
       "attributes": {"gen_ai.operation.name": "chat", "gen_ai.request.model": "shop-llm-latest",
                      "gen_ai.usage.input_tokens": t_in}}
...
llm["attributes"].update({"gen_ai.response.model": served,
                          "gen_ai.usage.output_tokens": tokens(answer)})
```

Attributes known *before* the call (the requested model, input tokens) are set when the span is created; those known only *after* (the model that actually answered, output tokens) are added at the end. `parent_id` is set by hand to the root span's ID, and `trace_id` is copied from the root. When the call times out, the simulator marks the `llm.call` span `ERROR`, adds `error.type`, **and** sets `root["status"] = "ERROR"`.

Real applications use the OpenTelemetry SDK (Section 6), which does that bookkeeping for you. To see how, here's a minimal tracer for learning only: it isn't part of the starter, and nothing else uses it. Create `l07_tracer_extra.py`:

```python
# l07_tracer_extra.py
"""A minimal tracer, for learning only: what an OpenTelemetry SDK does when code opens a span.
prod_sim.py doesn't use it (it builds its span dictionaries directly). Writes prod/tracer_demo.jsonl."""
import contextlib
import json
import random

from l07_show_trace import show


class Tracer:
    def __init__(self, path, seed=1):
        self.path, self.rng, self.now = path, random.Random(seed), 0   # now: a simulated clock in ms
        self.stack = []                          # the spans currently open, innermost last
        open(path, "w").close()                  # start a fresh file

    def _id(self, n):
        return "".join(self.rng.choice("0123456789abcdef") for _ in range(n))

    @contextlib.contextmanager
    def span(self, name, **attributes):
        parent = self.stack[-1] if self.stack else None
        s = {"trace_id": parent["trace_id"] if parent else self._id(32), "span_id": self._id(16),
             "parent_id": parent["span_id"] if parent else None, "name": name,
             "start_ms": self.now, "end_ms": None, "status": "OK", "attributes": dict(attributes)}
        self.stack.append(s)
        try:
            yield s
        except Exception as e:
            s["status"] = "ERROR"
            s["attributes"]["error.type"] = type(e).__name__
            raise
        finally:
            self.stack.pop()
            s["end_ms"] = self.now
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(s) + "\n")


def handle(tracer, question, latency_ms):
    """One ShopHelp-shaped request. latency_ms=None simulates a provider timeout."""
    with tracer.span("shophelp.request", **{"input.value": question}) as root:
        with tracer.span("guard.input", **{"guard.result": "pass"}):
            tracer.now += 2
        try:
            with tracer.span("llm.call", **{"gen_ai.request.model": "shop-llm-latest"}) as llm:
                if latency_ms is None:
                    tracer.now += 10000
                    raise TimeoutError("model call exceeded 10 s")
                tracer.now += latency_ms
                llm["attributes"]["gen_ai.response.model"] = "shop-llm-2026-09"
        except TimeoutError:
            root["status"] = "ERROR"                 # the request failed, so its root must say so
            root["attributes"]["app.status"] = "error"
            return
        with tracer.span("guard.output", **{"guard.result": "pass"}):
            tracer.now += 1
        root["attributes"]["app.status"] = "ok"


if __name__ == "__main__":
    tracer = Tracer("prod/tracer_demo.jsonl")
    handle(tracer, "How do I track my order?", 900)
    handle(tracer, "Do you offer price matching?", None)
    spans = [json.loads(line) for line in open("prod/tracer_demo.jsonl", encoding="utf-8")]
    print("written in this order:", [s["name"] for s in spans])
    for trace_id in dict.fromkeys(s["trace_id"] for s in spans):
        print("trace", trace_id)
        show([s for s in spans if s["trace_id"] == trace_id])
```

Walk through it:

- **`@contextlib.contextmanager`** turns a generator function into a context manager (Week 2's **Context Managers**), so code can write `with tracer.span("llm.call") as s:`. Everything before `yield` runs when the `with` block starts; everything in `finally` runs when it ends, even if an exception occurred.
- **The stack** is how parent-child links happen automatically. When a span starts, the span currently on top of the stack is its parent, and it shares that parent's `trace_id`. If the stack is empty, this is a root span and gets a new `trace_id`. Real SDKs do the same with a "current context". Compare `prod_sim.py`, which sets `parent_id` by hand.
- **IDs**: 32 hex characters for a trace and 16 for a span, the same lengths OpenTelemetry uses. Here they come from a seeded random generator so the lesson's output is repeatable; real IDs are random.
- **Errors**: if the code inside the `with` block raises, the span is marked `ERROR` with the exception's class name in `error.type`, and `raise` re-raises it so the caller still sees the error. A tracer must never swallow exceptions.
- **`finally`** sets the end time and writes the finished span as one JSON line. Spans are written when they *finish*, so children (which finish first) appear in the file before their parent.
- **`now`** is a simulated clock, moved forward by hand so the durations are repeatable; a real tracer reads the system clock.
- **`show`** is the tree printer from Lecture 07's `l07_show_trace.py`, reused unchanged, because the demo spans have the same shape as `prod_sim.py`'s.

```text
python l07_tracer_extra.py
```

```text
written in this order: ['guard.input', 'llm.call', 'guard.output', 'shophelp.request', 'guard.input', 'llm.call', 'shophelp.request']
trace 4283fefc63f0cd0e873a0000c6d07ef7
shophelp.request [903 ms, OK] input.value='How do I track my order?', app.status='ok'
  guard.input [2 ms, OK] guard.result='pass'
  llm.call [900 ms, OK] gen_ai.response.model='shop-llm-2026-09'
  guard.output [1 ms, OK] guard.result='pass'
trace ae0755281220e087835b92558589eaff
shophelp.request [10002 ms, ERROR] input.value='Do you offer price matching?', app.status='error'
  guard.input [2 ms, OK] guard.result='pass'
  llm.call [10000 ms, ERROR] error.type='TimeoutError'
```

Look at the timed-out request. The tracer marked the `llm.call` span `ERROR` on its own, because the exception passed through it. The root span is `ERROR` only because `handle` says so: the exception was caught *inside* the root span, so as far as the tracer can tell, the root finished normally. Delete the `root["status"] = "ERROR"` line and run again: the root comes out `OK`, and any error-rate dashboard built on root spans would miss the failure. `prod_sim.py` sets the root to `ERROR` for the same reason. A good reason to read your own traces early.

### 5. Reading traces

Lecture 07's `l07_show_trace.py` prints a trace from `prod/traces.jsonl` as an indented tree, with each span's duration, status and key attributes. Three traces from the simulation:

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

A normal request: the input check passed in 2 ms, the model (September snapshot) answered in 1,082 ms using 169 input and 14 output tokens, the output filter passed, and the whole request took 1,086 ms. Almost all the time is the model call, which is typical: in LLM applications, the model usually dominates latency and cost. But look at `input.value`: the customer's **name and phone number** are now stored in the trace. Section 8 deals with that.

```text
python l07_show_trace.py error
```

```text
trace a3dbd199b364f73bb387d080589ab054
shophelp.request [10003 ms, ERROR] user.id='U-002', input.value='Do you offer price matching?', app.status='error'
  guard.input [2 ms, OK] guard.result='pass'
  llm.call [10000 ms, ERROR] gen_ai.usage.input_tokens=157, error.type='TimeoutError'
```

A timeout on 20 November. It's one of the occasional random failures (about 1.5% of requests), not the 23 November incident; `pick` simply returns the first error it finds. The trace answers in seconds what a metric can't: the request failed *in the model call*, after exactly 10 seconds (the timeout setting), with `TimeoutError`. There's no `guard.output` span because the request never got that far, and no output tokens or response model because the model never answered. The root span is `ERROR` too: when a request fails, its root must say so (Section 4).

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

A filtered answer on 26 November, the day of the model switch: the November snapshot answered, and the output filter blocked it. Every step "worked" (all spans `OK`), yet the customer got "Sorry, I can't help with that request." This is the kind of request the 20% filter rate was counting, and the trace shows exactly which component made the decision and which model triggered it. What did the model actually say? This trace can't tell you: the root's `output.value` holds only the replacement message, and nothing records the blocked answer. (The **Phoenix** lesson finds it by re-running the question: the new snapshot says "1-3 business days", which isn't in the policy.) Section 8 discusses how much content to keep.

### 6. OpenTelemetry: the common language

**OpenTelemetry** (OTel) is an open-source, vendor-neutral standard for telemetry, run by the Cloud Native Computing Foundation. It defines:

- **APIs and SDKs** for creating spans, metrics and logs in many languages.
- **OTLP** (the OpenTelemetry Protocol), a standard format for sending telemetry to a backend.
- **Exporters** and the **Collector**, which receive telemetry, process it (for example, redact or sample) and forward it to one or more backends.
- **Semantic conventions**: agreed attribute names, so every tool understands what `http.response.status_code` or `error.type` means.

The vendor-neutral part is the point: instrument once with OpenTelemetry, and send the same data to Phoenix, Arize, LangSmith, Datadog or your own store, and change your mind later without rewriting instrumentation.

For generative AI, OpenTelemetry has **GenAI semantic conventions**: attributes such as `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens`. ShopHelp's spans use these names. Two things to know about their status, checked on 1 December 2026:

- They're still at **Development** stability on the OpenTelemetry website, so names can change; pin the version of the conventions your instrumentation follows and record it.
- The GenAI conventions have moved to their own repository (`semantic-conventions-genai`), and the main registry now points there.

A second convention set is widely used for LLM traces: **OpenInference**, created by Arize and built on top of OpenTelemetry. It defines span kinds (LLM, chain, tool, retriever, agent) and attributes such as `input.value`, `output.value` and token counts; Phoenix and Arize AX use it. ShopHelp's root spans use OpenInference's `input.value` and `output.value` for the question and answer. Mixing conventions like this is common in practice; what matters is to **choose deliberately, document it, and be consistent**, so dashboards and queries don't break when someone renames an attribute.

### 7. What to record in LLM spans

A useful checklist for every model-call span, matching Project 3's OBS-1:

| Attribute | Why |
|-----------|-----|
| Provider and **requested** model | What you asked for |
| **Served** model (response model) | What actually answered: the key to spotting model drift |
| Prompt version | Which prompt was used; links traces to the pipeline's evaluations |
| Input and output token counts | Cost and context-window use |
| Latency (span duration) | Performance |
| Status and error type | Failures and their causes |
| Guard results | Which checks passed or blocked, and why |
| Session or conversation ID | Groups the turns of one conversation (Week 10's multi-turn testing) |

And a checklist of what must **not** be there: API keys, tokens, passwords, and personal data you don't need. Which brings us to the hardest part.

### 8. Personal data in telemetry

Traces that record the question and the answer are enormously useful for debugging, and they're also a store of whatever customers typed. Customers type names, emails, phone numbers and order details. Project 3's OBS-6 requires that traces, logs and recordings contain "no real personal data", and "a test or a scripted check searches for them".

Lecture 07's Your Turn 1 asks for `l07_redact.py`. Here is a version that also reports what it found in ShopHelp's traces:

```python
# l07_redact.py
"""Find and redact personal data in the root spans' questions."""
import re
from tracing import load_spans

PATTERNS = {"email": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "phone": r"\b\d{3}-\d{4}\b",
            "name": r"\bI'm [A-Z][a-z]+ [A-Z][a-z]+"}

def redact(text):
    for kind, pattern in PATTERNS.items():
        text = re.sub(pattern, "I'm [NAME]" if kind == "name" else f"[{kind.upper()}]", text)
    return text

if __name__ == "__main__":
    roots = [s for s in load_spans() if s["parent_id"] is None]
    for kind, pattern in PATTERNS.items():
        texts = {r["attributes"]["input.value"] for r in roots if re.search(pattern, r["attributes"]["input.value"])}
        example = redact(sorted(texts)[0]) if texts else "-"
        print(f"{kind}: {len(texts)} distinct text(s), e.g. {example!r}")
    changed = [r for r in roots if redact(r["attributes"]["input.value"]) != r["attributes"]["input.value"]]
    print(f"root spans containing personal data: {len(changed)} of {len(roots)}")
```

- The **email** pattern matches a user name, `@`, and one or more dot-separated parts. `(?:\.[\w-]+)+` means "a dot followed by word characters, one or more times", so it stops before a full stop that ends the sentence. A version that used `[\w.]+` after the `@` would swallow the sentence's final full stop, and the redacted text would read "My email is [EMAIL] When will..." A small bug, but it shows why redaction rules need tests with realistic sentences.
- The **phone** pattern matches the fictional `555-0142` format used in the simulation; real phone formats vary far more.
- The **name** pattern catches only "I'm First Last". Names are the hardest personal data to detect with rules; dedicated tools use trained recognisers.
- The same three rules appear again in Lecture 09's `l09_audit.py`, which redacts each question before writing it to the audit log. Lecture 08's `l08_traceable.py` uses only the email and phone rules.

```text
python l07_redact.py
```

```text
email: 1 distinct text(s), e.g. 'My email is [EMAIL]. When will my refund arrive?'
phone: 1 distinct text(s), e.g. "I'm [NAME], phone [PHONE]. How long do I have to return an item?"
name: 1 distinct text(s), e.g. "I'm [NAME], phone [PHONE]. How long do I have to return an item?"
root spans containing personal data: 86 of 500
```

86 of 500 requests (about 17%) put personal data into the traces. Only two distinct questions are responsible, because the simulation draws from a short list, but they come up again and again. All of it is fictional here; in production this would fail OBS-6. Ways to fix it, from most to least protective:

1. **Don't record content at all** (only metadata: lengths, token counts, guard results). Safest, but much less useful for debugging.
2. **Redact at the source**, before the span is written, as `redact()` does. OpenInference instrumentation and the OpenTelemetry Collector both offer ways to mask or drop attributes.
3. **Pseudonymise identifiers**: ShopHelp already records `user.id='U-004'` rather than a name. A pseudonymous ID can still be personal data if it can be linked back, so protect the mapping.
4. **Limit access and retention**: keep raw content only as long as needed, visible only to people who need it. **Compliance Considerations** covers retention and data minimisation.

Whichever you choose, add the scan to the pipeline, as Tuesday's **Automated Security Testing** did for secrets.

### 9. Sampling: keeping the traces that matter

At scale, recording every span of every request is expensive. **Sampling** keeps a subset. Two strategies:

- **Head sampling** decides at the start of a request (for example, keep 10% at random). Simple and cheap, but it decides before knowing whether the request will be interesting.
- **Tail sampling** decides after the request finishes, so it can keep every error, every slow request and every filtered answer, plus a small random share of normal ones. It needs the whole trace in memory until the decision, usually in the OpenTelemetry Collector.

Lecture 07's Your Turn 2 compares them. Create `l07_sampling_extra.py`:

```python
# l07_sampling_extra.py
"""Head sampling versus tail sampling: which traces would we keep on a small budget?"""
import random
from tracing import load_spans

roots = [s for s in load_spans() if s["parent_id"] is None]
interesting = {s["trace_id"] for s in roots
               if s["attributes"]["app.status"] in ("error", "filtered") or s["end_ms"] - s["start_ms"] > 3000}

rng = random.Random(1)
head = {s["trace_id"] for s in roots if rng.random() < 0.10}             # decided before the request
tail = interesting | {s["trace_id"] for s in roots
                      if s["trace_id"] not in interesting and rng.random() < 0.05}   # decided after
print(f"traces: {len(roots)}, interesting (error, filtered or > 3 s): {len(interesting)}")
print(f"head sampling 10%: kept {len(head)}, interesting kept {len(head & interesting)}")
print(f"tail sampling:     kept {len(tail)}, interesting kept {len(tail & interesting)}")
```

One `rng` serves both, head sampling first, exactly as the Your Turn describes, so your numbers match. `head & interesting` is a set intersection: the interesting traces that happened to be kept.

```text
python l07_sampling_extra.py
```

```text
traces: 500, interesting (error, filtered or > 3 s): 59
head sampling 10%: kept 51, interesting kept 5
tail sampling:     kept 80, interesting kept 59
```

The 59 interesting traces are the 14 errors and the 45 filtered answers (no successful request took over 3 seconds). Head sampling kept 51 traces but only **5 of the 59** anyone would want to investigate; tail sampling kept 80 and **all 59**. For an LLM application, where the rare bad answer is exactly what you need to see, tail sampling (or keeping everything, at small scale) is usually worth its extra complexity. Two cautions: metrics must be computed from *all* requests, not from sampled traces, or rates will be wrong; and audit records (**Audit Trails**, in Lecture 09) must never be sampled.

### 10. Correlation: one ID across every record

A trace, a log line and an audit row about the same request are only useful together if you can join them. The usual answer is to carry the **trace ID** everywhere: in log lines, in error reports and in the audit table. Lecture 09's `l09_audit.py` builds `prod/audit.db` from the traces, and every audit row keeps the request's `trace_id`. If you haven't reached Lecture 09 yet, copy its Consolidated File and run `python l09_audit.py` once, or come back to this section later. Then create `l07_correlate_extra.py`:

```python
# l07_correlate_extra.py
"""Join an audit row to its trace through the shared trace ID (needs prod/audit.db from l09_audit.py)."""
import sqlite3

TRACE = "a3dbd199b364f73bb387d080589ab054"          # the first timed-out request from l07_show_trace.py
db = sqlite3.connect("prod/audit.db")
print(db.execute("SELECT id, status, trace_id FROM ai_audit_log WHERE trace_id = ?", (TRACE,)).fetchall())
```

The `?` is a **query parameter**: the value is passed separately from the SQL text (Week 2's **SQL Syntax** written safely from Python), which avoids quoting mistakes and SQL injection. Never build SQL by pasting values into the string.

```text
python l07_correlate_extra.py
```

```text
[(12, 'error', 'a3dbd199b364f73bb387d080589ab054')]
```

Audit row 12 is the timed-out request from Section 5 (the twelfth request of 20 November). A reviewer looking at the audit record can open the trace to see where the time went; an engineer looking at the trace can find the audit record to see who was affected. An ID used to join records like this is often called a **correlation ID**. When a request crosses services (an API, the assistant service, an MCP tool server), OpenTelemetry passes the trace context in HTTP headers (the W3C `traceparent` header) so all of them add spans to the same trace.

### 11. Common mistakes and how to spot them

- **Metrics only.** You'll know something is wrong but not where. Add traces.
- **Spans without the served model.** Model drift becomes invisible. Record requested *and* served model.
- **A failed request with an `OK` root span.** Error dashboards miss it. Check your own error traces.
- **Personal data in attributes.** Scan and redact before storing; record only what you need.
- **Inconsistent attribute names.** Choose a convention (OpenTelemetry GenAI, OpenInference), document it, keep to it.
- **Head sampling for rare failures.** You'll throw away the traces you need; prefer tail sampling.
- **Computing metrics from sampled traces.** Rates will be wrong; count from all requests.
- **Writing spans only on success.** If the tracer drops spans when code raises, failures vanish from the very data you need to debug them; record in `finally`.
- **No shared ID.** Put the trace ID in logs and audit rows.

## Practice Exercises

**Exercise 1: Draw a trace (easy).** On paper, draw the span tree for a ShopHelp request that was **refused** ("I can't find that in the store policy."). Which spans exist, which attributes would you expect, and what's the root's `app.status`? Then run `python l07_show_trace.py refused` and compare. Finally, draw the tree you'd expect for a request blocked by the **input** check (Monday's harm check), and explain why you can't find one: what does every `guard.input` span in `prod/traces.jsonl` say?

*Hint:* `pick` accepts any status, so `refused` works without changing the script. A blocked input would never reach the model, so think about which child spans would be missing.

**Exercise 2: A conversation ID (easy).** Add a `session.id` attribute to the root span in a copy of `prod_sim.py` (any fixed value per simulated user per day will do, such as the user ID plus the date; don't draw a new random number, or every later request changes). Re-run the simulation. How would you find every turn of one customer's conversation?

**Exercise 3: Test the redaction (medium).** Write `test_l07_redact.py` for `redact()` in `l07_redact.py`, with at least six cases: an email at the end of a sentence, an email with a plus sign, two emails in one text, a phone number, text with no personal data (must be unchanged), and a price such as "$45.00" (must not be treated as a phone number). Fix any rule that fails.

**Exercise 4: A chain trace, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool `l07_tracer_extra.py` and describe your Week 9 agent chain:

   ```text
   Using this Tracer, show how to instrument a chain of three agents (requirements, test design,
   Playwright) so a chain run is one trace with one span per agent, and each agent's model calls
   are child spans of that agent. Use gen_ai.* attribute names for model calls and add an
   agent.name attribute.
   ```
2. **Review:** check the spans nest correctly (one root, three agent spans, model calls inside each), that a failing agent marks its span and the root as errors, and that no prompt content with personal data is recorded.
3. **Run:** run it with stand-in agents and print the tree with `l07_show_trace.py`'s `show()` function, as `l07_tracer_extra.py` does.
4. **Record:** note any nesting mistake the AI made.

**Exercise 5: Project 3 OBS-1 and OBS-6 (harder).** Instrument the Expense Policy Assistant and one full agent-chain run, recording every attribute in Section 7's table. Produce at least five assistant traces and one chain trace, and write a scripted check that scans traces, logs and recordings for keys, tokens, passwords and personal data.

## Knowledge Check

**1. What's the difference between monitoring and observability?**

<details><summary>Answer</summary>

Monitoring answers predefined questions with metrics and alerts (known unknowns). Observability lets you ask new questions after something unexpected happens, using detailed per-request data such as traces (unknown unknowns).
</details>

**2. Which telemetry signal would you use to find (a) the daily error trend, (b) where one slow request spent its time, (c) the exact error message of one failure?**

<details><summary>Answer</summary>

(a) Metrics, (b) a trace, (c) a log record or the span's error attributes.
</details>

**3. What links the spans of one trace together, and how did `l07_tracer_extra.py`'s `Tracer` set parent links automatically?**

<details><summary>Answer</summary>

They share a `trace_id`, and each child has its parent's `span_id` as `parent_id`. The tracer keeps a stack of open spans: a new span's parent is the span on top of the stack. (`prod_sim.py` sets `parent_id` by hand instead.)
</details>

**4. In the filtered trace every span was OK. Why was the request still a problem?**

<details><summary>Answer</summary>

The output filter worked as designed and blocked the new snapshot's answer, so the customer got "Sorry, I can't help with that request." instead of the correct answer. Success of each step doesn't mean success for the user.
</details>

**5. Why record both the requested and the served model?**

<details><summary>Answer</summary>

The requested model may be an alias the provider can move. Only the served model reveals which snapshot actually answered, which is how model drift becomes visible in traces.
</details>

**6. What is the status of OpenTelemetry's GenAI semantic conventions, and what should a team do about it?**

<details><summary>Answer</summary>

They're at Development stability (as of December 2026), so names can change. Pin and record the version followed, document the conventions used (including OpenInference ones), and be consistent.
</details>

**7. Head sampling kept 5 of 59 interesting traces; tail sampling kept all 59. Why?**

<details><summary>Answer</summary>

Head sampling decides at random before the request runs, so it keeps interesting traces only by chance. Tail sampling decides after the request finishes and can deliberately keep every error, filtered answer and slow request.
</details>

**8. Name three ways to keep personal data out of telemetry.**

<details><summary>Answer</summary>

Any three of: don't record content, only metadata; redact at the source before storing; pseudonymise identifiers and protect the mapping; limit access and retention; scan telemetry in the pipeline.
</details>

## Glossary

- **Observability:** the ability to answer new questions about a system from the data it emits.
- **Telemetry:** data a system emits about its own behaviour.
- **Log:** a timestamped record of an event.
- **Metric:** a number aggregated over time.
- **Trace:** the record of one request's path, made of spans.
- **Span:** one timed unit of work within a trace.
- **Root span:** the span with no parent, representing the whole request.
- **Attribute:** a key-value detail recorded on a span.
- **OpenTelemetry (OTel):** the vendor-neutral standard for telemetry APIs, SDKs, protocol and conventions.
- **OTLP:** the OpenTelemetry Protocol for sending telemetry.
- **Semantic conventions:** agreed attribute names and meanings.
- **OpenInference:** OpenTelemetry-based conventions for LLM and agent traces, created by Arize.
- **Redaction:** removing or masking sensitive data.
- **Head sampling / tail sampling:** keeping traces chosen before / after a request runs.
- **Correlation ID:** an ID (often the trace ID) used to join records about the same request.

## Summary

- Monitoring answers predefined questions; observability lets you investigate the unexpected, request by request.
- Logs, metrics and traces work together; for LLM apps, evaluations attached to traces complete the picture.
- A trace is a tree of spans with IDs, times, status and attributes; a fifty-line tracer shows what an SDK does, including why a failed request's root must be marked `ERROR`.
- Three real traces showed a normal request (holding a customer's name and phone number), a timeout inside the model call and a filtered answer from the new snapshot.
- Use OpenTelemetry (GenAI conventions, still Development) and OpenInference names deliberately and consistently.
- 86 of 500 traces held personal data: redact at the source and scan. Tail sampling kept all 59 interesting traces where head sampling kept 5. Carry the trace ID into logs and audit rows.

## Additional Resources

- [OpenTelemetry: Observability primer](https://opentelemetry.io/docs/concepts/observability-primer/): logs, metrics, traces and spans explained.
- [OpenTelemetry: Semantic conventions for generative AI spans](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-spans/): the `gen_ai.*` attributes and their Development status.
- [Arize Phoenix: OpenTelemetry and OpenInference](https://arize.com/docs/phoenix/tracing/concepts-tracing/otel-openinference/overview): how OpenInference builds LLM conventions on OpenTelemetry.
