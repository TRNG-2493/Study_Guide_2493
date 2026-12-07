# Week 9 · Day 2 — Test Design & Automation Agents

> - **Module:** Agentic Quality Engineering
> - **Builds on:** W9 D1 (chaining, handoffs, retries) · W8 D3 (AI-assisted requirements, test cases, data, automation) · W8 D5 (agent pipeline) · W3 (BVA, EP) · W4–5 (pytest, Playwright, POM)
> - **Sets up:** W9 D3 (API testing agents) · W9 D4 (running these agents in CI/CD)
> - **Deferred to:** W9 D4 (running generated tests in a pipeline) · W10 (judging output quality with evaluation frameworks)

---

## Learning objectives

By the end of this reading you will be able to:

1. Design a requirements analysis agent that flags ambiguity, gaps, and untestable statements.
2. Design a requirements enhancement agent that rewrites requirements without adding scope.
3. Extend the test case design agent so it fits into a chain.
4. Build a test data generation agent whose output is checked against the field rules.
5. Build a Playwright script generation agent with static checks on the generated code.
6. Map agent output into executable pytest and Playwright tests, and run them against a real app.

---

## Overview

On Week 8 Day 3 you did each of these jobs by hand with a prompt. Today each job becomes an **agent** with its own contracts and validation, and the agents join Monday's chain:

```mermaid
flowchart LR
    R[Story] --> A[§1 Requirements<br/>analysis]
    A --> E[§2 Requirements<br/>enhancement]
    E --> H{Human<br/>approves?}
    H -- yes --> T[§3 Test case<br/>design]
    T --> D[§4 Test data<br/>generation]
    T --> P[§5 Playwright script<br/>generation]
    D --> M[§6 Map to<br/>executable tests]
    P --> M
    M --> X[pytest + Playwright<br/>against the QA Shop]
```

Every agent follows the Week 8 pattern: **instructions + template + input/output contract + validation**. For each one, this reading focuses on what is *specific*: its contract and the check that makes its output trustworthy.

At the end of the day the generated tests run in a real browser against the **QA Shop**, the small shop app in `shared/shop_app/`. The shop has planted bugs. Two of them are on the pages you test today. **Find these:**

- [ ] a discount code that should be refused is accepted
- [ ] a quantity outside the allowed range is accepted

You work in **`week-09/starter/day-2`**. Monday's chain is in it, finished. The **nine files you write** are already there, each holding a single `TODO` line. For each step, open the file the step names and **replace everything in it** with the code from the step's collapsible block (click ▶ to open it).

```text
day-2/
├── data/
│   ├── jira_export.csv                  provided   Monday's five shop stories
│   ├── pages.json                       provided   what the agents know about the shop's pages
│   └── approved/                        output     stories a human approved (section 2)
├── agents/
│   ├── requirements_analysis/           provided   §1 agent 1: reports problems in a story
│   ├── requirements_enhancement/
│   │   ├── instructions.md              step 3     YOU WRITE
│   │   └── agent.py                     step 4     YOU WRITE: no criterion dropped or invented
│   ├── test_case_designer/              provided   §3 agent 2: Monday's designer
│   ├── test_data/
│   │   ├── instructions.md              step 5     YOU WRITE
│   │   └── agent.py                     step 6     YOU WRITE: code re-checks every label
│   └── playwright_script/
│       ├── instructions.md              step 7     YOU WRITE
│       └── agent.py                     step 8     YOU WRITE: static checks on generated code
├── chain/                               provided   Monday's chain, finished
│   └── mapping.py                       step 9     YOU WRITE: agent output → files pytest runs
├── generated/                           output     generated test data (section 6)
├── tests/
│   ├── ui/test_quantity.py              step 10    YOU WRITE: a test fed by generated data
│   ├── generated/                       output     generated Playwright tests (section 6)
│   └── unit/
│       ├── test_chain.py                provided   Monday's chain tests
│       ├── test_agents.py               step 11    YOU WRITE: tests for today's checks
│       └── fixtures/                    provided   a deliberately bad generated script
├── conftest.py, pytest.ini              provided   reset the shop before each browser test; its address
├── day2.py                              provided   python day2.py <command>: the checkpoints
└── check_progress.py                    provided   shows which steps you have finished
```

Each agent folder also holds a `prompt_template.txt` and two schemas (`input.schema.json`, `output.schema.json`). They are provided: open them when a section shows a contract.

The finished folder is [`starter/solutions/day-2/`](starter/solutions/day-2/). Every file there is identical to the code on this page.

---

## Why it matters

- **This is the core of Project 3.** These agents form the test design half of your AI-augmented QE framework.
- **Each agent has a different "oracle."** How you check a requirements review is different from how you check generated code. Learning to design the right check for each output is the key QE skill in agentic work.
- **The last step is deterministic.** Agents produce structured data; plain code turns it into runnable tests. That keeps your test suite reviewable and stable.

---

## Get ready

**Step 1 · Get today's folder.** The `day-2` folder and an updated `shared/` folder are new since Monday. Update your course folder first (`git pull`), then copy both into your workspace. In PowerShell, from the course folder:

```powershell
Copy-Item -Recurse -Force week-09\starter\shared $HOME\qa-course\week-09
Copy-Item -Recurse week-09\starter\day-2 $HOME\qa-course\week-09
cd $HOME\qa-course\week-09\day-2
```

macOS / Linux / Git Bash: `cp -r week-09/starter/shared week-09/starter/day-2 ~/qa-course/week-09/ && cd ~/qa-course/week-09/day-2`

Missed Monday? Copy the whole starter instead, as in the [starter README](starter/README.md). Today's folder already contains Monday's work, finished.

**Step 2 · Check your progress.** With your virtual environment active, from inside `day-2`:

```text
python check_progress.py
```

It lists your nine steps and names the next one. Run it after each step.

**How to run things today.** Every `day2.py` command that calls an agent has two modes:

| Command | Model | Use it for |
|---|---|---|
| `python day2.py <command> --fake` | The scripted fake model in `shared/fake_llm.py` | Seeing the plumbing work in seconds, with the same output every time |
| `python day2.py <command>` | Claude Code (`claude -p`), one call per agent step | The real thing: results vary between runs |

The browser tests at the end need Playwright's Chromium, which you installed in [00-setup](../00-setup/README.md) (step 5).

---

## 1. Requirements analysis agent

**Job:** Review a story and report problems. Do not fix them. You used this agent on Monday without looking inside. Now look inside.

