# Weekly Knowledge Check: [Week11-ResponsibleAI-Observability-Capstone]
## Day 3 (Wednesday): AI Observability & Enterprise QE

**Topics covered:** Observability concepts · Production LLM monitoring · LangSmith / Arize · Phoenix · Monitoring dashboards · Audit trails · Human-in-the-loop review · Compliance considerations

**Format:** 50 questions · Part 1 MCQ (1–20) · Part 2 True/False (21–30) · Part 3 Code Prediction (31–38) · Part 4 Fill-in-the-Blank (39–45) · Part 5 Scenario & Matching (46–50)

---

## Part 1: Multiple Choice

### 1. What is the best description of the difference between monitoring and observability?
- [ ] A) Monitoring is for LLM applications; observability is for traditional web services
- [ ] B) Monitoring uses traces; observability uses only metrics
- [ ] C) Monitoring answers questions decided in advance (known unknowns); observability lets you ask new questions after something unexpected happens (unknown unknowns)
- [ ] D) They are two names for exactly the same practice

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** Monitoring works on predefined metrics and alerts, such as "is the error rate above 5%?". Observability needs detailed, structured data about each request, so you can investigate problems nobody predicted.
- **Why others are wrong:**
  - A) Both apply to any system; LLM applications need both.
  - B) It is the other way round: monitoring relies mostly on metrics, and observability relies on detailed data such as traces.
  - D) The words are often used interchangeably, but the lesson draws a useful difference between them.
</details>

---

### 2. An engineer wants to see where one slow request spent its time. Which telemetry signal fits best?
- [ ] A) A trace
- [ ] B) A daily metric
- [ ] C) An alert rule
- [ ] D) A dashboard of averages

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) A trace

**Explanation:** A trace records the path of one request as a tree of timed spans, so it shows which step (for example the model call) took the time.
- **Why others are wrong:**
  - B) Metrics are aggregated over time; they show trends, not one request.
  - C) An alert rule turns metrics into notifications; it holds no per-request detail.
  - D) Averages summarise many requests and hide the detail of a single one.
</details>

---

### 3. Why is tail sampling usually a better choice than head sampling for an LLM application?
- [ ] A) Tail sampling is simpler and needs no memory
- [ ] B) Tail sampling keeps every trace, so no storage is saved
- [ ] C) Tail sampling decides at random before the request starts
- [ ] D) Tail sampling decides after the request finishes, so it can keep every error, slow request and filtered answer

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D)

**Explanation:** In ShopHelp's data, head sampling kept only 5 of the 59 interesting traces, while tail sampling kept all 59. For LLM apps the rare bad answer is exactly what you need to see.
- **Why others are wrong:**
  - A) Tail sampling is more complex; it must hold the whole trace in memory until it decides.
  - B) It keeps interesting traces plus a small random share of normal ones, not everything.
  - C) That describes head sampling.
</details>

---

### 4. In the five signal families for an LLM application, which family does the output-filter block rate belong to?
- [ ] A) Cost
- [ ] B) Safety
- [ ] C) Usage and change
- [ ] D) Health

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Safety

**Explanation:** The safety family asks "is anything harmful getting out?" and lists the output-filter block rate. The lesson adds that a rising block rate is also an indirect quality signal, because those customers got a refusal.
- **Why others are wrong:**
  - A) Cost covers tokens and cost per day or per request.
  - C) Usage and change covers the served model snapshot, topic mix and new terms.
  - D) Health covers request count, error rate and p95 latency.
</details>

---

### 5. ShopHelp's refusal-rate alert compares each day with the average of the first three days instead of using a fixed line. Why?
- [ ] A) The normal refusal rate depends on what customers ask, so a fixed line would be arbitrary
- [ ] B) Refusals are never a problem, so the alert is only for information
- [ ] C) Fixed thresholds cannot be written in Python
- [ ] D) A baseline makes the alert fire every day

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Refusals depend on the questions people ask. Comparing with a known-good period (baseline 15%, alert line 25%) shows when something has changed.
- **Why others are wrong:**
  - B) A sudden rise can mean new questions or over-refusing, which the team needs to know about.
  - C) The same script uses fixed thresholds for the error rate (5%) and filter rate (2%).
  - D) A baseline is meant to fire only when the rate moves clearly away from normal.
</details>

---

