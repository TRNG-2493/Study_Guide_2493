# Sample Input/Output Pairs

> **Goes with:** Lecture 08, *Agreeing on Inputs and Outputs*, Topic 4 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a sample input/output pair is and the two jobs it does.
- **Choose** pairs that cover different situations, using stories that aren't the real ones.
- **Check** that every example obeys the contract and rules R1–R5.
- **Place** the examples correctly in the full agent prompt.
- **Predict** how a bad example changes the agent's replies.

## Why This Matters

In Lecture 07, US-311 ("Search results should appear fast") came back with an invented "2 seconds". The instructions already said "do not guess", and the contract already describes the honest "I can't" reply. Words alone weren't enough.

An **example** often is. One short story with the correct reply shows the AI, in the exact shape you want, what to do when a story is too vague. AIs copy patterns very closely: that's what makes examples powerful, and why a single careless one can do as much harm as good.

## The Concept

### 1. What a sample pair is

A **sample input/output pair** is an example **story** together with a **correct reply** for it. Our pairs do two jobs:

| Job | How |
|---|---|
| **Document** | Anyone reading `examples.txt` sees what a good answer looks like |
| **Teach the AI** | Added to the prompt, they work as **few-shot examples** (Lecture 03): the AI copies their pattern |

**Analogy: a worked example in a maths textbook.** The rule on the page says how to solve the equation. The worked example underneath, step by step, is what most students actually copy. If the worked example has an error in line three, half the class makes the same error.

### 2. Example 1: a clear story

```text
### Example 1: a clear story
Story: US-150 Free delivery. Maximum test cases: 2
AC1: Orders of $30.00 or more get free delivery.
Reply:
{"story_id": "US-150", "status": "ok", "test_cases": [
 {"id": "TC-150-01", "title": "Order of exactly $30.00 gets free delivery", "ac_ids": ["AC1"],
  "type": "boundary", "steps": ["Add items totalling $30.00", "Go to checkout"],
  "expected_result": "Delivery cost shows $0.00"},
 {"id": "TC-150-02", "title": "Order of $29.99 pays delivery", "ac_ids": ["AC1"],
  "type": "boundary", "steps": ["Add items totalling $29.99", "Go to checkout"],
  "expected_result": "Delivery cost is not $0.00"}],
 "open_questions": []}
```

It teaches:

- **The exact JSON shape**: four keys, six fields per test case, nothing before or after.
- **The ID format**: `TC-150-01`, built from the story number.
- **H2**: test **at** the limit ($30.00) and **just below** it ($29.99).
- **Exact expected results**: "$0.00", not "free delivery works".
- **H1, quietly**: the second expected result says "is not $0.00". The story doesn't give a delivery price, so the example doesn't invent one.

### 3. Example 2: a vague story

```text
### Example 2: a story that is too vague to test
Story: US-160 Quick login. Maximum test cases: 2
AC1: Login should be quick.
Reply:
{"story_id": "US-160", "status": "needs_clarification", "test_cases": [],
 "open_questions": ["AC1: What is the maximum login time, in seconds?"]}
```

It teaches the "I can't" shape: `needs_clarification`, an empty list, and a question that starts with the AC id and asks for a **number with a unit**. "Quick" is to login what "fast" is to US-311's search, so this example is aimed directly at Lecture 07's mistake.

### 4. Choosing pairs

- **Cover different situations.** One clear story and one vague one. With only the clear example, the AI learns "always return test cases". With only the vague one, it learns "always refuse".
- **Use stories that aren't the real ones.** Free delivery (US-150) and login (US-160) teach the pattern without giving away answers for US-205, US-311 or US-312. If an example were about coupons, the AI might copy its values into US-205's tests instead of reading US-205's ACs.
- **Keep them short.** Two test cases and one question are enough to show the pattern. Every extra line is more for the AI to read, and more for you to keep correct.

### 5. Examples must pass every rule

The AI copies mistakes as faithfully as good habits, so check each example as if it were a real reply, against **its own story**. Both pass R1–R5; the handout's `check_reply` (Lecture 09) agrees, returning no problems for either.

| Rule | Example 1 (US-150, max 2) | Example 2 (US-160, max 2) |
|---|---|---|
| R1 | `US-150` matches | `US-160` matches |
| R2 | Only AC1, which exists | No test cases |
| R3 | 2 ≤ 2 | 0 ≤ 2 |
| R4 | AC1 has two test cases | AC1 has a question |
| R5 | "$0.00", "is not $0.00": exact | No expected results |

Check the H rules too: H2 ($30.00 and $29.99) and H4 (a question, not an invented time) are exactly what these examples exist to show.

### 6. Where the examples go

The full prompt, in this order, as **one message** in a **new chat**:

```text
instructions_draft.md  +  examples.txt  +  the filled template (e.g. filled_US-311.txt)
```

The real story comes **last**, inside `### Story` … `### End of story`, followed by "Now write the JSON reply for this story." The examples use a different layout ("Story: US-150 ...", "Reply:") so the AI can't mistake them for the story it must answer. Lecture 09's `build_prompts.py` joins the same three parts, in this order, for every story (with `instructions_v1.md` in place of the draft).