| Contract | Key fields |
|---|---|
| Input | `source_id`, `story`, `criteria[]` |
| Output | `status` (`testable` / `needs_clarification`), `issues[]`, `open_questions[]` |

Each issue has a `type`: `ambiguous`, `untestable`, `missing_condition` or `contradiction`. `criterion: 0` means the issue applies to the story as a whole.

<details>
<summary><b>Provided</b> · <code>agents/requirements_analysis/output.schema.json</code> · the output contract</summary>

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": [
    "status",
    "issues",
    "open_questions"
  ],
  "additionalProperties": false,
  "properties": {
    "status": {
      "enum": [
        "testable",
        "needs_clarification"
      ]
    },
    "issues": {
      "type": "array",
      "items": {
        "type": "object",
        "required": [
          "criterion",
          "type",
          "text",
          "explanation"
        ],
        "additionalProperties": false,
        "properties": {
          "criterion": {
            "type": "integer",
            "minimum": 0
          },
          "type": {
            "enum": [
              "ambiguous",
              "untestable",
              "missing_condition",
              "contradiction"
            ]
          },
          "text": {
            "type": "string"
          },
          "explanation": {
            "type": "string"
          }
        }
      }
    },
    "open_questions": {
      "type": "array",
      "items": {
        "type": "string"
      }
    }
  }
}
```

</details>

**Validation beyond the schema.** A schema can't tell whether the model quoted words that are really in the story. Plain code can:

<details>
<summary><b>Provided</b> · <code>agents/requirements_analysis/agent.py</code> · already in your starter: open it and read</summary>

```python
"""Requirements analysis agent (W9 D2 section 1): report problems, do not fix them."""
import pathlib

from shared.agent_base import load_spec, numbered, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)


def quotes_are_real(output: dict, story: dict) -> list[str]:
    source = (story["story"] + " " + " ".join(story["criteria"])).lower()
    return [f"Quoted text not in requirement: {i['text']!r}"
            for i in output["issues"] if i["text"].lower() not in source]


def rules(story: dict, output: dict) -> list[str]:
    problems = quotes_are_real(output, story)
    for issue in output["issues"]:
        if issue["criterion"] > len(story["criteria"]):
            problems.append(f"Issue points to criterion {issue['criterion']}, which does not exist")
    blocking = [i for i in output["issues"] if i["type"] in ("ambiguous", "untestable")]
    if output["status"] == "testable" and blocking:
        problems.append("status is 'testable' but there are ambiguous or untestable issues")
    if output["status"] == "needs_clarification" and not output["open_questions"]:
        problems.append("status is 'needs_clarification' but there are no open questions")
    return problems


def render(story: dict) -> dict:
    return {"source_id": story["source_id"], "story": story["story"],
            "criteria": numbered(story["criteria"])}


def run(story: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, story, render, rules, llm=llm, feedback=feedback)
```

</details>

- `quotes_are_real`: each issue's `text` must appear in the story or criteria. This catches the model quoting words that are not there.
- If `status` is `testable`, there should be no `ambiguous` or `untestable` issues. A contradiction between fields means the reply can't be trusted.

**Run it:**

```text
$ python day2.py analyze --fake
testable             SHOP-12  no issues
needs_clarification  SHOP-9   ambiguous 'fast'; ambiguous 'easily'; ambiguous 'relevant'
testable             SHOP-15  no issues
rejected             SHOP-21  Handoff contract broken: ['[] should be non-empty']
testable             SHOP-7   no issues
```

SHOP-21 never reaches the model: Monday's handoff check rejects it (no criteria). Now run `python day2.py analyze` without `--fake`. A live analysis usually finds more than the fake does, for example that SHOP-9 never says what "handles errors" means.

---

## 2. Requirements enhancement agent

**Job:** Rewrite the story so every criterion is specific and testable, using the analysis agent's issues.

| Contract | Key fields |
|---|---|
| Input | Original story + `analysis` (the analysis agent's output) |
| Output | `refined_criteria[]` (each with `derived_from`), `assumptions[]`, `changes[]` |

The biggest risk is **scope creep**: the model "improves" a requirement by inventing new behavior. Two contract rules prevent it:

1. Every refined criterion must say which original criterion it came from (`derived_from`).
2. Anything not stated in the original goes into `assumptions[]`, never silently into a criterion.

**Step 3 · Write `agents/requirements_enhancement/instructions.md`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `agents/requirements_enhancement/agent.py` (the system prompt)

<details>
<summary><b>Step 3</b> · <code>agents/requirements_enhancement/instructions.md</code> · complete file to paste</summary>

```text
ROLE: You are a senior QA analyst who rewrites acceptance criteria so they can be tested.
TASK: Using the analysis issues, rewrite every criterion so it is specific and testable.
RULES:
- Every refined criterion records the original criterion number it came from in "derived_from".
- Keep every original criterion. Do not add new behavior.
- Anything not stated in the original story goes into "assumptions", never into a criterion.
- List what you changed, and why, in "changes".
OUTPUT: Return ONLY a JSON object that matches the provided schema.
No markdown fences. No commentary.
```

</details>

**What it does**

- The system prompt for the enhancement agent: tells the model to rewrite criteria so they can be tested.
- Its main rule prevents scope creep: keep every original criterion, add no new behaviour, and put anything new in `assumptions`.

**Key lines**

- `records the original criterion number it came from in "derived_from"`: lets code check where each criterion came from.
- `Anything not stated in the original story goes into "assumptions"`: guesses stay visible for a person to confirm.

The code checks rule 1. `check_enhancement` reports any refined criterion that points to a criterion that doesn't exist, and any original criterion that disappeared:

**Step 4 · Write `agents/requirements_enhancement/agent.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `shared/agent_base.py`, step 3, `prompt_template.txt`, both schemas · *Used by:* `day2.py enhance`, `tests/unit/test_agents.py`

<details>
<summary><b>Step 4</b> · <code>agents/requirements_enhancement/agent.py</code> · complete file to paste</summary>

