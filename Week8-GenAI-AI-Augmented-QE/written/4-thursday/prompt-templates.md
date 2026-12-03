# Prompt Templates

> **Goes with:** Lecture 07, *What Makes an Agent*, Topic 3 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a prompt template is and which part of the agent's prompt it holds.
- **Fill** `input_template.txt` by hand for a story, and check that nothing is left unfilled.
- **Explain** why the story is fenced off with delimiters.
- **Describe** how the full agent prompt is put together.
- **Predict** what goes wrong when a template and the code that fills it disagree.

## Why This Matters

The instructions stay the same for every story. The story itself changes every time: a different ID, title, maximum and set of criteria. If each tester types the story into the prompt in their own way ("Here's the story...", a pasted Jira page, a quick summary), the AI sees a different layout each time and may treat stories differently for no good reason.

A **prompt template** fixes the layout once. Every story arrives in exactly the same shape, with the same labels, between the same markers. That makes the agent consistent today, and it lets code fill the template for thirty stories in Lecture 09 without a single copy-paste mistake.

## The Concept

### 1. What a prompt template is

A **prompt template** is fixed text with **placeholders** (blanks) such as `$story_id` and `$title`. To use it, you **fill** each placeholder with one story's details. Here's TestCaseDesigner's whole template, `input_template.txt`:

```text
### Story
ID: $story_id
Title: $title
Maximum test cases: $max_cases
Acceptance criteria:
$acceptance_criteria
### End of story

Now write the JSON reply for this story.
```

It has four placeholders, fences around the story, and a final line telling the AI what to do next.

**Analogy: a form letter.** A bank doesn't write each letter from scratch. It has one letter with blanks for the name, the account number and the date. Every customer gets the same wording; only the blanks change. If someone forgets to fill a blank, the customer reads "Dear $name", and everyone knows exactly what went wrong.

### 2. Instructions versus template

| | Instructions | Template |
|---|---|---|
| Changes between stories? | Never | Yes: it carries the story |
| Holds | Role, scope, rules, output, what to do when unclear | The story's ID, title, maximum and criteria |
| File | `instructions_draft.md` (later `instructions_v1.md`) | `input_template.txt` |

Keeping them apart means you can improve the rules without touching the template, and add stories without touching the rules.

### 3. Fencing off the data

`### Story` and `### End of story` are **delimiters** (Lecture 03). They show the AI exactly where the story starts and ends. That matters for three reasons:

- **The story isn't mistaken for instructions.** An AC that says "show an error" is data to test, not an order to the AI.
- **The examples stay separate.** In Lecture 08, example stories go in the same prompt. The fences keep the real story clearly apart from them.
- **The last line comes after the fence.** "Now write the JSON reply for this story." tells the AI that the data is finished and what to do with it.

### 4. Filling it by hand

The handout fills the template for US-311. The values:

| Placeholder | Value for US-311 |
|---|---|
| `$story_id` | US-311 |
| `$title` | Fast search |
| `$max_cases` | 3 |
| `$acceptance_criteria` | AC1: Search results should appear fast. |

The filled copy, `filled_US-311.txt`:

```text
### Story
ID: US-311
Title: Fast search
Maximum test cases: 3
Acceptance criteria:
AC1: Search results should appear fast.
### End of story

Now write the JSON reply for this story.
```

Replace each placeholder **including the `$`**, and leave everything else exactly as it is. Before pasting, search the filled text for `$`. A leftover placeholder is the most common mistake, and the AI won't tell you about it: it will just answer a story titled "$title".

### 5. The full agent prompt

The template is one of three parts that make up the whole prompt:

```text
instructions  +  examples (from Lecture 08)  +  the filled template
```

This week, the order is always the same: instructions first, then examples, then the story **last**. The story goes last so the AI's final reading before it answers is the data it must answer about, followed by the instruction to reply.

### 6. US-311: a story the agent shouldn't test

US-311's only criterion is "Search results should appear fast." There's **no number**, so it can't be tested as written. A good reply should not invent a time limit; it should ask a question and, ideally, set `status` to `"needs_clarification"`. The handout's sample shows the typical mistake:

```json
{"story_id": "US-311", "status": "ok", "test_cases": [
 {"id": "TC-311-01", "title": "Search results appear within 2 seconds", "ac_ids": ["AC1"],
  "type": "positive", "steps": ["Open the search page", "Search for \"shoes\""],
  "expected_result": "Results are displayed within 2 seconds"}
], "open_questions": []}
```

The template worked perfectly: the format is right. The problem is "2 seconds", which was **invented**. A template can only make the input consistent; it can't make the answer right. Lecture 08's examples help with this mistake, and Lecture 10 adds a rule (H4) aimed at exactly it.

### 7. From hand to code

Filling one template by hand is a good way to learn it. Filling thirty is a recipe for mistakes. In Lecture 09, `build_prompts.py` does it with Python's built-in `string.Template`:

```python
        story_text = template.substitute(story_id=story["story_id"], title=story["title"],
                                         max_cases=story["max_cases"], acceptance_criteria=acs)
```

