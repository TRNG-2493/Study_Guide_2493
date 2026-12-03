# Required Fields and Validation Rules

> **Goes with:** Lecture 08, *Agreeing on Inputs and Outputs*, Topic 3 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Tell apart** a missing field from an empty one, and say what each means.
- **State** rules R1–R5 and H1–H4, and who checks each set.
- **Explain** why R1–R5 need both the story and the reply.
- **Check** a reply against the rules by hand, in order.
- **Decide** whether a new rule should be an R rule or an H rule.

## Why This Matters

A schema can say "`test_cases` must be a list". It can't say "every acceptance criterion in **this story** needs a test case or a question". That second kind of rule is where the real mistakes hide: a forgotten AC, an invented AC5, eight test cases when the story allowed five, an answer to the wrong story. None of them is a shape problem; all of them make the reply wrong.

Today you write those rules down, give each one an ID, and check two replies by hand. Tomorrow, code checks the R rules on every reply, and you review the H rules. The IDs you choose today are the ones you'll see in the instructions, the checker's messages and the review, so they have to be right.

## The Concept

### 1. Required, missing, empty

A **required** field must always be present; an **optional** one may be left out. In our contract, all four reply fields are required. But required doesn't mean "has something in it":

| | Example | Meaning for `open_questions` |
|---|---|---|
| **Missing** | A reply with no `open_questions` field at all | ❌ Broken reply: the contract says it's required |
| **Empty** | `"open_questions": []` | ✅ Fine: the agent has no questions |

**Analogy: a "nothing to declare" form at customs.** Ticking "nothing to declare" is an answer. Leaving the form blank isn't: the officer can't tell whether you have nothing, or forgot to say.

The same goes for `test_cases`. `[]` with `needs_clarification` is the honest "I can't" answer. A reply without `test_cases` at all is broken. Lecture 09's checker treats them differently: it stops on a missing field, and lets an empty list through.

### 2. Rules that compare with the story

| ID | Rule | Why |
|---|---|---|
| **R1** | `story_id` in the reply = `story_id` in the story | The reply answers the right story |
| **R2** | Every AC id in the reply exists in the story | No invented requirements |
| **R3** | Number of test cases ≤ `max_cases` | The agent respects the limit |
| **R4** | Every AC in the story has a test case **or** an open question starting with its id | Nothing is forgotten |
| **R5** | Expected results have no vague words ("works", "correctly", "properly", "as expected", "successfully") | Every test can clearly pass or fail |

Look at what each rule needs. R1 needs the story's ID. R2 and R4 need the story's list of ACs. R3 needs the story's `max_cases`. A schema sees only the reply, so it can't check any of them. That's the whole reason these rules exist separately from the schema.

R5 is the odd one out: it only looks at the reply. It's here because it's easy for code to check, and a vague expected result ("works correctly") is a test that can never clearly fail.

### 3. Rules only a person can check

| ID | Rule |
|---|---|
| **H1** | Nothing invented: every rule or value in the test cases is in the story |
| **H2** | Every numeric limit is tested at the limit **and** just below it |
| **H3** | Every message is copied **exactly** |
| **H4** | A criterion with no measurable value (like "fast") gets a question, not an invented value |

Why can't a simple script check these? H1 needs someone to understand the story: "Total is $45.00" is right for $50.00 with 10% off, but no word-matching code knows that. H2 needs someone to find the limits in the story's sentences. H3 needs the exact message from the AC compared with the one in the test. H4 needs judgement about what "fast" means. Lecture 10 is where you check these, with a checklist.

### 4. One list, one set of IDs

R1–R5 and H1–H4 are the **only** rule IDs for this agent. **R** means checked by the 🐍 script; **H** means checked by a 👀 human. The same ID means the same thing everywhere:

- in `contract.md`, today;
- in `instructions_v1.md` (Lecture 09), as `- [H2] For every numeric limit, ...`;
- in `check_reply.py`'s messages (Lecture 09), as `R3: 4 test cases, maximum is 3`;
- in the review (Lecture 10), as "this reply breaks H2".

When a reviewer says "R4 failed", anyone on the team can find the rule, the instruction and the check in seconds. An ID that changes, or two rules sharing one, breaks that.

### 5. The Rules section in `contract.md`

```text
## Rules (checked by check_reply.py, Lecture 09)
R1  story_id in the reply = story_id in the story
R2  every ac_id in the reply exists in the story (no invented ACs)
R3  number of test cases <= max_cases
R4  every AC in the story has a test case OR an open question starting with its id
R5  expected results are exact: no "works", "correctly", "properly",
    "as expected" or "successfully"

## Checked by a person (Lecture 10)
H1  nothing invented: every rule or value is in the story
H2  every numeric limit tested at the limit and just below it
H3  every message copied exactly
H4  no measurable value (like "fast") -> a question, not an invented value
```

### 6. Checking a reply by hand

The handout's Reply A is for US-312 (`max_cases` is 3; ACs are AC1 and AC2). Go through R1 to R5 **in order**:

| Rule | Broken? | Why |
|---|---|---|
| R1 | No | `US-312` matches |
| **R2** | **Yes** | TC-312-03 refers to **AC3**, which isn't in the story (invented) |
| **R3** | **Yes** | **4** test cases; the maximum is 3 |
| **R4** | **Yes** | **AC2** (the message) has no test case and no question |
| **R5** | **Yes** | TC-312-02: "works correctly" is vague |

R4 is the one people miss. TC-312-02 is about 9 items, which sounds like AC2's territory, but its `ac_ids` says **AC1**. R4 looks at `ac_ids`, not at what a title seems to cover. Code reads the same way, which is why it's useful to check like code does.