```python
"""Requirements enhancement agent (W9 D2 section 2).

Its output changes what "correct" means, so a person approves it before it
feeds test design (python day2.py enhance <story> asks you). The check: every
refined criterion comes from an original one, and none is dropped.
"""
import json
import pathlib

from shared.agent_base import load_spec, numbered, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)


def check_enhancement(original: dict, output: dict) -> list[str]:
    problems = []
    n = len(original["criteria"])
    sources = {c["derived_from"] for c in output["refined_criteria"]}
    for c in output["refined_criteria"]:
        if not 1 <= c["derived_from"] <= n:
            problems.append(f"Refined criterion has no valid source: {c['text']!r}")
    for missing in sorted(set(range(1, n + 1)) - sources):
        problems.append(f"Original criterion {missing} was dropped")
    return problems


def render(data: dict) -> dict:
    return {"source_id": data["source_id"], "story": data["story"],
            "criteria": numbered(data["criteria"]),
            "issues": json.dumps(data["analysis"]["issues"], indent=2)}


def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, check_enhancement, llm=llm, feedback=feedback)


def approved_story(original: dict, output: dict) -> dict:
    """After a human approves: the refined criteria become the test designer's input."""
    return {"source_id": original["source_id"], "story": original["story"],
            "criteria": [c["text"] for c in output["refined_criteria"]]}
```

</details>

**What it does**

- Runs the enhancement agent and checks its reply before anyone sees it.
- The check: every rewritten criterion comes from a real original criterion, and no original criterion was dropped.
- `approved_story` is used only after a person says yes: the rewritten criteria then replace the Jira ones.

**Key lines**

- `if not 1 <= c["derived_from"] <= n`: a criterion that points to a non-existent original was invented.
- `set(range(1, n + 1)) - sources`: original criteria no rewritten criterion came from, which means they were dropped.
- `run_agent(SPEC, data, render, check_enhancement, llm=llm, feedback=feedback)`: the Week 8 pattern: prompt, model, schema, then this check.

`approved_story` runs only after a person says yes: the refined criteria then replace the Jira criteria as the test designer's input.

**Run it.** The command shows the original and the refined criteria, then asks you. Type `y` to approve:

```text
$ python day2.py enhance SHOP-9 --fake
Original criteria for SHOP-9:
  1. Search returns relevant results
  2. Search handles errors
Refined criteria:
  (from 1) Search returns relevant results ('relevant' as defined in the assumptions)
  (from 2) Search handles errors
Assumptions:
  - 'fast' (in the story) needs a measurable definition from the product owner
  - 'easily' (in the story) needs a measurable definition from the product owner
  - 'relevant' (criterion 1) needs a measurable definition from the product owner
Changes:
  - Story: 'fast' is not testable as written; listed as an assumption
  - Story: 'easily' is not testable as written; listed as an assumption
  - Criterion 1: marked 'relevant' as needing a definition

Approve the refined criteria for test design? [y/N] y
Approved: saved data/approved/SHOP-9.json. build and design now use it instead of the Jira story.
```

The fake keeps every criterion and turns each vague word into an assumption. That is the honest answer: only the product owner knows what "fast" means. Now run it live (`python day2.py enhance SHOP-9`) and read the reply critically. Did Claude invent a number, such as "within 2 seconds"? If it is in `assumptions`, fine: a person can confirm it. If it is inside a criterion, answer `N`.

**Human gate.** Enhanced requirements change what "correct" means. A person (tester or product owner) approves them before they feed test design. This is Monday's conditional route, with a human as the condition. Your answer is saved in `data/approved/SHOP-9.json`, and section 6's `build` uses it: SHOP-9 is no longer blocked. To undo the approval, delete that file.

---

## 3. Test case design agent

You built this agent in Week 8, and Monday's chain already uses it. It needed three changes to fit into a chain:

1. **Input** can come from the enhancement agent: after approval, `criteria` holds the refined criteria.
2. **`source_id`** in the output, so every test case traces back to its Jira issue.
3. **`layer`** (`ui` / `api`) on each test case. The chain uses it to decide which automation agent receives the case: Playwright today, API tomorrow.

It keeps the business rules from Week 8 (a positive and a negative case for every criterion) and adds one more: every `ui` case must have a step that names a visible element in quotes, so the script agent has something to locate.

<details>
<summary><b>Provided</b> · <code>agents/test_case_designer/agent.py</code> · already in your starter: open it and read</summary>

```python
"""Test case designer (W8 D5), changed for the chain (W9 D2 section 3).

Changes: source_id in the output, a layer field (ui / api), and one more rule:
every ui case has a step that names a visible element in quotes.
"""
import pathlib
import re

from shared.agent_base import load_spec, numbered, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)
QUOTED = re.compile(r"'[^']+'|\"[^\"]+\"")


def business_rules(output: dict, criteria: list[str]) -> list[str]:
    """Exactly as in Week 8 Day 4, section 6."""
    problems = []
    cases = output["test_cases"]

    ids = [tc["id"] for tc in cases]
    if len(ids) != len(set(ids)):
        problems.append("Duplicate test case IDs")

    for tc in cases:
        if tc["covers_criterion"] > len(criteria):
            problems.append(f"{tc['id']} points to criterion "
                            f"{tc['covers_criterion']}, which does not exist")

    for number in range(1, len(criteria) + 1):
        kinds = {tc["type"] for tc in cases if tc["covers_criterion"] == number}
        for missing in sorted({"positive", "negative"} - kinds):
            problems.append(f"Criterion {number} has no {missing} test case")
    return problems


def rules(story: dict, output: dict) -> list[str]:
    problems = business_rules(output, story["criteria"])
    if output["source_id"] != story["source_id"]:
        problems.append(f"source_id is {output['source_id']!r}, expected {story['source_id']!r}")
    for tc in output["test_cases"]:
        if tc["layer"] == "ui" and not any(QUOTED.search(step) for step in tc["steps"]):
            problems.append(f"{tc['id']} is a ui case but no step names a visible element in quotes")
    return problems


def render(story: dict) -> dict:
    return {"source_id": story["source_id"], "story": story["story"],
            "criteria": numbered(story["criteria"])}


def run(story: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, story, render, rules, llm=llm, feedback=feedback)
```

</details>

**Run it:**

```text
$ python day2.py design SHOP-12 --fake
TC-001  criterion 1  positive ui   Positive check of criterion 1
TC-002  criterion 1  negative ui   Negative check of criterion 1
TC-003  criterion 2  positive ui   Positive check of criterion 2
TC-004  criterion 2  negative ui   Negative check of criterion 2
```

The fake's titles are generic. Run it live to see real test case titles, and compare them with the story's criteria.

---

## 4. Test data generation agent

**Job:** Produce test data for each input field, using the test design techniques from Week 3.

| Contract | Key fields |
|---|---|
| Input | `fields[]` with `name`, `type`, and constraints (`min`, `max`, `pattern`, `required`) |
| Output | `records[]` with `case_id`, `field`, `value`, `technique` (`boundary` / `partition` / `edge`), `expected` (`accept` / `reject`) |