`substitute` replaces every `$placeholder` with its value. The names in the code (`story_id`, `title`, `max_cases`, `acceptance_criteria`) must match the template **exactly**. If the template has a placeholder the code doesn't fill, `substitute` **stops with an error** instead of sending a broken prompt. That's the right behaviour: a loud failure beats a quiet "$title" in front of the AI.

### 8. How templates go wrong

- **A placeholder renamed on one side.** Someone changes `$title` to `$name` in the template but not in the code. With `substitute`, the program stops with an error naming the missing key. By hand, the AI gets "Title: $name".
- **Missing fences.** The AI treats the story as part of its instructions, or "answers" the example stories too.
- **Data in the wrong place.** A story detail typed into the instructions works for that story and confuses all the others.
- **An old chat.** The AI remembers the previous story. Always start a new chat per story.

**An illustrative scenario** (invented for this course): a team's template had `Maximum test cases: $max` while their script filled `max_cases`. Their script used a lenient fill function that left unknown placeholders in place, so every prompt said "Maximum test cases: $max". The AI ignored the line, returned twelve cases per story, and the team blamed the model for weeks. A strict fill, which stops on a missing value, would have shown the mistake on the first run.

### 9. Common mistakes and how to spot them

- **Leftover placeholders.** Symptom: a `$` in the pasted prompt. Fix: search for `$` before pasting; let code fill it.
- **No fences.** Symptom: the AI answers the wrong story, or the examples. Fix: keep `### Story` … `### End of story`.
- **Story details in the instructions.** Symptom: odd answers for other stories. Fix: every story detail goes through the template.
- **Different shapes for different stories.** Symptom: one story typed by hand, another pasted from a tool. Fix: one template for all.
- **Blaming the template for a wrong answer.** Symptom: rewriting the template after an invented value. Fix: fix the instructions or examples; the template only shapes the input.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 3. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat.

**Exercise 1: Fill US-312 (easy, ✍️).** Make `filled_US-312.txt` for US-312 Free gift wrap (maximum 3): *AC1: Orders of 10 or more items get free gift wrap. AC2: Orders under 10 items show "Add 10 items for free gift wrap".* Search it for `$` before you finish.

**Exercise 2: Run it (easy, 🤖).** Paste `instructions_draft.md` and `filled_US-312.txt` into a new chat as one message. Did the AI test **10** and **9** items? Did it copy the AC2 message exactly?

**Exercise 3: A leftover placeholder (medium, 🤖).** In a copy of `filled_US-311.txt`, put `$max_cases` back in place of the 3. Run it with the instructions. Did the AI notice? What did it do about the maximum?

**Exercise 4: No fences (medium, 🤖).** In another copy, delete `### Story` and `### End of story`. Run it with the instructions and compare the reply with the fenced version. Then predict what would happen with Lecture 08's examples in the same prompt and no fences.

**Exercise 5: A renamed placeholder (harder, ✍️).** Someone renames `$title` to `$name` in `input_template.txt` but doesn't change `build_prompts.py`. Using Section 7, describe what happens when the script runs. Why is that better than what happens if a person fills it by hand?

## Knowledge Check

1. What is a prompt template, and what changes between stories?
2. What are the four placeholders in `input_template.txt`?
3. Why is the story fenced with `### Story` and `### End of story`?
4. In what order are the parts of the full prompt joined, and why is the story last?
5. Why should you search the filled text for `$` before pasting it?
6. What does `string.Template.substitute` do when a placeholder isn't filled?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Fixed text with `$placeholders`, filled with one story's data; only the story's data changes.
2. `$story_id`, `$title`, `$max_cases`, `$acceptance_criteria`.
3. So the AI knows exactly where the data starts and ends, doesn't mistake it for instructions, and keeps it apart from the examples.
4. Instructions, then examples, then the filled template; the story is last so the AI reads it, and the request to reply, just before answering.
5. A leftover placeholder means part of the story is missing, and the AI won't say so.
6. It stops with an error, so a broken prompt is never sent.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Prompt template** | Fixed text with `$placeholders`, filled with one story's data |
| **Placeholder** | A blank in a template, such as `$story_id` |
| **Fill** | Replace each placeholder with a value |
| **Delimiters** | Markers like `### Story` that fence off data |
| **Full agent prompt** | Instructions + examples + the filled template |
| **`string.Template`** | Python's built-in tool that fills `$placeholders` (Lecture 09) |

## Summary

- A **template** holds the part of the prompt that changes: the story, in the **same shape every time**.
- **Delimiters** keep the story apart from the instructions and the examples.
- The full prompt is **instructions + examples + the filled template**, with the story last.
- A template makes the **input** consistent; it can't make the **answer** right.
- In Lecture 09, **code** fills it, and stops loudly if a placeholder is missing.

## Additional Resources

- [Python documentation: Template strings](https://docs.python.org/3/library/string.html#template-strings): `$placeholders`, `substitute` and `safe_substitute`.
- [Anthropic: Use XML tags to structure your prompts](https://docs.claude.com/en/docs/build-with-claude/prompt-engineering/use-xml-tags): fencing off data inside a prompt.