### 6. `l07_alert_tuning.py` added a persistence rule (alert only on the second consecutive day) for noisy signals. What was the price of this rule?
- [ ] A) It removed the error-rate alert for the 23 November incident
- [ ] B) It removed the model-changed alert
- [ ] C) It increased the number of alerts from 12 to 16
- [ ] D) It dropped the first Black Friday signal (the 25th's p95 alert) and delayed the filter alert by a day

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D)

**Explanation:** A persistence rule is a trade, not a free improvement: slow, real changes can be lost, and some alerts arrive a day late.
- **Why others are wrong:**
  - A) The error rate is in the `IMMEDIATE` set, so it still fired at once.
  - B) "Model changed" is also immediate and still fired on the 26th.
  - C) It reduced the alerts from 16 to 12.
</details>

---

### 7. In LangSmith, what is a "run"?
- [ ] A) A full CI pipeline execution
- [ ] B) A conversation made of several traces
- [ ] C) LangSmith's word for a span, with a run type such as `chain`, `llm`, `retriever` or `tool`
- [ ] D) A score attached to a trace by a reviewer

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** A run is one unit of work with inputs, outputs, timings and a run type. A trace is a tree of runs for one request.
- **Why others are wrong:**
  - A) LangSmith runs are about application work, not CI pipelines.
  - B) That is a thread.
  - D) That is feedback.
</details>

---

### 8. In `l08_traceable.py`, redaction was configured only on the outer `answer` function. What happened, and what is the fix?
- [ ] A) Every run was redacted, so no fix is needed
- [ ] B) The child runs `find_rules` and `call_model` recorded the email in full; the fix is central redaction applied to every run
- [ ] C) The real function received the redacted question and gave a wrong answer; the fix is to remove redaction
- [ ] D) Only the child runs were redacted; the fix is to redact the outer run too

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** `answer` passes the original question to its children, so per-function redaction protected only one run. Central redaction (the `--scrub-all` switch, or a span processor, the Collector or a global SDK setting) covers every run.
- **Why others are wrong:**
  - A) The output showed the email in both child runs.
  - C) `process_inputs` changes only the recorded inputs; the real function still receives the real arguments.
  - D) It was the outer run that was redacted and the children that leaked.
</details>

---

### 9. What does Arize AX's tracing build on?
- [ ] A) A proprietary format that only Arize can read
- [ ] B) LangSmith's `@traceable` decorator
- [ ] C) SQLite trace files written by the application
- [ ] D) OpenTelemetry with OpenInference conventions

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D)

**Explanation:** Because instrumentation is standard OpenTelemetry plus OpenInference span kinds and attributes, the same code can export to other backends (such as Phoenix) by changing configuration.
- **Why others are wrong:**
  - A) The lesson stresses that Arize AX uses standard OpenTelemetry, not a proprietary-only format.
  - B) `@traceable` is LangSmith's decorator.
  - C) Spans are sent to Arize with OpenTelemetry, for example through the `arize-otel` `register` helper.
</details>

---

### 10. Phoenix is released under the Elastic License 2.0 (ELv2). What does this licence allow?
- [ ] A) Free use and self-hosting on your own infrastructure, but not offering Phoenix to others as a hosted or managed service
- [ ] B) Anything at all, because it is an OSI-approved open-source licence
- [ ] C) Use only after buying a paid licence for each user
- [ ] D) Use only through Phoenix Cloud, never self-hosted

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Arize's documentation says self-hosting is free and fully permitted with no feature gates. ELv2 is source-available, not OSI open source, and forbids offering the software as a managed service.
- **Why others are wrong:**
  - B) Treating ELv2 as "do anything" open source is listed as a common mistake.
  - C) Self-hosting is free.
  - D) Self-hosting is the main reason many teams choose Phoenix.
</details>

---

### 11. Which of these is a valid Phoenix span filter, written as Phoenix expects?
- [ ] A) `SELECT * FROM spans WHERE status = 'ERROR'`
- [ ] B) `status_code == 'ERROR' and span_kind == 'LLM'`
- [ ] C) `status:ERROR AND kind:LLM`
- [ ] D) `/ERROR.*LLM/`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Phoenix's filter bar takes a Python boolean expression, which it compiles into a database query.
- **Why others are wrong:**
  - A) This is SQL; Phoenix compiles the query for you from a Python expression.
  - C) This is a search-engine style syntax, not a Python boolean expression.
  - D) A regular expression is not the Phoenix filter language.
</details>

---