The input comes from `data/pages.json`. SHOP-15 has one field:

```json
{"name": "quantity", "type": "integer", "min": 1, "max": 99, "required": true}
```

**Step 5 · Write `agents/test_data/instructions.md`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `agents/test_data/agent.py` (the system prompt)

<details>
<summary><b>Step 5</b> · <code>agents/test_data/instructions.md</code> · complete file to paste</summary>

```text
ROLE: You are a QA engineer who designs test data with boundary value analysis
and equivalence partitioning.
TASK: Produce test data records for every field below.
RULES:
- For a field with min and max, include the boundary values min-1, min, max and max+1.
- Add partition and edge cases: wrong types, empty values, unusual text.
- The values are typed into a text field. Write whole numbers as JSON numbers (5, not "5");
  use strings only for text that is not a whole number ("abc", "2.5", "").
- "expected" is "accept" if the application must accept the value, otherwise "reject".
- case_id values look like D-01, D-02, ...
OUTPUT: Return ONLY a JSON object that matches the provided schema.
No markdown fences. No commentary.
```

</details>

**What it does**

- The system prompt for the test data agent: boundary values and equivalence partitions (Week 3) for each field.
- Tells the model which values to include and how to label each one: `accept` or `reject`.

**Key lines**

- `include the boundary values min-1, min, max and max+1`: the four values code will insist on.
- `Write whole numbers as JSON numbers (5, not "5")`: keeps the label check simple and correct.

Why the rule about whole numbers? The value is typed into a text box. `5` and `"5"` look the same on screen, and the shop accepts both. A label check that sees `"5"` as text would wrongly call it invalid, so the instructions ask for numbers as numbers.

The model's most common mistake is **labelling data wrongly**: calling `100` valid when the maximum is 99. Because the field rules are known, plain code can act as the oracle and re-check every label (`check_record`). It also checks **coverage**: the boundary values `min-1, min, max, max+1` must all be there.

**Step 6 · Write `agents/test_data/agent.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `shared/agent_base.py`, step 5, `prompt_template.txt`, both schemas · *Used by:* `day2.py check-data`, `day2.py data`, `day2.py build`, `tests/unit/test_agents.py`

<details>
<summary><b>Step 6</b> · <code>agents/test_data/agent.py</code> · complete file to paste</summary>

```python
"""Test data generation agent (W9 D2 section 4).

The field rules are known, so plain code is the oracle: it re-checks every
accept/reject label and the boundary coverage. This example checks integer
fields with min and max; add checks for your other field types.
"""
import json
import pathlib

from shared.agent_base import load_spec, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)


def check_record(record: dict, field: dict) -> str | None:
    """Return a problem if the record's label disagrees with the field rules."""
    value = record["value"]
    truly_valid = isinstance(value, int) and field["min"] <= value <= field["max"]
    claimed_valid = record["expected"] == "accept"
    if truly_valid != claimed_valid:
        return (f"{record['case_id']}: value {value!r} is labelled "
                f"'{record['expected']}' but the rules say "
                f"{'accept' if truly_valid else 'reject'}")
    return None


def rules(data: dict, output: dict) -> list[str]:
    fields = {f["name"]: f for f in data["fields"]}
    problems = []
    for record in output["records"]:
        field = fields.get(record["field"])
        if field is None:
            problems.append(f"{record['case_id']}: unknown field {record['field']!r}")
        elif field["type"] == "integer" and "min" in field and "max" in field:
            if isinstance(record["value"], bool):          # True is an int in Python
                record = {**record, "value": str(record["value"])}
            if problem := check_record(record, field):
                problems.append(problem)
    for field in fields.values():
        if field["type"] == "integer" and "min" in field and "max" in field:
            present = {r["value"] for r in output["records"]
                       if r["field"] == field["name"] and type(r["value"]) is int}
            needed = [field["min"] - 1, field["min"], field["max"], field["max"] + 1]
            for value in needed:
                if value not in present:
                    problems.append(f"{field['name']}: boundary value {value} is missing")
    return problems


def render(data: dict) -> dict:
    return {"fields": json.dumps(data["fields"], indent=2)}


def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, rules, llm=llm, feedback=feedback)
```

</details>

**What it does**

- Runs the test data agent, then uses plain code as the oracle: the field rules are known, so code can re-check every label.
- Also checks coverage: the four boundary values must all be present.

**Key lines**

- `truly_valid = isinstance(value, int) and field["min"] <= value <= field["max"]`: the rule, applied by code.
- `if truly_valid != claimed_valid`: the model's `accept`/`reject` label disagrees with the rule.
- `needed = [field["min"] - 1, field["min"], field["max"], field["max"] + 1]`: the boundary values that must exist.

**Run it.** First the check on its own, with no model: four hand-made records, one labelled wrongly.

```text
$ python day2.py check-data
D-01  1      labelled accept  OK
D-02  0      labelled reject  OK
D-03  100    labelled accept  D-03: value 100 is labelled 'accept' but the rules say reject
D-04  'abc'  labelled reject  OK
```

Then the agent:

```text
$ python day2.py data SHOP-15 --fake
D-01  quantity  0      boundary   reject
D-02  quantity  1      boundary   accept
D-03  quantity  99     boundary   accept
D-04  quantity  100    boundary   reject
D-05  quantity  50     partition  accept
D-06  quantity  'abc'  partition  reject
D-07  quantity  '2.5'  edge       reject
D-08  quantity  ''     edge       reject
8 records; every label and boundary value checked by the rules
```

The agent supplies variety (odd strings, empty values, decimals); your code makes sure the basics are complete and correctly labelled. Run it live: if Claude labels a value wrongly, the check catches it and `run_agent` retries with the problem as feedback (Monday's retry-with-feedback).

---

## 5. Playwright script generation agent

**Job:** Turn validated `ui` test cases into a pytest + Playwright (Python) test file.

| Contract | Key fields |
|---|---|
| Input | `source_id`, `ui` test cases, `page` (path, labels, buttons, messages, test data) |
| Output | `file_name` (pattern `^test_[a-z0-9_]+\.py$`), `code` (string), `covers[]` (TC IDs) |

The model has never seen the QA Shop. Everything it knows about a page comes from the page context in `data/pages.json`:

<details>
<summary><b>Provided</b> · <code>data/pages.json</code> · already in your starter: open it and read</summary>

```json
{
  "SHOP-12": {
    "automation": "script",
    "page": {
      "path": "/checkout",
      "labels": ["Discount code"],
      "buttons": ["Apply"],
      "messages": {
        "applied": "Discount applied",
        "expired": "This code has expired",
        "unknown": "This code is not valid"
      },
      "test_data": {
        "valid codes": ["SAVE10", "WELCOME5"],
        "expired codes": ["SUMMER20"],
        "unknown codes": ["NOPE"]
      }
    }
  },
  "SHOP-15": {
    "automation": "data",
    "data_name": "quantity",
    "fields": [
      {"name": "quantity", "type": "integer", "min": 1, "max": 99, "required": true}
    ]
  },
  "SHOP-7": {
    "automation": "script",
    "page": {
      "path": "/login",
      "labels": ["Email", "Password"],
      "buttons": ["Log in"],
      "messages": {
        "wrong login": "Incorrect email or password",
        "account heading": "My account",
        "login heading": "Log in"
      },
      "test_data": {
        "registered user": {"email": "shopper@example.com", "password": "test1234"},
        "wrong password": "not-the-password"
      }
    }
  }
}
```

</details>

**The instructions must include your conventions**, because the model doesn't know them: label and role locators only, `expect()` assertions, no hard waits, one test function per test case named `test_<tc_id>_...`, and paths instead of full URLs.

**Step 7 · Write `agents/playwright_script/instructions.md`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `agents/playwright_script/agent.py` (the system prompt)

<details>
<summary><b>Step 7</b> · <code>agents/playwright_script/instructions.md</code> · complete file to paste</summary>

```text
ROLE: You are a test automation engineer who writes pytest + Playwright (Python) tests.
TASK: Turn the ui test cases below into one test file for the page described in the page context.
RULES:
- One test function per test case, named test_<tc_id>_<short_name>, for example
  test_tc_001_valid_code. Put every TC ID you covered in "covers".
