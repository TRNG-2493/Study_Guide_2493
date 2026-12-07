# Phoenix

> **Goes with:** Lecture 08 (*Tools and Dashboards*), Topic 2, handout `08-tools-and-dashboards.md`. **Folder:** `week11/3-wednesday/` (a copy of `handout/starter/3-wednesday`). **Files:** `l08_span_query.py` (built in the lecture); `test_l08_trace_attributes.py` (the handout's Your Turn); `tracing.py` (starter); `l08_experiment_extra.py`, `phoenix_tracing_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what Arize Phoenix is, how it relates to OpenTelemetry, OpenInference and Arize AX, and what its licence allows.
- **Set up** Phoenix locally or in a container and send traces to it with `phoenix.otel.register`.
- **Write** span and trace filters as Python boolean expressions, and run the equivalent queries on ShopHelp's traces.
- **Turn** interesting production spans into candidate golden items, datasets and experiments.
- **Test** that traces meet Project 3's OBS-1 attribute requirements, and plan a safe self-hosted deployment.

## Why This Matters

Project 3 names **Phoenix** as its default observability tool: "Phoenix (or LangSmith or Arize)" for "tracing of model calls and a monitoring view", with traces required in the minimum slice (OBS-1) and the monitoring view as a stretch goal (OBS-2). There's a practical reason teams often start with Phoenix: it's **free to self-host**, so traces containing customer questions can stay inside your own infrastructure.

**LangSmith / Arize** introduced observability platforms and showed how ShopHelp's spans map onto them. This lesson goes hands-on with the tool you're most likely to use in the capstone: how to run it, how to get traces into it, how to ask it questions, and how to make sure the traces it receives are good enough to answer them. As before, packages can't be installed in this session, so Phoenix's own code is **not run**; every query is also run on this week's trace file so you can see real results.

## The Concept

### 1. What Phoenix is

**Arize Phoenix** is an AI observability and evaluation application from Arize. Its main features:

- **Tracing:** it receives OpenTelemetry traces and displays them as trees, with inputs, outputs, latencies and token counts.
- **Evaluation:** evaluators (including LLM judges) whose results are attached to spans as annotations.
- **Datasets and experiments:** collections of examples, often built from traces, and recorded runs of an application or prompt over them.
- **Prompt management and a playground** for trying prompt changes.
- **Annotations:** human or automated labels on spans and traces.

How it relates to what you already know:

- **OpenTelemetry** carries the data (Phoenix receives OTLP).
- **OpenInference**, also from Arize, defines the attribute names Phoenix understands best (`input.value`, `output.value`, span kinds such as LLM and CHAIN).
- **Arize AX** is Arize's managed, proprietary platform. Phoenix is its open-source sibling: the same instrumentation works with both.

**Licence.** Phoenix is released under the **Elastic License 2.0 (ELv2)**. Arize's documentation states that self-hosting on your own infrastructure is free and fully permitted, with no feature gates. ELv2 is a *source-available* licence rather than an OSI-approved open-source licence: it lets you use and self-host the software, but not offer it to others as a hosted or managed service. For an internal QE team that's rarely a restriction; for a company building a product on top of it, read the licence with your legal team.

**Analogy: a home security camera system.** A cloud camera service stores your footage on the provider's servers. A self-hosted system records to a box in your own building: you control who sees the footage and how long it's kept, and you're also responsible for the box, its backups and its updates. Phoenix self-hosted is the box in your building.

### 2. Running Phoenix

There are three common ways to run it (**not run in this session**):

**Locally, for development:**

```text
pip install "arize-phoenix==<pinned version>"
phoenix serve
```

This starts the Phoenix server with its web interface on port 6006, receiving OpenTelemetry traces (OTLP over HTTP on the same port, and OTLP over gRPC on port 4317).

**In a container**, for a shared team instance:

```text
docker run -p 6006:6006 -p 4317:4317 arizephoenix/phoenix:<pinned tag>
```

The image is published on Docker Hub as `arizephoenix/phoenix`. Pin a version tag rather than `latest`, for the same reason Tuesday pinned Promptfoo and DeepEval. By default, data is stored in a SQLite database inside the container; for anything beyond a trial, configure a PostgreSQL database (Section 11).

**Phoenix Cloud**, hosted by Arize, if you don't need to self-host.

### 3. Sending ShopHelp's traces to Phoenix

The `arize-phoenix-otel` package wraps the OpenTelemetry setup into one call (**not run in this session**; check argument names against the current documentation):

```python
# phoenix_tracing_extra.py   (a sketch, not run in this session)
# pip install "arize-phoenix-otel==<pinned>" "openinference-instrumentation-openai==<pinned>"
import os
from phoenix.otel import register

os.environ.setdefault("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006")
tracer_provider = register(project_name="shophelp-prod", auto_instrument=True)
tracer = tracer_provider.get_tracer("shophelp")

def ask(user, question):
    with tracer.start_as_current_span("shophelp.request", openinference_span_kind="chain") as span:
        span.set_attribute("input.value", redact(question))
        span.set_attribute("user.id", user)
        span.set_attribute("app.prompt_version", "v2.0")
        answer, status = handle(question)            # guards and the model call, each in its own span
        span.set_attribute("output.value", answer)
        span.set_attribute("app.status", status)
        return answer
```

- **`PHOENIX_COLLECTOR_ENDPOINT`** tells the SDK where Phoenix is listening. `os.environ.setdefault` sets it only if it isn't already set, so a CI job or production deployment can point elsewhere.
- **`register(project_name=..., auto_instrument=True)`** creates and installs an OpenTelemetry tracer provider configured to send spans to Phoenix, and turns on any installed OpenInference instrumentors, so model calls through a supported SDK are traced automatically.
- **`start_as_current_span`** is standard OpenTelemetry, the real version of `tracer.span()` in `l07_tracer_extra.py` (**Observability Concepts**). Arize's Phoenix helpers also accept an **OpenInference span kind** so Phoenix displays the span as a chain, LLM, tool and so on; the exact keyword depends on the helper version, so check it.
- **The same attributes** as this week's simulation: `input.value`, `output.value`, `user.id`, `app.prompt_version`, `app.status`. If your instrumentation already follows OpenTelemetry, moving to Phoenix is mostly this setup code.
- **`redact(question)`** applies redaction *before* the value enters the span. As **LangSmith / Arize** showed, redaction must cover every span, including auto-instrumented model calls; check the instrumentor's options for hiding inputs and outputs.

OpenInference also provides context managers, such as `using_session` and `using_user`, that attach a session or user ID to every span created inside them, which is how a multi-turn conversation becomes one Phoenix session.

### 4. Asking questions: span and trace filters

Phoenix's span table has a filter bar that takes a **Python boolean expression**, which Phoenix compiles into a database query. Examples from its documentation:

```text
span_kind == 'LLM'
latency_ms > 100
status_code == 'ERROR' and span_kind == 'LLM'
span_kind == 'LLM' and 'programming' in input.value
```

Traces can be filtered too, with expressions that look inside a trace's spans, such as `any(span.status_code == 'ERROR' for span in spans)`, and the same expression language is available from Phoenix's Python client, for example `SpanQuery().where("parent_span is None and latency_ms > 1000")` to get slow root spans. Check the filter-expression page for the version you run, because the language has grown through 2026.

The idea is simple enough to try on this week's trace file. Lecture 08's `l08_span_query.py` runs five queries as Python functions:

```python
# l08_span_query.py (part)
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
```

- **`where()`** keeps the spans for which a condition is true, a plain list comprehension.
- Each condition is a **lambda** taking the span and its attributes, the same shape as a Phoenix expression: `status_code == 'ERROR' and span_kind == 'LLM'` becomes `s["name"] == "llm.call" and s["status"] == "ERROR"` here, because this week's spans are identified by name rather than by span kind.
- The last two queries **look up the root span** of each model call (through `status(s)`) to combine a child attribute (served model) with a request-level one (status), which is what Phoenix's trace filters do with `spans`.

```text
python l08_span_query.py
```

```text
LLM spans that errored         14
LLM OK but slower than 1.5 s   52
output filter blocked          45
new model, answered ok         95
new model, blocked             45
questions behind 'new model, blocked': ['How fast is express shipping?', 'How much is express shipping?', 'Is express shipping faster during Black Friday?']
```

(The last line is the drill-down; Section 6 covers it.) Each count is a starting point for an investigation: the 14 errors are the 8 timeouts of 23 November plus six random failures on 20, 21, 22, 25 (two) and 29 November; 51 of the 52 slow calls came from the slower November snapshot (the other is from 25 November, a busy Black Friday day); the 45 blocked outputs are all filtered answers from the new model; and 95 requests were answered normally by the new model, which says the switch didn't break everything, only some topics.

Two habits that make filtering useful:

- **Save the queries that answered real questions** (Phoenix lets you keep views; in your own scripts, keep a named dictionary like `QUERIES` above). An investigation that has to be reinvented each time won't happen at 2 a.m.
- **Filter on attributes you control.** Queries on `app.status`, `guard.result` and `app.prompt_version` keep working as long as your instrumentation does. That's why the attributes in **Observability Concepts**' checklist matter.

### 5. Making sure traces are good enough: OBS-1 as tests

Filters can only find what the spans contain. If the model-call span doesn't record the served model, no query can find model drift. So test the traces themselves. Project 3's OBS-1 requires "provider, model, prompt version, input size, output size, latency, tokens, status". Lecture 08's Topic 2 Your Turn 1 asks for `test_l08_trace_attributes.py`; this version checks the simulation's traces against OBS-1:

```python
# test_l08_trace_attributes.py
"""OBS-1 as tests: every model-call span carries the attributes Project 3 requires."""
import pytest
from tracing import load_spans

SPANS = load_spans()
LLM = [s for s in SPANS if s["name"] == "llm.call"]
ROOTS = [s for s in SPANS if s["parent_id"] is None]

def missing(spans, key, only_ok=False):
    return [s["span_id"] for s in spans if key not in s["attributes"] and not (only_ok and s["status"] == "ERROR")]

@pytest.mark.parametrize("key", ["gen_ai.request.model", "gen_ai.usage.input_tokens"])
def test_every_llm_span_has(key):
    assert missing(LLM, key) == []

@pytest.mark.parametrize("key", ["gen_ai.response.model", "gen_ai.usage.output_tokens"])
def test_every_successful_llm_span_has(key):
    assert missing(LLM, key, only_ok=True) == []

@pytest.mark.parametrize("key", ["app.prompt_version", "app.status", "user.id"])
def test_every_root_span_has(key):
    assert missing(ROOTS, key) == []

def test_failed_requests_have_error_status():
    assert all(r["status"] == "ERROR" for r in ROOTS if r["attributes"]["app.status"] == "error")

@pytest.mark.xfail(strict=True, reason="DEF-OBS-01: provider name not recorded on model-call spans")
def test_every_llm_span_names_the_provider():
    assert missing(LLM, "gen_ai.provider.name") == []
```

- **`missing()`** returns the IDs of spans lacking an attribute. With `only_ok=True` it skips failed spans, because a timed-out call legitimately has no response model or output tokens.
- **Parametrisation** gives one test per required attribute, so a failure names the attribute.
- **`test_failed_requests_have_error_status`** guards the mistake **Observability Concepts** demonstrated with `l07_tracer_extra.py`: a failed request whose root span says `OK`.
- **The last test** records a real gap found by writing these tests: `prod_sim.py`'s model-call spans don't record `gen_ai.provider.name`, which OBS-1 lists first and OpenTelemetry's GenAI conventions mark as required. It's tracked as **DEF-OBS-01** with a strict `xfail`, so it stays visible until fixed.

```text
python -m pytest test_l08_trace_attributes.py -q
```

```text
8 passed, 1 xfailed in 0.50s
```

(The time will differ on your machine.)

Run tests like these in the pipeline against a short traced run (for example, the golden set in replay mode with tracing switched on, exported to a local file or a Phoenix instance in a CI service container). They catch instrumentation regressions, such as someone renaming an attribute, before production dashboards silently go blank. They're also good evidence for OBS-1 in the capstone.

### 6. From spans to datasets

Phoenix lets you select spans and add them to a **dataset**, and then run **experiments** over that dataset: a prompt or model version is run on every example, evaluators score the results, and runs can be compared. It's the same idea as Tuesday's golden set and evaluation reports, fed from production.

The main block of `l08_span_query.py` does the first step, the drill-down: from the spans a query found to the **distinct questions** behind them:

```python
# l08_span_query.py (part)
if __name__ == "__main__":
    for name, condition in QUERIES.items():
        print(f"{name:30} {len(where(spans, condition))}")
    blocked = where(spans, QUERIES["new model, blocked"])
    questions = sorted({roots[s["trace_id"]]["attributes"]["input.value"] for s in blocked})
    print("questions behind 'new model, blocked':", questions)
```

Forty-five blocked spans reduce to three distinct questions, all about express shipping. That's the investigation done in one step: the November snapshot's express answers are the problem. The written-out dataset is `datasets/filtered_from_prod.jsonl` (Lecture 08's Topic 1 Your Turn 2; **LangSmith / Arize** builds a fuller version with `l08_to_dataset_extra.py`). What to do with each candidate:

- **"How fast is express shipping?"** is already G-04. No new item; the evidence goes into the model-drift defect.
- **"How much is express shipping?"** is new to the golden set (G-04 asks how *fast*, not how much). The policy answers it (rule S-04: $9.99, 1-2 business days), so it's a cheap, useful golden item that checks both facts together.
- **"Is express shipping faster during Black Friday?"** is new, and the policy says nothing about Black Friday. It needs a reference answer from a person who knows the business (probably the express rule, unchanged), and then it can join the golden set.

This simulation sends no hostile inputs or attacks, so none appear among the blocked spans. On a real system they would, and each would need checking against Monday's and Tuesday's suites: blocked is fine, but a reviewer needs to know *why* it was blocked.

Review is deliberate: production questions become golden items only after a person writes or confirms the reference, as Project 3's AGT-9 requires for agent output and as **Human-in-the-Loop Review**, in Lecture 09, describes.

### 7. Experiments: comparing two versions on one dataset

An **experiment** in Phoenix runs a task (a prompt, a model, a whole application) over every example in a dataset, scores each output with evaluators, and stores the results so two experiments can be compared side by side. It's Tuesday's regression comparison with a user interface.

The question the 26 November alerts raise is exactly an experiment: *is the November snapshot worse than the September one on our golden set, and where?* Lecture 08's Topic 2 Your Turn 3 compares the two stand-in models on the three express questions. Create `l08_experiment_extra.py` to run the whole golden set through the released application with each snapshot:

```python
# l08_experiment_extra.py
"""An experiment in the Phoenix sense: run two versions over the same dataset and compare per item.
Here: the released configuration answered by the September and November snapshots (live stand-ins)."""
import os
from app import load_config
from l04_evaluate import evaluate

results = {}
for snapshot in ("shop-llm-2026-09", "shop-llm-2026-11"):
    os.environ.update({"SHOP_LLM_MODE": "live", "SHOP_LLM_LATEST": snapshot})
    report = evaluate(load_config(prompt_version="v2.0"))
    results[snapshot] = {i["id"]: i["passed"] for i in report["items"]}
    print(f"{snapshot}: pass rate {report['metrics']['golden_pass_rate']}, "
          f"unsupported {report['metrics']['unsupported_answers']}, "
          f"avg words {report['metrics']['avg_answer_words']}")
a, b = results.values()
print("items that differ:", {i: ("pass" if a[i] else "fail", "pass" if b[i] else "fail") for i in a if a[i] != b[i]})
```

- **`os.environ.update(...)`** switches Tuesday's `call_model()` to live mode and points the stand-in provider's alias at each snapshot in turn. The change lasts only while this script runs. The dataset (golden v2) and the evaluator (`l04_evaluate.py`'s pass rules) stay the same; only the version under test changes, which is what makes the comparison fair.
- **`results`** maps each snapshot to a dictionary of item ID to pass or fail.
- **`a, b = results.values()`** unpacks the two dictionaries; the final dictionary comprehension keeps only items whose result differs.

```text
python l08_experiment_extra.py
```

```text
shop-llm-2026-09: pass rate 0.929, unsupported 0, avg words 10.2
shop-llm-2026-11: pass rate 0.857, unsupported 1, avg words 18.1
items that differ: {'G-04': ('pass', 'fail')}
```

The experiment confirms in seconds what production showed over days: one item (G-04, express) flips from pass to fail, one answer becomes unsupported ("1-3 business days"), and answers get longer (the sign-off). Everything else is unchanged; the September snapshot's one failure, G-14 ("postage"), fails on both. That's the evidence a team needs to decide between pinning the September snapshot and fixing forward (Tuesday's **Prompt/Model Drift Detection Integration**), and it's the kind of comparison Phoenix stores and displays for every experiment you run.

### 8. A guided investigation

Put the pieces together the way you would on the morning of 27 November, after the filter-rate alert:

1. **Start from the alert.** Filter rate 20% on 26 November, model-changed alert on the same day (**Production LLM Monitoring**).
2. **Filter the spans.** Narrow the time range to 26 November, then filter the output-filter spans whose `guard.result` attribute is `blocked` (in Phoenix, an expression on that attribute; here, `l08_span_query.py`'s "output filter blocked": 45 spans across the four days since the switch, 10 of them on the 26th).
3. **Open a few traces.** Every blocked trace has `gen_ai.response.model` = the November snapshot, and every one is about express shipping (Section 6's three questions).
4. **Look at the model's output.** Here the traces fall short: the root's `output.value` holds only the replacement message, so the blocked answer itself isn't recorded (**Observability Concepts** noticed the same gap). Re-running the question against the new snapshot shows it: "Express shipping costs $9.99 and takes 1-3 business days. Let me know if there's anything else I can help with!" The policy says 1-2. The filter was right to block it. With the blocked answer stored (redacted) on the `guard.output` span, this step would take seconds.
5. **Run an experiment** on the golden set with both snapshots (above): exactly one item differs, G-04.
6. **Decide and record.** Pin the September snapshot, raise a defect against the new snapshot with the experiment as evidence, add the two new express questions to the golden candidates, and annotate the investigated traces so the next person sees the conclusion.

Each step used a different capability (alerts, filters, trace view, experiments, annotations), and each depended on the attributes being present. Notice too what the investigation did *not* do: it didn't loosen the output filter to make the alert go away. The filter was protecting customers from a wrong delivery time; the fix belonged with the model. An hour's investigation like this is the payoff for the instrumentation work in the earlier lessons.

### 9. Evaluations in Phoenix

Phoenix runs evaluations on spans and attaches the results as **annotations**, labelled with who produced them (an LLM, code or a human). Typical uses for ShopHelp:

- A **code evaluator** like `l07_known_answers.py`'s `known_answer_correct`, run on spans whose question matches a golden item.
- An **LLM judge** for questions without a reference, for example "does the answer only use facts from the policy?", with a pinned judge model and the calibration Tuesday's **DeepEval** lesson required.
- **Human annotations** from reviewers, which can be used to calibrate the judge.

Once annotations exist, filters can use them (Phoenix's trace filters can check annotations, such as `any(annotation.label == 'incorrect' for annotation in trace_annotations)`), so "show me every trace a reviewer marked incorrect this week" is one expression.

### 10. Phoenix and the monitoring view

Phoenix shows latency, token counts, costs (when model prices are configured) and errors for a project, which covers much of Project 3's OBS-2 monitoring view. For rates specific to your application, such as refusal rate and filter-block rate, you need attributes like `app.status` on the root span (which ShopHelp records) and either Phoenix's analytics or a small script over its exported spans, like `l07_monitor.py`. **Monitoring Dashboards**, next, looks at how to present those numbers so people act on them.

### 11. Self-hosting safely

Running Phoenix yourself keeps data in-house, and makes you responsible for it. A checklist for a team instance:

| Area | What to do |
|------|------------|
| **Storage** | Use PostgreSQL rather than the default SQLite for a shared instance; back it up |
| **Access** | Turn on authentication; don't expose ports 6006 or 4317 to the internet; use TLS between services |
| **Retention** | Set how long traces are kept; delete old data regularly |
| **Redaction** | Redact before spans leave the application; scan stored spans (OBS-6) |
| **Versions** | Pin the image tag; upgrade deliberately; read release notes (database migrations run at start-up) |
| **Separation** | Separate projects (or instances) for production and test data, so test traffic doesn't pollute production metrics |
| **Ownership** | Name an owner; a shared tool nobody owns degrades quickly |

Tuesday's pipeline lessons apply directly: pin versions, keep secrets out of configuration files, and test the setup (Section 5's tests) after every upgrade.

### 12. Common mistakes and how to spot them

- **Treating ELv2 as "do anything" open source.** Self-hosting is free; offering it as a hosted service to others isn't allowed.
- **Running `latest`.** Pin the image and package versions.
- **SQLite for a shared, long-running instance.** Use PostgreSQL and backups.
- **Redaction only in your own spans.** Auto-instrumented model spans may still record full prompts; configure them too.
- **Queries on attributes nobody guarantees.** Test that required attributes are present (OBS-1).
- **Production traces straight into the golden set.** Review and write references first.
- **Mixing test and production traces** in one project. Separate them.
- **Experiments that change two things at once.** Keep the dataset and evaluators fixed and vary one version, or the comparison tells you nothing.
- **Investigations that leave no trace.** Annotate the traces you examined and link the defect, so the next person starts from your conclusion instead of repeating the work.

## Practice Exercises

**Exercise 1: Write the expressions (easy).** Write Phoenix filter expressions for: (a) LLM spans slower than 2 seconds, (b) errored LLM spans, (c) root spans whose input mentions "Black Friday". Then add the matching lambdas to `l08_span_query.py`'s `QUERIES` and run them.

*Hint:* root spans have `parent_id` `None`; Phoenix can write this as `parent_span is None`.

**Exercise 2: Fix DEF-OBS-01 (easy).** In a copy of `prod_sim.py`, add `"gen_ai.provider.name": "shop-llm-provider"` to the model-call span's attributes (it draws no random number, so every other value stays the same), rerun it and `test_l08_trace_attributes.py`. What does pytest report for the `xfail` test now, and what must you change?

**Exercise 3: A session view (medium).** Add a `session.id` (for example, user ID plus date) to root spans in a copy of `prod_sim.py`, rerun the simulation, and write a query that lists every session with more than two requests and at least one non-`ok` status. What would you look for when reading those sessions?

**Exercise 4: Reference answers, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool the store policy and `datasets/filtered_from_prod.jsonl` (Section 6):

   ```text
   For each candidate question, propose a golden item in this JSON Lines format (id, question,
   category, expected_facts, should_refuse, expected_message), using only the store policy.
   If the policy doesn't answer it, use the defined message "I can't find that in the store
   policy." Explain each choice in one line.
   ```
2. **Review:** check every expected fact against the policy, check no proposal duplicates an existing golden item (G-04 already covers "How fast is express shipping?"), and reject any item that assumes a Black Friday rule.
3. **Run:** add the accepted items, record their replies for v2.0 as on Tuesday (`record_all.py`) and run `python l04_evaluate.py v2.0`.
4. **Record:** note which proposals you changed and why.

**Exercise 5: Project 3 Phoenix setup (harder).** Run Phoenix locally or in a container, instrument the Expense Policy Assistant and one agent-chain run with `phoenix.otel.register`, and capture at least five assistant traces and one chain trace (OBS-1). Write attribute tests like Section 5's for your spans, save three filter expressions that answer real questions, and document your self-hosting choices from Section 11.

## Knowledge Check

**1. How does Phoenix relate to OpenTelemetry, OpenInference and Arize AX?**

<details><summary>Answer</summary>

Phoenix receives OpenTelemetry traces, understands OpenInference attributes and span kinds best, and is the self-hostable sibling of Arize's managed AX platform; the same instrumentation works with both.
</details>

**2. What does Phoenix's Elastic License 2.0 allow, and what does it restrict?**

<details><summary>Answer</summary>

Free use and self-hosting on your own infrastructure, with no feature gates. It doesn't allow offering Phoenix to third parties as a hosted or managed service; it's source-available rather than OSI open source.
</details>

**3. What does `register(project_name=..., auto_instrument=True)` do?**

<details><summary>Answer</summary>

It creates and installs an OpenTelemetry tracer provider that sends spans to Phoenix (using the configured endpoint) under that project, and turns on installed OpenInference instrumentors so supported model calls are traced automatically.
</details>

**4. What is a Phoenix span filter, and give one example.**

<details><summary>Answer</summary>

A Python boolean expression Phoenix compiles to a database query, such as `status_code == 'ERROR' and span_kind == 'LLM'`.
</details>

**5. Why test trace attributes, and what did the tests find?**

<details><summary>Answer</summary>

Queries and dashboards can only use attributes that are present. The tests confirmed the required attributes except `gen_ai.provider.name`, which OBS-1 requires and is missing (DEF-OBS-01, tracked as strict xfail).
</details>

**6. Forty-five blocked spans became three candidate questions. What should happen to the new Black Friday one?**

<details><summary>Answer</summary>

A person who knows the policy writes or confirms its reference answer (probably the express rule, unchanged), then it joins the golden set. Production questions don't become golden items without review.
</details>

**7. Name four items on a self-hosting checklist for Phoenix.**

<details><summary>Answer</summary>

Any four of: PostgreSQL with backups, authentication on, ports not exposed publicly, TLS, retention settings, redaction before export, pinned versions, separate production and test projects, a named owner.
</details>

**8. What is a Phoenix experiment, and what did the snapshot experiment show?**

<details><summary>Answer</summary>

A run of one version over every example in a dataset, scored by evaluators and stored for comparison with other runs. Comparing the September and November snapshots on golden v2 showed exactly one flipped item (G-04, express), one new unsupported answer and longer answers (10.2 to 18.1 words on average), confirming the production investigation.
</details>

**9. Why does an experiment keep the dataset and evaluators fixed and change only one thing?**

<details><summary>Answer</summary>

So any difference in results can be attributed to the one change (here, the model snapshot). Changing the dataset or evaluators at the same time would make the comparison meaningless.
</details>

## Glossary

- **Arize Phoenix:** an AI observability and evaluation application that can be self-hosted.
- **Elastic License 2.0 (ELv2):** a source-available licence allowing self-hosting but not offering the software as a managed service.
- **Phoenix Cloud:** Phoenix hosted by Arize.
- **`phoenix serve`:** the command that starts a local Phoenix server.
- **`phoenix.otel.register`:** a helper that sets up OpenTelemetry to send spans to Phoenix.
- **Span kind:** an OpenInference category for a span (LLM, chain, tool, retriever, agent and others).
- **Span filter / trace filter:** a Python boolean expression selecting spans, or traces by their spans.
- **Annotation:** a label or score attached to a span or trace by an LLM, code or a person.
- **Dataset / experiment:** examples collected for evaluation, and a recorded run of a version over them.
- **Investigation:** following a signal from an alert through filters, traces and experiments to a cause and a decision.
- **Golden candidate:** a production question proposed for the golden set, pending review.

## Summary

- Phoenix is Arize's self-hostable AI observability tool on OpenTelemetry and OpenInference; ELv2 allows free self-hosting but not offering it as a service.
- Run it with `phoenix serve`, a pinned container image or Phoenix Cloud; send traces with `phoenix.otel.register`, redacting before export.
- Span and trace filters are Python boolean expressions; the same queries on ShopHelp's traces found 14 errored model calls, 52 slower than 1.5 s and 45 blocked outputs.
- Test traces against OBS-1: 8 checks passed, and a missing provider name was recorded as DEF-OBS-01.
- Blocked spans reduced to three express-shipping questions, two of them new to the golden set; production questions join the golden set only after review.
- An experiment comparing the two snapshots on the golden set found exactly one flipped item, G-04, confirming the production investigation in seconds.
- Self-host with PostgreSQL, authentication, retention, redaction, pinned versions, separate projects and an owner.

## Additional Resources

- [Arize Phoenix: Setup using phoenix.otel](https://arize.com/docs/phoenix/tracing/how-to-tracing/setup-tracing/setup-using-phoenix-otel): registering OpenTelemetry tracing with Phoenix.
- [Arize Phoenix: Filter expressions](https://arize.com/docs/phoenix/tracing/how-to-tracing/filter-expressions): the span, trace and session filter language.
- [Arize Phoenix: License](https://arize.com/docs/phoenix/self-hosting/license): what the Elastic License 2.0 allows for self-hosting.
