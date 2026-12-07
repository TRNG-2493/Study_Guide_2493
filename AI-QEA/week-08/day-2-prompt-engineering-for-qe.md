# Week 8 · Day 2 — Prompt Engineering for QE

> - **Module:** Generative AI & AI-Augmented Quality Engineering
> - **Builds on:** W8 D1 (LLMs, tokens, temperature, non-determinism) · W3 (test design techniques: BVA, EP, decision tables) · W4–5 (pytest, Playwright)
> - **Sets up:** W8 D3 (using AI across the QA lifecycle) · W8 D4 (turning prompts into agent templates)
> - **Deferred to:** W8 D4 (JSON Schema and IO contracts) · W10 (prompt-based test design *for testing LLMs*)

---

## Learning objectives

By the end of this reading you will be able to:

1. Apply core prompt engineering principles to QA tasks.
2. Add the specificity and context a model needs to give a useful answer.
3. Lock the output format so a reply can be parsed by code.
4. Use few-shot examples to show the model exactly what "good" looks like.
5. Recognize common prompt failure modes and fix them.
6. Use prompts to support test design, coding, and debugging, and verify the results.

---

## Overview

A **prompt** is the only steering wheel you have for an LLM. Yesterday you learned that a model predicts likely text from what it is given. Today's skill follows directly: **change what it is given, and you change what it predicts.**

**Prompt engineering** is the practice of writing prompts that produce useful, consistent, checkable output. For a QE, "useful" means the result can go into a test plan, a test file, or a CI pipeline with minimal rework.

---

## Why it matters

- **Quality in, quality out.** "Write tests for login" produces generic filler. A specific prompt produces tests you can actually run.
- **Repeatability.** A well-structured prompt gives similar output across runs and teammates.
- **Automation-ready output.** Code can only consume model output if its format is predictable.
- **Foundation for agents.** On Day 4 the prompts you write today become reusable agent templates.

---

## 1. Prompt engineering principles

Most good prompts share the same building blocks. You will not always need all of them, but check each one:

| Element | Question it answers | QA example |
|---|---|---|
| **Role** | Whose perspective? | "You are a senior QA engineer." |
| **Task** | What exactly to do? | "Design negative test cases." |
| **Context** | What does the model need to know? | The user story, field rules, tech stack |
| **Constraints** | What are the limits? | "Max 8 cases. Use only stated rules." |
| **Format** | What should the output look like? | "Markdown table with columns ID, Input, Expected." |
| **Examples** | What does good look like? | One sample row (few-shot) |

Four principles cover most of the craft:

1. **Be explicit.** The model cannot read your mind or your Jira board.
2. **One task per prompt.** Split "analyze, design, and code" into separate steps.
3. **Show, don't just tell.** An example beats a paragraph of description.
4. **Iterate.** Treat a prompt like code: run it, inspect the output, refine it, and keep the version that works.

---

## 2. Specificity and context

Compare two prompts for the same task.

**Vague:**

```text
Write test cases for the password field.
```

**Specific with context:**

```text
You are a QA engineer testing a sign-up form.

Password rules (from story SIGN-42):
- 8 to 64 characters
- At least one uppercase letter, one digit, one symbol
- Must not contain the username

Using boundary value analysis and equivalence partitioning, list test
inputs for the password field. For each, give the input, the partition
or boundary it covers, and whether it should be accepted or rejected.
Use only the rules above. Do not invent extra rules.
```

The second prompt names the **rules**, the **technique**, the **fields to return**, and a **guardrail** against invented requirements. That is the difference between generic advice and test data you can use.

**Context checklist for QA prompts**

- The actual requirement or acceptance criteria (pasted, not summarized)
- Relevant constraints: field rules, API spec excerpt, error messages
- Tech stack: "Python 3.12, pytest, Playwright sync API"
- What already exists: "We already cover the happy path"
- Audience: "Output will be imported into our test management tool"

> **Never paste secrets, credentials, real customer data, or confidential code into a public AI tool.** Day 3 covers responsible use in detail.

---

## 3. Format locking

**Format locking** means instructing the model to return output in a precise, machine-readable shape, and then checking that it did.

Techniques that work at the prompt level:

- Name the format exactly: "Return **only** a JSON array. No prose, no markdown fences."
- Spell out the keys and allowed values.
- Give one example of the exact shape.
- Restate the format at the end of the prompt.

```text
Return ONLY a JSON array. Each item must have exactly these keys:
  "input"    (string)
  "covers"   (string: the partition or boundary)
  "expected" ("accept" or "reject")
Do not include any text before or after the JSON.
```

Even with a locked format, models sometimes wrap JSON in markdown fences or add a sentence before it. Parse defensively and fail loudly:

```python
import json

def parse_json_reply(reply: str):
    text = reply.strip()
    if text.startswith("```"):                 # tolerate ```json ... ``` fences
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        return json.loads(text)
    except json.JSONDecodeError as err:
        raise ValueError(f"Model did not return valid JSON: {err}") from err
```

This only checks that the reply *is* JSON. Checking that the JSON has the *right fields and values* is the job of a contract, which you will learn on Day 4.

---

## 4. Few-shot prompting

**Zero-shot** means asking with no examples. **Few-shot** means including a few input → output examples so the model copies the pattern. Few-shot is the fastest way to get consistent style, depth, and format.

```text
Convert each requirement into one Given/When/Then scenario.

