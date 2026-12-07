# Week 8 · Day 5 — Building a First QA Agent

> - **Module:** Generative AI & AI-Augmented Quality Engineering
> - **Builds on:** W8 D4 (agent anatomy: instructions, templates, IO contracts, JSON Schema, sample pairs) · W8 D2 (format locking, defensive parsing) · W4 (pytest, fixtures, `unittest.mock`)
> - **Sets up:** W9 D1 (chaining agents) · W9 D2 (a family of test design agents)
> - **Deferred to:** W9 D1 (retries and error handling across a chain) · W9 D4 (running agents in CI/CD) · W10 (scoring output *quality* with evaluation frameworks)

---

## Learning objectives

By the end of this reading you will be able to:

1. Turn an agent spec into files: instructions, prompt template, and schemas.
2. Implement the agent pipeline in Python: validate input, render, call, parse, validate output.
3. Write a reusable validation module and a command-line validation script.
4. Run an agent against a folder of real QA requirements and save the results.
5. Unit-test an agent without calling a real model.
6. Refine an agent systematically using its failure data.

---

## Overview

Yesterday you designed a **test case designer** agent on paper. Today you build it.

You start from a **starter folder**, [`week-08/starter/day-5/qa-agent/`](starter/day-5/qa-agent/). It already contains everything that is not today's topic: the model call, the test data, a fake model and some empty package files. The **nine files you write** are already there too, each holding a single `TODO` line. For each step below, open the file the step names and **replace everything in it** with the code from the step's collapsible block (click ▶ to open it).

```text
qa-agent/
├── requirements.txt                       provided   Python packages
├── check_progress.py                      provided   shows which steps you have finished
├── shared/
│   ├── __init__.py                        provided   (empty)
│   └── llm.py                             provided   call_llm(): the model call (Claude Code)
├── agents/
│   ├── __init__.py                        provided   (empty)
│   └── test_case_designer/
│       ├── __init__.py                    provided   (empty)
│       ├── instructions.md                step 4     YOU WRITE: role, task, rules, output
│       ├── prompt_template.txt            step 5     YOU WRITE: $story, $criteria, $schema
│       ├── input.schema.json              step 6     YOU WRITE: input contract
│       ├── output.schema.json             step 7     YOU WRITE: output contract (from Day 4)
│       ├── validation.py                  step 9     YOU WRITE: parse + schema + business rules
│       ├── agent.py                       step 12    YOU WRITE: the pipeline
│       └── samples/                       provided   known-good input/output pairs
├── validate_output.py                     step 10    YOU WRITE: CLI validation script
├── out.json                               provided   a bad output to practise on
├── requirements/*.json                    provided   six stories to run the agent against
├── fake_llm.py                            provided   scripted model for offline runs
├── run_agent.py                           step 15    YOU WRITE: batch runner
└── tests/
    ├── test_agent.py                      step 16    YOU WRITE: unit tests with a fake model
    └── test_samples.py                    provided   checks the samples
```

The finished project is in [`examples/week-08/qa-agent/`](../examples/week-08/qa-agent/). Every file there is identical to the code on this page, so you can compare your work with it.

Everything except one line of `agent.py` is ordinary Python you already know. The model call is the only non-deterministic part, and the code around it keeps it in check.

---

## Why it matters

- **This is the pattern for the rest of the course.** Every agent in Week 9 (requirements, test data, Playwright scripts, API tests) uses this same structure.
- **Validation makes AI output safe to automate.** An agent that fails loudly on bad output can be trusted in a pipeline. One that fails silently cannot.
- **Testable agents are maintainable agents.** If you can unit-test the agent without a model, you can change it with confidence.

---

## Set up the project

**Step 1 · Copy the starter to your workspace**, so the original stays clean if you want to start again. In PowerShell, from the course folder:

```powershell
mkdir $HOME\qa-course -Force
Copy-Item -Recurse week-08\starter\day-5\qa-agent $HOME\qa-course\qa-agent
cd $HOME\qa-course\qa-agent
```

On macOS, Linux or Git Bash: `mkdir -p ~/qa-course && cp -r week-08/starter/day-5/qa-agent ~/qa-course/qa-agent && cd ~/qa-course/qa-agent`

From now on, **every command runs from inside `qa-agent`**. Python finds the `shared` and `agents` packages from there.

**Step 2 · Install the packages and check your progress**

```text
pip install -r requirements.txt
python check_progress.py
```

`check_progress.py` lists every step you write, marks the ones you have finished, and names the next one. Run it after each step. It only reads your files.

<details>
<summary><b>Provided</b> · <code>requirements.txt</code> · already in your starter: open it and read</summary>

