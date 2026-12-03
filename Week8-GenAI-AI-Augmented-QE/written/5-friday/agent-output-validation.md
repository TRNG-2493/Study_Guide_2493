# Agent Output Validation

> **Goes with:** Lecture 10, *Run and Improve the Agent*, Topic 1 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** the two layers of output validation and what each one catches.
- **Apply** the human checklist H1–H4 to a reply, using the story as the only source of truth.
- **Triage** each reply: decide the action and the owner.
- **Record** every problem with its rule ID, ready for Lecture 10's improvement loop.
- **Use** an AI as a second reviewer without letting it decide.

## Why This Matters

On Friday morning your checker said US-311 **PASS**. The reply was well-formed JSON with all four fields, the right story ID, one test case and no vague words. It was also wrong: "within 2 seconds" appears nowhere in the story. If a PASS were enough, that invented requirement would now be in the test team's plan, and someone would be filing bugs against a limit nobody agreed.

Validation means checking every answer **before anyone uses it**, and code can only do half of that. Today you add the other half: a short, structured human review, and a decision for every reply.

## The Concept

### 1. Two layers, different jobs

| Layer | Checks | Strength | Blind spot |
|---|---|---|---|
| 🐍 **Script** (`check_reply.py`) | JSON, fields, R1–R5 | Fast, identical every time | Can't see invented values or meaning |
| 👀 **Human checklist** | H1–H4 | Understands meaning | Slower; needs care |

A reply is **accepted** only when it passes **both**. A script PASS means "well-formed", not "correct".

**Analogy: spell-check and an editor.** Spell-check finds every misspelt word, instantly, every time. It never notices that the article says the meeting is on Tuesday when it was on Thursday. You need both, and nobody publishes on spell-check alone.

### 2. The human checklist

The H rules from `contract.md`, written as questions:

| ID | Question |
|---|---|
| **H1** | Is every rule or value in the test cases actually in the story? |
| **H2** | Is every numeric limit tested at the limit **and** just below it? |
| **H3** | Is every message copied **exactly**? |
| **H4** | Is the status right? (A story with no measurable value should be `needs_clarification`) |

Answer each one with the **story open beside the reply**. You're not asking "does this look reasonable?" but "is this in the story?". Plausible inventions are the dangerous ones: "lowercase codes are accepted" sounds like something a shop would do.

### 3. Reviewing the three v1 replies

With the handout's sample replies:

| Story | 🐍 Script | 👀 Human | Decision |
|---|---|---|---|
| US-205 | **FAIL**: R3 (6 test cases, max 5), R4 (AC4 forgotten) | **H1 ✗**: TC-205-05 invents "lowercase save10 is accepted". H2 ✓, H3 ✓, H4 ✓ | 🔧 Fix the instructions |
| US-311 | **PASS** | **H1 ✗**: "2 seconds" is invented. **H4 ✗**: should be `needs_clarification` | 🔧 Fix the instructions. **The script missed this one** |
| US-312 | **FAIL**: R5 (TC-312-02 vague) | H2 ✓ (10 and 9 items). **H3 ✗**: AC2's message "Add 10 items for free gift wrap" isn't copied | 🔧 Fix the instructions |

Three details worth noticing:

- **US-205's H2 is fine.** TC-205-02 tests $50.00 and TC-205-03 tests $49.99. TC-205-06 ($50.01) isn't wrong, just one test too many.
- **US-312 fails two layers for one cause.** "The message works as expected" is vague (R5) **and** doesn't copy AC2's message (H3). Fix the cause once; both clear.
- **US-311 is the big lesson.** It passed the script and was still wrong.

### 4. Triage: every reply gets a decision and an owner

| Script | Human | Decision | Owner |
|---|---|---|---|
| PASS | OK | ✅ **Accept**: the test cases go to the tester | Tester |
| FAIL | (any) | 🔧 **Fix the instructions** or rerun | You (agent maintainer) |
| PASS | Problem found | 🔧 **Fix the instructions**: the script missed it | You (agent maintainer) |
| PASS, `needs_clarification` | OK | ❓ **Send the questions to the BA** | Tester → BA |

**Triage** is the step that turns a review into action. Without it, a results table is just a report nobody owns. Notice the last row: an honest "I can't" is a **good** outcome. The agent found a gap in the requirements, and the questions go to the business analyst who can answer them.

### 5. Record why

For every problem, write down the rule it breaks: "US-205, TC-205-05, H1". Save your table as `review_v1.md`. In Topic 4 you'll count these notes by rule, and the counts tell you what to change first. A review that says "a few replies were a bit off" can't be counted, so it can't drive a fix.