Requirement: Users can reset their password via email.
Scenario:
  Given a registered user on the login page
  When they request a password reset for their email
  Then a reset link is sent to that email

Requirement: Cart total updates when quantity changes.
Scenario:
  Given a cart containing 1 item priced at $10
  When the user changes the quantity to 3
  Then the cart total shows $30

Requirement: Admins can deactivate a user account.
Scenario:
```

The model now knows the format (Gherkin from Week 6), the level of detail, and that concrete values are expected.

**Few-shot tips**

- Use **2–5 examples**. More examples use up context without adding much.
- Make examples **varied**. Three login examples teach the model that everything is about login.
- Make examples **correct**. The model copies their mistakes too.
- Keep the example format **identical** to the format you want back.

---

## 5. Common prompt failure modes

| Failure | Symptom | Fix |
|---|---|---|
| Vague task | Generic, shallow output | Name the technique, scope, and fields |
| Missing context | Invented features or rules | Paste the real requirement. Add "use only the information given" |
| Format drift | Prose around JSON, fences, extra keys | Lock the format, add an example, parse defensively |
| Instruction overload | Some rules silently ignored | Split into smaller prompts, one task each |
| Conflicting instructions | Inconsistent output across runs | Remove contradictions ("be brief" vs. "be thorough") |
| No outlet for uncertainty | Confident guesses (hallucination) | Allow "list open questions instead of guessing" |
| Leading the model | Output just echoes your assumption | Ask neutrally: "What could fail?" not "Confirm this works" |
| Overlong input | Key details ignored or cut off | Send only the relevant excerpt; keep inside the context window |

When output is wrong, **change one thing at a time** and re-run. That is the same discipline you use when isolating a flaky test.

---

## 6. AI-assisted test design

LLMs are good at applying named test design techniques *when you tell them which one to use*. You stay responsible for checking the result against the technique.

```text
Role: QA engineer.
Technique: Decision table testing.
Rules (story PAY-7):
- Free shipping if order total >= $50 OR customer is a member.
- Express shipping costs $15 regardless of membership.
Task: Build the full decision table (conditions, actions, rules),
then list one test case per rule.
Format: Markdown table, then a numbered test list.
```

**Review the output like a peer's work:**

- Are all condition combinations present? (2 conditions → 4 rules for a full table.)
- Do any test cases rely on rules that are not in the story?
- Are boundaries exact? ($49.99, $50.00, $50.01)

The model drafts; **you** decide whether coverage is complete.

---

## 7. AI-assisted coding and debugging

**Generating code.** Give the model the stack, the conventions, and the exact target:

```text
Write a pytest + Playwright (Python, sync API) test.
Page: https://example.test/login
Locators: use get_by_label("Email"), get_by_label("Password"),
          get_by_role("button", name="Sign in").
Test: invalid password shows the text "Invalid credentials".
Constraints: no hard-coded sleeps; use expect() assertions.
Return only the Python code.
```

**Debugging.** Give it the **error**, the **code**, and what you **expected**:

```text
This Playwright test fails intermittently in CI but passes locally.

Error:
  TimeoutError: locator.click: Timeout 30000ms exceeded.
  waiting for get_by_role("button", name="Submit")

Code:
  page.goto(URL)
  page.get_by_role("button", name="Submit").click()

Expected: the Submit button becomes enabled after the form loads.
List the three most likely causes, most likely first, and how to confirm each.
```

Asking for **ranked hypotheses plus a way to confirm each one** keeps you in control of the investigation instead of blindly pasting a fix.

**Verify all generated code:** run it, read it, and check that locators exist on the real page. Models often invent plausible-looking locators, method names, and library options.

---

## Use cases

- Turn a vague story into a precise list of **clarifying questions** before sprint planning.
- Generate **boundary values** for a numeric field from its stated min and max.
- Convert **manual test steps into Playwright code** using your team's conventions.
- Get **ranked root-cause hypotheses** for a failing test from the stack trace.

---

## Key takeaways

- Good prompts state the **role, task, context, constraints, format, and examples**.
- **Specific context** beats clever wording.
- **Lock the format** and parse defensively. Never assume the reply is clean.
- **Few-shot** examples are the fastest route to consistent output.
- Most bad output traces back to a **known failure mode**. Fix one variable at a time.

### Check your understanding

1. Rewrite "Test the search feature" into a prompt with role, context, technique, and format.
2. A model keeps adding "Here are your test cases:" before its JSON. Name two fixes.
3. Why should few-shot examples be varied?

---

## Sources & further reading (optional)

- Anthropic — *Prompt engineering overview*: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview
- OpenAI — *Prompt engineering* guide: https://developers.openai.com/api/docs/guides/prompt-engineering
- Google — *Prompt design strategies* (Gemini API): https://aistudio.google.com/docs/prompting-strategies
- Microsoft — *Prompt engineering techniques*: https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/prompt-engineering
- Prompting Guide — *Few-shot prompting*: https://www.promptingguide.ai/techniques/fewshot
- Brown et al. (2020) — *Language Models are Few-Shot Learners*: https://arxiv.org/abs/2005.14165
- DeepLearning.AI — *ChatGPT Prompt Engineering for Developers* (free short course): https://www.deeplearning.ai/courses/chatgpt-prompt-eng