```text
# Python packages for the Week 8 Day 5 agent.
# Live runs also need Claude Code (the `claude` command), which is installed separately.
jsonschema==4.26.0
pytest==9.2.0
```

</details>

**Step 3 · Read the model call** (provided). `call_llm()` is the **only** place that talks to a model. It runs Claude Code as `claude -p` with no tools, so Claude Code behaves like a plain model: it receives the prompt and the instructions, and returns text. Every other file only sees a function that takes a prompt and returns a string. For live runs you need Claude Code installed and signed in. Offline runs (step 15) and unit tests (step 16) never call it.

<details>
<summary><b>Provided</b> · <code>shared/llm.py</code> · already in your starter: open it and read</summary>

```python
"""call_llm(): send one prompt to the model and return its reply as text.

The model is Claude Code, run as `claude -p` with no tools, so it behaves like a
plain model: it only sees the prompt and cannot touch your files. You must have
Claude Code installed and signed in. Offline runs use --fake and never call this.
(A short version of the repo's shared/llm.py, which adds options for CI.)
"""
import json
import os
import shutil
import subprocess
import tempfile


class LLMError(RuntimeError):
    """The model call itself failed: not installed, not signed in, timeout."""


def call_llm(prompt: str, *, system: str | None = None, temperature: float = 0.0) -> str:
    claude = shutil.which("claude")
    if claude is None:
        raise LLMError("Claude Code (`claude`) was not found. Install it, or run with --fake.")

    with tempfile.TemporaryDirectory() as folder:      # empty folder: no project files loaded
        command = [claude, "-p", "--output-format", "json",
                   "--tools", "", "--max-turns", "1", "--no-session-persistence"]
        if system:
            system_file = os.path.join(folder, "system.txt")
            with open(system_file, "w", encoding="utf-8") as f:
                f.write(system)
            command += ["--system-prompt-file", system_file]
        try:
            done = subprocess.run(command, input=prompt, capture_output=True, text=True,
                                  encoding="utf-8", cwd=folder, timeout=180)
        except subprocess.TimeoutExpired as err:
            raise LLMError("Claude Code did not reply within 180 seconds") from err

    try:
        result = json.loads(done.stdout)
    except json.JSONDecodeError:
        raise LLMError(f"Claude Code failed: {(done.stderr or done.stdout)[:300]}") from None
    if result.get("is_error"):
        raise LLMError(f"Claude Code returned an error: {result.get('result')}")
    return result["result"]
```

</details>

---

## 1. Building agent instructions

Save the instructions from Day 4 as a file, so they are versioned and reviewed like code.

**Step 4 · Write `agents/test_case_designer/instructions.md`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `agent.py` (sent as the system prompt)

<details>
<summary><b>Step 4</b> · <code>agents/test_case_designer/instructions.md</code> · complete file to paste</summary>

```text
ROLE: You are a senior QA analyst who writes black-box functional test cases.
TASK: Given one user story and its numbered acceptance criteria, produce test
cases that cover every criterion.
RULES:
- Cover each criterion with at least one positive and one negative test case,
  and record its number in "covers_criterion".
- Use only behavior stated in the story. If something is unclear, add it to
  "open_questions" instead of guessing.
- Priority must be one of: high, medium, low.
OUTPUT: Return ONLY a JSON object that matches the provided schema.
No markdown fences. No commentary.
```

</details>

**Checklist before moving on**

- Does every rule map to something the validation code checks? If a rule cannot be checked, consider whether it belongs.
- Is there exactly **one** task?
- Is there an outlet for uncertainty (`open_questions`)?

---

## 2. Creating reusable prompt templates

The template holds the *variable* part of the prompt. Keep it in its own file.

**Step 5 · Write `agents/test_case_designer/prompt_template.txt`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `agent.py` (fills `$story`, `$criteria`, `$schema`)

<details>
<summary><b>Step 5</b> · <code>agents/test_case_designer/prompt_template.txt</code> · complete file to paste</summary>

```text
User story:
$story

Acceptance criteria:
$criteria

Return JSON that matches this schema:
$schema
```

</details>

The agent fills it with `string.Template.substitute()`. The schema goes in as a *value*, so its `"$schema"` key does not clash with template placeholders (see the Day 4 note on `$`).

**Reusability** comes from keeping templates small and generic. The same template works for any story. A different agent (say, test data generation) gets its own template and its own schemas, but the same pipeline code pattern.

---

## 3. Implementing IO contracts

Two contracts, both JSON Schema files.

**Input contract.** Reject bad input before spending a model call on it: a story of at least 10 characters, and at least one acceptance criterion.

**Step 6 · Write `agents/test_case_designer/input.schema.json`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `agent.py` (checks every story before the model call)