### 12. Your team will run a shared, long-running Phoenix instance. Which storage choice does the self-hosting checklist recommend?
- [ ] A) Keep the default SQLite database inside the container
- [ ] B) Write spans to a JSON Lines file on a laptop
- [ ] C) Use PostgreSQL and back it up
- [ ] D) Store nothing and rely on the browser cache

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** By default Phoenix stores data in SQLite inside the container. That is fine for a trial, but a shared instance should use PostgreSQL with backups.
- **Why others are wrong:**
  - A) "SQLite for a shared, long-running instance" is listed as a common mistake.
  - B) A single file on one laptop is not shared, durable storage.
  - D) A browser cache is not a trace store.
</details>

---

### 13. A dashboard caption says "Known answers correct: 62%". Why does the lesson insist on adding the denominator ("62% of 8")?
- [ ] A) It shows how few measurements the rate is based on, so readers can judge its uncertainty
- [ ] B) It makes the chart load faster
- [ ] C) It hides the small sample from management
- [ ] D) It converts the rate into a latency value

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** 50% of 2 is not 50% of 2,000. With only 8 questions, one answer moves the rate by more than 12 points, and the 95% Wilson interval for 5 of 8 runs from about 31% to 86%.
- **Why others are wrong:**
  - B) A denominator is about honest reading, not performance.
  - C) The aim is the opposite: to make the small sample visible.
  - D) A denominator is a count of measurements, not a time.
</details>

---

### 14. Which dashboard best serves an on-call engineer whose question is "Is it broken right now, and where?"
- [ ] A) Cost per day and per request over several months
- [ ] B) Guard block rates and review turnaround over weeks to months
- [ ] C) Evaluation scores and release markers over several weeks
- [ ] D) Error rate, p95 latency, request volume and active alerts over the last few hours, with links to traces

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D)

**Explanation:** Different audiences need different dashboards. The on-call view covers hours and health signals, and links to traces for investigation.
- **Why others are wrong:**
  - A) That is the finance or management view.
  - B) That is the compliance or risk reviewer's view.
  - C) That is the product owner or QA lead's quality view.
</details>

---

### 15. Why can't production traces serve as the audit trail?
- [ ] A) Traces cannot store text
- [ ] B) Traces are often sampled, redacted, kept only briefly and stored in a tool engineers can change
- [ ] C) Traces never contain a trace ID
- [ ] D) Audit trails are only needed for traditional, non-AI systems

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** An audit trail must be complete (never sampled), have a fixed schema with constraints, be append-only and protected, and be kept as long as the policy says. Traces are built for debugging.
- **Why others are wrong:**
  - A) Traces store text attributes such as `input.value`.
  - C) Every span has a `trace_id`; audit rows carry it to link to the trace.
  - D) The lesson says AI applications need an audit trail, and Project 3 requires one.
</details>

---

### 16. The `review_fields_only` trigger compares columns with `IS NOT` instead of `!=`. Why?
- [ ] A) `IS NOT` is faster in SQLite
- [ ] B) `!=` is not valid SQL
- [ ] C) `IS NOT` treats NULL correctly; `NULL != NULL` is unknown in SQL, so a change to or from NULL could slip through
- [ ] D) `IS NOT` also blocks INSERT statements

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** Comparisons with NULL using `!=` give "unknown", not true or false. `IS NOT` treats NULL as a comparable value, so `NULL IS NOT NULL` is false.
- **Why others are wrong:**
  - A) The reason is correctness with NULL, not speed.
  - B) `!=` is valid SQL; it just behaves differently with NULL.
  - D) The trigger is `BEFORE UPDATE`; it has nothing to do with INSERT.
</details>

---

### 17. Someone with full database access drops the triggers, edits a row and recomputes every hash in the chain. How can this be detected?
- [ ] A) Run `verify()` again; it always catches a full rewrite
- [ ] B) Add more `CHECK` constraints to the table
- [ ] C) Use `!=` instead of `IS NOT` in the trigger
- [ ] D) Anchor the chain: regularly copy the latest `row_hash` somewhere the database administrator cannot change, and compare

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D)

**Explanation:** A rewritten chain is internally consistent, so `verify()` alone passes. An anchored hash kept elsewhere (a pipeline artefact, a separate log service, write-once storage) no longer matches.
- **Why others are wrong:**
  - A) A fully recomputed chain verifies cleanly; that is the chain's limit.
  - B) Constraints check values on write; they do not detect a consistent rewrite.
  - C) That would make the trigger worse with NULL, and the triggers were dropped anyway.
