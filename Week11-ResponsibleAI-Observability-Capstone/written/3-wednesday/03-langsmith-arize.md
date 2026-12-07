# LangSmith / Arize

> **Goes with:** Lecture 08 (*Tools and Dashboards*), Topic 1, handout `08-tools-and-dashboards.md`. **Folder:** `week11/3-wednesday/` (a copy of `handout/starter/3-wednesday`). **Files:** `l08_traceable.py` (built in the lecture); `tracing.py` (starter); `l08_to_dataset_extra.py`, `langsmith_tracing_extra.py`, `arize_tracing_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what LLM observability platforms add to raw traces: storage, search, evaluation, human feedback, dashboards and alerts.
- **Describe** LangSmith's and Arize AX's core concepts and how ShopHelp's spans map onto them.
- **Instrument** a function with a decorator in the style of LangSmith's `@traceable`, and spot where per-function redaction leaks personal data.
- **Outline** how each platform runs online evaluations and collects feedback, and connect that to the pipeline's offline evaluations.
- **Compare** platforms against a team's requirements, including data handling, hosting and cost.

## Why This Matters

In **Observability Concepts** and **Production LLM Monitoring** you worked with ShopHelp's observability by hand: spans in a JSON Lines file, a tree printer and a fifty-line tracer, scripts for daily metrics and alerts, a known-answer evaluator producing feedback records, and a redaction check. Building it yourself is the best way to understand it. Running it yourself at scale is a different matter: millions of spans, many engineers searching them, dashboards, alert routing, retention, access control, evaluations that call judge models on a schedule.

**LLM observability platforms** provide all of that. This lesson covers two widely used ones named in the curriculum and in Project 3: **LangSmith**, from the company behind LangChain, and **Arize AX**, Arize's managed platform. The next lesson covers **Phoenix**, Arize's open-source, self-hostable sibling, which Project 3 names as its default ("Phoenix (or LangSmith or Arize)") for OBS-1's traces.

You won't need to know every button. As a QE engineer you need to know what these platforms can do for testing and quality, how your application's data gets into them, what leaves your network when it does, and how to judge whether a platform fits your team. Packages can't be installed in this session, so platform code below is **not run**; the runnable parts use Lecture 08's miniature, `l08_traceable.py`, and this week's trace file.

## The Concept

### 1. What a platform adds

Compare what ShopHelp has today with what a platform provides:

| Need | ShopHelp's scripts | A platform |
|------|--------------------|-----------|
| Store traces | One JSON Lines file, `prod/traces.jsonl` | A database built for spans, with retention settings |
| Find traces | Write a Python filter (`l08_span_query.py`) | Search and filter in a UI; saved views |
| Look at a trace | `l07_show_trace.py` text tree | Interactive tree with inputs, outputs, timings, token counts |
| Conversations | Not grouped | Sessions or threads that group turns |
| Online evaluation | `l07_known_answers.py`, run by hand | Evaluators run automatically on new traces, including judge models |
| Human feedback | Review columns in the audit log (Lecture 09) | Annotation queues, feedback scores attached to traces |
| Datasets | Golden files written by hand | "Add to dataset" from any trace; experiments comparing versions |
| Dashboards and alerts | `l07_monitor.py`, `l08_dashboard.py` | Built-in dashboards, alert rules, notifications |
| Access control | Whoever can read the file | Users, roles, projects |

None of these is magic; each is a more scalable version of something you've built this week. That's useful to remember when evaluating a platform: you can ask exactly what it does that your scripts did, and what it does better.

**Analogy: spreadsheets and accounting software.** A small shop can do its accounts in a spreadsheet, and doing so teaches exactly how accounts work. As it grows, it moves to accounting software: same debits and credits, but with audit trails, reports, multiple users and automatic checks. Knowing the spreadsheet version makes you a much better user of the software.

### 2. LangSmith: concepts

LangSmith organises observability around a few concepts:

- **Project:** a container for traces, usually one per application and environment (for example `shophelp-prod`, `shophelp-staging`).
- **Run:** LangSmith's word for a span. Each run has a **run type** such as `chain`, `llm`, `retriever` or `tool`, plus inputs, outputs, timings, metadata and tags.
- **Trace:** a tree of runs for one request, with a root run.
- **Thread:** runs grouped into a conversation.
- **Feedback:** a score or comment attached to a run, from a person, an evaluator or the end user.
- **Dataset and experiment:** a set of examples (inputs and reference outputs) and a recorded run of an application over it, the platform's version of the golden set and Tuesday's evaluation reports.
- **Rules (automations) and online evaluators:** actions that run automatically on new traces, such as scoring a sample with an evaluator or adding failing traces to a dataset or an annotation queue.

LangSmith works with any Python or TypeScript code, not only LangChain. Tracing is switched on with environment variables:

```text
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=<from a secret store, never in code>
LANGSMITH_PROJECT=shophelp-prod
```

`LANGSMITH_TRACING` turns tracing on and off without code changes, which is useful for keeping it off in unit tests and on in production.

### 3. Instrumenting ShopHelp for LangSmith

The usual way to trace your own code is the **`@traceable`** decorator. A sketch for ShopHelp (**not run in this session**; check names against the current LangSmith documentation):

```python
# langsmith_tracing_extra.py   (a sketch, not run in this session)
# pip install "langsmith==<pinned version>"
from langsmith import Client, traceable