Reply B, for US-311, looks perfect:

```json
{"story_id": "US-031", "status": "needs_clarification", "test_cases": [],
 "open_questions": ["AC1: What is the maximum time, in seconds, for search results to appear?"]}
```

Only R1 is broken: `US-031` should be `US-311`, a typo. `test_cases: []` is **correct**, because the contract allows an empty list for `needs_clarification`. A reply can be 99% right and still answer the wrong story.

### 7. Order matters

Lecture 09's checker runs in this order: find the JSON, check the required fields, then R1–R5. It **stops** after a missing field, because the rules need those fields: R4 can't look at `open_questions` if it isn't there. Checking by hand in the same order teaches you to read the checker's output, and to fix the first problem first.

### 8. R or H for a new rule?

Ask: **could a short piece of code decide it, from the story and the reply alone, every time?**

- "Test case IDs are unique" → yes, an **R** rule.
- "Every message is copied exactly" → partly: code could compare quoted text, but deciding which message belongs to which test needs judgement. It stays **H3** this week.
- "The steps are in a sensible order" → no, an **H** rule.

When code **can** check a rule, let it: code never gets tired on reply forty. When it can't, don't pretend: a weak automated check that sometimes passes bad replies is worse than an honest human check.

**An illustrative scenario** (invented for this course): a team's checker searched each expected result for a number and called that "exact". "Total is about 45" passed every time. Their reviewers, trusting the check, stopped reading expected results. The rule should have stayed a human check until the code could really decide it.

### 9. Common mistakes and how to spot them

- **Empty treated as missing.** Symptom: honest "I can't" replies rejected. Fix: required means present, not non-empty.
- **Reading titles instead of `ac_ids`.** Symptom: R4 marked passed when an AC is uncovered. Fix: look at `ac_ids` only.
- **Rules without IDs.** Symptom: "the reply's a bit wrong" in reviews. Fix: every rule has one ID, used everywhere.
- **Pretending code can check an H rule.** Symptom: a check that passes bad replies. Fix: keep it human until code can decide it.
- **Stopping at the first problem by hand.** Symptom: fixing one rule, then finding three more. Fix: check every rule, in order.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 3. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat.

**Exercise 1: Missing or empty? (easy, ✍️).** Valid or broken by the contract, and why: (a) `"test_cases": []` with `"status": "ok"`; (b) no `status` field; (c) `"open_questions": []` with `needs_clarification`; (d) `"test_cases": []` with `needs_clarification`. Is (a) or (c) a problem the rules R1–R5 would catch?

**Exercise 2: Fix Reply A (easy, ✍️).** Make the smallest set of changes to Reply A so it breaks no R rule. Then check your fixed reply against H1–H4 too.

**Exercise 3: Break exactly one rule (medium, ✍️).** Write a reply for US-205 that breaks **only R4**. Swap with a classmate and check each other's, rule by rule, in order.

**Exercise 4: R or H? (medium, ✍️).** Classify each proposed rule as R or H, and say why: (a) every test case has at least one step; (b) the steps would really reach the screen being tested; (c) `type` is "boundary" for every test at a limit; (d) no two test cases test the same thing.

**Exercise 5: An AI checks the rules (medium, 🤖).** Paste `contract.md` and Reply A into a new chat and ask: *"Which of the rules R1, R2, R3, R4 and R5 does this reply break? Answer as a table."* Compare with Section 6. Did it find all four? Did it miss R4, and if so, why might that be?

## Knowledge Check

1. What's the difference between a missing field and an empty one?
2. What do R1–R5 check?
3. Why can't a JSON Schema check R4?
4. What do H1–H4 check, and why can't a simple script check them?
5. Why do R and H rules have IDs that never change?
6. In Reply B, which rule is broken, and is the empty `test_cases` a problem?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Missing: the field isn't there, so the reply is broken. Empty: it's there with no items (`[]`), which can be fine.
2. R1: the right story. R2: no invented AC ids. R3: no more than `max_cases` test cases. R4: every AC has a test case or a question. R5: no vague words in expected results.
3. R4 compares the reply with the story's list of ACs; a schema only sees the reply.
4. Nothing invented, limits tested at and just below, messages copied exactly, no invented measurements. Each needs understanding of the story, not just matching text.
5. So the same ID means the same rule in the contract, the instructions, the checker's messages and the review.
6. R1: `US-031` instead of `US-311`. The empty `test_cases` is correct with `needs_clarification`.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Required field** | A field that must be present (it may be empty) |
| **Missing vs. empty** | Not there at all vs. there with nothing in it |
| **Validation rule** | A rule that compares the reply with the story (R1–R5) |
| **R rule** | Checked by the script, `check_reply.py` (Lecture 09) |
| **H rule** | Checked by a person, with the checklist (Lecture 10) |
| **Rule ID** | A short name like R4 or H2 that means the same everywhere |

## Summary

- **Missing ≠ empty**: a missing required field breaks a reply; an empty list can be the honest answer.
- **R1–R5** compare the reply with the story, so a schema can't check them; **code** does.
- **H1–H4** need understanding of the story; a **person** checks them.
- **One ID per rule**, the same in the contract, instructions, checker and review.
- When code can decide a rule, let it; when it can't, keep it **human** and honest.

## Additional Resources

- [ISTQB Glossary](https://glossary.istqb.org/): test oracle, expected result and review.
- [Understanding JSON Schema: required](https://json-schema.org/understanding-json-schema/reference/object#required): what a schema can and can't require.
