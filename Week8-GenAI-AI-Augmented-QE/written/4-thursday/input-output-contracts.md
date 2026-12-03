# Input/Output Contracts

> **Goes with:** Lecture 08, *Agreeing on Inputs and Outputs*, Topic 1 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what an input/output contract is and who relies on it.
- **Read** `contract.md` and answer questions about valid input and output from it alone.
- **Explain** how the agent says "I can't", and why that must be part of the contract.
- **Write** a story as a JSON data file that follows the input contract.
- **Explain** why a contract matters more for an AI agent than for ordinary code.

## Why This Matters

In Lecture 07 the output format was a few lines in the instructions. That's enough for the AI to try, but not enough for anyone to check. Is a reply with `"status": "done"` valid? Can `test_cases` be empty? Can `open_questions` be left out? Different people will answer differently, and so will the checker you write in Lecture 09, unless someone writes the answers down.

A **contract** is that written answer. It defines a valid story going in and a valid reply coming out, field by field. Every later piece of the agent is built from it: the instructions point to it, `check_reply.py` checks it, and the reviewer judges against it. When the AI's answers vary from run to run, the contract is the one thing that doesn't.

## The Concept

### 1. What a contract is

An **input/output contract** is a written agreement about **what an agent receives** and **what it must return**: which fields, what kind of values, what's required, and what's allowed.

| Side | Describes | Our version |
|---|---|---|
| **Input** | What a story looks like when it goes in | A JSON file in `stories/` |
| **Output** | What every reply must look like | One JSON object with four fields |

**Analogy: an electrical socket standard.** A lamp maker and a socket maker never meet. Both build to the same written standard: pin shape, spacing, voltage. Any lamp fits any socket. If one side changes the spacing without updating the standard, nothing fits, and both sides "passed their own tests".

### 2. The input side

```text
# TestCaseDesigner contract - v1

## Input: one story (one JSON file in stories/)
| Field               | Kind   | Required? | Rule                                      |
|---------------------|--------|-----------|-------------------------------------------|
| story_id            | text   | yes       | "US-" + 3 digits, e.g. US-205             |
| title               | text   | yes       | A short name for the story                |
| acceptance_criteria | list   | yes       | At least 1; each has an id (AC1...) and text |
| max_cases           | number | yes       | The most test cases the agent may return  |
```

Each row answers four questions: what is it called, what kind of value, must it be there, and what does valid look like? A story that breaks the input side shouldn't reach the AI at all: there's no point asking for test cases for a story with no criteria.

### 3. The output side

```text
## Output: one JSON object, and nothing else
| Field          | Kind | Required? | Rule                                          |
|----------------|------|-----------|-----------------------------------------------|
| story_id       | text | yes       | The same as the input story_id                |
| status         | text | yes       | "ok" or "needs_clarification"                 |
| test_cases     | list | yes       | May be empty                                  |
| open_questions | list | yes       | May be empty; each starts with an AC id       |

Each test case has: id (e.g. TC-205-01), title, ac_ids (a list, e.g. ["AC1"]),
type (positive, negative or boundary), steps (a list), expected_result.
```

Notice "**may be empty**". Every field is **required**, but a list may have nothing in it. That difference (missing versus empty) is the subject of Topic 3.

Notice also the first rule: the output `story_id` must be **the same as the input's**. That rule can only be checked by looking at both sides together. Topic 3 turns rules like it into R1–R5.

### 4. Saying "I can't"

```text
## Saying "I can't"
If no criterion can be tested: status = "needs_clarification", test_cases = [],
and one open question per problem, starting with the AC id (e.g. "AC1: ...").
```

This section is what makes honest refusal **valid**. Without it, a reply with no test cases might look like a failure, and an AI "trying to please" would invent tests for US-311's "fast" search instead. With it, the honest answer has a defined shape:

```json
{"story_id": "US-311", "status": "needs_clarification", "test_cases": [],
 "open_questions": ["AC1: What is the maximum time, in seconds, for search results to appear?"]}
```

A contract that only describes success pushes the agent to fake success.

### 5. The story becomes a data file

Code can't read "US-205 Apply coupon..." from a handout table, but it can read a JSON file that follows the input contract. `stories/US-205.json`:

```json
{
  "story_id": "US-205",
  "title": "Apply coupon at checkout",
  "acceptance_criteria": [
    {"id": "AC1", "text": "SAVE10 gives 10% off a subtotal of $50.00 or more."},
    {"id": "AC2", "text": "Subtotals under $50.00 are unchanged and show \"Spend $50.00 to use SAVE10\"."},
    {"id": "AC3", "text": "Unknown codes show \"Coupon code not recognised\"."},
    {"id": "AC4", "text": "Only one coupon per order."}
  ],
  "max_cases": 5
}
```

Inside a JSON string, a double quote is written as `\"`. The three stories each test the agent differently: **US-205** has a boundary and an incomplete AC (AC4), **US-311** is too vague to test, and **US-312** has a whole-number boundary (10 items versus 9).

### 6. Who relies on the contract

- **You, writing the instructions.** The Output section says the same thing as the contract's output table, in words the AI reads.
- **`check_reply.py`** (Lecture 09). Its list of required fields and its rules come straight from the contract.
- **`build_prompts.py`** (Lecture 09). It reads `story_id`, `title`, `max_cases` and `acceptance_criteria` from each story file, so the input side must be right.
- **The reviewer** (Lecture 10). When a reply looks odd, the contract decides whether it's actually wrong.