def hide_personal_inputs(inputs):
    return {k: redact(v) if isinstance(v, str) else v for k, v in inputs.items()}

@traceable(run_type="llm", name="shophelp.model_call")
def call_model(system, question):
    ...                                            # the real provider call

@traceable(run_type="chain", name="shophelp.request", process_inputs=hide_personal_inputs,
           metadata={"prompt_version": "v2.0"}, tags=["production"])
def ask(question):
    ...                                            # input guard, call_model(...), output filter

# Later, an evaluator or a reviewer attaches feedback to a run:
Client().create_feedback(run_id, key="known_answer_correct", score=0, comment="express: 1-3 days")
```

- **`@traceable`** wraps a function so each call becomes a run, with its arguments as inputs and its return value as output. Calls made inside it become child runs automatically, so `call_model` appears nested under `ask`.
- **`run_type`** tells LangSmith how to display the run; `llm` runs show model details and token counts.
- **`metadata` and `tags`** add searchable context: the prompt version is exactly what Tuesday's pipeline uses to link evaluations to releases.
- **`process_inputs`** lets you change what's recorded, for example redacting personal data before it leaves your process.
- **`create_feedback`** attaches a score to a specific run, the platform version of `l07_known_answers.py`'s feedback records.

### 4. A decorator you can run, and a leak it reveals

Decorators were introduced in Week 1's **Introduction to Decorators and Closures**. To see how `@traceable` works inside, and to test an idea before trusting a platform with it, Lecture 08 builds a miniature version in `l08_traceable.py`. Its core is the decorator and three decorated functions:

```python
# l08_traceable.py (part)
RUNS, STACK = [], []
SCRUB_ALL = "--scrub-all" in sys.argv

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
```

How it works, layer by layer:

- **`traceable(...)`** is a function that *returns a decorator*. That's why it's written with brackets, `@traceable(run_type="llm")`: the call runs first and produces `decorate`, which is then applied to the function.
- **`decorate(func)`** returns `wrapper`, which replaces the original function. **`functools.wraps(func)`** copies the original's name and docstring onto the wrapper, so the run is named `find_rules` rather than `wrapper`.
- **`wrapper(*args)`** records the inputs, appends a run to `RUNS`, calls the original function, records the result and the time, and returns the result unchanged. `try` / `finally` records the time even if the function raises.
- **`STACK`** holds the runs in progress; its length when a run starts is the run's **depth**. Because `answer` is still on the stack when it calls `find_rules` and `call_model`, they get depth 1 and print as its children with no extra code. It's the same stack idea as the `Tracer` in **Observability Concepts**.
- **`process_inputs`** is an optional function that rewrites the inputs before they're recorded; here `hide_personal` redacts each string argument with the file's `redact()`, which replaces emails and phone numbers. Only the **recorded** inputs change; the real function still receives the real arguments.
- **`SCRUB_ALL`** is a switch for applying redaction to *every* decorated function, explained below.

The main block calls `answer()` with a question containing an email address and prints the recorded inputs of each run:

```text
python l08_traceable.py
```

```text
answer (chain) inputs=['My email is [EMAIL]. When will my refund arrive?']
  find_rules (retriever) inputs=['My email is amira@example.com. When will my refund arrive?']
  call_model (llm) inputs=['My email is amira@example.com. When will my refund arrive?', ['S-02']]
