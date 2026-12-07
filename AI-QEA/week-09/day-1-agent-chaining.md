# Week 9 · Day 1 — Agent Chaining

> - **Module:** Agentic Quality Engineering
> - **Builds on:** W8 D4–D5 (agent anatomy, IO contracts, validation, the test case designer agent) · W2 (CSV/JSON files, exceptions) · W3 (Jira issues)
> - **Sets up:** W9 D2 (a chain of test design agents) · W9 D3 (API testing agents) · W9 D4 (running chains in CI/CD)
> - **Deferred to:** W9 D4 (pipeline-level error handling in CI) · W10 (evaluating output quality)

---

## Learning objectives

By the end of this reading you will be able to:

1. Ingest requirements and data from real sources and normalize them into an agent's input contract.
2. Build a sequential chain where each agent's output feeds the next agent.
3. Build a conditional chain that routes work based on an agent's output.
4. Pass structured output safely between agents using contracts at every handoff.
5. Classify agent errors and handle each type correctly.
6. Apply retry strategies: exponential backoff, jitter, and retry-with-feedback.
7. Validate a whole chain, not just its individual agents.

---

## Overview

Last week you built one agent that does one job well. Real QA work is a sequence of jobs: understand the requirement, design tests, create data, write automation. **Agent chaining** connects single-purpose agents so the output of one becomes the input of the next.

```mermaid
flowchart LR
    S[(Jira export<br/>CSV)] --> I[Ingest &<br/>normalize]
    I --> A[Requirements<br/>analysis agent]
    A -->|testable| B[Test case<br/>designer agent]
    A -->|needs clarification| H[Stop: send questions<br/>to product owner]
    B -->|open questions| R1[Needs review]
    B --> R[Ready: validated<br/>test package]
```

Each box is an agent like the one you built on Friday: instructions, template, contracts, and validation. **Both agents are provided today.** Today's skill is the **connective tissue** around them: ingestion, routing, handoffs, errors, retries, and checks on the whole chain.

You work in **`week-09/starter/day-1`**. It contains the agents, five shop stories exported from Jira, and a runner, `day1.py`, with one command for each "Run it" checkpoint. The **nine files you write** are already there, each holding a single `TODO` line. For each step, open the file the step names and **replace everything in it** with the code from the step's collapsible block (click ▶ to open it).

```text
day-1/
├── data/jira_export.csv            provided   five shop stories: the chain's input
├── agents/
│   ├── requirements_analysis/      provided   agent 1: reports problems in a story
│   └── test_case_designer/         provided   agent 2: your Week 8 agent (+ source_id, ui/api layer)
├── chain/
│   ├── ingest.py                   step 3     YOU WRITE: CSV → input contract
│   ├── sequential.py               step 4     YOU WRITE: run steps in order
│   ├── router.py                   step 5     YOU WRITE: choose the route from an enum field
│   ├── handoff.py                  step 6     YOU WRITE: check data against the next contract
│   ├── batch.py                    step 7     YOU WRITE: one bad story doesn't stop the batch
│   ├── retry.py                    step 8     YOU WRITE: backoff and retry-with-feedback
│   ├── agents.py                   step 9     YOU WRITE: real agents + handoff + retry
│   └── invariants.py               step 10    YOU WRITE: rules for the whole chain
├── tests/test_chain.py             step 11    YOU WRITE: chain tests with a fake per agent
├── day1.py                         provided   python day1.py <command>: the checkpoints
└── check_progress.py               provided   shows which steps you have finished
```

The finished folder is [`starter/solutions/day-1/`](starter/solutions/day-1/). Every file there is identical to the code on this page.

---

## Why it matters

- **Small agents are easier to get right.** One agent doing "analyze, design, and generate data" fails in confusing ways. Three focused agents fail in clear, fixable ways.
- **Errors compound.** If Agent A is right 90% of the time and Agent B is right 90% of the time, a two-step chain with no checks is fully right only about 81% of the time. Validating at each handoff stops bad data from spreading.
- **It mirrors how QA teams work.** Analysis, design, and data are separate activities with separate reviews today. Chains keep that separation.

---

## Get ready

**Step 1 · Copy the starter** (once for the whole week; see the [starter README](starter/README.md)). In PowerShell, from the course folder:

```powershell
mkdir $HOME\qa-course -Force                                  # a folder for your work (fine if it exists)
Copy-Item -Recurse week-09\starter $HOME\qa-course\week-09   # copy the starter there: once only
cd $HOME\qa-course\week-09\day-1                              # go to Monday's folder
```

**Step 2 · Check your progress.** With your virtual environment active, from inside `day-1`:

```text
python check_progress.py
```

It lists your nine steps and names the next one. Run it after each step.

**How to run things today.** Every `day1.py` command that calls an agent has two modes:

| Command | Model | Use it for |
|---|---|---|
| `python day1.py <command> --fake` | The scripted fake model in `shared/fake_llm.py` | Seeing the plumbing work in seconds, with the same output every time |
| `python day1.py <command>` | Claude Code (`claude -p`), one call per agent step | The real thing: results vary between runs |

The fake is a scripted test double: it flags vague words such as "fast", and it asks a question when a criterion mentions an error without the exact message. That is enough to send stories down every route today. **The point of the week is the live run**: after each fake run, run the same command without `--fake` and compare.

---

## 1. Requirement and data ingestion

A chain is only as good as its first input. **Ingestion** means reading requirements from wherever they live and converting them into the first agent's input contract.

Common sources:

| Source | Typical format | Watch out for |
|---|---|---|
| Jira / issue tracker export | CSV or JSON | Multi-line fields, HTML markup, empty criteria |
| Requirement documents | Markdown, Word, PDF | Long text that exceeds the context window; split by section |
| API specifications | OpenAPI (YAML/JSON) | Very large files; send only the relevant endpoint |
| Existing test suites | Python files, CSV test tables | Duplicates of what already exists |

Today's input is a Jira export of five shop stories. Notice SHOP-21: it has no acceptance criteria.

<details>
<summary><b>Provided</b> · <code>data/jira_export.csv</code> · already in your starter: open it and read</summary>

```text
Issue key,Summary,Acceptance Criteria
SHOP-12,"As a shopper, I want to apply a discount code at checkout.","- A valid discount code reduces the order total
- An expired code shows the message ""This code has expired"""
SHOP-9,"As a user, I want fast search so I can find products easily.","- Search returns relevant results
- Search handles errors"
SHOP-15,"As a shopper, I want to change the quantity of an item in my cart.","- The quantity field accepts whole numbers from 1 to 99
- A quantity outside 1 to 99 shows an error and keeps the previous quantity"
SHOP-21,"As a user, I want to export my order history.",
SHOP-7,"As a registered shopper, I want to log in with my email and password.","- A correct email and password opens the account page
- A wrong password shows ""Incorrect email or password"" and stays on the login page"
```

</details>

**Step 3 · Write `chain/ingest.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `data/jira_export.csv` · *Used by:* `day1.py`, `chain/agents.py` (via `day1.py run`), `tests/test_chain.py`

<details>
<summary><b>Step 3</b> · <code>chain/ingest.py</code> · complete file to paste</summary>

```python
"""Section 1: read a Jira CSV export and normalize it into the agents' input contract."""
import csv