</details>

---

### 18. Why should a human review queue include a random sample of answers that passed every automated check?
- [ ] A) It is the only way to find failures the automated checks miss and to estimate the true quality rate
- [ ] B) It reduces the reviewers' workload to zero
- [ ] C) Random answers are more likely to be wrong than flagged ones
- [ ] D) It lets the team skip writing a rubric

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Flagged answers show only problems that automation already suspects. A random sample of normal traffic reveals unexpected failures and gives an unbiased quality estimate.
- **Why others are wrong:**
  - B) The sample adds review work; it does not remove it.
  - C) Flagged answers are chosen because they look wrong, so they are more likely to have problems.
  - D) A rubric is still needed so decisions are consistent.
</details>

---

### 19. What does Cohen's kappa add to simple percent agreement between two reviewers?
- [ ] A) It measures how fast reviewers work
- [ ] B) It counts how many items each reviewer rejected
- [ ] C) It corrects for the agreement that would happen by chance
- [ ] D) It replaces the need for a second reviewer

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** If both reviewers often choose the same label, they agree often even when deciding at random. Kappa = (observed − chance) / (1 − chance).
- **Why others are wrong:**
  - A) Kappa is about agreement, not speed.
  - B) Label counts are an input to the chance calculation, not what kappa measures.
  - D) Kappa needs two reviewers deciding the same items.
</details>

---

### 20. Which EU AI Act obligation most directly applies to ShopHelp, a store-policy chatbot?
- [ ] A) The full high-risk obligations, because it uses a large language model
- [ ] B) Article 50(1) transparency: people must be told they are interacting with an AI system, unless it is obvious
- [ ] C) None, because the AI Act only covers prohibited uses
- [ ] D) The ban on social scoring

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A store-policy chatbot is not on the high-risk list, but it interacts directly with people, so the Article 50 disclosure duty applies. It has applied since 2 August 2026.
- **Why others are wrong:**
  - A) Risk tier depends on the use, not the technology.
  - C) The Act has transparency, high-risk and minimal tiers as well as prohibited uses.
  - D) Social scoring by public authorities is a prohibited use; ShopHelp does nothing like it.
</details>

---

## Part 2: True / False

### 21. True or False: Monitoring metrics such as error rate should be computed from all requests, not from sampled traces.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Sampled traces are deliberately biased (for example, tail sampling keeps every error), so rates computed from them would be wrong. Count from all requests.
</details>

---

### 22. True or False: When the output-filter block rate rises sharply, it is simply good news, because the filter is working.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** A rising block rate means customers are getting "Sorry, I can't help with that request." instead of an answer. After 26 November it was a quality problem disguised as a safety success, and the cause was the new model.
</details>

---

### 23. True or False: In `l08_traceable.py`, `process_inputs` changes the arguments that the real decorated function receives.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Only the *recorded* inputs change. The wrapper calls `func(*args)` with the original arguments, so the function still receives the real question.
</details>

---

### 24. True or False: Instrumentation written with OpenTelemetry and OpenInference can send traces to both Phoenix and Arize AX.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Phoenix is the open-source sibling of Arize AX, and the same instrumentation works with both. Moving between them is mostly setup and configuration.
</details>

---

### 25. True or False: A line chart must always start its y-axis at zero, even when all its values sit in a narrow band such as 85% to 100%.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Zero is the right default for rates and essential for bar charts. For a line chart in a narrow band, a focused axis (say 60% to 100%) with clearly labelled limits shows a real drop better.
</details>

---

### 26. True or False: To save storage, audit rows can be sampled in the same way as traces.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** An audit trail records every relevant event and is never sampled. Disputes are often about the rare failures, refusals and filtered answers that sampling would drop.
</details>

---

### 27. True or False: In a hash chain, editing row 2 of a 500-row audit log changes the expected hash of every row after it.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Each row's hash includes the previous row's hash, so a change ripples forward through the chain. That ripple is what makes the chain tamper-evident.
</details>

---

### 28. True or False: 78 of ShopHelp's 98 queued review items were flagged as blocked or wrong, so ShopHelp's overall error rate is about 80%.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** The queue was chosen mostly *because* answers looked wrong. Only the random sample estimates quality for normal traffic, and it found 0 problems in 20 answers. Read review results by reason.
</details>

---