- Use the pytest-playwright "page" fixture. Start each test with page.goto() and the
  page's path only (for example "/checkout"). The base URL comes from pytest. Never
  write a full URL with a host.
- Locate elements with get_by_label, get_by_role or get_by_test_id only, using the
  labels, buttons and messages listed in the page context.
- Assert with expect(). Errors appear in role "alert"; success messages in role "status".
- Use the test data from the page context. Do not invent other values.
- No hard waits: no time.sleep and no page.wait_for_timeout.
- The shop is reset before every test, so tests do not need to clean up.
- file_name matches ^test_[a-z0-9_]+\.py$ and "code" is the full file content.
OUTPUT: Return ONLY a JSON object that matches the provided schema.
No markdown fences. No commentary.
```

</details>

**What it does**

- The system prompt for the Playwright script agent: your team's test conventions, which the model can't know otherwise.
- The model only knows the shop through the page context (`data/pages.json`): labels, buttons, messages and test data.

**Key lines**

- `get_by_label, get_by_role or get_by_test_id only`: stable locators, no CSS selectors.
- `page.goto()` with the `page's path only (for example "/checkout")`: the base URL comes from pytest, so tests run against any environment.
- `No hard waits`: no `time.sleep`, no `wait_for_timeout`.

Generated code is checked **statically, before it ever runs**, with Python's `ast` module. It must parse, have a test function for every test case, and contain no hard waits and no hard-coded URLs:

**Step 8 · Write `agents/playwright_script/agent.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `shared/agent_base.py`, step 7, `prompt_template.txt`, both schemas · *Used by:* `day2.py check-script`, `day2.py script`, `chain/mapping.py`, `tests/unit/test_agents.py`

<details>
<summary><b>Step 8</b> · <code>agents/playwright_script/agent.py</code> · complete file to paste</summary>

```python
"""Playwright script generation agent (section 5). Its output is code, so the check is static analysis."""
import ast
import json
import pathlib

from shared.agent_base import load_spec, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)
FORBIDDEN_CALLS = {"sleep", "wait_for_timeout"}


def check_playwright_script(code: str, expected_ids: list[str]) -> list[str]:
    """What we can prove without running the code: it parses, every test case has a
    test function, and it breaks none of our conventions."""
    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        return [f"Syntax error on line {err.lineno}: {err.msg}"]

    problems = []
    test_names = [n.name for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    for tc_id in expected_ids:
        prefix = "test_" + tc_id.lower().replace("-", "_")
        if not any(name.startswith(prefix) for name in test_names):
            problems.append(f"No test function for {tc_id} (expected {prefix}...)")

    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in FORBIDDEN_CALLS:
                problems.append(f"Line {node.lineno}: hard wait "
                                f"'{node.func.attr}' is not allowed")
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and node.value.startswith(("http://", "https://")):
            problems.append(f"Line {node.lineno}: hard-coded URL {node.value!r}; use a path")
    return problems


def rules(data: dict, output: dict) -> list[str]:
    expected = [tc["id"] for tc in data["test_cases"]]
    problems = check_playwright_script(output["code"], expected)
    for extra in sorted(set(output["covers"]) - set(expected)):
        problems.append(f"covers lists {extra}, which was not in the input")
    return problems


def render(data: dict) -> dict:
    return {"page": json.dumps(data["page"], indent=2),
            "test_cases": json.dumps(data["test_cases"], indent=2)}


def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, rules, llm=llm, feedback=feedback)
```

</details>

**What it does**

- Runs the script agent and checks the generated code before it is ever run, by reading its structure (static analysis).
- Proves the file parses, has one test per test case, and breaks none of the conventions. It cannot prove the locators exist: only a real run can.

**Key lines**

- `ast.parse(code)`: Python reads the code without running it; a syntax error is reported here.
- `prefix = "test_" + tc_id.lower().replace("-", "_")`: each test case needs a function such as `test_tc_001_...`.
- `node.func.attr in FORBIDDEN_CALLS` and `node.value.startswith(("http://", "https://"))`: hard waits and hard-coded URLs are rejected.

**Run it.** First the static check on a deliberately bad file, with no model. It skips `TC-002` and uses a hard wait:

<details>
<summary><b>Provided</b> · <code>tests/unit/fixtures/bad_generated_script.txt</code> · already in your starter: open it and read</summary>

```python
from playwright.sync_api import Page, expect


def test_tc_001_valid_code(page: Page):
    page.goto("/checkout")
    page.get_by_label("Discount code").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    page.wait_for_timeout(2000)
    expect(page.get_by_text("Discount applied")).to_be_visible()
