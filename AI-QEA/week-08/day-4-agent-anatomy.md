# Week 8 · Day 4 — Agent Anatomy

> - **Module:** Generative AI & AI-Augmented Quality Engineering
> - **Builds on:** W8 D2 (format locking, few-shot prompting) · W8 D3 (AI-generated test cases) · W2 (JSON files) · W4 (pytest)
> - **Sets up:** W8 D5 (Building a First QA Agent): today we *design* an agent, tomorrow we *build and run* it.
> - **Deferred to:** W8 D5 (running and refining the agent) · W9 D1 (chaining agents) · W10 (judging output *quality*)

---

## Learning objectives

By the end of this reading you will be able to:

1. Describe the parts of a QA agent and how data flows between them.
2. Write agent instructions that define a role, a task, rules, and an output format.
3. Turn a one-off prompt into a reusable prompt template with named placeholders.
4. Explain what an input/output (IO) contract is and why agents need one.
5. Read and write a basic JSON Schema with types, required fields, and validation rules.
6. Use sample input/output pairs to document and test an agent's expected behavior.

---

## Overview

On Day 2 you wrote prompts by hand and locked their output format. On Day 3 you used those prompts to draft test cases and test data. Each time, a human typed the prompt, read the answer, and decided whether it was usable.

An **agent** removes the human from the copy-paste loop. In this course, a QA agent is a small piece of Python code that wraps an LLM call with four things:

| Part | Question it answers |
|---|---|
| **Instructions** | Who is the agent and what rules must it follow? |
| **Prompt template** | What exactly do we send each time, with which inputs filled in? |
| **IO contract** | What must the input look like, and what must the output look like? |
| **Validation** | Did the model's reply actually satisfy the output contract? |

Today is a design day. You will learn to specify each part on paper (or in a spec file) *before* writing the code that runs it.

> **Runnable files:** the finished spec (instructions, template, both schemas, rules, sample pairs) is in [`examples/week-08/qa-agent/agents/test_case_designer/`](../examples/week-08/qa-agent/agents/test_case_designer/).

> **Scope note:** "Agent" is a broad term in industry. Some agents call tools, keep memory, or plan multi-step actions on their own. This course starts with the narrow, testable version above. Chaining agents together comes in Week 9.

---

## Why it matters

- **Repeatability.** A prompt typed by hand drifts from person to person. A template plus a contract gives the same shape of request and answer every run.
- **Testability.** You cannot assert on "a good answer." You *can* assert that the output is valid JSON, has the required fields, and uses allowed values.
- **Safe automation.** Week 9 feeds one agent's output into another and into CI. If the output shape is not guaranteed, every downstream step breaks.
- **Hand-off.** A written agent spec lets a teammate review, reuse, or fix the agent without reading through prompt history.

---

## 1. Agent architecture

Every agent in this course follows the same pipeline:

```mermaid
flowchart LR
    A[Input data] --> B{Validate input<br/>against contract}
    B -- invalid --> X[Reject with error]
    B -- valid --> C[Render prompt template]
    C --> D[call_llm with instructions]
    D --> E[Parse reply as JSON]
    E --> F{Validate output<br/>against contract}
    F -- invalid --> Y[Flag / retry / fail]
    F -- valid --> G[Structured result]
```

Read it left to right:

1. **Input**: e.g. a user story with acceptance criteria.
2. **Input validation**: refuse bad input early. A missing story title should never reach the model.
3. **Template rendering**: insert the input into a fixed prompt.
4. **Model call**: send the instructions plus the rendered prompt. Every example uses the shared `call_llm()` helper in [`shared/llm.py`](../shared/llm.py). In this course it runs **Claude Code** (`claude -p`) as the model, so you can run every agent live with your own Claude Code login. Every example also has a `--fake` mode that runs offline.
5. **Parsing**: convert the reply text to a Python object.
6. **Output validation**: check the object against the output contract.
7. **Result**: a structured, trusted object your test code can use.

The LLM is one box out of seven. Most of an agent's reliability comes from the deterministic code around it.

---

## 2. Agent instructions

Instructions (often sent as the **system prompt**) give the agent a stable identity and rules. They do not change between runs; only the input does.

A useful structure has four parts:

| Section | Purpose | Example |
|---|---|---|
| Role | Sets expertise and perspective | "You are a senior QA analyst." |
| Task | One clear job | "Generate functional test cases from a user story." |
| Rules | Constraints and boundaries | "Only use information in the story. Do not invent features." |
| Output | Exact format | "Return only JSON matching the schema below. No prose." |