def load_stories(csv_path: str) -> list[dict]:
    """One dict per issue: {"source_id", "story", "criteria"}, the agents' input contract."""
    with open(csv_path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    stories = []
    for row in rows:
        # One criterion per line; drop the "- " bullets and empty lines
        criteria = [line.strip(" -") for line in (row["Acceptance Criteria"] or "").splitlines()
                    if line.strip(" -")]
        stories.append({
            "source_id": row["Issue key"].strip(),   # keep the link back to Jira
            "story": row["Summary"].strip(),
            "criteria": criteria,
        })
    return stories
```

</details>

**What it does**

- Reads the Jira export (a CSV file) and turns each row into one story in the shape the agents expect: `source_id`, `story`, `criteria`.
- Splits the acceptance criteria into a list, one per line, and removes bullets and empty lines.
- Keeps every story, even one with no criteria: rejecting bad input is the handoff check's job (section 4).

**Key lines**

- `csv.DictReader(file)`: reads each row as a dictionary, using the header row as names (`row["Issue key"]`).
- `line.strip(" -") for line in (row["Acceptance Criteria"] or "").splitlines()`: one criterion per line, without "- "; the `if` at the end drops empty lines.
- `"source_id": row["Issue key"].strip()`: keeps the Jira ID, so every test can be traced back to its story.

**Run it:**

```text
$ python day1.py stories
SHOP-12  2 criteria   As a shopper, I want to apply a discount code at checkout.
SHOP-9   2 criteria   As a user, I want fast search so I can find products easily.
SHOP-15  2 criteria   As a shopper, I want to change the quantity of an item in my cart.
SHOP-21  0 criteria   As a user, I want to export my order history.
SHOP-7   2 criteria   As a registered shopper, I want to log in with my email and password.
```

**Ingestion rules**

- **Keep a source ID** (`SHOP-12`) on every record. It is how you trace a generated test back to its requirement.
- **Validate after normalizing.** Check each record against the input schema, and reject empty criteria *before* any model call (section 4).
- **Send only what is needed.** A 40-page spec in one prompt is slow, costly, and less accurate. Split it by section or story.

---

## 2. Sequential agent chains

A **sequential chain** runs steps in a fixed order. Each step receives the previous step's validated output.

**Step 4 · Write `chain/sequential.py`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `day1.py sequence`, `tests/test_chain.py`

<details>
<summary><b>Step 4</b> · <code>chain/sequential.py</code> · complete file to paste</summary>

```python
"""Section 2: a sequential chain. Each step gets the previous step's output."""


def run_chain(data: dict, steps: list) -> dict:
    for step in steps:
        data = step(data)   # each step validates its own input and output, and raises on failure
    return data
```

</details>

**What it does**

- Runs a list of steps one after another, like an assembly line.
- Each step receives what the previous step returned, and adds its own result.

**Key lines**

- `for step in steps:`: runs the steps in order.
- `data = step(data)`: the output of one step becomes the input of the next.

`day1.py sequence` chains the two agents on SHOP-12. Each step adds its output to a growing *package*: step 1 adds the analysis, step 2 adds the test cases.

**Run it:**

```text
$ python day1.py sequence --fake
  step 1: requirements analysis
  step 2: test case design
package keys: ['story', 'analysis', 'test_cases']
analysis status: testable, test cases: 4
```

Live: `python day1.py sequence` makes 2 Claude Code calls.

This only works if each step's **output contract matches the next step's input contract** (section 4). Tomorrow you will chain three new agents this way: enhance requirements → design test cases → generate a Playwright script.

Because every agent validates its input and output and raises on failure, the chain **stops at the first broken step** and never passes bad data forward.

**When to use:** the steps always happen in the same order, and each step needs the previous result.

**Design tip:** keep the chain short. Three to five agents is plenty. Long chains are slow and harder to debug.

---

## 3. Conditional agent chains

A **conditional chain** chooses the next step based on an agent's output. The decision is made by **your code**, using a field from the validated output, not by asking the model "what should I do next?"

**Step 5 · Write `chain/router.py`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `chain/batch.py`, `day1.py route`, `tests/test_chain.py`

<details>
<summary><b>Step 5</b> · <code>chain/router.py</code> · complete file to paste</summary>

```python
"""Section 3: a conditional chain. Code, not the model, decides the next step."""


def process_story(story: dict, analyze, design) -> dict:
    """Run one story through analysis, then (only if it is testable) test design.

    analyze and design are agent functions, passed in as parameters: the real
    agents in a live run, fakes in tests. Each takes a story and returns
    validated output.
    """
    analysis = analyze(story)

    if analysis["status"] == "needs_clarification":
        # Route to a human instead of generating tests from a vague story
        return {"source_id": story["source_id"], "status": "blocked",
                "questions": analysis["open_questions"]}

    test_cases = design(story)
    result = {"source_id": story["source_id"], "status": "ready", **test_cases}

    if test_cases["open_questions"]:
        # Tests were produced, but the designer flagged doubts: a human checks them
        result["status"] = "needs_review"
    return result
```

</details>

**What it does**

- Sends one story through analysis and decides what happens next: stop, continue, or continue and ask a person to check.
- The decision is made by code, from the analysis agent's `status` field, never by the model choosing a path.
- Returns one result per story: `blocked`, `ready` or `needs_review`.

**Key lines**

- `if analysis["status"] == "needs_clarification":`: a vague story is stopped and its questions go to a human.
- `test_cases = design(story)`: only testable stories reach the test designer.
- `if test_cases["open_questions"]:`: tests were made but the designer has doubts, so the status becomes `needs_review`.

`analyze` and `design` are **parameters**, just like `llm` was in Week 8. The real chain passes the real agents. A test passes fakes, so it can check the routing without a model.

**Run it:** three stories, three routes.

```text
$ python day1.py route --fake
ready         SHOP-12  4 test cases
blocked       SHOP-9   questions: ["What does 'fast' mean, as a number or a rule?", "What does 'easily' mean, as a number or a rule?", "What does 'relevant' mean, as a number or a rule?"]
needs_review  SHOP-15  4 test cases, questions: ['What exact message should appear for: A quantity outside 1 to 99 shows an error and keeps the previous quantity?']
```

Live: `python day1.py route` makes 5 Claude Code calls. Does the real model also block SHOP-9? Does it have doubts about SHOP-15?

Common routing decisions in QA chains:

| Condition (from validated output) | Route |
|---|---|
| Requirement is ambiguous | Stop and send questions to a human |
| Story touches an API | Add the API testing agent (Day 3) |
| Story touches the UI | Add the Playwright script agent (Day 2) |
| Risk is `high` | Add a mandatory human review step |

Putting the routing field in the output **schema** (`"status": {"enum": ["testable", "needs_clarification"]}`) guarantees the branch condition is always one of the values your code expects.

---

## 4. Passing structured output between agents

The handoff between two agents is a contract boundary. **Agent A's output contract must satisfy Agent B's input contract.**

```text
Agent A output.schema.json  ──must be compatible with──▶  Agent B input.schema.json
```

Three practices keep handoffs reliable:

1. **Validate at the boundary.** Even though A validated its own output, check it against B's input contract. This catches *schema drift*, where someone changes A's schema without updating B.
2. **Use an envelope.** Wrap the payload with metadata that travels through the whole chain, so any output can be traced back to its requirement and to the prompt version that produced it.
3. **Pass data, not prose.** Never pass a model's raw text to the next agent. Parse it, validate it, and pass the structured object. Prose handoffs make the next agent re-interpret, and errors pile up.

**Step 6 · Write `chain/handoff.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `jsonschema` · *Used by:* `chain/agents.py`, `day1.py handoff`, `tests/test_chain.py`

<details>
<summary><b>Step 6</b> · <code>chain/handoff.py</code> · complete file to paste</summary>

```python
"""Section 4: check data against the next agent's input contract before handing it over."""
from jsonschema import Draft202012Validator


def handoff(data: dict, next_input_schema: dict) -> dict:
    """Return data unchanged if it fits the next agent's input contract, else raise ValueError."""
    errors = [e.message for e in Draft202012Validator(next_input_schema).iter_errors(data)]
    if errors:
        raise ValueError(f"Handoff contract broken: {errors}")
    return data


def envelope(source_id: str, step: str, payload: dict, prompt_version: str = "v1") -> dict:
    """Wrap a step's output with metadata that travels through the whole chain."""
    return {"source_id": source_id, "step": step,
            "prompt_version": prompt_version, "payload": payload}
```

</details>

**What it does**

- Before data is passed to the next agent, checks it against that agent's input contract (its JSON Schema).
- Bad data is stopped at the boundary with a clear error, instead of producing a confusing failure later.
- `envelope` wraps a step's output with information that travels with it: the story ID, the step and the prompt version.

**Key lines**

- `Draft202012Validator(next_input_schema).iter_errors(data)`: lists every way the data breaks the contract.
- `raise ValueError(f"Handoff contract broken: {errors}")`: stops the handoff; the batch records the story as rejected.
- `return data`: if the data fits, it passes through unchanged.

**Run it:** every story against the analysis agent's input contract, then an envelope.

```text
$ python day1.py handoff
OK        SHOP-12
OK        SHOP-9
OK        SHOP-15
REJECTED  SHOP-21: Handoff contract broken: ['[] should be non-empty']
OK        SHOP-7

An envelope around SHOP-12's input:
{
  "source_id": "SHOP-12",
  "step": "requirements_analysis",
  "prompt_version": "v1",
  "payload": {
    "source_id": "SHOP-12",
    "story": "As a shopper, I want to apply a discount code at checkout.",
    "criteria": [
      "A valid discount code reduces the order total",
      "An expired code shows the message \"This code has expired\""
    ]
  }
}
```

SHOP-21 is rejected **before** any model call: no tokens spent, and a clear reason to send back to the product owner.

---

## 5. Error handling

Not all failures are equal. Classify them, because each type needs a different response:

| Error type | Example | Retry? | Response |
|---|---|---|---|
| **Input error** | Story has no acceptance criteria | No | Reject and report. Retrying will not help |
| **Transport error** (`LLMError`) | Timeout, rate limit (HTTP 429), 5xx | Yes | Back off and retry |
| **Contract error** (`AgentOutputError`) | Invalid JSON, missing field, bad enum | Yes, limited | Retry with feedback about what was wrong |
| **Business outcome** | `needs_clarification` | No | Not a failure. Route it (section 3) |
| **Bug in your code** | `KeyError` in a handoff | No | Let it crash. Fix the code |

**Step 7 · Write `chain/batch.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `chain/router.py`, `shared/agent_base.py` (`AgentOutputError`) · *Used by:* `day1.py batch`, `day1.py run`, `tests/test_chain.py`

<details>
<summary><b>Step 7</b> · <code>chain/batch.py</code> · complete file to paste</summary>

```python
"""Section 5: run many stories. One bad story is recorded, and the batch keeps going."""
from chain.router import process_story
from shared.agent_base import AgentOutputError


def process_batch(stories: list[dict], analyze, design) -> list[dict]:
    results = []
    for story in stories:
        try:
            results.append(process_story(story, analyze, design))
        except ValueError as err:                    # input / handoff problems: never retried
            results.append({"source_id": story["source_id"], "status": "rejected",
                            "reason": str(err)})
        except AgentOutputError as err:              # still invalid after retries
            results.append({"source_id": story["source_id"], "status": "failed",
                            "problems": err.problems})
    return results
```

</details>

**What it does**

- Runs many stories in one go. One bad story is recorded and the batch carries on with the rest.
- Sorts problems into classes: bad input is `rejected`; output still invalid after retries is `failed`.

**Key lines**

- `results.append(process_story(story, analyze, design))`: the normal path for each story, inside a `try`.
- `except ValueError`: an input or handoff problem; never retried, because retrying can't fix bad input.
- `except AgentOutputError`: the agent's reply stayed invalid after retries; its `problems` are kept for the report.

**Run it:** all five stories.

```text
$ python day1.py batch --fake
ready         SHOP-12  4 test cases
blocked       SHOP-9   questions: ["What does 'fast' mean, as a number or a rule?", "What does 'easily' mean, as a number or a rule?", "What does 'relevant' mean, as a number or a rule?"]
needs_review  SHOP-15  4 test cases, questions: ['What exact message should appear for: A quantity outside 1 to 99 shows an error and keeps the previous quantity?']
rejected      SHOP-21  Invalid input: ['criteria: [] should be non-empty']
ready         SHOP-7   4 test cases
```

Live: `python day1.py batch` makes 7 Claude Code calls (none for SHOP-21).

One bad story does not stop the whole batch: it is recorded with its reason, and the batch keeps going. **Never catch bare `Exception`** to hide bugs. Catch the specific types you know how to handle.

---

## 6. Retry strategies

**Exponential backoff** waits longer after each failure (1s, 2s, 4s...) so you do not hammer a struggling service. **Jitter** adds randomness so many clients do not retry at the same instant.

**Retry with feedback** is specific to LLM agents. When the output breaks the contract, send the validation errors back so the model can correct itself.

**Step 8 · Write `chain/retry.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `shared/llm.py` (`LLMError`), `shared/agent_base.py` (`AgentOutputError`) · *Used by:* `chain/agents.py`, `day1.py retry`, `tests/test_chain.py`

<details>
<summary><b>Step 8</b> · <code>chain/retry.py</code> · complete file to paste</summary>

```python
"""Section 6: retries. Back off on transport errors; send feedback on contract errors."""
import random
import time

from shared.agent_base import AgentOutputError
from shared.llm import LLMError


def call_with_retry(agent, data, max_attempts=3, base_delay=1.0):
    feedback = None
    for attempt in range(1, max_attempts + 1):
        try:
            return agent(data, feedback=feedback)
        except LLMError as err:                  # transport: wait, then retry
            if attempt == max_attempts:
                raise
            delay = base_delay * 2 ** (attempt - 1)
            wait = delay + random.uniform(0, delay)          # backoff + jitter
            print(f"  attempt {attempt}: model error ({err}); retrying in {wait:.1f}s")
            time.sleep(wait)
        except AgentOutputError as err:          # contract: retry with feedback
            if attempt == max_attempts:
                raise
            print(f"  attempt {attempt}: reply broke the contract; retrying with feedback")
            feedback = err.problems
```

</details>

**What it does**

- Calls an agent again when it fails, in two different ways depending on why it failed.
- If the model could not be reached (timeout, network), it waits longer each time and tries again.
- If the model answered but broke the contract, it tries again at once and tells the model what was wrong.

**Key lines**

- `except LLMError`: a transport error. `delay = base_delay * 2 ** (attempt - 1)` waits 1 s, then 2 s (backoff), plus `random.uniform(0, delay)` (jitter).
- `except AgentOutputError`: a contract error. `feedback = err.problems` sends the list of problems with the next attempt.
- `if attempt == max_attempts:` then `raise`: after the last attempt the error goes up to the batch.

Inside every agent, the feedback is appended to the prompt. This part is provided, in `shared/agent_base.py`:

```python
if feedback:
    prompt += ("\n\nYour previous reply was rejected for these reasons:\n- "
               + "\n- ".join(feedback)
               + "\nReturn a corrected reply that fixes every problem.")
```

**Run it:** a scripted agent that fails with a rate limit, then with a broken contract, then succeeds. No model is called.

```text
$ python day1.py retry
  attempt 1: model error (429 Too Many Requests); retrying in 0.8s
  attempt 2: reply broke the contract; retrying with feedback
  attempt 3: the agent received this feedback: ["status: 'maybe' is not one of ['testable', 'needs_clarification']"]
result after 3 attempts: {'status': 'testable', 'issues': [], 'open_questions': []}
```

The wait time is random: that is the jitter.

**Retry rules of thumb**

- **Cap attempts** (2–3). If three tries fail, the prompt or contract needs fixing, not more retries.
- **Never retry input errors.** The same bad input gives the same failure.
- **Log every attempt.** A story that only passes on attempt 3 is a warning sign about your prompt.
- Libraries such as `tenacity` provide backoff and jitter if you prefer not to write your own.

### Putting it together

Now wrap each real agent: first the handoff check against that agent's input contract, then the call with retries.

**Step 9 · Write `chain/agents.py`**: open the file and replace its TODO line with the code below.  
*Uses:* both agents, `chain/handoff.py`, `chain/retry.py` · *Used by:* `day1.py agents`, `day1.py run`

<details>
<summary><b>Step 9</b> · <code>chain/agents.py</code> · complete file to paste</summary>

```python
"""Section 6: the real agents, each wrapped with a handoff check and retries."""
from functools import partial

from agents.requirements_analysis import agent as analysis_agent
from agents.test_case_designer import agent as designer_agent
from chain.handoff import handoff
from chain.retry import call_with_retry


def make_agents(llm=None):
    """Return (analyze, design), ready for process_story() and process_batch().

    llm=None means the real model (Claude Code); pass fake_llm for offline runs.
    """
    def analyze(story: dict) -> dict:
        handoff(story, analysis_agent.SPEC["input_schema"])
        return call_with_retry(partial(analysis_agent.run, llm=llm), story)

    def design(story: dict) -> dict:
        handoff(story, designer_agent.SPEC["input_schema"])
        return call_with_retry(partial(designer_agent.run, llm=llm), story)

    return analyze, design
```

</details>

**What it does**

- Builds the two real agents the chain uses: analysis and test design.
- Wraps each one with the handoff check (section 4) and the retries (section 6).
- `llm` decides the model: `None` for the real one (Claude Code), the fake model for offline runs.

**Key lines**

- `handoff(story, analysis_agent.SPEC["input_schema"])`: check the input before any model call.
- `call_with_retry(partial(analysis_agent.run, llm=llm), story)`: run the agent, with retries.
- `return analyze, design`: two ready-to-use functions for `process_story` and `process_batch`.

`partial(analysis_agent.run, llm=llm)` makes a new function that calls `analysis_agent.run` with `llm` already filled in. That is the `agent(data, feedback=...)` shape `call_with_retry` expects.

**Run it:** the two real agents, now wrapped, on their own (Step 10's full run comes next):

```text
$ python day1.py agents --fake
analyze(SHOP-12)  status testable, 0 issues   (model calls so far: 1)
design(SHOP-12)   4 test cases, source_id SHOP-12   (model calls so far: 2)
analyze(SHOP-21)  REJECTED by the handoff check: Handoff contract broken: ['[] should be non-empty']   (model calls so far: 2)
```

SHOP-12 goes through both agents: one model call each. SHOP-21 (no acceptance criteria) is stopped by the handoff check, and the model call count stays at 2: a broken input never costs a model call. Live, `python day1.py agents` makes the same 2 Claude Code calls; if one fails, you'll see `call_with_retry` retry it.

---

## 7. Agent pipeline validation

Validating each agent is necessary but not enough. Also validate the **chain as a whole**.

**End-to-end invariants** are rules that must hold across the full chain: here, the package keeps its `source_id`, and every criterion has at least one test.

**Step 10 · Write `chain/invariants.py`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `day1.py run`, `tests/test_chain.py`

<details>
<summary><b>Step 10</b> · <code>chain/invariants.py</code> · complete file to paste</summary>

```python
"""Section 7: rules that must hold across the whole chain, not just inside one agent."""


def validate_package(source: dict, package: dict) -> list[str]:
    problems = []
    if package["source_id"] != source["source_id"]:
        problems.append("Lost traceability: source_id changed")
    covered = {tc["covers_criterion"] for tc in package["test_cases"]}
    for n in range(1, len(source["criteria"]) + 1):
        if n not in covered:
            problems.append(f"Criterion {n} from {source['source_id']} has no test")
    return problems
```

</details>

**What it does**

- Checks rules about the chain's final result as a whole, not about one agent's reply.
- Two rules: the story ID must not change on the way, and every acceptance criterion must have at least one test.

**Key lines**

- `if package["source_id"] != source["source_id"]`: traceability was lost somewhere in the chain.
- `covered = {tc["covers_criterion"] for tc in package["test_cases"]}`: the criteria that have tests.
- `if n not in covered`: names each criterion that has no test.

**Run the whole chain, offline first:**

```text
$ python day1.py run --fake
ready         SHOP-12  4 test cases
blocked       SHOP-9   questions: ["What does 'fast' mean, as a number or a rule?", "What does 'easily' mean, as a number or a rule?", "What does 'relevant' mean, as a number or a rule?"]
needs_review  SHOP-15  4 test cases, questions: ['What exact message should appear for: A quantity outside 1 to 99 shows an error and keeps the previous quantity?']
rejected      SHOP-21  Handoff contract broken: ['[] should be non-empty']
ready         SHOP-7   4 test cases

{'ready': 2, 'blocked': 1, 'needs_review': 1, 'rejected': 1} -> runs/20261206-175433-fake/results.json
```

Compare with `batch`: SHOP-21 is now rejected by your **handoff check** ("Handoff contract broken"), not by the agent itself. No invariant is broken. If one were, it would print `INVARIANT BROKEN: ...` under the story. The results are saved in `runs/<timestamp>-fake/results.json`.

**Then live, with Claude Code:**

```text
$ python day1.py run
```

That is 7 Claude Code calls, saved to `runs/<timestamp>-live/`. Compare the two folders: which stories did the real model route differently? *(The live run was **not run** for this lesson; it needs your Claude Code login.)* If it prints `MODEL ERROR`, Claude Code is not installed or not signed in: see [00-setup](../00-setup/README.md), or keep working with `--fake`.

**Chain tests with a fake per agent.** Each test passes its own small `analyze` and `design` functions, so it checks routing, handoffs, errors and retries without a model:

**Step 11 · Write `tests/test_chain.py`**: open the file and replace its TODO line with the code below.  
*Uses:* every `chain/` file · *Used by:* `pytest`

<details>
<summary><b>Step 11</b> · <code>tests/test_chain.py</code> · complete file to paste</summary>

```python
"""Section 7: test the chain with a fake for each agent. No model, no login, no network."""
import pytest

from chain import retry
from chain.batch import process_batch
from chain.handoff import handoff
from chain.ingest import load_stories
from chain.invariants import validate_package
from chain.retry import call_with_retry
from chain.router import process_story
from chain.sequential import run_chain
from shared.agent_base import AgentOutputError
from shared.llm import LLMError

STORY = {"source_id": "SHOP-12",
         "story": "As a shopper, I want to apply a discount code at checkout.",
         "criteria": ["A valid discount code reduces the order total",
                      'An expired code shows the message "This code has expired"']}
TESTABLE = {"status": "testable", "issues": [], "open_questions": []}


def design_ok(story):
    return {"source_id": story["source_id"], "test_cases": [], "open_questions": []}


def test_jira_csv_is_normalized():
    stories = load_stories("data/jira_export.csv")
    assert stories[0] == STORY
    assert [s["source_id"] for s in stories] == ["SHOP-12", "SHOP-9", "SHOP-15", "SHOP-21", "SHOP-7"]
    assert stories[3]["criteria"] == []                  # SHOP-21 has no criteria


def test_sequential_chain_passes_each_output_forward():
    assert run_chain({"n": 1}, [lambda d: {"n": d["n"] + 1}, lambda d: {"n": d["n"] * 10}]) == {"n": 20}


def test_vague_story_is_blocked_before_test_design():
    def analyze(story):
        return {"status": "needs_clarification", "issues": [],
                "open_questions": ["What does 'fast' mean?"]}

    def design(story):
        pytest.fail("test design must not run for a blocked story")

    result = process_story(STORY, analyze, design)
    assert result == {"source_id": "SHOP-12", "status": "blocked",
                      "questions": ["What does 'fast' mean?"]}


def test_open_questions_route_to_review():
    def design(story):
        return {**design_ok(story), "open_questions": ["Which codes exist?"]}

    assert process_story(STORY, lambda s: TESTABLE, design)["status"] == "needs_review"


def test_handoff_rejects_data_that_breaks_the_next_contract():
    schema = {"type": "object", "required": ["criteria"],
              "properties": {"criteria": {"type": "array", "minItems": 1}}}
    assert handoff(STORY, schema) is STORY
    with pytest.raises(ValueError, match="Handoff contract broken"):
        handoff({**STORY, "criteria": []}, schema)


def test_batch_records_each_error_class_and_keeps_going():
    def analyze(story):
        if not story["criteria"]:
            raise ValueError("Invalid input: criteria is empty")
        if story["source_id"] == "BAD":
            raise AgentOutputError(["status: 'maybe' is not one of [...]"], "{}")
        return TESTABLE

    stories = [{**STORY, "criteria": []}, {**STORY, "source_id": "BAD"}, STORY]
    results = process_batch(stories, analyze, design_ok)
    assert [r["status"] for r in results] == ["rejected", "failed", "ready"]


def test_contract_error_is_retried_with_feedback():
    received = []

    def agent(data, feedback=None):
        received.append(feedback)
        if len(received) == 1:
            raise AgentOutputError(["status: 'maybe' is not one of ['testable', 'needs_clarification']"], "{}")
        return TESTABLE

    assert call_with_retry(agent, STORY) == TESTABLE
    assert received[0] is None and "'maybe'" in received[1][0]


def test_transport_errors_back_off_then_give_up(monkeypatch):
    waits = []
    monkeypatch.setattr(retry.time, "sleep", waits.append)   # don't really wait in a test

    def agent(data, feedback=None):
        raise LLMError("429 Too Many Requests")

    with pytest.raises(LLMError):
        call_with_retry(agent, STORY, max_attempts=3, base_delay=1.0)
    assert len(waits) == 2
    assert 1.0 <= waits[0] <= 2.0 and 2.0 <= waits[1] <= 4.0   # backoff + jitter


def test_package_invariants():
    package = {"source_id": "SHOP-12", "test_cases": [{"covers_criterion": 1}]}
    assert validate_package(STORY, package) == ["Criterion 2 from SHOP-12 has no test"]
    assert validate_package(STORY, {**package, "source_id": "SHOP-99"})[0] == \
        "Lost traceability: source_id changed"
```

</details>

**What it does**

- Tests every part of the chain without a model, a login or a network.
- Each agent is replaced by a tiny fake function that returns a known answer, so the chain's logic can be checked exactly.

**Key lines**

- `def design_ok(story):`: a fake agent that returns a fixed answer; the chain can't tell it apart from a real one.
- A fake agent that raises `AgentOutputError` on its first call: simulates a bad reply, to test retry with feedback.
- `monkeypatch.setattr(retry.time, "sleep", waits.append)`: records the waits instead of waiting, so the backoff test runs instantly.

**Run it:**

```text
$ python -m pytest tests
.........                                                                [100%]
9 passed in 0.08s
```

| Level | What it checks | Tool |
|---|---|---|
| Agent | Its own input/output contract and rules | Week 8 validation module (`shared/agent_base.py`) |
| Handoff | A's output fits B's input | `handoff()` with B's input schema |
| Chain | Routing, error handling, end-to-end invariants | pytest with a fake per agent |

---

## Today's files: what uses what

| File | You write or provided | Uses | Used by |
|---|---|---|---|
| `data/jira_export.csv` | provided | — | `chain/ingest.py` |
| `chain/ingest.py` | step 3 | the CSV | `day1.py`, tests |
| `chain/sequential.py` | step 4 | — | `day1.py sequence`, tests |
| `chain/router.py` | step 5 | the agents you pass in | `chain/batch.py`, `day1.py route`, tests |
| `chain/handoff.py` | step 6 | `jsonschema` | `chain/agents.py`, `day1.py handoff`, tests |
| `chain/batch.py` | step 7 | `chain/router.py`, `AgentOutputError` | `day1.py batch`, `day1.py run`, tests |
| `chain/retry.py` | step 8 | `LLMError`, `AgentOutputError` | `chain/agents.py`, `day1.py retry`, tests |
| `chain/agents.py` | step 9 | both agents, `handoff.py`, `retry.py` | `day1.py agents`, `day1.py run` |
| `chain/invariants.py` | step 10 | — | `day1.py run`, tests |
| `tests/test_chain.py` | step 11 | every `chain/` file | `pytest` |
| `agents/*`, `shared/*`, `day1.py` | provided | `shared/llm.py` (Claude Code) or `shared/fake_llm.py` | `chain/agents.py`, `day1.py` |

| Command | Calls the model? |
|---|---|
| `python day1.py stories` / `handoff` / `retry` | No |
| `python day1.py sequence` / `route` / `batch` / `run` with `--fake` | No (`shared/fake_llm.py`) |
| `python day1.py sequence` / `agents` / `route` / `batch` / `run` | Yes: 2 / 2 / 5 / 7 / 7 Claude Code calls |
| `python -m pytest tests` | No |

---

## Use cases

- **Story-to-test-package:** Jira export → analysis → test cases → test data, with blocked stories routed back to the product owner.
- **Release triage:** a chain that ingests changed stories, flags high-risk ones, and adds a human review step only for those.
- **Backlog clean-up:** a single-agent "chain" over 300 stories that safely skips failures and reports them at the end.

---

## Key takeaways

- Chains connect **single-purpose agents**. Keep them short.
- **Ingest and normalize** first, keeping a `source_id` for traceability.
- Routing decisions are made by **code**, using **enum fields** from validated output.
- Validate at every **handoff**. Pass structured data, never raw prose.
- **Classify errors**: retry transport errors with backoff and jitter, retry contract errors with feedback, never retry input errors.
- Test the chain with **a fake per agent**, and check **end-to-end invariants**.

### Check your understanding

1. Why should routing use an `enum` field instead of searching the model's text for "unclear"?
2. Which error types should never be retried, and why?
3. Agent A's output passes A's schema but fails B's input schema. What has likely happened?

---

## Sources & further reading (optional)

- Anthropic — *Building effective agents* (prompt chaining, routing): https://www.anthropic.com/research/building-effective-agents
- AWS Architecture Blog — *Exponential backoff and jitter*: https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
- `tenacity` — Python retry library: https://tenacity.readthedocs.io/en/latest/
- `jsonschema` Python library docs: https://python-jsonschema.readthedocs.io/en/stable/
- Python docs — `csv` module: https://docs.python.org/3/library/csv.html
- Python docs — `functools.partial`: https://docs.python.org/3/library/functools.html#functools.partial