```

The outer run is redacted, but **both child runs recorded the email address in full**. `process_inputs` was configured on `answer` only, and `answer` passes the original question to `find_rules` and `call_model`. The redaction protected one run and gave a false sense of safety for the whole trace. (`S-02` is the store policy's refunds rule.)

This is a common real-world leak: per-function redaction misses nested calls, and the model-call run (the one that most needs redacting, because it holds the full prompt) is often the one that's missed. The fix is **central redaction**, applied to every run regardless of which function created it:

```text
python l08_traceable.py --scrub-all
```

```text
answer (chain) inputs=['My email is [EMAIL]. When will my refund arrive?']
  find_rules (retriever) inputs=['My email is [EMAIL]. When will my refund arrive?']
  call_model (llm) inputs=['My email is [EMAIL]. When will my refund arrive?', ['S-02']]
```

In real deployments, central redaction lives in one place every span passes through: a span processor in the OpenTelemetry SDK, the OpenTelemetry Collector, or the platform SDK's global settings for hiding inputs and outputs. Whatever the mechanism, **test it with a nested trace**, as above, before sending production data anywhere. And test it with every kind of personal data you expect: `l08_traceable.py`'s `redact()` knows emails and phone numbers, but not names (Exercise 3).

### 5. Arize AX: concepts

**Arize AX** is Arize's managed platform for AI observability and evaluation. Its tracing is built on **OpenTelemetry** with **OpenInference** conventions (from **Observability Concepts**), so instrumentation is standard OpenTelemetry plus OpenInference's span kinds (LLM, chain, tool, retriever, agent) and attributes. Its main concepts:

- **Spaces and projects** organise traces by team and application.
- **Traces, spans and sessions**, as you've seen.
- **Online evaluations**: evaluation tasks, often LLM judges, that run automatically on incoming traces and write their results back onto the spans.
- **Monitors**: alert rules on trace metrics and evaluation results. Arize's release notes describe options to set thresholds automatically from historical data, the same baseline-relative idea as **Production LLM Monitoring**'s refusal-rate rule.
- **Datasets and experiments** for offline evaluation, and dashboards.

Sending ShopHelp's traces to Arize AX uses Arize's small `arize-otel` helper, which configures OpenTelemetry to export to Arize (**not run in this session**; check the current documentation for exact arguments):

```python
# arize_tracing_extra.py   (a sketch, not run in this session)
# pip install "arize-otel==<pinned>" "openinference-instrumentation-openai==<pinned>"
import os
from arize.otel import register
from openinference.instrumentation.openai import OpenAIInstrumentor

tracer_provider = register(space_id=os.environ["ARIZE_SPACE_ID"], api_key=os.environ["ARIZE_API_KEY"],
                           project_name="shophelp-prod")
OpenAIInstrumentor().instrument(tracer_provider=tracer_provider)    # if the provider is OpenAI-compatible
tracer = tracer_provider.get_tracer("shophelp")

with tracer.start_as_current_span("shophelp.request") as span:
    span.set_attribute("input.value", redact(question))
    ...