<details>
<summary><b>Step 6</b> · <code>agents/test_case_designer/input.schema.json</code> · complete file to paste</summary>

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["story", "criteria"],
  "properties": {
    "story":    { "type": "string", "minLength": 10 },
    "criteria": { "type": "array", "minItems": 1,
                  "items": { "type": "string", "minLength": 3 } }
  }
}
```

</details>

**Output contract.** The `output.schema.json` you designed on Day 4, unchanged.

**Step 7 · Write `agents/test_case_designer/output.schema.json`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `agent.py` (in the prompt, and to check the reply), `validate_output.py`, `tests/test_samples.py`

<details>
<summary><b>Step 7</b> · <code>agents/test_case_designer/output.schema.json</code> · complete file to paste</summary>

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["test_cases", "open_questions"],
  "additionalProperties": false,
  "properties": {
    "test_cases": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["id", "title", "covers_criterion", "type",
                     "steps", "expected_result", "priority"],
        "additionalProperties": false,
        "properties": {
          "id":               { "type": "string", "pattern": "^TC-[0-9]{3}$" },
          "title":            { "type": "string", "minLength": 5 },
          "covers_criterion": { "type": "integer", "minimum": 1 },
          "type":             { "enum": ["positive", "negative"] },
          "steps":            { "type": "array", "minItems": 1, "items": { "type": "string" } },
          "expected_result": { "type": "string", "minLength": 3 },
          "priority":        { "enum": ["high", "medium", "low"] }
        }
      }
    },
    "open_questions": { "type": "array", "items": { "type": "string" } }
  }
}
```

</details>

---

## 4. Agent output validation

All validation lives in one module, so the agent, the CLI script, and the tests share it. (The empty `__init__.py` files in `agents/` and `agents/test_case_designer/` are provided: they make `from agents.test_case_designer.validation import ...` work.)

**Step 9 · Write `agents/test_case_designer/validation.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `jsonschema` · *Used by:* `agent.py`, `validate_output.py`, `tests/test_samples.py`

<details>
<summary><b>Step 9</b> · <code>agents/test_case_designer/validation.py</code> · complete file to paste</summary>

```python
"""All checks on the agent's output, shared by agent.py, validate_output.py and the tests."""
import json

from jsonschema import Draft202012Validator


def parse_json_reply(reply: str):
    """Day 2: tolerate markdown fences, fail loudly on anything else."""
    text = reply.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        return json.loads(text)
    except json.JSONDecodeError as err:
        raise ValueError(f"Reply is not valid JSON: {err}") from err


def schema_errors(schema: dict, data) -> list[str]:
    """Every JSON Schema violation, as 'path: message' strings."""
    return [
        f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
        for e in Draft202012Validator(schema).iter_errors(data)
    ]


def business_rules(output: dict, criteria: list[str]) -> list[str]:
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
```

</details>

`business_rules` is exactly the function from Day 4, section 6. Validation runs in a fixed order, and each layer assumes the previous one passed:

| Layer | Function | Catches | Example failure |
|---|---|---|---|
| 1. Parse | `parse_json_reply` | Not JSON at all | `"Sure! Here are your tests..."` |
| 2. Schema | `schema_errors` | Wrong shape, type, or value | `priority: "urgent"` |
| 3. Business rules | `business_rules` | Valid shape, wrong content logic | Criterion 2 has no negative case |

---

## 5. Building validation scripts

A **validation script** checks any saved output file from the command line. This is useful for reviewing past runs, checking hand-edited outputs, and (in Week 9) gating CI jobs.

**Step 10 · Write `validate_output.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `validation.py`, `output.schema.json` · *Used by:* you, from the command line

<details>
<summary><b>Step 10</b> · <code>validate_output.py</code> · complete file to paste</summary>

```python
"""Check a saved agent output file against the contract and the rules.

Usage: python validate_output.py <requirement.json> <output.json>
"""
import json
import pathlib
import sys

from agents.test_case_designer.validation import business_rules, schema_errors

OUTPUT_SCHEMA = json.loads(
    pathlib.Path("agents/test_case_designer/output.schema.json").read_text())

requirement = json.loads(pathlib.Path(sys.argv[1]).read_text())
output = json.loads(pathlib.Path(sys.argv[2]).read_text())

problems = schema_errors(OUTPUT_SCHEMA, output)
if not problems:
    problems = business_rules(output, requirement["criteria"])

for problem in problems:
    print(f"FAIL  {problem}")
print("PASS" if not problems else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
```

</details>

To try it you need two files, both provided: a requirement (`requirements/discount.json`) and an output to check against it (`out.json`). The output is deliberately wrong: it has only positive test cases.