```

</details>

```text
$ python day2.py check-script tests/unit/fixtures/bad_generated_script.txt
['No test function for TC-002 (expected test_tc_002...)', "Line 8: hard wait 'wait_for_timeout' is not allowed"]
```

Then the agent, on SHOP-12 (discount codes):

```text
$ python day2.py script SHOP-12 --fake
# test_shop_12.py  (covers TC-001, TC-002, TC-003, TC-004; static checks passed)
from playwright.sync_api import Page, expect


def test_tc_001_positive(page: Page):
    page.goto('/checkout')
    page.get_by_label('Discount code').fill('SAVE10')
    page.get_by_role('button', name='Apply').click()
    expect(page.get_by_role('status')).to_contain_text('Discount applied')


def test_tc_002_negative(page: Page):
    page.goto('/checkout')
    page.get_by_label('Discount code').fill('NOPE')
    page.get_by_role('button', name='Apply').click()
    expect(page.get_by_role('alert')).to_have_text('This code is not valid')


def test_tc_003_positive(page: Page):
    page.goto('/checkout')
    page.get_by_label('Discount code').fill('SUMMER20')
    page.get_by_role('button', name='Apply').click()
    expect(page.get_by_role('alert')).to_have_text('This code has expired')


def test_tc_004_negative(page: Page):
    page.goto('/checkout')
    page.get_by_label('Discount code').fill('SAVE10')
    page.get_by_role('button', name='Apply').click()
    expect(page.get_by_role('alert')).to_be_hidden()
```

Static checks catch structure and convention problems. They **can't** prove the locators exist on the real page, or that the assertions are right. Only running the test proves that (section 6).

> **Safety:** generated code is untrusted until reviewed. Run it only against test environments, never production, and review it like any other pull request.

---

## 6. Mapping agent output to executable tests

The final step is **deterministic code**, not another model call. It turns validated agent output into files pytest can run. There are two patterns:

- **Pattern A: generated data feeds a hand-written test.** The test logic is written and reviewed by a person once. The data file is regenerated by the agent whenever requirements change.
- **Pattern B: generated scripts are written to their own folder**, but only if they still pass the static checks.

**Step 9 · Write `chain/mapping.py`**: open the file and replace its TODO line with the code below.  
*Uses:* step 8 (`check_playwright_script`), `AgentOutputError` · *Used by:* `day2.py build`, `tests/unit/test_agents.py`

<details>
<summary><b>Step 9</b> · <code>chain/mapping.py</code> · complete file to paste</summary>

```python
"""Section 6: turn validated agent output into files pytest can run. Plain code, no model."""
import json
import pathlib

from agents.playwright_script.agent import check_playwright_script
from shared.agent_base import AgentOutputError


def save_test_data(output: dict, name: str, out_dir=pathlib.Path("generated")) -> pathlib.Path:
    """Pattern A: the data agent's records become generated/<name>.data.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.data.json"
    path.write_text(json.dumps(output, indent=2) + "\n")
    return path


def write_generated_test(output: dict, out_dir=pathlib.Path("tests/generated")) -> pathlib.Path:
    """Pattern B: a generated script is written only if it still passes the static checks."""
    problems = check_playwright_script(output["code"], output["covers"])
    if problems:
        raise AgentOutputError(problems, output["code"])
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / output["file_name"]
    path.write_text(output["code"])
    return path
```

</details>

**What it does**

- Plain code (no model) that turns validated agent output into files pytest can run.
- Pattern A saves generated test data as a JSON file. Pattern B saves a generated test file, but only after re-checking it.

**Key lines**

- `path = out_dir / f"{name}.data.json"`: Pattern A writes `generated/quantity.data.json`.
- `problems = check_playwright_script(output["code"], output["covers"])`: Pattern B checks again just before writing.
- `raise AgentOutputError(problems, output["code"])`: a script that fails the checks never reaches `tests/generated/`.

`day2.py build` is Monday's chain with today's agents added. For each story it runs analysis and design (an approved story skips analysis), then looks the story up in `data/pages.json`: `"data"` goes to the test data agent and Pattern A, `"script"` goes to the script agent and Pattern B. Like Monday's agents, every new agent is wrapped in a handoff check and retries.

**Run it:**

```text
$ python day2.py build --fake
ready             SHOP-12  tests/generated/test_shop_12.py (4 tests)
ready (approved)  SHOP-9   test cases only (no page or fields in pages.json)
needs_review      SHOP-15  generated/quantity.data.json (8 records)
rejected          SHOP-21  Handoff contract broken: ['[] should be non-empty']
ready             SHOP-7   tests/generated/test_shop_7.py (4 tests)
```

SHOP-9 is ready because you approved it in section 2. It has no page in `pages.json`, so it stops at test cases. SHOP-15 is `needs_review` because the designer asked a question, but its test data is still generated: a reviewer decides whether to keep it.

Now the hand-written half of Pattern A. It reads the generated records and runs one test per record:

**Step 10 · Write `tests/ui/test_quantity.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `generated/quantity.data.json` (from `build`), pytest-playwright's `page` · *Used by:* `day2.py test-shop`

<details>
<summary><b>Step 10</b> · <code>tests/ui/test_quantity.py</code> · complete file to paste</summary>

```python
"""Pattern A: a hand-written test, fed by data the test data agent generated.

The test logic is written and reviewed once. The data file is regenerated by
the agent whenever the requirement changes (python day2.py build).
"""
import json
import pathlib

import pytest
from playwright.sync_api import Page, expect

DATA_FILE = pathlib.Path("generated/quantity.data.json")
if not DATA_FILE.exists():
    pytest.skip("generated/quantity.data.json not found: run python day2.py build", allow_module_level=True)
DATA = json.loads(DATA_FILE.read_text())["records"]


@pytest.mark.parametrize("record", DATA, ids=[r["case_id"] for r in DATA])
def test_quantity_field(page: Page, record):
    page.goto("/cart")
    page.get_by_label("Quantity").fill(str(record["value"]))
    page.get_by_role("button", name="Update").click()
    error = page.get_by_role("alert")
    if record["expected"] == "accept":
        expect(error).to_be_hidden()
    else:
        expect(error).to_be_visible()
```

</details>

**What it does**

- A test written once by a person, fed by data the agent generates (Pattern A).
- Runs once per data record: types the value into the cart's Quantity box, clicks Update, and checks whether an error appears.

**Key lines**

- `pytest.skip(...)` with `allow_module_level=True`: skips cleanly until `build` has generated the data.
- `@pytest.mark.parametrize("record", DATA, ids=[r["case_id"] for r in DATA])`: one test per record, named by its case ID (D-01, D-02, ...).
- `expect(error).to_be_hidden()` / `to_be_visible()`: accepted values show no error; rejected values must show one.

Two provided files connect the browser tests to the shop. `conftest.py` resets the shop before every browser test, so tests never depend on each other. `pytest.ini` holds the shop's usual address.

<details>
<summary><b>Provided</b> · <code>conftest.py</code> · already in your starter: open it and read</summary>

```python
"""Provided: makes `shared` importable, and resets the QA Shop before every browser test."""
import pytest

import starter_path  # noqa: F401


@pytest.fixture(autouse=True)
def fresh_shop(request):
    """Browser tests start from the shop's starting data (one item in the cart, no discount)."""
    if "page" in request.fixturenames:
        request.getfixturevalue("page").request.post("/api/reset")
    yield