```

- **`register(...)`** returns an OpenTelemetry **tracer provider** set up to send spans to Arize.
- **Auto-instrumentation** (`OpenAIInstrumentor().instrument(...)`) records model calls made through a supported SDK automatically, with OpenInference attributes, so you don't hand-write the model-call span. OpenInference has instrumentors for many providers and frameworks.
- **`start_as_current_span`** is the standard OpenTelemetry API, the real version of `tracer.span()` in `l07_tracer_extra.py` from **Observability Concepts**. Because it's standard, the same code could export to Phoenix or another backend by changing the exporter.

Two practical points apply to both platforms. Auto-instrumentation records prompts and completions by default in many libraries, so check its settings for hiding inputs and outputs before production use. And API keys and space IDs come from the environment or a secret store, never from code, as Tuesday's **Automated Security Testing** required.

### 6. Mapping ShopHelp's data onto the platforms

Because all three systems use the same underlying ideas, mapping is mostly vocabulary:

| ShopHelp (this week) | LangSmith | Arize AX / OpenInference |
|----------------------|-----------|--------------------------|
| Span in `traces.jsonl` | Run | Span |
| Root span `shophelp.request` | Root run (type `chain`) | Root span (kind CHAIN) |
| `llm.call` with `gen_ai.*` | Run of type `llm` with token usage | Span of kind LLM with `llm.*` token attributes |
| `guard.input`, `guard.output` | Child runs (type `chain` or `tool`) | Child spans (kind CHAIN or GUARDRAIL) |
| `input.value`, `output.value` | Run inputs and outputs | `input.value`, `output.value` |
| `app.prompt_version` | Run metadata | Span attribute or metadata |
| Feedback record (`known_answer_correct`) | Feedback on a run | Evaluation result on a span |
| Golden set | Dataset | Dataset |
| `l04_evaluate.py` report (`reports/golden.json`) | Experiment | Experiment |

Two consequences for QE. First, if your instrumentation follows OpenTelemetry, switching platforms is mostly configuration. Second, your **pipeline artefacts and production data can share a vocabulary**: the golden set becomes a dataset, each release's evaluation becomes an experiment, and production traces with low feedback scores can be added to the dataset. That closes the loop between Tuesday's offline evaluation and today's online evaluation.

### 7. Online evaluation and feedback on a platform

**Production LLM Monitoring** ran `l07_known_answers.py` by hand over ten days of traces. On a platform, the same idea becomes configuration:

1. **Choose the traffic:** for example, 20% of root spans in `shophelp-prod`, or every trace whose output filter blocked an answer.
2. **Choose the evaluator:** a rule-based check (like `known_answer_correct`), or an LLM judge with a rubric (Week 10's **LLM-as-Judge**), with a pinned judge model.
3. **Write results back** as feedback on each trace, so dashboards and monitors can use them.
4. **Route failures:** add low-scoring traces to an **annotation queue** for people to review, or to a dataset for future regression tests.

Everything Tuesday's **DeepEval** lesson said about judges applies here, with one difference: online evaluators run continuously, so their cost and variability accumulate. Sample, pin the judge, calibrate it against human labels, and watch averages over days rather than single scores. Human review of the queue is the subject of **Human-in-the-Loop Review**, in Lecture 09.

### 8. Closing the loop: failing traces become dataset examples

The most valuable link between a platform and your pipeline is the one that turns production failures into tests. Platforms offer it as "add to dataset". Lecture 08's Your Turn 2 does the same by hand: every **filtered** request's question goes to `datasets/filtered_from_prod.jsonl`, one line per distinct question, with the trace it came from. Create `l08_to_dataset_extra.py`, a version that also records what a reviewer will need:

```python
# l08_to_dataset_extra.py
"""'Add to dataset', by hand: every distinct question whose answer the output filter blocked becomes
a candidate dataset example, with a link back to production and a reference if the golden set has one."""
import json
import os
from collections import defaultdict

from tracing import load_spans

GOLDEN = {g["question"]: g for g in map(json.loads, open("golden/golden_v2.jsonl", encoding="utf-8"))}

spans = load_spans()
served = {s["trace_id"]: s["attributes"].get("gen_ai.response.model") for s in spans if s["name"] == "llm.call"}
by_question = defaultdict(list)
for s in spans:
    if s["parent_id"] is None and s["attributes"]["app.status"] == "filtered":
        by_question[s["attributes"]["input.value"]].append(s["trace_id"])

os.makedirs("datasets", exist_ok=True)
with open("datasets/filtered_from_prod.jsonl", "w", encoding="utf-8") as f:
    for question, traces in sorted(by_question.items()):
        g = GOLDEN.get(question)
        example = {"question": question, "source_trace": traces[0], "times_filtered": len(traces),
                   "served_models": sorted({served[t] for t in traces}),
                   "golden_id": g["id"] if g else None,
                   "reference": "; ".join(g["expected_facts"]) if g else None}
        f.write(json.dumps(example) + "\n")
        print(f"{example['golden_id'] or 'new':5} x{len(traces):<3} {example['served_models']} {question}")
