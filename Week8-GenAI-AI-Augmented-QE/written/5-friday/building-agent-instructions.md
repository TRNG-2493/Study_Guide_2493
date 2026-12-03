# Building Agent Instructions

> **Goes with:** Lecture 09, *Build the Agent*, Topic 1 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Turn** a draft into a versioned instructions file with rule IDs.
- **Read** the rule map and say who checks each rule: the script or a person.
- **Spot** which checked rules the instructions don't mention, and predict what that costs.
- **Explain** why a version is never edited once it has been run.
- **Judge** an AI's review of your instructions and decide what to keep.

## Why This Matters

On Thursday you wrote `instructions_draft.md` and a contract with rules R1–R5 and H1–H4. Right now they're two separate documents. If a reply breaks H2, which line of the instructions was supposed to prevent it? If you change a rule next week, which replies came from the old wording?

Today's small change answers both questions. Every rule in the instructions gets the **same ID** it has in the contract, and the file gets a **version**. It takes five minutes, and it's what makes Lecture 10's improvement loop possible: you can only improve what you can point at, and only compare versions that both still exist.

## The Concept

### 1. From draft to v1

Two changes turn the draft into the official file:

| Change | Where | Why |
|---|---|---|
| A **version** | File name `instructions_v1.md` **and** line 2 `Version: v1` | Every reply can be traced to the exact text that produced it |
| **Rule IDs** | Each rule starts with its ID in square brackets | The same ID in the contract, instructions, checker and review |

The top of the file becomes:

```text
# TestCaseDesigner - Instructions
Version: v1
```

The draft stays as it is. `instructions_v1.md` is a **copy**, and from now on it's the official one: `build_prompts.py` looks for that exact name.

**Analogy: a published edition of a book.** Once the first edition is printed, the publisher doesn't change its pages. Corrections go into the second edition, with a note saying what changed. A reader who quotes "page 42 of the first edition" can always be checked.

### 2. Rule IDs in the instructions

```text
## Rules
- [H1] Use only facts stated in the acceptance criteria. Do not invent rules or values.
- [H2] For every numeric limit, test the limit and just below it (e.g. $50.00 and $49.99).
- [H3] Copy expected messages exactly, character for character.
- [R3] Never return more than the maximum number of test cases.
```

And in the last section:

```text
## When something is unclear
- [R4] If a criterion is unclear or incomplete, do not guess. Add a question to
  open_questions that starts with the criterion id, e.g. "AC4: ...".
```

Five IDs: H1, H2, H3, R3, R4. The wording of each rule is unchanged from the draft; only the label is new. Now "this reply breaks H2" points to one line of the instructions, one line of `contract.md`, and one question in Lecture 10's checklist.

### 3. The rule map

| Rule in the instructions | Checked by |
|---|---|
| H1: no invented rules or values | 👀 Human review |
| H2: test each limit and just below it | 👀 Human review |
| H3: copy messages exactly | 👀 Human review |
| R3: at most `max_cases` test cases | 🐍 `check_reply.py` |
| R4: unclear AC → question starting with its id | 🐍 `check_reply.py` |
| Output section: four fields, `story_id` copied (R1) | 🐍 `check_reply.py` |

The map answers, for every rule: where is it written, and who makes sure it was followed? A rule with no checker is a hope. A check with no rule in the instructions is a test the agent was never told about.

### 4. What's not in v1, on purpose

Compare the map with the contract's full list. **R1** is covered by the Output section ("story_id: copied from the story"), and **R2** by H1 (an invented AC is an invented rule). But two rules that are checked appear **nowhere** in the instructions:

- **R5**: no vague words in expected results. `check_reply.py` checks it from today.
- **H4**: no invented measurements. The human checks it in Lecture 10.

The handout leaves them out deliberately, so you can see what that costs. With the sample replies, US-312's v1 reply says "The message works as expected" (R5) and US-311's invents "within 2 seconds" (H4). In Lecture 10, both rules go into v1.1, and both replies improve. A rule you check but never state is a trap for the agent.

### 5. Keep it short

Instructions that are too long get partly ignored: the model gives some lines less weight than others, and you can't predict which. Every line should earn its place. Before adding a rule, ask:

- Which failure, seen in a real reply, does it prevent?
- How will anyone know whether it was followed?

If you can't answer both, leave it out. v1 has five rules; v1.1 will have seven, each added because of a failure in `results_v1.md` or your review.

### 6. Asking an AI to review the instructions

The handout pastes `instructions_v1.md` under a short review request: list any rule that is vague, contradicts another, or couldn't be checked by looking at the answer, and suggest clearer wording. The sample review suggests:

1. R4 doesn't say what to do when **no** criterion can be tested; add "set status to needs_clarification".
2. Vague expected results aren't mentioned; forbid words like "works correctly".
3. For R3, ask the agent to count its test cases before replying.

