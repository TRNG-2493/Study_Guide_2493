# JSON Schema

> **Goes with:** Lecture 08, *Agreeing on Inputs and Outputs*, Topic 2 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Read** a JSON Schema and say in plain words what it allows.
- **Use** the keywords `type`, `required`, `enum`, `pattern` and `items` to find problems in a reply.
- **Explain** why a schema checks shape, not meaning.
- **Spot** what a schema leaves unchecked, and decide whether that matters.
- **Judge** an AI's schema check, and know when to trust a real validator instead.

## Why This Matters

`contract.md` describes a valid reply in a table that people read. A computer can't read that table. **JSON Schema** says the same thing in a form a program can check: which fields are required, what type each one is, which values are allowed. Thousands of tools understand it, in every language.

You don't write a schema this week, and the checker you build in Lecture 09 does its checks in plain Python. But schemas are everywhere in testing (API specifications, configuration files, AI tools that promise "structured output"), and reading one is a skill you'll use long after this agent.

## The Concept

### 1. A quick JSON refresher

| JSON | Means | Example |
|---|---|---|
| `{ }` | An object: named fields | `{"status": "ok"}` |
| `[ ]` | A list (an "array") | `["AC1", "AC2"]` |
| `"text"` | A string (always double quotes) | `"US-205"` |
| `5`, `45.00` | A number | `5` |

### 2. What JSON Schema is

**JSON Schema** is a standard way to describe **what valid JSON looks like**, written in JSON itself. A **validator** is a tool that checks any JSON document against a schema and lists every mismatch.

**Analogy: a form with labelled boxes.** A passport application has a box for the date of birth (in a set format), a box that must be ticked yes or no, and boxes you can't leave empty. A clerk checks the form against those rules before anyone reads what you wrote. The schema is the form's rules; the validator is the clerk.

### 3. Our contract as a schema

This is the output side of `contract.md` as a JSON Schema:

```json
{
  "type": "object",
  "required": ["story_id", "status", "test_cases", "open_questions"],
  "properties": {
    "story_id": {"type": "string", "pattern": "^US-[0-9]{3}$"},
    "status": {"enum": ["ok", "needs_clarification"]},
    "test_cases": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "title", "ac_ids", "type", "steps", "expected_result"],
        "properties": {
          "id": {"type": "string", "pattern": "^TC-[0-9]{3}-[0-9]{2}$"},
          "type": {"enum": ["positive", "negative", "boundary"]}
        }
      }
    },
    "open_questions": {"type": "array"}
  }
}
```

### 4. The five keywords

| Keyword | Meaning | In our schema |
|---|---|---|
| `type` | What kind of value | The reply is an `object`; `test_cases` is an `array` |
| `required` | Fields that must be present | The four reply fields; the six test case fields |
| `enum` | Only these values are allowed | `status`: `ok` or `needs_clarification` |
| `pattern` | Text must match this pattern | `story_id` like `US-205`; `id` like `TC-205-01` |
| `items` | Rules for every item in a list | Each test case is an object with six required fields |

Reading `"^US-[0-9]{3}$"`: `^` is the start, then `US-`, then exactly three digits, then `$`, the end. So `US-205` matches; `US-2050` and `us-205` don't.

Compare the schema with the output table in `contract.md`, row by row. It's the same contract in a second form: a table for people, a schema for machines.

### 5. Using it: three problems

The handout's practice reply:

```json
{"story_id": "US-205", "status": "done", "test_cases": [
 {"id": "TC-1", "title": "SAVE10 on exactly $50.00", "ac_ids": ["AC1"], "type": "boundary",
  "steps": ["Add items totalling $50.00", "Enter SAVE10", "Click Apply"], "expected_result": "Total is $45.00"},
 {"id": "TC-205-02", "title": "SAVE10 on $49.99", "ac_ids": ["AC2"], "type": "boundary",
  "steps": ["Add items totalling $49.99", "Enter SAVE10", "Click Apply"]}
], "open_questions": ["AC4: What message is shown when a second coupon is entered?"]}
```