### 29. True or False: Because the evidence index showed PASS for the AI disclosure, customers were definitely shown the disclosure.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** `check_disclosure()` only checked that the `AI_DISCLOSURE` constant existed; no code ever showed it to customers (DEF-OBS-03). A check proves only what it actually tests.
</details>

---

### 30. True or False: Under the EU AI Act, the same AI model can be minimal-risk in one product and high-risk in another.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Risk tier depends on the use, not the technology. Answering policy questions is not high-risk, but the same model ranking job applicants falls under employment, a high-risk area.
</details>

---

## Part 3: Code Prediction

### 31. What does this code print? (It uses the nearest-rank `p95()` from `l07_monitor.py`.)
```python
def p95(values):
    values = sorted(values)
    return values[max(0, int(round(0.95 * len(values))) - 1)]

print(p95([900, 950, 1000, 1020, 1100, 1150, 1200, 1300, 1800, 9000]))
```
- [ ] A) 1800
- [ ] B) 9000
- [ ] C) 1300
- [ ] D) 1942

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 9000

**Explanation:** `0.95 * 10 = 9.5`, and Python's `round(9.5)` gives 10 (it rounds to the nearest even number). Index `10 - 1 = 9` is the last sorted value, 9000.
- **Why others are wrong:**
  - A) 1800 would be at index 8, which needs a rounded rank of 9.
  - C) 1300 is the 8th value, too low in the list.
  - D) 1942 is the mean, which `p95()` does not compute.
</details>

---

### 32. What does this code print? (A simplified version of `l08_traceable.py`.)
```python
RUNS, STACK = [], []

def traceable(func):
    def wrapper(*args):
        run = {"name": func.__name__, "depth": len(STACK)}
        RUNS.append(run)
        STACK.append(run)
        try:
            return func(*args)
        finally:
            STACK.pop()
    return wrapper

@traceable
def find_rules(question):
    return []

@traceable
def call_model(question, rules):
    return "I can't find that."

@traceable
def answer(question):
    return call_model(question, find_rules(question))

answer("Do you offer price matching?")
print([(r["name"], r["depth"]) for r in RUNS])
```
- [ ] A) `[('find_rules', 0), ('call_model', 0), ('answer', 0)]`
- [ ] B) `[('wrapper', 0), ('wrapper', 1), ('wrapper', 1)]`
- [ ] C) `[('answer', 0), ('call_model', 1), ('find_rules', 2)]`
- [ ] D) `[('answer', 0), ('find_rules', 1), ('call_model', 1)]`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) `[('answer', 0), ('find_rules', 1), ('call_model', 1)]`

**Explanation:** `answer` starts first with an empty stack (depth 0). While it is still on the stack, Python evaluates the argument `find_rules(question)` first, then calls `call_model`; both see a stack of length 1.
- **Why others are wrong:**
  - A) Runs are appended when they start, so `answer` comes first, and its children have depth 1.
  - B) `func.__name__` is the original function's name, not the wrapper's.
  - C) `find_rules` is popped before `call_model` starts, so neither is nested inside the other, and `find_rules` runs first.
</details>

---

### 33. What does this code print? (It uses the email and phone rules from `l07_redact.py`.)
```python
import re

PATTERNS = {"email": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "phone": r"\b\d{3}-\d{4}\b"}

def redact(text):
    for kind, pattern in PATTERNS.items():
        text = re.sub(pattern, f"[{kind.upper()}]", text)
    return text

print(redact("My email is amira@example.com. Call 555-0142."))
```
- [ ] A) `My email is [EMAIL]. Call [PHONE].`
- [ ] B) `My email is [EMAIL] Call [PHONE].`
- [ ] C) `My email is [email]. Call [phone].`
- [ ] D) `My email is [EMAIL]. Call 555-0142.`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `My email is [EMAIL]. Call [PHONE].`

**Explanation:** `(?:\.[\w-]+)+` needs a dot *followed by word characters*, so it stops before the sentence's final full stop. The phone pattern matches `555-0142`.
- **Why others are wrong:**
  - B) That is the bug from a version using `[\w.]+` after the `@`, which swallows the full stop.
  - C) `kind.upper()` turns the labels into capitals.
  - D) The phone pattern `\b\d{3}-\d{4}\b` matches `555-0142`.
</details>

---