print(len(by_question), "examples -> datasets/filtered_from_prod.jsonl")
```

- **`by_question`** groups the filtered requests' trace IDs by question, so 45 blocked answers become one candidate example per distinct question.
- Each example keeps the Your Turn's two fields, **`question`** and **`source_trace`** (the first trace that asked it), and adds what most platforms store with an example: how often it happened, the **model that answered** (from the `llm.call` spans) and a **reference** answer.
- **`GOLDEN.get(question)`** finds a reference only when the question is already a golden item, word for word; for a new question, `reference` is `None` until a person writes one.

```text
python l08_to_dataset_extra.py
```

```text
G-04  x11  ['shop-llm-2026-11'] How fast is express shipping?
new   x14  ['shop-llm-2026-11'] How much is express shipping?
new   x20  ['shop-llm-2026-11'] Is express shipping faster during Black Friday?
3 examples -> datasets/filtered_from_prod.jsonl
```

The grouping turns 45 blocked answers into one story told three ways: every one came from the **November snapshot**, and every question is about **express shipping**, where the new model says "1-3 business days". Only one of the three, G-04, is already a golden item with a reference ("1-2 business days"). "How much is express shipping?" is new, but the policy answers it (rule S-04), so a reviewer can write its reference in a minute. "Is express shipping faster during Black Friday?" is new *and* the policy is silent on Black Friday, so its reference needs a business decision, not just a QE one (**Human-in-the-Loop Review**). That makes the obvious next step: after review, add the three questions to Tuesday's golden or regression suite, so the next snapshot change fails in the pipeline instead of in production.

Two cautions. Grouping hides nothing here because the cause is single, but on a real system always group by model and status as well as question, or several causes will look like one vague "quality is down". And examples copied from production carry production data: redact them before they enter a dataset that many people can see. (These three questions hold none, but the email and phone questions from **Observability Concepts** would.)

### 9. Estimating volume before you choose

Platform pricing is usually based on volume (traces, spans, data stored, evaluations), so estimate yours before a trial. Work it by hand from this week's simulation:

- Spans per request: 1,986 spans ÷ 500 requests ≈ **4.0** (root, input check, model call, output filter; three when a model call times out, because there's no output filter span).
- Average stored span size: on Windows the trace file is 657,495 bytes for 1,986 spans, about **331 bytes** per span (macOS and Linux write one byte less per line). Real platform spans carry more (full prompts, metadata), often several kilobytes.
- Suppose production ShopHelp gets **20,000 requests a day**: 20,000 × 4.0 ≈ **80,000 spans a day**, about **2.4 million a month**.
- At 331 bytes, that's about 0.8 GB a month; at a more realistic 4 KB per span with prompts, about **9.6 GB a month**.
- Online evaluation of a 20% sample with one judge call each: 4,000 judge calls a day, about 120,000 a month, which has its own model cost on top of the platform's.

Numbers like these turn a vague "is it expensive?" into a concrete comparison between platforms, and show which levers matter most: recording full prompts (span size), sampling (span count) and evaluation sampling (judge calls).

### 10. Choosing a platform

There's no single best platform; there's a best fit for a team's requirements. Criteria worth writing down before a trial:

| Criterion | Questions to ask |
|-----------|------------------|
| **Data handling** | Where is data stored (region)? Can we self-host? What can we redact or exclude? How long is it kept? Who at the vendor can access it? |
| **Standards** | Does it accept OpenTelemetry/OTLP? Which conventions? Can we export our data? |
| **Fit with our stack** | SDKs for our languages; auto-instrumentation for our provider and frameworks |
| **Evaluation** | Online and offline evaluators; custom code evaluators; judge model choice; datasets and experiments |
| **Human review** | Annotation queues, feedback types, reviewer roles |
| **Monitoring** | Dashboards, alert rules, notification channels |
| **Access and audit** | Single sign-on, roles, an audit log of who viewed or changed what |
| **Cost** | Pricing basis (users, traces, spans, data volume, evaluations) at our expected volume |

Some starting points: LangSmith is a strong fit for teams already using LangChain or LangGraph, but works with any code; Arize AX targets production scale with online evaluation and monitors (Arize states that it prices AX on span and data volume); **Phoenix**, next, is open source and self-hostable, which matters when data mustn't leave your infrastructure. Several other platforms exist (Langfuse, Datadog LLM Observability and others), and the criteria above apply to all of them.

A good trial is itself a QE activity: send the same week of (redacted) traces to two candidates, run the same online evaluator in each, try three real investigations (the timeout, the filtered answers, a Black Friday question), and compare against the criteria. Record the results like a test report.

### 11. Data leaving your network

Sending traces to a hosted platform means sending prompts, questions and answers outside your infrastructure. Before production use:

- **Get approval** from whoever owns data protection, as Week 8's **Responsible Use of AI in QE** required for any external AI service.
- **Redact centrally** and test it with nested traces (Section 4).
- **Check retention settings** and set them to the shortest period that meets your needs.
- **Limit access** with roles; not every engineer needs to read customer questions.
- **Prefer fictional or synthetic data** for experiments and demos; Project 3 requires fictional data everywhere.

If any of these can't be met, self-hosting (Phoenix, or a self-hosted edition of another platform) may be the right choice.

### 12. Common mistakes and how to spot them

- **Adopting a platform before knowing what you need.** Write the criteria first; trial with real investigations.
- **Per-function redaction.** Nested runs leak, as `l08_traceable.py` showed. Redact centrally and test.
- **Auto-instrumentation with default settings.** It may record full prompts and completions; check and configure.
- **Keys in code.** Use environment variables or a secret store.
- **Online judges without sampling or pinning.** Costs and noise accumulate; sample, pin, calibrate.
- **Proprietary-only instrumentation.** Prefer OpenTelemetry so you can change backends.
- **Disconnected offline and online evaluation.** Use the same golden items, datasets and evaluators in both.
- **Copying production data into datasets unredacted.** Datasets are shared widely; redact examples first.

## Practice Exercises

**Exercise 1: Map the vocabulary (easy).** For the timed-out request from **Observability Concepts**, write what you'd expect to see in LangSmith (runs, run types, status, feedback) and in Arize AX (spans, span kinds, attributes).

*Hint:* use Section 6's table, and remember the model call never returned output tokens.

**Exercise 2: Add metadata and tags (easy).** Extend `l08_traceable.py` so the decorator accepts `metadata` and `tags` arguments and stores them on the run. Record the prompt version on `answer`. How would you find all runs for prompt v2.0 in `RUNS`? And which attribute would find all v2.0 requests in `prod/traces.jsonl`?

**Exercise 3: Test the central redaction (medium).** Extend `test_l08_traceable.py` (Lecture 08's Your Turn 1) so it clears `RUNS`, runs `answer()` with each of three personal-data questions (an email, a phone number, and "I'm Sam Lee") and asserts that **no** run's inputs contain the raw value, with `monkeypatch.setattr(l08_traceable, "SCRUB_ALL", True)`. Show the test fails with `SCRUB_ALL` off. With it on, the name case still fails: add the name rule from `l07_redact.py` (or `l09_audit.py`) to `redact()` and run again.

**Exercise 4: A platform comparison, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool Section 10's criteria table:

   ```text
   For a team testing a customer-help assistant whose traces contain customer questions, fill in
   this criteria table for LangSmith, Arize AX and Arize Phoenix. For every claim, give the
   documentation page it comes from. Mark anything you're unsure of as "check".
   ```
2. **Review:** open every cited page and check each claim, especially hosting, data region, retention and pricing, which change often. Strike out anything you can't confirm.
3. **Run:** pick the two most important criteria for ShopHelp and write a one-paragraph recommendation.
4. **Record:** count how many of the AI's claims you couldn't confirm.

**Exercise 5: Project 3 platform choice (harder).** For the Expense Manager, write a one-page decision record choosing Phoenix, LangSmith or Arize for OBS-1 and OBS-2, using Section 10's criteria, including how you'll redact traces (OBS-6), how online evaluation results reach your monitoring view, and how production traces feed your golden dataset.

## Knowledge Check

**1. Name four things an observability platform adds to raw trace files.**

<details><summary>Answer</summary>

Any four of: scalable storage and retention, search and filtering, an interactive trace view, sessions or threads, automatic online evaluation, human feedback and annotation queues, datasets and experiments, dashboards and alerts, access control.
</details>

**2. What are a run, a trace, feedback and a dataset in LangSmith?**

<details><summary>Answer</summary>

A run is a span (one unit of work, with a run type); a trace is a tree of runs for one request; feedback is a score or comment attached to a run; a dataset is a set of examples with inputs and reference outputs used for experiments.
</details>

**3. Why is `@traceable` written with brackets, `@traceable(run_type="llm")`?**

<details><summary>Answer</summary>

`traceable(...)` is a function that returns the actual decorator. The call runs first with the options, then the returned decorator wraps the function.
</details>

**4. What did `l08_traceable.py` reveal about per-function redaction, and what's the fix?**

<details><summary>Answer</summary>

Redaction configured on `answer` only protected that run; the child runs `find_rules` and `call_model` recorded the email in full. Redact centrally, for every run or span (span processor, Collector or global SDK setting), and test with nested traces.
</details>

**5. What does Arize AX's tracing build on, and why does that matter?**

<details><summary>Answer</summary>

OpenTelemetry with OpenInference conventions. Instrumentation is standard, so the same code can export to other backends (such as Phoenix) by changing configuration.
</details>

**6. How do online evaluation results on a platform connect to Tuesday's offline evaluation?**

<details><summary>Answer</summary>

The golden set becomes a dataset, each release's evaluation an experiment, and production traces with low online scores can be added to the dataset, so production findings become future regression tests.
</details>

**7. Name four questions about data handling to ask before sending traces to a hosted platform.**

<details><summary>Answer</summary>

Any four of: where is data stored, can we self-host, what can we redact or exclude, how long is it kept, who at the vendor can access it, can we export it, who in our team can see it.
</details>

**8. `l08_to_dataset_extra.py` turned 45 filtered requests into three dataset examples. What did grouping them reveal, and which example needs more than a QE engineer to complete?**

<details><summary>Answer</summary>

All 45 came from the November snapshot and all three questions are about express shipping, so there's one cause: the new model's "1-3 business days". Only G-04 already has a reference; "How much is express shipping?" can get one from the policy (S-04), but "Is express shipping faster during Black Friday?" needs a business decision because the policy says nothing about Black Friday.
</details>

**9. What are the three main levers on platform volume and cost?**

<details><summary>Answer</summary>

Span size (especially whether full prompts and outputs are recorded), span count (sampling) and the number of online judge evaluations (evaluation sampling).
</details>

## Glossary

- **LLM observability platform:** a service that stores, displays, evaluates and monitors LLM traces.
- **Project:** a container for traces, typically one per application and environment.
- **Run (LangSmith):** a span, with a run type such as chain, llm, retriever or tool.
- **Thread / session:** traces grouped into one conversation.
- **Feedback:** a score or comment attached to a run or span.
- **Dataset / experiment:** examples with references, and a recorded evaluation run over them.
- **Online evaluator:** an evaluator that runs automatically on new production traces.
- **Annotation queue:** a list of traces waiting for human review.
- **Monitor:** an alert rule on trace metrics or evaluation results.
- **Tracer provider:** the OpenTelemetry object that creates tracers and sends their spans to an exporter.
- **Auto-instrumentation:** a library that records spans for supported SDKs automatically.
- **Central redaction:** removing sensitive data at one point every span passes through.
- **`functools.wraps`:** copies a function's name and docstring onto its wrapper.

## Summary

- Platforms scale what you built by hand: storage, search, online evaluation, feedback, datasets, dashboards, alerts and access control.
- LangSmith organises traces as runs in projects, with `@traceable`, metadata, feedback, datasets and automations; Arize AX builds on OpenTelemetry and OpenInference with online evaluations and monitors.
- A runnable `@traceable`-style decorator showed per-function redaction leaking an email into two child runs; central redaction fixed it.
- ShopHelp's spans, feedback, golden set and reports map directly onto platform runs, feedback, datasets and experiments.
- Failing traces become dataset examples with the question, a link to the source trace, the model and a reference; 45 filtered requests became three express-shipping examples, all from the November snapshot.
- Estimate volume by hand (about 2.4 million spans a month at 20,000 requests a day) and choose a platform from written criteria, especially data handling, then trial it with real investigations.

## Additional Resources

- [LangSmith: Observability](https://docs.langchain.com/langsmith/observability): tracing, monitoring, automations and online evaluation.
- [LangSmith: Annotate code for tracing](https://docs.langchain.com/langsmith/annotate-code): `@traceable`, `LANGSMITH_TRACING` and the trace context manager.
- [Arize AX: arize-otel](https://arize.com/docs/ax/integrations/opentelemetry/opentelemetry-arize-otel): the `register` helper for sending OpenTelemetry traces to Arize AX.