All three are good, and all three become v1.1 changes. But note **when** you make them: not now. You write them down, run v1, and change the instructions only when real replies show the problem. A suggestion from a review is a guess; a failure in your results is evidence. An AI reviewer may also nit-pick ("use the word 'must' consistently"). You decide.

### 7. Never edit a version you've run

Once `instructions_v1.md` has produced replies, it's frozen. If you edited it afterwards:

- `replies/v1/` would hold replies from text that no longer exists.
- `run_agent.py` rebuilds `prompts/v1/` from the file every time it runs, so the saved prompts would silently change too.
- Comparing v1 with v1.1 in Lecture 10 would compare a moving target with a new one.

Improvements go into a **copy** with a new version (`instructions_v1.1.md`) and a line in `CHANGELOG.md`.

**An illustrative scenario** (invented for this course): a tester "just tidied up" the wording of their agent's live instructions on a Friday. On Monday, the pass rate had dropped and nobody could say why: the old text was gone, and every result since Friday had come from a version that didn't officially exist. A two-line changelog and a copied file would have saved the investigation.

### 8. Common mistakes and how to spot them

- **Editing the draft instead of copying.** Symptom: no draft to compare with. Fix: copy first, then edit the copy.
- **`instructions_v1.md.txt`.** Symptom: `FileNotFoundError` in Topic 2. Fix: the name must end exactly in `.md`.
- **IDs that differ from the contract.** Symptom: "R3" means different things in two files. Fix: copy IDs from `contract.md`.
- **Adding every review suggestion now.** Symptom: v1 changes before it's ever run. Fix: write suggestions down for Lecture 10.
- **Checking a rule you never state.** Symptom: the agent "fails" a rule it was never told. Fix: the rule map shows the gaps.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 1. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat.

**Exercise 1: Complete the map (easy, ✍️).** Add rows to the rule map for R1, R2, R5 and H4. For each, write where it's stated in v1 (or "not stated") and who checks it.

**Exercise 2: Human or script? (easy, ✍️).** Explain in one sentence each why a short script can count test cases (R3) but can't check H1. Use US-205's "Lowercase save10 is accepted" as your example.

**Exercise 3: Review the instructions (medium, 🤖).** Run the handout's Step 3 review on your `instructions_v1.md`. Sort its suggestions into three groups: *matches a rule we check*, *nit-pick*, *would add story details*. Keep the first group for Lecture 10.

**Exercise 4: The cost of a missing rule (medium, 🤖).** Paste `instructions_v1.md`, `examples.txt` and the US-312 story (filled template) into a new chat. Does the reply use any word from `VAGUE_WORDS`? Would it have, if R5 were in the instructions? (You'll test that in Lecture 10.)

**Exercise 5: Write a v1.1 rule (harder, ✍️).** Choose one review suggestion you agree with. Write it as a rule with an ID, checkable, in one or two lines. Say which reply would have to change for you to call it a success.

## Knowledge Check

1. What two things change when the draft becomes `instructions_v1.md`?
2. Why does each rule in the instructions use the same ID as in `contract.md`?
3. Which rules does v1 state, and which checked rules does it leave out?
4. Who checks H1–H3, and who checks R3 and R4?
5. Why write down an AI reviewer's good suggestions instead of adding them now?
6. Why is `instructions_v1.md` never edited after it has been run?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. It gets a version (in the file name and on line 2), and every rule gets its ID from the contract.
2. So "this reply breaks H2" means the same thing in the contract, instructions, checker and review.
3. States H1, H2, H3, R3, R4 (R1 through the Output section, R2 through H1). Leaves out R5 and H4.
4. A person checks H1–H3; `check_reply.py` checks R3 and R4.
5. Changes should be driven by failures in real replies, so you can show they helped.
6. Its replies and prompts would no longer match the text, and versions couldn't be compared fairly.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Rule ID** | A label like H2 or R3, the same in every file |
| **Rule map** | A table showing where each rule lives and who checks it |
| **Version** | A label (v1, v1.1) in the file name and on line 2 |
| **`instructions_v1.md`** | The first official, frozen instructions |
| **Changelog** | A record of what changed in each version, and why (Lecture 10) |

## Summary

- `instructions_v1.md` is the draft with a **version** and **rule IDs** from the contract.
- The **rule map** shows each rule and its checker: 🐍 script for R, 👀 person for H.
- v1 deliberately leaves out **R5** and **H4**; Lecture 10 shows what that costs.
- Keep instructions **short**; add rules only for failures you've **seen**.
- **Never edit** a version once it's run: copy, change, and record it in the changelog.

## Additional Resources

- [Anthropic: Be clear, direct, and detailed](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/be-clear-and-direct): writing instructions a model follows.
- [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): a simple, widely used changelog format.