<details>
<summary><b>Provided</b> · <code>requirements/discount.json</code> · already in your starter: open it and read</summary>

```json
{
  "story": "As a shopper, I want to apply a discount code at checkout.",
  "criteria": [
    "A valid code reduces the order total",
    "An expired code shows an error"
  ]
}
```

</details>

<details>
<summary><b>Provided</b> · <code>out.json</code> · already in your starter: open it and read</summary>

```json
{
  "test_cases": [
    {
      "id": "TC-001",
      "title": "Valid code reduces the total",
      "covers_criterion": 1,
      "type": "positive",
      "steps": [
        "Add an item to the cart",
        "Go to checkout",
        "Enter a valid discount code",
        "Click Apply"
      ],
      "expected_result": "The order total is reduced by the code's discount",
      "priority": "high"
    },
    {
      "id": "TC-003",
      "title": "Expired code shows an error",
      "covers_criterion": 2,
      "type": "positive",
      "steps": [
        "Add an item to the cart",
        "Go to checkout",
        "Enter an expired discount code",
        "Click Apply"
      ],
      "expected_result": "An error message says the code has expired",
      "priority": "high"
    }
  ],
  "open_questions": []
}
```

</details>

**Run it:**

```text
$ python validate_output.py requirements/discount.json out.json
FAIL  Criterion 1 has no negative test case
FAIL  Criterion 2 has no negative test case
2 problem(s)
```

The **non-zero exit code** matters. CI tools (Week 7) treat any non-zero exit as a failed job.

---

## 6. The agent pipeline

Now connect the parts. This follows the architecture diagram from Day 4 step by step.

**Step 12 · Write `agents/test_case_designer/agent.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `instructions.md`, `prompt_template.txt`, `input.schema.json`, `output.schema.json`, `validation.py`, `shared/llm.py` · *Used by:* `run_agent.py`, `tests/test_agent.py`

<details>
<summary><b>Step 12</b> · <code>agents/test_case_designer/agent.py</code> · complete file to paste</summary>

```python
"""The test case designer agent: validate input, render, call the model, parse, validate output."""
import json
import pathlib
from string import Template

from shared.llm import call_llm
from agents.test_case_designer.validation import (
    business_rules, parse_json_reply, schema_errors)

HERE = pathlib.Path(__file__).parent
INSTRUCTIONS = (HERE / "instructions.md").read_text()
TEMPLATE = Template((HERE / "prompt_template.txt").read_text())
INPUT_SCHEMA = json.loads((HERE / "input.schema.json").read_text())
OUTPUT_SCHEMA = json.loads((HERE / "output.schema.json").read_text())


class AgentOutputError(Exception):
    """The model replied, but the reply broke the output contract."""

    def __init__(self, problems: list[str], raw_reply: str):
        super().__init__("; ".join(problems))
        self.problems = problems
        self.raw_reply = raw_reply


def run(story_input: dict, llm=None) -> dict:
    llm = llm or call_llm  # tests pass a fake; production uses the real model

    # 1. Validate input against the input contract
    problems = schema_errors(INPUT_SCHEMA, story_input)
    if problems:
        raise ValueError(f"Invalid input: {problems}")

    # 2. Render the prompt template
    criteria = story_input["criteria"]
    prompt = TEMPLATE.substitute(
        story=story_input["story"],
        criteria="\n".join(f"{n}. {c}" for n, c in enumerate(criteria, start=1)),
        schema=json.dumps(OUTPUT_SCHEMA, indent=2),
    )

    # 3. Call the model with the agent's instructions
    reply = llm(prompt, system=INSTRUCTIONS)

    # 4. Parse, then 5. validate structure, then business rules
    try:
        output = parse_json_reply(reply)
    except ValueError as err:
        raise AgentOutputError([str(err)], reply) from err
    problems = schema_errors(OUTPUT_SCHEMA, output)
    if not problems:  # business rules assume the structure is valid
        problems = business_rules(output, criteria)
    if problems:
        raise AgentOutputError(problems, reply)
    return output