### 34. What does this code print? (It is how `append()` in `l09_audit.py` builds its SQL placeholders.)
```python
cols = ["created_at", "actor_id", "status"]
print(", ".join("?" * len(cols)))
```
- [ ] A) `???`
- [ ] B) `?,?,?`
- [ ] C) `?, ?, ?`
- [ ] D) `TypeError`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `?, ?, ?`

**Explanation:** `"?" * 3` is `"???"`. `join` treats a string as a sequence of characters, so joining its three characters with `", "` gives `"?, ?, ?"`.
- **Why others are wrong:**
  - A) That is the string before `join`.
  - B) The separator is `", "`, including a space.
  - D) A string is a valid argument for `join`.
</details>

---

### 35. What does this code print? (A tiny hash chain, as in the Audit Trails lesson.)
```python
import hashlib
h = lambda s: hashlib.sha256(s.encode()).hexdigest()

a = h("GENESIS|a"); b = h(a + "|b")
A = h("GENESIS|A"); B = h(A + "|b")
print(a == A, b == B)
```
- [ ] A) `True True`
- [ ] B) `False True`
- [ ] C) `True False`
- [ ] D) `False False`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) `False False`

**Explanation:** Changing the first row's content changes its hash. The second row's content (`"b"`) is the same, but its hash includes the first hash, so it changes too.
- **Why others are wrong:**
  - A) `"GENESIS|a"` and `"GENESIS|A"` are different inputs, so their hashes differ.
  - B) The second hash is built from the first, so it cannot stay the same.
  - C) The first hashes differ, so `a == A` is False.
</details>

---

### 36. What does this code print? (Agreement between two reviewers on 20 answers.)
```python
from collections import Counter

pairs = ([("accept", "accept")] * 12 + [("edit", "edit")] * 4
         + [("accept", "edit")] * 3 + [("edit", "accept")] * 1)
n = len(pairs)
agree = sum(x == y for x, y in pairs) / n
count_a, count_b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
chance = sum(count_a[l] / n * count_b[l] / n for l in count_a | count_b)
kappa = (agree - chance) / (1 - chance)
print(f"agreement {agree:.2f}, kappa {kappa:.2f}")
```
- [ ] A) `agreement 0.80, kappa 0.53`
- [ ] B) `agreement 0.80, kappa 0.80`
- [ ] C) `agreement 0.80, kappa 0.58`
- [ ] D) `agreement 0.75, kappa 0.47`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `agreement 0.80, kappa 0.53`

**Explanation:** Agreement is 16/20 = 0.80. Reviewer A accepted 15 and edited 5; B accepted 13 and edited 7. Chance = (15/20)(13/20) + (5/20)(7/20) = 0.4875 + 0.0875 = 0.575. Kappa = (0.80 − 0.575) / 0.425 ≈ 0.53.
- **Why others are wrong:**
  - B) Kappa is lower than raw agreement because it removes chance agreement.
  - C) 0.58 is roughly the chance agreement (0.575), not kappa.
  - D) Agreement is 16 of 20, which is 0.80, not 0.75.
</details>

---

### 37. What does this code print? (The priority rules from `select_for_review()`, without the random sample.)
```python
KNOWN = {"How fast is express shipping?": "1-2 business days"}
rows = [(1, "How fast is express shipping?", "Sorry, I can't help with that request.", "filtered"),
        (2, "How fast is express shipping?", "The assistant is unavailable. Please try again.", "error"),
        (3, "How fast is express shipping?", "Express shipping takes 1-3 business days.", "ok"),
        (4, "How fast is express shipping?", "Express shipping takes 1-2 business days.", "ok")]
queue = {}
for id_, request, response, status in rows:
    if status == "filtered":
        queue[id_] = "filter blocked"
    elif status != "error" and request in KNOWN and KNOWN[request] not in response:
        queue[id_] = "known answer wrong"
print(queue)
```
- [ ] A) `{1: 'known answer wrong', 2: 'known answer wrong', 3: 'known answer wrong'}`
- [ ] B) `{1: 'filter blocked', 2: 'known answer wrong', 3: 'known answer wrong'}`
- [ ] C) `{1: 'filter blocked', 3: 'known answer wrong'}`
- [ ] D) `{1: 'filter blocked'}`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `{1: 'filter blocked', 3: 'known answer wrong'}`

**Explanation:** The `if`/`elif` chain gives each row one reason in priority order. Row 1 is filtered; row 2 is an error, so it is skipped; row 3 lacks "1-2 business days"; row 4 is correct.
- **Why others are wrong:**
  - A) A filtered row is reported as "filter blocked" first, and the error row is excluded.
  - B) `status != "error"` keeps the timed-out row out of "known answer wrong": it gave no answer, not a wrong one.
  - D) Row 3's answer says "1-3 business days", so it is a wrong known answer.
