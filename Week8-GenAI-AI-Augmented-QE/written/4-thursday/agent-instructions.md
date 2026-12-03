# Agent Instructions

> **Goes with:** Lecture 07, *What Makes an Agent*, Topic 2 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Name** the five sections of TestCaseDesigner's instructions and what each one answers.
- **Explain** why every rule should be checkable, and rewrite a vague rule so it is.
- **Explain** how giving the AI a way out reduces invented answers.
- **Tell apart** what belongs in the instructions and what belongs in the template.
- **Mark** an AI reply against the instructions with the handout's checklist.

## Why This Matters

On Tuesday you learnt to write a good prompt for one task. An agent needs more than a good prompt: it needs **standing orders** that are sent with every story and work for stories nobody has seen yet. If the instructions say "write good tests", every run decides for itself what "good" means. If they say "test the limit and just below it ($50.00 and $49.99)", every run is held to the same standard, and you can check whether it was.

Instructions are the part of the agent you'll change most. In Lecture 09 they get rule IDs and a version number; in Lecture 10 you'll improve them based on real replies. Writing them clearly now makes every later step easier.

## The Concept

### 1. What agent instructions are

**Agent instructions** are a fixed text that tells the AI who it is, what its one job is, what's in and out of scope, which rules to follow, exactly what format to reply in, and what to do when something is unclear. The **same** instructions go with **every** story, so every story gets the same treatment.

**Analogy: a job description and a procedures manual for a new colleague.** You don't re-explain the job every morning. You write it down once: what the role is, what's not their job, the rules of the house, how to fill in the form, and who to ask when something's unclear. The colleague reads it before every task.

### 2. The five sections

| Section | Answers |
|---|---|
| **Role and goal** | Who are you, and what's your one job? |
| **Scope** | What's in, and what's explicitly **out**? |
| **Rules** | What must you always or never do? |
| **Output** | Exactly what shape is the reply? |
| **When something is unclear** | What do you do instead of guessing? |

You build `instructions_draft.md` one section at a time in the handout. Here's the whole file:

```text
# TestCaseDesigner - Instructions (draft)

## Role and goal
You are TestCaseDesigner, a QA agent on an e-commerce test team.
Your job: turn ONE user story into functional test cases that a tester can review.

## Scope
Only functional test cases for the acceptance criteria you are given.
No performance, security or accessibility tests. No automation code.

## Rules
- Use only facts stated in the acceptance criteria. Do not invent rules or values.
- For every numeric limit, test the limit and just below it (e.g. $50.00 and $49.99).
- Copy expected messages exactly, character for character.
- Never return more than the maximum number of test cases.

## Output
Reply with ONE JSON object and nothing else. Keys:
- story_id: copied from the story
- status: "ok", or "needs_clarification" if no criterion can be tested
- test_cases: a list; each has id (like TC-205-01), title, ac_ids (a list),
  type (positive, negative or boundary), steps (a list), expected_result
- open_questions: a list of strings

## When something is unclear
- If a criterion is unclear or incomplete, do not guess. Add a question to
  open_questions that starts with the criterion id, e.g. "AC4: ...".
```

### 3. Why each section is there

- **Role and goal.** The role sets the expertise. "ONE user story" in capitals stresses the unit of work; "a tester can review" says what "good" means.
- **Scope.** AIs like to be extra helpful. Every out-of-scope item (performance, security, accessibility, automation code) is something an AI often adds when nobody says not to.
- **Rules.** Each rule fixes a mistake you've already seen this week: invented rules (Lecture 02), missed boundaries (Lecture 04), paraphrased messages (Lecture 05), and too many cases.
- **Output.** This is **format locking** from Lecture 03: every key is named, and "nothing else" stops the friendly sentence before the JSON. Lecture 08 turns this section into a full contract.
- **When something is unclear.** It gives the AI a **permitted alternative to guessing**, and says exactly **where** questions go.

### 4. Every rule should be checkable

A rule is useful only if you can look at an answer and say whether it was followed.

| Weak | Checkable |
|---|---|
| Write good test cases. | For every numeric limit, test the limit and just below it. |
| Be accurate. | Use only facts stated in the acceptance criteria. |
| Use the right messages. | Copy expected messages exactly, character for character. |
| Don't write too many. | Never return more than the maximum number of test cases. |

The checkable rules have something in common: they name **what to look at** in the reply. "Total is $45.00" either matches the AC or it doesn't. "Good" has no test.

Checkable doesn't always mean a **script** can check it. "Never return more than the maximum" is easy for code: count the test cases. "Use only facts stated in the ACs" needs a person who knows the story. Lecture 08 gives each rule an ID and says who checks it: **R** rules by the script, **H** rules by a human.

### 5. Give the AI a way out

Without the last section, an AI faced with AC4 ("Only one coupon per order") must answer **something**, so it invents: "the second coupon replaces the first" or "an error is shown". With it, there's a better option the AI is allowed to take: a question in `open_questions` starting with `AC4:`.

The handout's checkpoint reply does exactly that:

```text
"open_questions": ["AC4: What message is shown when a second coupon is entered?"]
```

The same idea makes the `status` value `needs_clarification` necessary: a story so vague that **no** criterion can be tested should be able to come back with no test cases at all, honestly. Lecture 07's US-311 ("results should appear fast") is that story.

### 6. Why the instructions are pasted into the chat