```

</details>

What happens when `run()` is called:

| Order | Line(s) | Uses |
|---|---|---|
| 1 | `schema_errors(INPUT_SCHEMA, story_input)` | `input.schema.json` |
| 2 | `TEMPLATE.substitute(...)` | `prompt_template.txt`, `output.schema.json` |
| 3 | `llm(prompt, system=INSTRUCTIONS)` | `instructions.md`, then `call_llm` or a fake |
| 4 | `parse_json_reply(reply)` | `validation.py` |
| 5 | `schema_errors(OUTPUT_SCHEMA, output)`, then `business_rules(...)` | `output.schema.json`, `validation.py` |

Two design choices to notice:

- **`llm` is a parameter.** The agent does not care which model it talks to. `run_agent.py --fake` and the tests hand it a fake; otherwise it uses `call_llm`.
- **Errors keep the raw reply.** When the agent fails, you can see exactly what the model said. That is your main debugging evidence.

---

## 7. Executing agents against QA requirements

The six stories in `requirements/` (provided) each match the input contract.

**Choose requirement files the way you choose test inputs:** cover each input partition at least once (equivalence partitioning, Week 3), including the awkward and invalid ones. Two happy-path stories prove very little.

| File | Partition | What a good run looks like |
|---|---|---|
| `discount.json` | Clear story, 2 criteria | Pass |
| `deactivate.json` | Clear story, 1 criterion | Pass, with every test case pointing to criterion 1 |
| `password.json` | Many criteria (5) | Pass only if all 5 criteria get a positive and a negative case |
| `quantity.json` | Boundary-heavy (1 to 99) | Pass, with boundary values (0, 1, 99, 100) in the steps |
| `search.json` | Ambiguous ("fast", "relevant") | Pass **with** `open_questions` filled in, not invented rules |
| `empty_criteria.json` | Invalid input | Rejected **before** the model is called |

<details>
<summary><b>Provided</b> · <code>requirements/deactivate.json</code> · already in your starter: open it and read</summary>

```json
{
  "story": "As an admin, I can deactivate a user account.",
  "criteria": [
    "Deactivated users cannot log in"
  ]
}
```

</details>

<details>
<summary><b>Provided</b> · <code>requirements/password.json</code> · already in your starter: open it and read</summary>

```json
{
  "story": "As a new user, I want to set a password when I sign up.",
  "criteria": [
    "The password must be 8 to 64 characters long",
    "The password must contain at least one uppercase letter",
    "The password must contain at least one digit",
    "The password must contain at least one symbol",
    "The password must not contain the username"
  ]
}
```

</details>

<details>
<summary><b>Provided</b> · <code>requirements/quantity.json</code> · already in your starter: open it and read</summary>

```json
{
  "story": "As a shopper, I want to change the quantity of an item in my cart.",
  "criteria": [
    "The quantity field accepts whole numbers from 1 to 99",
    "A quantity outside 1 to 99 shows an error and keeps the previous quantity"
  ]
}
```

</details>

<details>
<summary><b>Provided</b> · <code>requirements/search.json</code> · already in your starter: open it and read</summary>

```json
{
  "story": "As a user, I want fast search so I can find products easily.",
  "criteria": [
    "Search returns relevant results",
    "Search handles errors"
  ]
}
```

</details>

<details>
<summary><b>Provided</b> · <code>requirements/empty_criteria.json</code> · already in your starter: open it and read</summary>

```json
{
  "story": "As a user, I want to export my order history.",
  "criteria": []
}
```

</details>

Keep this set small and fixed, and re-run it whenever you change the instructions or template. Building larger evaluation sets with expected answers is covered in Week 10.

To run the whole batch offline you need a **fake model** (provided). It reads the story from the prompt and writes test cases the way a model might, including two mistakes real models often make, so you can watch validation catch them.

<details>
<summary><b>Provided</b> · <code>fake_llm.py</code> · already in your starter: open it and read</summary>

```python
"""A scripted stand-in for the model, so run_agent.py works offline (--fake).

It reads the story and criteria from the prompt and writes test cases the way
a model might, including two mistakes real models often make, so you can watch
validation catch them:

- a story with one criterion gets test cases for a criterion 2 that does not exist;
- a story with five or more criteria stops after criterion 4.

Vague words ("fast", "relevant", "handles errors") become open questions, and
criteria with a numeric range get an extra boundary test case.

It is a TEST DOUBLE: it proves the pipeline (render, parse, validate, save),
not whether a model writes good tests. Run without --fake to use Claude Code.
"""
import json
import re

VAGUE = {"fast": "What response time counts as 'fast'?",
         "relevant": "How is 'relevant' measured?",
         "handles errors": "Which errors must be handled, and what should the user see?"}