```text
ROLE: You are a senior QA analyst who writes black-box functional test cases.

TASK: Given one user story and its acceptance criteria, produce test cases
that cover every acceptance criterion.

RULES:
- Acceptance criteria are numbered starting at 1. Cover each one with at least
  one positive and one negative test case, and record its number in
  "covers_criterion".
- Use only behavior stated in the story. If something is unclear, list it
  under "open_questions" instead of guessing.
- Priority must be one of: high, medium, low.

OUTPUT: Return ONLY a JSON object that matches the provided schema.
Do not wrap it in markdown fences. Do not add commentary.
```

**Tips**

- One agent, one job. "Analyze requirements *and* write tests *and* generate data" is three agents.
- Give the model a safe outlet like `open_questions`. Without one, it fills gaps by inventing details.
- State the output format clearly and restate it at the end of the prompt, so it is the last thing the model reads before answering.

---

## 3. Prompt templates

A **prompt template** is a prompt with named placeholders. The agent fills them in at runtime. This separates the *fixed* part (wording you have tuned and reviewed) from the *variable* part (each new story).

Python's built-in `string.Template` is enough:

```python
from string import Template

TEST_CASE_TEMPLATE = Template("""\
User story:
$story

Acceptance criteria:
$criteria

Return JSON that matches this schema:
$schema
""")

prompt = TEST_CASE_TEMPLATE.substitute(
    story="As a shopper, I want to apply a discount code at checkout.",
    criteria="1. A valid code reduces the order total\n2. An expired code shows an error",
    schema=SCHEMA_TEXT,  # the JSON Schema from section 5, as a string
)
```

`substitute()` raises a `KeyError` if a placeholder is missing, so you find the gap before the model does.

> **Watch the `$` sign.** `string.Template` treats every `$name` in the template text as a placeholder. Pass JSON (which contains `"$schema"`) and regexes (which end in `$`) in as *values*, as above, or write a literal dollar as `$$`.

**Template hygiene**

- Store templates in files or constants, not inline f-strings scattered across tests.
- Version them in Git like code. A wording change is a behavior change.
- Name placeholders after the contract fields (`$story`, `$criteria`) so it is obvious what fills them.

---

## 4. Input/output contracts

An **IO contract** is a written agreement about data shape:

- **Input contract**: what the agent accepts. Example: `story` (string, required), `criteria` (list of strings, at least 1).
- **Output contract**: what the agent promises to return. Example: an object with a `test_cases` array where each item has `id`, `title`, `covers_criterion`, `type`, `steps`, `expected_result`, and `priority`.

You already rely on contracts every day. A REST API (Week 7) promises a response shape, and your tests check it. An agent is the same idea with an LLM behind the endpoint.

| Without a contract | With a contract |
|---|---|
| "The model usually returns a list of tests." | "The reply is a JSON object; `test_cases` has at least one item." |
| Parsing breaks silently when wording changes | Validation fails loudly with the exact field that is wrong |
| Downstream code guesses at field names | Downstream code relies on fixed field names |

Contracts are written in **JSON Schema** so both humans and code can read them.

---

## 5. JSON Schema

**JSON Schema** is a standard vocabulary for describing the structure of JSON data. A schema is itself a JSON document.

Core keywords you will use constantly:

| Keyword | Meaning |
|---|---|
| `type` | `object`, `array`, `string`, `integer`, `number`, `boolean`, `null` |
| `properties` | Defines the fields of an object |
| `required` | Lists fields that must be present |
| `items` | Schema each array element must match |
| `enum` | Value must be one of a fixed list |
| `minItems` / `minLength` | Lower bounds for arrays / strings |
| `pattern` | String must match a regex |
| `additionalProperties` | `false` forbids fields not listed in `properties` |

The output contract for our test-case agent:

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

Checking data against it in Python with the `jsonschema` package (`pip install jsonschema`):

```python
import json
import pathlib
from jsonschema import Draft202012Validator

schema_path = pathlib.Path("agents/test_case_designer/output.schema.json")
validator = Draft202012Validator(json.loads(schema_path.read_text()))

reply = {"test_cases": [{"id": "TC-1", "title": "Apply code", "covers_criterion": 1,
                         "type": "positive", "steps": [],
                         "expected_result": "Total reduced", "priority": "urgent"}],
         "open_questions": []}

for error in validator.iter_errors(reply):
    print(f"{list(error.absolute_path)}: {error.message}")
# ['test_cases', 0, 'id']: 'TC-1' does not match '^TC-[0-9]{3}$'
# ['test_cases', 0, 'steps']: [] should be non-empty
# ['test_cases', 0, 'priority']: 'urgent' is not one of ['high', 'medium', 'low']
```

`iter_errors` reports *every* problem at once, which is more useful than stopping at the first one. (The exact wording of messages varies slightly by `jsonschema` version.)

---

## 6. Required fields and validation rules

JSON Schema checks **structure**. Some rules depend on meaning or on the input, and a schema cannot express them. Write those as small Python checks that run after the schema passes.