### 6. An AI as a second reviewer

The handout's optional prompt asks an AI to answer H1–H4 for a story and a reply, Yes or No with one line each. It's useful: a second reader catches things a tired first reader misses. But:

- **The AI can be wrong too.** It may call "2 seconds" reasonable, or invent a problem.
- **Where you disagree, the story decides.** Re-read the acceptance criteria; they are the only source of truth.
- **It never makes the decision.** Triage stays with you.

An AI reviewing an AI's work has the same blind spots in a different place. It's a second opinion, not a second layer.

### 7. Could code check the H rules?

Partly, and it's worth thinking about. A script could search each expected result for numbers and check that each number appears in the story: that would catch "2 seconds" for US-311. It would also flag "Total is $45.00" for US-205, because $45.00 is **calculated** from the story, not written in it. Every H rule has this problem: code can catch some cases and wrongly flag others. That's why they stay human this week, and why any automated version still needs a person reading what it flags.

**An illustrative scenario** (invented for this course): a team's dashboard showed their test-design agent at a 96% pass rate, and they stopped reviewing. Three sprints later, an audit found that a fifth of the "passing" test cases tested behaviour no requirement mentioned. Their checker had only ever checked the format.

### 8. Common mistakes and how to spot them

- **Accepting on a script PASS.** Symptom: US-311 marked "accept". Fix: the human checklist for every reply.
- **Reviewing from memory.** Symptom: plausible inventions missed. Fix: the story open beside the reply.
- **"A bit off" notes.** Symptom: no counts in Topic 4. Fix: a rule ID for every problem.
- **Letting the AI decide.** Symptom: its "Yes" copied into the review. Fix: the story decides; you triage.
- **No owner.** Symptom: questions for the BA never sent. Fix: the triage table's owner column.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 1. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat.

**Exercise 1: Your own review (easy, ✍️).** Fill the H1–H4 table for your **own** AI's three v1 replies, with the story open. Compare with the answer key. Where do yours differ, and why?

**Exercise 2: Triage (easy, ✍️).** Decide action and owner for each: (a) script PASS, human OK; (b) script FAIL on R4 only; (c) script PASS, `needs_clarification`, a good question; (d) script PASS, H3 ✗.

**Exercise 3: Second opinion (medium, 🤖).** Run the handout's Step 3 prompt for US-311's sample reply. Did the AI catch H1 and H4? Run it again in a new chat. Same answer?

**Exercise 4: An H5 (medium, ✍️).** Write a fifth human check, about test steps, as a one-line question. Apply it to the US-205 sample reply. Did it find anything?

**Exercise 5: Automate one H rule (harder, ✍️).** Pick H1, H2, H3 or H4. Describe in one sentence how a script might check it. Then give one reply it would wrongly pass and one it would wrongly flag.

## Knowledge Check

1. What are the two layers of validation, and what does each catch?
2. What does a script PASS mean, and what doesn't it mean?
3. Why did US-311 pass the script but fail the review?
4. What is triage, and who owns a `needs_clarification` reply?
5. Why is every problem recorded with a rule ID?
6. When you and an AI reviewer disagree, who decides?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The script (JSON, fields, R1–R5) and the human checklist (H1–H4: invented values, limits, exact messages, right status).
2. It means well-formed and following R1–R5; it doesn't mean correct.
3. "2 seconds" isn't in the story (H1) and the status should be `needs_clarification` (H4); code checks neither.
4. Deciding an action and owner for each reply. The tester, who sends the questions to the BA.
5. So problems can be counted by rule in Topic 4 to decide what to fix first.
6. The story. Re-read the acceptance criteria; they are the only source of truth.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Output validation** | Checking every agent answer before it's used |
| **Human checklist** | Questions H1–H4 that check meaning, which code can't |
| **Triage** | Deciding the action and owner for each result |
| **Accept** | Passed both layers; the test cases go to a tester |
| **`review_v1.md`** | Your recorded human review and decisions for v1 |

## Summary

- Validate in **two layers**: the script checks the contract; a person checks the meaning.
- **PASS means well-formed**, not correct. US-311 proves it.
- Review with the **story open**: it's the only source of truth.
- Every reply gets a **decision and an owner**; an honest "I can't" goes to the BA.
- Record every problem with its **rule ID**, so Topic 4 can count them.

## Additional Resources

- [ISTQB Glossary](https://glossary.istqb.org/): review, test oracle and defect triage.
- [Anthropic: Reduce hallucinations](https://docs.claude.com/en/docs/test-and-evaluate/strengthen-guardrails/reduce-hallucinations): why models invent plausible details, and how to check.