def fake_llm(prompt: str, system: str | None = None, temperature: float = 0.0) -> str:
    story = prompt.split("User story:\n", 1)[1].split("\n\n", 1)[0]
    block = prompt.split("Acceptance criteria:\n", 1)[1].split("\n\n", 1)[0]
    criteria = [re.sub(r"^\d+\.\s*", "", line) for line in block.splitlines()]

    numbers = list(range(1, len(criteria) + 1))
    if len(criteria) == 1:
        numbers.append(2)             # mistake: invents a second criterion
    if len(criteria) >= 5:
        numbers = numbers[:4]         # mistake: runs out before the last criterion

    cases = []
    for number in numbers:
        text = criteria[number - 1] if number <= len(criteria) else story
        kinds = ["positive", "negative"]
        if re.search(r"\d+ to \d+", text):
            kinds.append("negative")  # an extra boundary case for ranges
        for kind in kinds:
            cases.append({"id": f"TC-{len(cases) + 1:03d}",
                          "title": f"{kind.capitalize()} check: {text[:40]}",
                          "covers_criterion": number, "type": kind,
                          "steps": ["Open the page", f"Exercise: {text}"],
                          "expected_result": "Behaves as the criterion states" if kind == "positive"
                          else "The invalid action is refused with a clear message",
                          "priority": "high" if kind == "positive" else "medium"})

    everything = (story + " " + " ".join(criteria)).lower()
    questions = [q for word, q in VAGUE.items() if word in everything]
    return json.dumps({"test_cases": cases, "open_questions": questions}, indent=2)
```

</details>

Now write the batch runner. It runs the agent over every requirement file and saves the results.

**Step 15 · Write `run_agent.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `agent.py`, `shared/llm.py`, `fake_llm.py` (with `--fake`), `requirements/*.json` · *Used by:* you, from the command line

<details>
<summary><b>Step 15</b> · <code>run_agent.py</code> · complete file to paste</summary>

```python
"""Run the agent against every requirement file and save the results."""
import datetime
import json
import pathlib
import sys

from agents.test_case_designer.agent import AgentOutputError, run
from shared.llm import LLMError

llm = None                               # None = the real model through call_llm (Claude Code)
mode = "live"
if "--fake" in sys.argv:
    from fake_llm import fake_llm as llm   # offline: scripted replies, same every run
    mode = "fake"

stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
run_dir = pathlib.Path("runs") / f"{stamp}-{mode}"     # e.g. runs/20261119-110007-fake
run_dir.mkdir(parents=True, exist_ok=True)

passed = failed = rejected = 0
for req_file in sorted(pathlib.Path("requirements").glob("*.json")):
    try:
        requirement = json.loads(req_file.read_text())
        output = run(requirement, llm=llm)
        (run_dir / f"{req_file.stem}.output.json").write_text(json.dumps(output, indent=2))
        print(f"PASS      {req_file.name}: {len(output['test_cases'])} test cases, "
              f"{len(output['open_questions'])} open questions")
        passed += 1
    except AgentOutputError as err:      # model replied, but broke the output contract
        (run_dir / f"{req_file.stem}.error.json").write_text(
            json.dumps({"problems": err.problems, "raw_reply": err.raw_reply}, indent=2))
        print(f"FAIL      {req_file.name}: {err.problems}")
        failed += 1
    except ValueError as err:            # broken file or invalid input: never sent to the model
        print(f"REJECTED  {req_file.name}: {err}")
        rejected += 1
    except LLMError as err:              # the model call itself failed: stop the whole batch
        print(f"MODEL ERROR {req_file.name}: {err}")
        print("Check that Claude Code is installed and signed in, or run with --fake.")
        sys.exit(2)

print(f"\n{passed} passed, {failed} failed, {rejected} rejected -> {run_dir}")
```

</details>

The runner sorts every outcome into one of four kinds:

| Printed | Meaning | What happens next |
|---|---|---|
| `PASS` | Valid output | Saved as `runs/<run>/<story>.output.json` |
| `FAIL` | The model replied, but broke the contract or the rules | Problems and the raw reply saved as `<story>.error.json`; the batch continues |
| `REJECTED` | Bad input file: never sent to the model | Printed; the batch continues. (`json.JSONDecodeError` is a kind of `ValueError`, so a malformed file lands here too.) |
| `MODEL ERROR` | The model call itself failed (Claude Code missing, not signed in, timeout) | The batch stops with exit code 2: every other story would fail the same way |

**Run it, offline first:**

```text
$ python run_agent.py --fake
FAIL      deactivate.json: ['TC-003 points to criterion 2, which does not exist', 'TC-004 points to criterion 2, which does not exist']
PASS      discount.json: 4 test cases, 0 open questions
REJECTED  empty_criteria.json: Invalid input: ['criteria: [] should be non-empty']
FAIL      password.json: ['Criterion 5 has no negative test case', 'Criterion 5 has no positive test case']
PASS      quantity.json: 6 test cases, 0 open questions
PASS      search.json: 4 test cases, 3 open questions

3 passed, 2 failed, 1 rejected -> runs/20261119-110007-fake
```

The fake invented a criterion 2 for the one-criterion story and stopped after criterion 4 of the password story. Validation caught both. Open the new `runs/<timestamp>-fake/` folder: each story has an `.output.json`, or an `.error.json` file with the problems and the raw reply.