| Rule type | Where it lives | Example |
|---|---|---|
| Field present, correct type | Schema (`required`, `type`) | `priority` exists and is a string |
| Allowed values | Schema (`enum`) | `priority` is high/medium/low |
| Format | Schema (`pattern`) | `id` looks like `TC-001` |
| Cross-field / business | Python | Test case IDs are unique |
| Depends on the input | Python | Every acceptance criterion has a positive *and* a negative case |

```python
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

The `covers_criterion` field exists *because* of this rule. When a rule needs to link output to input, add a field to the contract that makes the link explicit.

**Design guidance**

- Mark a field `required` only if downstream code truly needs it. Every extra required field is one more way for a valid answer to fail.
- Prefer `enum` over free text for anything you will filter or count (priority, type, status).
- Use `additionalProperties: false` on output contracts. Extra fields often signal the model drifting from instructions.
- Keep checks **structural and rule-based** this week. Judging whether a test case is *good* is a separate skill covered in Week 10.

---

## 7. Sample input/output pairs

A **sample pair** is a realistic input plus the output you consider correct. Pairs do three jobs:

1. **Documentation.** A reviewer understands the agent faster from one example than from a page of rules.
2. **Few-shot examples.** Insert one pair into the prompt to show the model the target format (Day 2).
3. **Test fixtures.** Your validation code must accept every sample output. If a "known good" output fails validation, the contract or the sample is wrong.

Store pairs as files next to the agent spec:

```text
agents/test_case_designer/
├── instructions.md
├── prompt_template.txt
├── input.schema.json
├── output.schema.json
└── samples/
    ├── discount_code.input.json
    └── discount_code.output.json
```

A quick pytest guard that keeps samples and schemas in sync:

```python
import json, pathlib
from jsonschema import Draft202012Validator

AGENT = pathlib.Path("agents/test_case_designer")
OUTPUT_SCHEMA = json.loads((AGENT / "output.schema.json").read_text())

def test_sample_outputs_match_contract():
    for sample in (AGENT / "samples").glob("*.output.json"):
        data = json.loads(sample.read_text())
        errors = list(Draft202012Validator(OUTPUT_SCHEMA).iter_errors(data))
        assert not errors, f"{sample.name}: {[e.message for e in errors]}"
```

Aim for at least one happy-path pair and one edge-case pair, such as a story with a vague criterion that should produce `open_questions`.

---

## Use cases in QE

| Agent (built in) | Input contract | Output contract highlights |
|---|---|---|
| Test case designer (W8 D5, W9 D2) | User story + numbered acceptance criteria | `test_cases[]` with criterion link, type, steps, priority |
| Requirements analysis (W9 D2) | Requirement text | `issues[]` with type (`ambiguous`, `untestable`, `missing`) |
| Test data generator (W9 D2) | Field definitions + constraints | `records[]` matching field types and boundary values |
| Playwright script generator (W9 D2) | Validated test cases + page details | Test file name + code, checked before it runs |
| API request generator (W9 D3) | Endpoint description | Method, path, headers, body, expected status |

Each one uses the same anatomy. Only the instructions, template, and schemas change.

---

## Common pitfalls

- **Contract lives only in the prompt.** If the schema is in the prompt but never checked in code, you are still trusting the model blindly.
- **Over-strict schemas.** `minLength: 50` on a title rejects good answers. Constrain what matters downstream.
- **No outlet for uncertainty.** Without `open_questions` (or similar), the model invents answers to fill required fields.
- **Template and schema drift.** Someone edits the schema but not the prompt that describes it. Keep both in the same folder and review them together.

---

## Key takeaways

- A QA agent = **instructions + prompt template + IO contract + validation**, wrapped in code around one LLM call.
- Write the contract in **JSON Schema**, then add Python checks for rules a schema cannot express.
- **Sample input/output pairs** document behavior, act as few-shot examples, and become test fixtures.
- Design first. Tomorrow you implement this spec and run it against real QA requirements.

### Check your understanding

1. Which pipeline step would catch a reply of `"Sure! Here are your tests: ..."`?
2. Why is "every acceptance criterion is covered" a Python rule rather than a schema rule?
3. Name two benefits of keeping sample pairs as files instead of only in the prompt.

---

## Sources & further reading (optional)

- Anthropic — *Building effective agents*: https://www.anthropic.com/research/building-effective-agents
- JSON Schema — *Getting started step by step*: https://json-schema.org/learn/getting-started-step-by-step
- JSON Schema — *Understanding JSON Schema* (reference): https://json-schema.org/understanding-json-schema/reference
- `jsonschema` Python library docs: https://python-jsonschema.readthedocs.io/en/stable/
- Python docs — `string.Template`: https://docs.python.org/3/library/string.html#template-strings
- OpenAI — *Structured outputs* guide (provider-side schema enforcement): https://developers.openai.com/api/docs/guides/structured-outputs