Chat tools don't let you set an agent's hidden standing orders, so this week you paste the instructions at the **top** of the first message, with the story underneath, as **one** message in a **new** chat. That's the closest equivalent, and it works the same in ChatGPT, Copilot and Claude. When code calls a model directly (next week), the instructions go in a separate "system" slot, but the text is the same.

### 7. Marking a reply

The handout's checklist for US-205:

- ✅ JSON **only**, with no sentence before or after
- ✅ All four keys: `story_id`, `status`, `test_cases`, `open_questions`
- ✅ IDs like `TC-205-01`, and **no more than 5** test cases
- ✅ Tests at **$50.00** and **$49.99**
- ✅ Messages copied **exactly**
- ✅ An **open question about AC4** instead of invented behaviour

When an item fails, ask **which section** should change. A table instead of JSON: the Output section was missed in the paste. An invented AC4 rule: the "unclear" section is weak or missing. That habit, tracing a symptom back to a section, is the whole of Lecture 10's improvement loop.

### 8. Instructions versus the template

The instructions **never change** between stories. The part that **does** change, the story itself, goes in the **prompt template** (Topic 3). Keep them apart: if a story's details creep into the instructions ("for US-205, remember that SAVE10..."), the instructions stop working for every other story.

### 9. Versions, from the start

Your draft becomes `instructions_v1.md` in Lecture 09, with `Version: v1` at the top and each rule tagged with its ID, like `- [H2] For every numeric limit, ...`. In Lecture 10 you'll copy it to `instructions_v1.1.md` rather than edit it, and record what changed in `CHANGELOG.md`. The reason: every reply was produced by one exact version, and you'll want to know which.

**An illustrative scenario** (invented for this course): a team's test-design agent started inventing currency conversions in its expected results. The instructions had been edited "slightly" by three people over a month, with no versions. Nobody could tell which edit introduced it, so they couldn't undo it. They started again from an old copy found in an email.

### 10. Common mistakes and how to spot them

- **Vague rules.** Symptom: replies that "follow" the rule in different ways. Fix: name what to look at in the reply.
- **No way out.** Symptom: invented behaviour for unclear ACs. Fix: the "when something is unclear" section.
- **Story details in the instructions.** Symptom: odd answers for other stories. Fix: data goes in the template.
- **Instructions that keep growing.** Symptom: rules partly ignored. Fix: keep every line earning its place.
- **Editing without versions.** Symptom: nobody knows which change broke it. Fix: a new version for every change.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 2. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat. Back up any file you change and restore it afterwards.

**Exercise 1: Make it checkable (easy, ✍️).** Rewrite each rule so a person could check it by reading a reply: (a) "Cover all the requirements"; (b) "Keep it short"; (c) "Test edge cases"; (d) "Be realistic with data".

**Exercise 2: Which section? (easy, ✍️).** For each problem, name the section of the instructions you'd change: (a) the reply includes a load test; (b) the reply is a Markdown table; (c) AC4 gets an invented message; (d) "Spend $50 to use SAVE10" instead of the exact message.

**Exercise 3: Remove the way out (medium, 🤖).** Back up `instructions_draft.md`. Delete the "When something is unclear" section and run the handout's Step 5 (instructions plus US-205) in a new chat. What does the reply say about AC4? Restore the file and run again. Compare.

**Exercise 4: Same instructions, another tool (medium, 🤖).** Run Step 5 in a different AI tool from the one you used in class. Mark both replies with Section 7's checklist. Which items differ? What does that tell you about relying on instructions alone?

**Exercise 5: Ask for a review (medium, 🤖).** Paste your `instructions_draft.md` into a new chat and ask: *"Which of these rules is vague, contradicts another rule, or couldn't be checked by reading the answer?"* Decide for each suggestion whether you agree. Did it suggest anything that would put story details into the instructions?

## Knowledge Check

1. What are the five sections of the instructions, and what does each answer?
2. Why is "Write good test cases" a weak rule?
3. How does the "When something is unclear" section reduce invented answers?
4. Why are the instructions pasted at the top of a new chat?
5. What's the difference between the instructions and the prompt template?
6. Why do instructions get a version number?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Role and goal (who and what job), scope (what's in and out), rules (always/never), output (the exact shape), when something is unclear (what to do instead of guessing).
2. It can't be checked: there's nothing specific to look at in a reply to decide whether it was followed.
3. It gives the AI a permitted alternative to guessing: a question in `open_questions` that starts with the AC id.
4. Chat tools have no place for an agent's hidden standing orders; the top of a new chat is the closest equivalent.
5. The instructions are the same for every story; the template holds the part that changes, the story.
6. So you know exactly which version produced which reply, and can compare or undo changes.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Agent instructions** | The agent's standing orders, the same for every story |
| **Scope** | What the agent should and shouldn't do |
| **Checkable rule** | A rule you can test by reading a reply |
| **Format locking** | Naming the exact output shape and asking for nothing else |
| **Way out** | A permitted alternative to guessing, such as an open question |
| **`needs_clarification`** | The status the agent uses when it can't test a story without more information |

## Summary

- Instructions have **five sections**: role and goal, scope, rules, output, and what to do when unclear.
- Every rule should be **checkable**: it names what to look at in a reply.
- A **way out** ("ask, don't guess") reduces invented answers.
- Instructions **never change** between stories; the story goes in the **template**.
- Instructions get **versions**, so every reply can be traced to the text that produced it.

## Additional Resources

- [Anthropic: Prompt engineering overview](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/overview): clear, direct instructions and system prompts.
- [OpenAI: Prompt engineering guide](https://platform.openai.com/docs/guides/prompt-engineering): writing clear instructions for models.