**Then live, with Claude Code:**

```text
$ python run_agent.py
```

Each story is now one `claude -p` call (a few seconds each). The results go to `runs/<timestamp>-live/`. They will differ from the fake's, and may differ between two live runs: compare the folders. *(The live run was **not run** for this lesson; it needs your Claude Code login.)* If it prints `MODEL ERROR`, Claude Code is not installed or not signed in: run `claude` once to sign in, or keep working with `--fake`.

| Command | Model | Use it for |
|---|---|---|
| `python run_agent.py --fake` | `fake_llm.py` | Seeing the whole pipeline in seconds, offline, with the same output every time |
| `python run_agent.py` | Claude Code, through `call_llm` | The real thing: results vary between runs |

Passing validation means the output is **well-formed and follows the rules**. A human still reviews the content (Day 3, section 6).

---

## 8. Agent testing and refinement

### Testing without a model

Unit tests must be fast, free, and repeatable, so they never call a real model. Each test passes a fake `llm` that returns a canned reply.

**Step 16 · Write `tests/test_agent.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `agent.py` · *Used by:* `pytest`

<details>
<summary><b>Step 16</b> · <code>tests/test_agent.py</code> · complete file to paste</summary>

```python
"""Unit tests for the agent. A fake llm returns canned replies, so no model is called."""
import json

import pytest

from agents.test_case_designer.agent import AgentOutputError, run

STORY = {"story": "As a shopper, I want to apply a discount code at checkout.",
         "criteria": ["A valid code reduces the order total",
                      "An expired code shows an error"]}

def case(id_, criterion, kind):
    return {"id": id_, "title": f"Discount check {id_}", "covers_criterion": criterion,
            "type": kind, "steps": ["Go to checkout", "Enter code"],
            "expected_result": "As specified", "priority": "high"}

GOOD = {"test_cases": [case("TC-001", 1, "positive"), case("TC-002", 1, "negative"),
                       case("TC-003", 2, "positive"), case("TC-004", 2, "negative")],
        "open_questions": []}

def fake_llm(reply: str):
    return lambda prompt, system=None: reply

def test_valid_reply_is_returned():
    assert run(STORY, llm=fake_llm(json.dumps(GOOD))) == GOOD

def test_prose_reply_is_rejected():
    with pytest.raises(AgentOutputError, match="not valid JSON"):
        run(STORY, llm=fake_llm("Sure! Here are your test cases..."))

def test_missing_negative_case_is_rejected():
    bad = {**GOOD, "test_cases": GOOD["test_cases"][:3]}  # drop TC-004
    with pytest.raises(AgentOutputError) as err:
        run(STORY, llm=fake_llm(json.dumps(bad)))
    assert "Criterion 2 has no negative test case" in err.value.problems

def test_bad_input_never_reaches_the_model():
    def exploding_llm(prompt, system=None):
        raise AssertionError("model should not be called")
    with pytest.raises(ValueError, match="Invalid input"):
        run({"story": "too short", "criteria": []}, llm=exploding_llm)
```

</details>

**Run it:**

```bash
python -m pytest tests
```

This runs your `test_agent.py` and the provided `test_samples.py`. That second file checks that every sample output in `samples/` still passes your contract and rules (Day 4, section 7), so samples and schemas never drift apart.

Use `python -m pytest`, not a bare `pytest`. It adds the current folder to Python's import path. A bare `pytest` may fail with `ModuleNotFoundError: No module named 'agents'`.

These tests check **your code**: parsing, contracts, rules, and error handling. They do not check whether the model is good at writing test cases. Measuring that is the subject of Week 10.

You can also patch the module-level function with `unittest.mock` (Week 4): `mock.patch("agents.test_case_designer.agent.call_llm", return_value=reply)`.

<details>
<summary><b>Provided</b> · <code>tests/test_samples.py</code> · already in your starter: open it and read</summary>

```python
"""W8 D4 section 7: every known-good sample output must pass the contract and the rules."""
import json
import pathlib

from jsonschema import Draft202012Validator

from agents.test_case_designer.validation import business_rules

AGENT = pathlib.Path("agents/test_case_designer")
OUTPUT_SCHEMA = json.loads((AGENT / "output.schema.json").read_text())


def test_sample_outputs_match_contract():
    for sample in (AGENT / "samples").glob("*.output.json"):
        data = json.loads(sample.read_text())
        errors = list(Draft202012Validator(OUTPUT_SCHEMA).iter_errors(data))
        assert not errors, f"{sample.name}: {[e.message for e in errors]}"