```

</details>

### Run the tests against the QA Shop

`test-shop` starts its own QA Shop on a free port, runs `tests/ui` and `tests/generated` in a headless Chromium, then stops the shop. Start with every bug fixed, to prove the tests themselves are right:

```text
$ python day2.py test-shop --no-bugs
QA Shop started at http://127.0.0.1:34923 (bugs fixed)
................
16 passed in 3.98s
```

All green. (The port number changes every run.) Now against the shop as it really is, with its bugs:

```text
$ python day2.py test-shop
QA Shop started at http://127.0.0.1:35589 (with the planted bugs)
...F......F.....
=================================================================== short test summary info ====================================================================
FAILED tests/ui/test_quantity.py::test_quantity_field[D-04] - AssertionError: Locator expected to be visible
FAILED tests/generated/test_shop_12.py::test_tc_003_positive - AssertionError: Locator expected to have text 'This code has expired'
2 failed, 14 passed in 13.86s
```

Two tests fail, and each failure is a bug you can now report. (Each failing check waits up to five seconds for the expected message, so this run is slower.)

| Failing test | What it expected | What the shop did | Bug |
|---|---|---|---|
| `test_quantity_field[D-04]` | Quantity 100 is refused (the maximum is 99) | Accepted it: no error appeared | Quantity range not enforced |
| `test_tc_003_positive` | `SUMMER20` is refused with "This code has expired" | Applied it: "Discount: -$5.00" | Expired code accepted |

Tick both boxes in the **Find these** list. This is why section 6 ran `--no-bugs` first: when a test fails, you need to know whether the test or the app is wrong.

Want to watch? `python day2.py test-shop --headed` opens the browser and slows each step down. Or run the shop yourself in a second terminal (`python ../shared/shop_app/server.py`), and run `python -m pytest tests/ui tests/generated --headed` from this folder: `pytest.ini` points the tests at `http://localhost:8000`.

### Test the checks

The checks are code, so they get unit tests like any other code. No model and no browser: each test gives a check a known-bad input and expects a known problem.

**Step 11 · Write `tests/unit/test_agents.py`**: open the file and replace its TODO line with the code below.  
*Uses:* steps 4, 6, 8, 9, `tests/unit/fixtures/` · *Used by:* `pytest`

<details>
<summary><b>Step 11</b> · <code>tests/unit/test_agents.py</code> · complete file to paste</summary>

```python
"""Section 6: unit tests for each new agent's check, and for the mapping. No model, no browser."""
import json
import pathlib

import pytest

from agents.playwright_script import agent as script_agent
from agents.requirements_enhancement import agent as enhancement_agent
from agents.test_data import agent as data_agent
from chain.mapping import save_test_data, write_generated_test
from shared.agent_base import AgentOutputError

STORY = {"source_id": "SHOP-9",
         "story": "As a user, I want fast search so I can find products easily.",
         "criteria": ["Search returns relevant results", "Search handles errors"]}
QUANTITY = {"name": "quantity", "type": "integer", "min": 1, "max": 99}
FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def reply(data):
    """A fake model that always returns this JSON."""
    return lambda prompt, system=None: json.dumps(data)


# ---------- enhancement: derived_from ----------
def test_dropped_and_invented_criteria_are_reported():
    output = {"refined_criteria": [{"text": "Results appear within 1 second", "derived_from": 1},
                                   {"text": "Search supports voice input", "derived_from": 7}],
              "assumptions": [], "changes": []}
    with pytest.raises(AgentOutputError) as err:
        enhancement_agent.run({**STORY, "analysis": {"issues": []}}, llm=reply(output))
    assert err.value.problems == ["Refined criterion has no valid source: 'Search supports voice input'",
                                  "Original criterion 2 was dropped"]


# ---------- test data: code is the oracle ----------
def test_wrong_label_is_reported():
    record = {"case_id": "D-03", "value": 100, "technique": "boundary", "expected": "accept"}
    assert data_agent.check_record(record, QUANTITY) == \
        "D-03: value 100 is labelled 'accept' but the rules say reject"


def test_text_is_never_a_valid_quantity():
    record = {"case_id": "D-04", "value": "abc", "technique": "partition", "expected": "reject"}
    assert data_agent.check_record(record, QUANTITY) is None


def test_missing_boundary_values_are_reported():
    output = {"records": [{"case_id": "D-01", "field": "quantity", "value": 1,
                           "technique": "boundary", "expected": "accept"}]}
    with pytest.raises(AgentOutputError) as err:
        data_agent.run({"source_id": "SHOP-15", "fields": [QUANTITY]}, llm=reply(output))
    assert err.value.problems == ["quantity: boundary value 0 is missing",
                                  "quantity: boundary value 99 is missing",
                                  "quantity: boundary value 100 is missing"]


# ---------- Playwright script: static checks ----------
def test_missing_test_and_hard_wait_are_reported():
    code = (FIXTURES / "bad_generated_script.txt").read_text()
    assert script_agent.check_playwright_script(code, ["TC-001", "TC-002"]) == [
        "No test function for TC-002 (expected test_tc_002...)",
        "Line 8: hard wait 'wait_for_timeout' is not allowed"]


def test_hard_coded_url_and_syntax_errors_are_reported():
    code = "def test_tc_001_x(page):\n    page.goto('http://localhost:8000/cart')\n"
    assert script_agent.check_playwright_script(code, ["TC-001"]) == [
        "Line 2: hard-coded URL 'http://localhost:8000/cart'; use a path"]
    assert script_agent.check_playwright_script("def test_tc_001(:\n", ["TC-001"])[0] \
        .startswith("Syntax error on line 1")


# ---------- mapping ----------
def test_only_checked_scripts_are_written(tmp_path):
    good = {"file_name": "test_ok.py", "covers": ["TC-001"],
            "code": "def test_tc_001_ok(page):\n    page.goto('/cart')\n"}
    bad = {**good, "file_name": "test_bad.py", "covers": ["TC-001", "TC-002"]}
    assert write_generated_test(good, out_dir=tmp_path).name == "test_ok.py"
    with pytest.raises(AgentOutputError):
        write_generated_test(bad, out_dir=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["test_ok.py"]


def test_test_data_is_saved_for_pattern_a(tmp_path):
    path = save_test_data({"records": []}, "quantity", out_dir=tmp_path)
    assert path.name == "quantity.data.json" and json.loads(path.read_text()) == {"records": []}
```