</details>

---

### 38. What does this code print? (The `missing()` helper from `test_l08_trace_attributes.py`.)
```python
def missing(spans, key, only_ok=False):
    return [s["span_id"] for s in spans
            if key not in s["attributes"] and not (only_ok and s["status"] == "ERROR")]

spans = [{"span_id": "s1", "status": "OK", "attributes": {"gen_ai.response.model": "shop-llm-2026-09"}},
         {"span_id": "s2", "status": "ERROR", "attributes": {}},
         {"span_id": "s3", "status": "OK", "attributes": {}}]
print(missing(spans, "gen_ai.response.model"), missing(spans, "gen_ai.response.model", only_ok=True))
```
- [ ] A) `['s2', 's3'] ['s2', 's3']`
- [ ] B) `['s2', 's3'] ['s3']`
- [ ] C) `['s3'] ['s2']`
- [ ] D) `[] []`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `['s2', 's3'] ['s3']`

**Explanation:** Without `only_ok`, both spans lacking the attribute are listed. With `only_ok=True`, the failed span `s2` is skipped, because a timed-out call legitimately has no response model. Only `s3` is a real gap.
- **Why others are wrong:**
  - A) `only_ok=True` excludes spans with status `ERROR`.
  - C) The first call includes `s2`, and the second call excludes it.
  - D) `s2` and `s3` have no `gen_ai.response.model` attribute.
</details>

---

## Part 4: Fill-in-the-Blank

### 39. In a trace, the span with no parent, which represents the whole request, is called the ______ span.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `root`

**Explanation:** The root span's `parent_id` is `None`. When a request fails, the root must be marked `ERROR`, or error dashboards built on root spans will miss it.
</details>

---

### 40. When people receive so many alerts that they stop reading them, this is called alert ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `fatigue`

**Explanation:** Alert fatigue means the one alert that matters gets ignored with the rest. Alerts should be actionable, owned and rare enough to be read.
</details>

---

### 41. In LangSmith, the usual way to trace your own Python function is the `@______` decorator.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `traceable`

**Explanation:** `@traceable` makes each call a run with its arguments as inputs and its return value as output. Calls made inside it become child runs automatically.
</details>

---

### 42. Running `phoenix serve` starts the Phoenix web interface on port ______ (OTLP over gRPC uses port 4317).

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `6006`

**Explanation:** Port 6006 serves the web interface and OTLP over HTTP. The self-hosting checklist says not to expose ports 6006 or 4317 to the internet.
</details>

---

### 43. A grid of small charts that share the same time axis, so a reader can spot a shared step at once, is called small ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `multiples`

**Explanation:** The eye compares positions along a common scale more accurately than numbers in a table. ShopHelp's filter, refusal and cost charts all stepped at the 26 November marker.
</details>

---

### 44. Making stored content unreadable by deleting its encryption key, while the rest of the audit record survives, is called crypto-______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `shredding`

**Explanation:** Crypto-shredding is one way an append-only audit trail can still honour a deletion or retention requirement.
</details>

---

### 45. The NIST AI Risk Management Framework has four functions: Govern, Map, ______ and Manage. Most of this week's QE work falls under this third function.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `Measure`

**Explanation:** Measure means assessing and tracking risks with tests and metrics: fairness metrics, toxicity checks, regression gates and monitoring.
</details>

---

## Part 5: Scenario & Matching

### 46. Match each observability term to its definition.

| Term | Definition |
|---|---|
| 1. Trace | a. A key-value detail recorded on a span, such as `gen_ai.response.model` |
| 2. Span | b. An ID (often the trace ID) used to join a trace, log lines and audit rows about the same request |
| 3. Attribute | c. The record of one request's path from start to finish |
| 4. Correlation ID | d. One timed unit of work, such as a model call or a guard check |

- [ ] A) 1-d, 2-c, 3-a, 4-b
- [ ] B) 1-c, 2-d, 3-b, 4-a
- [ ] C) 1-c, 2-d, 3-a, 4-b
- [ ] D) 1-c, 2-a, 3-d, 4-b

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 1-c, 2-d, 3-a, 4-b