def test_sample_outputs_follow_business_rules():
    for sample in (AGENT / "samples").glob("*.output.json"):
        source = sample.with_name(sample.name.replace(".output.", ".input."))
        criteria = json.loads(source.read_text())["criteria"]
        assert business_rules(json.loads(sample.read_text()), criteria) == [], sample.name
```

</details>

### Refining the agent

After a batch run, group the failures and fix the **most common category first**, changing one thing at a time:

| Failure pattern in `runs/` | Likely fix |
|---|---|
| Reply not JSON / wrapped in prose | Restate the format at the end of the template; add a one-line example |
| Wrong enum values (`"urgent"`) | List allowed values in the instructions as well as the schema |
| Missing negative cases | Add a few-shot sample pair that shows both types per criterion |
| Criterion numbers out of range | Number the criteria clearly in the template (already done) |
| Valid but shallow cases | Add the test design technique to the instructions; review samples |

After each change, **re-run the full requirement set**, not just the story that failed. A fix for one story can break another. Commit the prompt change and the run results together so the history explains itself.

---

## Your finished project: what uses what

| File | You write or provided | Uses | Used by |
|---|---|---|---|
| `shared/llm.py` | provided | Claude Code | `agent.py` (live runs), `run_agent.py` (`LLMError`) |
| `agents/test_case_designer/instructions.md` | step 4 | — | `agent.py` |
| `agents/test_case_designer/prompt_template.txt` | step 5 | — | `agent.py` |
| `agents/test_case_designer/input.schema.json` | step 6 | — | `agent.py` |
| `agents/test_case_designer/output.schema.json` | step 7 | — | `agent.py`, `validate_output.py`, `tests/test_samples.py` |
| `agents/test_case_designer/validation.py` | step 9 | `jsonschema` | `agent.py`, `validate_output.py`, `tests/test_samples.py` |
| `validate_output.py` | step 10 | `validation.py`, `output.schema.json` | you |
| `agents/test_case_designer/agent.py` | step 12 | the five agent files above + `shared/llm.py` | `run_agent.py`, `tests/test_agent.py` |
| `run_agent.py` | step 15 | `agent.py`, `fake_llm.py`, `shared/llm.py`, `requirements/` | you |
| `tests/test_agent.py` | step 16 | `agent.py` | `pytest` |
| `requirements/*.json`, `out.json` | provided | — | `run_agent.py`, `validate_output.py` |
| `fake_llm.py` | provided | — | `run_agent.py --fake` |
| `samples/`, `tests/test_samples.py` | provided | `output.schema.json`, `validation.py` | `pytest` |

**Commands**, all from inside `qa-agent`:

| Command | Reads | Writes | Calls the model? |
|---|---|---|---|
| `python check_progress.py` | the files you write | nothing | No |
| `python validate_output.py requirements/discount.json out.json` | the two files, `output.schema.json` | nothing (prints, exit code) | No |
| `python run_agent.py --fake` | `requirements/*.json` | `runs/<timestamp>-fake/` | No (`fake_llm.py`) |
| `python run_agent.py` | `requirements/*.json` | `runs/<timestamp>-live/` | Yes: one Claude Code call per valid story |
| `python -m pytest tests` | the agent files, `samples/` | nothing | No |

---

## Use cases

- **Sprint kickoff:** run all new stories through the agent and hand testers a validated first draft per story.
- **Regression of the agent itself:** keep `requirements/` as a fixed set and re-run it whenever instructions or templates change.
- **Pre-merge check:** run `validate_output.py` on any committed agent output so broken files never land.

---

## Key takeaways

- An agent is mostly **plain, testable Python** around a single model call.
- Validate in layers: **parse → schema → business rules**, and keep the raw reply on failure.
- A **CLI validation script** with a proper exit code is reusable in CI later.
- **Fake the model** in unit tests and offline runs. Test your code, not the model.
- Refine using **failure data**, one change at a time, re-running the full requirement set.

### Check your understanding

1. Why does `run()` validate the *input* before calling the model?
2. What does a passing unit test with a fake `llm` prove, and what does it not prove?
3. Your batch run shows 6 of 20 stories failing on `priority` values. What do you change first?

---

## Sources & further reading (optional)

- `jsonschema` Python library docs: https://python-jsonschema.readthedocs.io/en/stable/
- Anthropic — *Building effective agents*: https://www.anthropic.com/research/building-effective-agents
- Claude Code — *Run Claude Code programmatically* (`claude -p`): https://code.claude.com/docs/en/headless
- pytest — *How to parametrize fixtures and test functions*: https://docs.pytest.org/en/stable/how-to/parametrize.html
- Python docs — `json` module: https://docs.python.org/3/library/json.html
- Pydantic (an alternative way to define contracts as Python classes): https://pydantic.dev/docs/validation/latest/get-started/