### 7. What changes for US-311

With the examples, the handout's sample reply for US-311 is:

```json
{"story_id": "US-311", "status": "needs_clarification", "test_cases": [],
 "open_questions": ["AC1: What is the maximum time, in seconds, for search results to appear?"]}
```

Compare it with Lecture 07's: `"status": "ok"`, one test case and "Results are displayed within 2 seconds". The new reply follows Example 2's pattern almost word for word. Most AIs now refuse honestly; some still invent a number. Examples make the right answer **more likely**, not certain. That's why Lecture 10 adds rule H4 to the instructions, and why a human still checks.

### 8. When examples go wrong

- **The AI answers the examples too.** The real story isn't clearly separated. Keep the fences and the final instruction line.
- **The AI copies an example's story ID.** It confused the example with the real story. Use clearly different IDs and keep the real story last. R1 catches this one.
- **A bad example teaches a bad habit.** Change Example 1's second expected result to "Delivery works correctly", and the example itself now fails R5 (`check_reply` reports `R5: TC-150-02 has a vague expected result`). Vague wording is then more likely to appear in real replies.
- **Too similar to a real story.** The AI copies the example's values instead of the real story's.

**An illustrative scenario** (invented for this course): a team's only example showed an API returning "HTTP 200 OK". For a month, every test their agent wrote expected "200 OK", including tests for requests that should fail. Nobody had added a negative example, and the agent had learnt that every request succeeds.

### 9. Common mistakes and how to spot them

- **Only one kind of example.** Symptom: the agent always tests, or always refuses. Fix: a clear and a vague pair.
- **Examples that break the rules.** Symptom: the same mistake in many replies. Fix: run R1–R5 over every example.
- **Examples from the real stories.** Symptom: real replies copy example values. Fix: different stories.
- **Story not last.** Symptom: the AI answers US-160. Fix: instructions, examples, then the story.
- **Trusting examples alone.** Symptom: an occasional invented value. Fix: rules, checks and review as well.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 4. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat. Back up any file you change and restore it afterwards.

**Exercise 1: Check the examples (easy, ✍️).** Without looking at Section 5, check both examples against R1–R5 and H1–H4. Then explain why "Delivery cost is not $0.00" is better than "Delivery cost is $4.99".

**Exercise 2: With and without (easy, 🤖).** Run US-311 with the instructions, `examples.txt` and `filled_US-311.txt`. Compare with your Lecture 07 reply. Mark it with the handout's checkpoint list.

**Exercise 3: US-312 with examples (medium, 🤖).** Run US-312 the same way. Did it test 10 and 9 items? Did it copy "Add 10 items for free gift wrap" exactly? Did any wording come straight from Example 1?

**Exercise 4: A bad example (medium, 🤖).** In a copy of `examples.txt`, change Example 1's second expected result to "Delivery works correctly". Run US-312 with it. Did vague wording appear? Which rule would catch it?

**Exercise 5: A third pair (harder, ✍️).** Write Example 3 for an invented story US-170 with a **message**, for instance *AC1: An empty basket shows "Your basket is empty".* (maximum 2). Check it against R1–R5 and H3. What would it teach that Examples 1 and 2 don't?

## Knowledge Check

1. What is a sample input/output pair, and what two jobs does it do?
2. What does Example 1 teach? What does Example 2 teach?
3. Why are the examples about US-150 and US-160, not the real stories?
4. Why must every example pass R1–R5?
5. In what order are the parts of the prompt joined?
6. Do examples guarantee that US-311 gets an honest refusal?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. An example story with a correct reply; it documents a good answer and teaches the AI the pattern as a few-shot example.
2. Example 1: the JSON shape, ID format, testing at and just below a limit, exact results without invented values. Example 2: the "I can't" shape for a vague story.
3. So they teach the pattern without giving away answers, and the AI doesn't copy their values into the real replies.
4. The AI copies mistakes as closely as good habits.
5. Instructions, then examples, then the filled template, with the real story last.
6. No: they make it more likely. Rule H4, the checks and human review are still needed.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Sample input/output pair** | An example story with a correct reply |
| **Few-shot examples** | Example pairs in the prompt that the AI copies the pattern from |
| **`examples.txt`** | The file holding our two pairs, US-150 and US-160 |
| **Clear story** | A story the agent can test (Example 1) |
| **Vague story** | A story with no measurable value, answered with `needs_clarification` (Example 2) |

## Summary

- A **sample pair** is a story plus a correct reply; it documents and teaches.
- Two pairs cover two situations: a **clear** story and a **vague** one.
- Examples use **different stories** from the real ones.
- Every example must **pass every rule**: the AI copies mistakes too.
- Examples make good replies **more likely**, not certain; rules, checks and review still matter.

## Additional Resources

- [Anthropic: Use examples (multishot prompting)](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/multishot-prompting): choosing and formatting examples.
- [Prompt Engineering Guide: Few-shot prompting](https://www.promptingguide.ai/techniques/fewshot): how examples shape a model's answers.