A real validator (Python's `jsonschema` library) reports exactly three problems:

```text
['status'] 'done' is not one of ['ok', 'needs_clarification']
['test_cases', 0, 'id'] 'TC-1' does not match '^TC-[0-9]{3}-[0-9]{2}$'
['test_cases', 1] 'expected_result' is a required property
```

Each line names **where** (the path through the reply) and **which keyword** failed: `enum`, `pattern`, `required`. The third is the one people and AIs miss most: a wrong value catches the eye, a **missing** one doesn't.

### 6. Shape, not meaning

A schema checks the **shape** of a reply. It can't check whether the answer is right:

- `"expected_result": "Total is $99.00"` for a $50.00 cart passes. The schema doesn't know the discount rule.
- `"ac_ids": ["AC9"]` passes. The schema can't see the story, so it can't know there is no AC9.
- `"story_id": "US-312"` in a reply to US-205 passes. The pattern only says "US- and three digits".

That's why Topic 3's rules R1–R5 exist: they compare the reply **with the story**, which a schema never sees. And it's why H1–H4 exist: some things only a person who understands the story can judge.

### 7. What this schema leaves open

A schema only checks what it says. This one is deliberately short, so in a test with a real validator, all of these passed:

- `"ac_ids": "AC1"`: a string, not a list. The schema never says `ac_ids` is an array.
- `"steps": "one"` and `"expected_result": 45`: no `type` for either.
- An extra field such as `"extra": 1`: nothing forbids it.

Would they matter? `"ac_ids": "AC1"` would: Lecture 09's checker loops over `ac_ids`, and looping over a string gives `A`, `C`, `1`. In a test it reported `R2: A is not in the story (invented)`, the same for `C` and `1`, and `R4: AC1 has no test case and no open question`: four confusing messages for one wrong type. A fuller schema would add `"type": "array"` for `ac_ids` and `steps`, and `"type": "string"` for `expected_result`. Reading a schema well means reading what it **doesn't** say, too.

### 8. Asking an AI to check, and its limits

The handout asks your AI tool to check the reply against the schema, with one firm instruction: "Only report schema problems. Do not comment on anything else." Two things to watch:

- **Did it find all three?** The missing `expected_result` is the usual miss.
- **Did it report anything extra?** "The expected result should mention the discount" isn't a schema problem. It's a sign the AI drifted from the task.

An AI is a useful second reader for a schema, and a poor validator. It can miss problems, invent them, or "fix" the reply instead of listing what's wrong. A real validator gives the same answer every time. In Lecture 09, code does the most important checks exactly.

### 9. Where else you'll meet schemas

- **API specifications** (OpenAPI) describe every request and response with JSON Schema.
- **AI tools** offer "structured output" or "JSON mode" that takes a schema and makes the model's reply match its shape.
- **Configuration files** in editors and CI tools are often checked against a schema, which is how your editor knows a setting is misspelt.

Each of these still checks only shape. A perfectly shaped wrong answer is still wrong.

**An illustrative scenario** (invented for this course): a team turned on their AI tool's structured-output mode with a schema much like this one and stopped checking replies. Every reply had the perfect shape. Two months later a tester noticed that a third of the test cases had `ac_ids` pointing at criteria that didn't exist. The schema had never been able to see the stories.

### 10. Common mistakes and how to spot them

- **Treating a valid shape as a correct answer.** Symptom: wrong totals in "valid" replies. Fix: rules that compare with the story, and human review.
- **Missing the missing.** Symptom: an absent field not noticed. Fix: check `required` lists one field at a time.
- **Assuming the schema checks every field.** Symptom: `"ac_ids": "AC1"` passes. Fix: read what the schema doesn't say.
- **Trusting an AI as the validator.** Symptom: different answers on different runs. Fix: a real validator, or code.
- **An AI that fixes instead of listing.** Symptom: a rewritten reply. Fix: "Do not rewrite it. Only list the problems."

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 2. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat.

**Exercise 1: Which keyword? (easy, ✍️).** Name the keyword that rejects each reply, or say it's valid: (a) `"status": "OK"`; (b) a test case with `"type": "edge"`; (c) `"story_id": "US-20"`; (d) a reply with no `test_cases` field; (e) `"open_questions": "none"`; (f) `"test_cases": []`.

**Exercise 2: Shape or meaning? (easy, ✍️).** For each problem, say whether this schema can catch it: (a) a reply for US-205 with `story_id` "US-312"; (b) 7 test cases when `max_cases` is 5; (c) `"id": "TC-205-1"`; (d) a paraphrased error message. For each one the schema can't catch, say what would.

**Exercise 3: Check with an AI (medium, 🤖).** Run the handout's Step 3 prompt with the practice reply. Did the AI find all three problems and nothing else? Run it again in a new chat. Did you get the same answer?

**Exercise 4: Tighten the schema (medium, ✍️).** Add `"type"` lines so `ac_ids` and `steps` must be lists and `expected_result` must be a string. Then write a reply that your tighter schema rejects but the original accepts.

**Exercise 5: A valid reply (medium, 🤖).** Run the handout's Step 3 prompt with the valid sample reply from Lecture 07, Topic 2. Does the AI correctly say there are no problems? If it reported one, check it against the schema yourself: was it real?

## Knowledge Check

1. What is a JSON Schema, and what does a validator do?
2. What do `required`, `enum` and `pattern` each check?
3. What does `"^US-[0-9]{3}$"` accept?
4. Why can't the schema catch `"ac_ids": ["AC9"]` in a reply for US-205?
5. Why does this schema accept `"ac_ids": "AC1"`, and why would that matter?
6. Why is an AI a poor replacement for a real validator?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. A machine-readable description of valid JSON; a validator checks a document against it and lists every mismatch.
2. `required`: the fields that must be present. `enum`: the only values allowed. `pattern`: the text format a string must match.
3. Exactly `US-` followed by three digits, nothing before or after, e.g. `US-205`.
4. The schema sees only the reply, not the story, so it can't know which ACs exist.
5. It never says `ac_ids` is an array. Code that loops over `ac_ids` would get single characters instead of AC ids.
6. It can miss problems, invent them or rewrite the reply, and may answer differently each run; a validator gives the same exact answer every time.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **JSON Schema** | A machine-readable description of valid JSON |
| **Validator** | A tool that checks JSON against a schema |
| **`type` / `required` / `enum` / `pattern` / `items`** | Kind of value / must be present / only these values / text format / rules for each list item |
| **Shape** | The structure of a reply: fields, types, formats |
| **Meaning** | Whether the reply's content is right for the story |

## Summary

- **JSON Schema** is the contract's output table in a form a computer can check.
- Five keywords (`type`, `required`, `enum`, `pattern`, `items`) cover our whole schema.
- A schema checks **shape, not meaning**: it never sees the story.
- A schema checks **only what it says**: read what it leaves open.
- An AI can read a schema with you; a **validator or code** checks it exactly.

## Additional Resources

- [Understanding JSON Schema](https://json-schema.org/understanding-json-schema/): the keywords, explained for beginners.
- [jsonschema (Python) documentation](https://python-jsonschema.readthedocs.io/en/stable/): validating JSON in Python.