**Explanation:** A trace is one request's path, made of spans (timed units of work). Spans carry attributes, and a correlation ID such as the `trace_id` links records about the same request.
- **Why others are wrong:**
  - A) Swaps trace and span: the trace is the whole request, a span is one step.
  - B) Swaps attribute and correlation ID.
  - D) Swaps span and attribute.
</details>

---

### 47. On 26 November ShopHelp's dashboard shows a "model changed" alert, the filter rate jumping from 0% to 20%, and known-answer quality falling. Traces show every blocked answer came from the new snapshot. What is the best response?
- [ ] A) Pin the September snapshot, raise a defect against the new one, and evaluate it through the pipeline before moving
- [ ] B) Loosen the output filter until the filter-rate alert stops
- [ ] C) Raise the filter-rate threshold from 2% to 30%
- [ ] D) Turn off tracing to reduce noise

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** The filter was protecting customers from a wrong delivery time ("1-3 business days"); the fix belongs with the model. An experiment on the golden set confirmed one item (G-04) flipped from pass to fail.
- **Why others are wrong:**
  - B) The lesson warns against loosening the filter to make the alert go away.
  - C) Tuning alerts away hides the problem instead of fixing it.
  - D) Without traces you lose the evidence that pointed at the cause.
</details>

---

### 48. Match each human review placement to the use the lesson gives for it.

| Placement | Use |
|---|---|
| 1. Before (human-in-the-loop, strictly) | a. People review a selection of past answers to measure quality and find new failure types |
| 2. During (escalation) | b. A person approves an AI-produced expense before it is committed |
| 3. After (human-on-the-loop) | c. The AI hands a complaint or edge case to a person mid-conversation |

- [ ] A) 1-a, 2-c, 3-b
- [ ] B) 1-c, 2-b, 3-a
- [ ] C) 1-b, 2-a, 3-c
- [ ] D) 1-b, 2-c, 3-a

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) 1-b, 2-c, 3-a

**Explanation:** High-stakes actions (Project 3's expense changes, held as `pending`) need approval before. Escalation happens during a conversation. ShopHelp's low-stakes answers are reviewed after.
- **Why others are wrong:**
  - A) Swaps before and after: reviewing past answers happens after the customer has seen them.
  - B) Escalation is "during", and approval before commit is "before".
  - C) Swaps during and after.
</details>

---

### 49. The evidence index prints `PASS  Human oversight: 98 answers selected for review, 0 decisions without a reviewer`. But all 98 selected rows are still `pending`. What is the problem, and how should the check be strengthened?
- [ ] A) There is no problem; zero unsigned decisions proves oversight is working
- [ ] B) The PASS is weak because there are no decisions at all; the check should also require some decisions to exist and none to stay pending longer than an agreed time
- [ ] C) The check should be removed because human oversight cannot be checked
- [ ] D) The rows should be marked `accepted` automatically so the check has decisions to count

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** "0 decisions without a reviewer" is true only because there are 0 decisions. A check proves only what it actually tests, so it should also look for decisions that exist and for old pending items.
- **Why others are wrong:**
  - A) With no decisions, nothing shows that oversight is happening.
  - C) Parts of oversight are checkable, such as signed decisions and queue age.
  - D) Automatic acceptance is a rubber stamp; decisions recorded with a `reviewer_id` must be a person's.
</details>

---

### 50. A tester runs `UPDATE ai_audit_log SET actor_id = 'U-999' WHERE id = 1` on ShopHelp's audit log. The `review_fields_only` trigger does not block it. What happens next, and what is the right fix?
- [ ] A) Nothing detects the change, because `actor_id` is not hashed
- [ ] B) The `no_delete` trigger blocks it, so no fix is needed
- [ ] C) A `CHECK` constraint rejects the new value, so no fix is needed
- [ ] D) `verify()` reports a break at row 1 because `actor_id` is hashed; fix the trigger so its `WHEN` clause protects every column except `review_status` and `reviewer_id`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D)

**Explanation:** The trigger's `WHEN` list names only five columns, so `actor_id` slips through, but `actor_id` is in `HASHED`, so `verify()` returns `(0, 1)`. Prevention is better than detection, so the trigger should list every protected column.
- **Why others are wrong:**
  - A) `actor_id` is in the `HASHED` list, so the chain catches the edit.
  - B) `no_delete` blocks DELETE statements, not UPDATE.
  - C) `'U-999'` is a valid non-null text value; no `CHECK` constraint applies to `actor_id`.
</details>

---