</details>

**What it does**

- Unit tests for today's checks: each test gives a check a known-bad input and expects a known problem.
- No model and no browser: a fake `llm` returns a fixed reply, and the bad script is a fixture file.

**Key lines**

- `lambda prompt, system=None: json.dumps(data)` (in `reply`): a fake model that always returns this JSON.
- `pytest.raises(AgentOutputError)`: the agent must refuse a reply that breaks the rules.
- `tmp_path`: a temporary folder, so the mapping tests never touch your real `generated/` folder.

```text
$ python -m pytest tests/unit
.................                                                        [100%]
17 passed in 0.10s
```

Seventeen tests: Monday's nine and today's eight.

| | Pattern A: generated data | Pattern B: generated scripts |
|---|---|---|
| What the agent produces | JSON data | Python code |
| Human review effort | Low (review the test once) | Higher (review each file) |
| Flexibility | Fixed test shape | Any test shape |
| Best for | Data-driven checks on one form or flow | New flows from new stories |

**Mapping rules**

- Keep generated files in their own folder (`generated/`, `tests/generated/`) so they are never confused with hand-written code.
- Keep the **TC ID in the test name or parametrize ID**. Test reports then trace back to test cases, and test cases trace back to Jira.
- Commit generated files so changes show up in code review.

---

## 7. The live run

Everything so far ran with `--fake`. Now the real thing. From `day-2`:

```text
python day2.py build
python day2.py test-shop --no-bugs
python day2.py test-shop
```

`build` makes about ten Claude Code calls (more if a reply fails a check and is retried), so it takes a few minutes. It overwrites the fake's files in `generated/` and `tests/generated/`. Then:

1. **Read the generated files** in `tests/generated/` before you trust them, as you would review a colleague's pull request. Are the assertions the ones the story asks for?
2. **Run `--no-bugs` first.** If a generated test fails against the fixed shop, the *test* is wrong: a wrong locator, or a wrong message. That is what static checks can't catch. Fix it by improving the instructions or the page context, then build again.
3. **Then run with the bugs.** Did Claude's tests find the same two bugs as the fake's? If one bug was missed, which test case would have caught it?

Results vary between runs. That variation is exactly what Week 10 (evaluating agent output) measures.

---

## Today's files: what uses what

| File | You write or provided | Uses | Used by |
|---|---|---|---|
| `agents/requirements_analysis/` | provided | `shared/agent_base.py` | `day2.py analyze`, `build` |
| `agents/requirements_enhancement/instructions.md`, `agent.py` | steps 3, 4 | `shared/agent_base.py` | `day2.py enhance`, tests |
| `agents/test_case_designer/` | provided | `shared/agent_base.py` | `day2.py design`, `script`, `build` |
| `agents/test_data/instructions.md`, `agent.py` | steps 5, 6 | `shared/agent_base.py` | `day2.py check-data`, `data`, `build`, tests |
| `agents/playwright_script/instructions.md`, `agent.py` | steps 7, 8 | `shared/agent_base.py` | `day2.py check-script`, `script`, `chain/mapping.py`, tests |
| `chain/mapping.py` | step 9 | step 8, `AgentOutputError` | `day2.py build`, tests |
| `tests/ui/test_quantity.py` | step 10 | `generated/quantity.data.json` | `day2.py test-shop` |
| `tests/unit/test_agents.py` | step 11 | steps 4, 6, 8, 9 | `pytest` |
| `data/pages.json` | provided | — | `day2.py data`, `script`, `build` |
| `conftest.py`, `pytest.ini` | provided | `shared/shop_app` (`/api/reset`) | every browser test |
| `chain/*` (Monday), `shared/*`, `day2.py` | provided | `shared/llm.py` (Claude Code) or `shared/fake_llm.py` | `day2.py` |

| Command | Calls the model? |
|---|---|
| `python day2.py check-data` / `check-script FILE` | No |
| `python day2.py <command> --fake` | No (`shared/fake_llm.py`) |
| `python day2.py analyze` / `enhance` / `design` / `data` / `script` | Yes: 4 / 2 / 1 / 1 / 2 Claude Code calls |
| `python day2.py build` | Yes: about 10 Claude Code calls |
| `python day2.py test-shop` / `python -m pytest tests/unit` | No |

---

## Use cases

- **New feature intake:** analysis → enhancement (human-approved) → test cases → data + scripts, ready on day one of the sprint.
- **Form-heavy apps:** the data agent plus Pattern A gives broad boundary coverage with one reviewed test.
- **Legacy manual suites:** feed existing manual test cases straight into the Playwright script agent to start automating them.

---

## Key takeaways

- Each agent gets a **purpose-built check**: real quotes for analysis, `derived_from` for enhancement, rule-based labels for data, `ast` checks for code.
- **Human gates** belong where an agent changes what "correct" means (enhanced requirements).
- Generated code is **untrusted** until static checks, review, and a real run, first against a known-good version of the app.
- Turning output into tests is **deterministic code**. Keep TC IDs visible in test names for traceability.

### Check your understanding

1. Why does the enhancement agent need `derived_from` and `assumptions[]`?
2. What can `ast`-based checks prove about a generated script, and what can they not prove?
3. When would you choose generated data (Pattern A) over generated scripts (Pattern B)?
4. A generated test fails. How do you decide whether the test or the app is wrong?

---

## Sources & further reading (optional)

- Playwright (Python) — *Writing tests*: https://playwright.dev/python/docs/writing-tests
- Playwright (Python) — *Pytest plugin reference*: https://playwright.dev/python/docs/test-runners
- pytest — *How to parametrize fixtures and test functions*: https://docs.pytest.org/en/stable/how-to/parametrize.html
- Python docs — `ast` module: https://docs.python.org/3/library/ast.html
- Faker — Python library docs: https://faker.readthedocs.io/en/master/
- Anthropic — *Building effective agents*: https://www.anthropic.com/research/building-effective-agents