If any of them disagrees with the contract, the contract wins, and the other one is fixed.

### 7. Why agents need contracts more than ordinary code

An ordinary function returns the same shape every time because its code says so. An AI's reply is **generated**: the same prompt can produce a table today and JSON tomorrow, a missing field, an extra sentence, a status nobody defined. You can't fix that by reading the AI's code, because there isn't any. The contract is the only fixed point, and the checker enforces it on every reply.

### 8. Reading the contract alone

The handout's checkpoint asks four questions you should be able to answer from `contract.md` without asking anyone:

| Question | Answer |
|---|---|
| Can `test_cases` be an empty list? | **Yes**, for example when status is `needs_clarification` |
| Can `open_questions` be left out of a reply? | **No**: it's required (but may be empty) |
| A reply says `"status": "done"`. Valid? | **No**: only `"ok"` or `"needs_clarification"` |
| How does the agent say "this story is too vague"? | `status: "needs_clarification"`, empty `test_cases`, a question starting `AC1:` |

If a question about a reply can't be answered from the contract, the contract has a gap. Add a row or a sentence; don't leave it to each person's judgement.

### 9. Contracts change too

The heading says `v1`. If the team later adds a field (a `priority` on each test case, say), the contract gets a new version, and the instructions, the checker and the examples change with it. Adding a field is usually safe for anyone who ignores unknown fields; renaming or removing one breaks everyone who reads it. That's why changes are written down, not made quietly.

**An illustrative scenario** (invented for this course): two testers on a team each wrote a checker for their agent's replies. One treated an empty `open_questions` as an error, the other as fine. The same reply passed one checker and failed the other, and the team spent a sprint arguing about whose checker was "right". There was no contract. Writing one took an hour and ended the argument.

### 10. Common mistakes and how to spot them

- **Only the happy path.** Symptom: invented tests for vague stories. Fix: a defined "I can't" shape.
- **Missing and empty treated alike.** Symptom: valid refusals rejected, or broken replies accepted. Fix: "required" and "may be empty" as separate columns.
- **A contract nobody checks.** Symptom: replies that break it reach testers. Fix: `check_reply.py` built from it (Lecture 09).
- **Broken story files.** Symptom: "Expecting ',' delimiter". Fix: commas between fields, none after the last, `\"` inside strings.
- **Rules only in people's heads.** Symptom: two reviewers disagree on the same reply. Fix: write the answer into the contract.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 1. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat.

**Exercise 1: Valid or not? (easy, ✍️).** Using only `contract.md`, decide whether each reply is valid, and quote the row that decides: (a) 7 test cases for US-205; (b) `"open_questions": []` for US-205; (c) no `open_questions` field at all; (d) `"status": "needs_clarification"` with two test cases.

**Exercise 2: Write a story file (easy, ✍️).** Write `stories/US-313.json` for: *US-313 Track an order. AC1: Guests can track an order by entering its order number. AC2: An unknown order number shows "Order not found".* Use `"max_cases": 3`. Check the quotes and commas.

**Exercise 3: Find the gap (medium, ✍️).** Answer from the contract alone: can two test cases have the same `id`? Can `steps` be an empty list? If the contract doesn't say, write the line you'd add, and say who would check it.

**Exercise 4: An AI writes to the contract (medium, 🤖).** Paste `contract.md` into a new chat and ask: *"Write one valid example reply for story US-312 that follows this contract."* Check its reply against every row of the output table. Did it break any row?

**Exercise 5: The refusal (medium, 🤖).** Paste `contract.md`, then US-311's story, and ask for a reply that follows the contract. Did it use the "I can't" shape exactly? If it invented a time limit, which part of the contract did it ignore?

## Knowledge Check

1. What are the two sides of the agent's contract?
2. What four things does the contract say about each field?
3. How does the agent say "I can't test this story"?
4. Why must "I can't" be part of the contract?
5. Why is the story written as a JSON file?
6. Why does an AI agent need a contract more than an ordinary function does?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The input (what a story looks like) and the output (what every reply must look like).
2. Its name, the kind of value, whether it's required, and the rule for valid values.
3. `status: "needs_clarification"`, an empty `test_cases` list, and one open question per problem starting with the AC id.
4. Otherwise a reply with no test cases looks like a failure, and the agent is pushed to invent tests for a vague story.
5. Code can read a JSON file that follows the input contract; it can't read a story from a handout.
6. Its replies are generated and can change shape from run to run; the contract is the only fixed definition of a valid answer.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Contract** | A written agreement on what goes into the agent and what must come out |
| **Input side** | The fields a story must have, in `stories/*.json` |
| **Output side** | The fields every reply must have |
| **Required** | The field must be present (it may still be empty) |
| **"I can't" shape** | `needs_clarification`, empty `test_cases`, questions starting with AC ids |
| **`contract.md`** | The file that holds the contract, version v1 |

## Summary

- A **contract** defines a valid story going in and a valid reply coming out, field by field.
- Every field has a **name, kind, required flag and rule**; "required" and "may be empty" are different things.
- The contract includes an honest way to say **"I can't"**, so the agent isn't pushed to invent tests.
- Stories become **JSON files** that code can read.
- The instructions, the checker and the reviewer all **build from the contract**.

## Additional Resources

- [Martin Fowler: Contract Test](https://martinfowler.com/bliki/ContractTest.html): agreements between programs, and checking them.
- [MDN: Working with JSON](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Scripting/JSON): JSON syntax, quotes and escaping.
