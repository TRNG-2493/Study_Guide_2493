# Week 8 · Day 3 — AI-Augmented QA Lifecycle

> - **Module:** Generative AI & AI-Augmented Quality Engineering
> - **Builds on:** W3 (STLC, requirements analysis, test design techniques) · W4–5 (Playwright record & playback, POM) · W8 D2 (prompting techniques)
> - **Sets up:** W8 D4–D5 (packaging these prompts into agents) · W9 D2 (agents that automate these steps)
> - **Deferred to:** W9 D2 (requirements, test case, and test data *agents*) · W10 (evaluating LLM output quality) · W11 (bias/fairness testing, human-in-the-loop at enterprise scale)

---

## Learning objectives

By the end of this reading you will be able to:

1. Map where AI can assist each phase of the Software Testing Life Cycle (STLC).
2. Use AI to review requirements for ambiguity, gaps, and testability.
3. Generate test cases and test data with AI, and judge whether they are usable.
4. Use AI to speed up automation development without losing code quality.
5. Apply a repeatable human validation process to any AI output.
6. Follow responsible-use practices for AI in a QE team.

---

## Overview

Yesterday you learned *how* to prompt. Today you learn *where* prompting fits in the testing work you already know.

The STLC phases from Week 3 do not change when AI arrives. What changes is who drafts the first version of each artifact. In an **AI-augmented** lifecycle, the model drafts and the tester reviews, corrects, and decides. The tester's judgment becomes *more* important, not less, because there is now more material to judge.

Throughout today, you are still the one typing the prompt and reading the answer. Packaging these steps into repeatable agents starts tomorrow.

---

## Why it matters

- **Speed on the boring parts.** First drafts of test cases, data sets, and boilerplate code take minutes instead of hours.
- **Wider coverage ideas.** A model can suggest edge cases a tired human misses.
- **New risks.** Unchecked AI output can introduce wrong tests, invented requirements, and leaked data. A QE must know how to control those risks.

---

## 1. AI within the QA lifecycle

| STLC phase (W3) | AI can draft or assist | Tester must still |
|---|---|---|
| Requirements analysis | Ambiguity and gap lists, clarifying questions | Confirm meaning with the product owner |
| Test planning | Risk list, scope outline, effort breakdown | Set priorities and accept risk |
| Test case design | Cases from stories using a named technique | Verify coverage and correctness |
| Test environment / data | Synthetic data sets, boundary values | Ensure privacy and validity |
| Test execution | Automation code, locator suggestions | Review, run, and maintain the code |
| Defect reporting | Clean bug reports from rough notes, log summaries | Confirm reproduction and severity |
| Test closure | Run summaries, trend narratives | Own the conclusions shared with stakeholders |

A simple rule of thumb: **AI drafts, humans decide.** The further an artifact travels (to stakeholders, into CI, into production), the more review it needs.

---

## 2. AI-assisted requirements analysis

Most defects start as unclear requirements. Models are good at spotting vague language, missing conditions, and untestable statements, because those follow recognizable patterns.

```text
You are a QA analyst reviewing a user story before sprint planning.

Story: "As a user, I want fast search so I can find products easily."
Acceptance criteria:
- Search returns relevant results
- Search handles errors

For each acceptance criterion, list:
1. Ambiguous words and why they are untestable
2. Missing conditions (inputs, limits, error cases)
3. A rewritten, testable version
Then list clarifying questions for the product owner.
Use only the story. Do not assume features that are not mentioned.
```

Typical findings: *"fast"* has no target (under 1 second? at what load?), *"relevant"* has no definition, and *"handles errors"* does not say which errors or what the user sees.

**Treat the output as questions, not answers.** The model can point out that "fast" is vague. Only the product owner can say what "fast" means.

---

## 3. AI-generated test cases

Building on Day 2's prompting techniques, a good test-generation prompt includes the story, the technique, the format, and a coverage instruction:

```text
Using equivalence partitioning and boundary value analysis, write test
cases for: "Quantity field accepts whole numbers from 1 to 99."
Include positive and negative cases. Format each as:
ID | Input | Partition/Boundary | Expected result
```

**Review generated cases against this checklist:**

- [ ] Every acceptance criterion is covered by at least one case
- [ ] Both positive and negative paths exist
- [ ] Boundaries are exact (0, 1, 2, 98, 99, 100) and not approximate
- [ ] No case tests a rule that is not in the requirement
- [ ] Expected results are specific ("error message *X* shown"), not vague ("handled correctly")
- [ ] No duplicates under different wording

Models tend to over-produce happy paths and under-produce cases involving state, concurrency, permissions, and data that already exists. Prompt for those explicitly.

---

## 4. AI-generated test data

Models can produce realistic **synthetic data**: names, addresses, edge-case strings, and records shaped like your schema. They are especially useful for *creative* edge cases:

```text
Generate 10 test values for a "full name" field that commonly break
systems. Include Unicode, apostrophes, very long values, leading/trailing
spaces, and right-to-left text. Return a JSON array of strings only.
```

For **volume** (thousands of rows), a library like Faker is cheaper, faster, and repeatable. A practical split:

| Need | Best tool |
|---|---|
| Unusual, creative edge cases | LLM |
| Thousands of realistic rows | Faker or a script |
| Exact boundary values | You (from the requirement) |

**Always validate generated data with code** before it reaches a test. Generated "valid" data is often not actually valid:

```python
import re

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

def check_users(users: list[dict]) -> list[str]:
    problems = []
    for i, user in enumerate(users):
        if not EMAIL.match(user.get("email", "")):
            problems.append(f"row {i}: bad email {user.get('email')!r}")
        if not 18 <= user.get("age", -1) <= 120:
            problems.append(f"row {i}: age out of range {user.get('age')}")
    return problems
```

> **Never feed real customer data to a model to "make it more realistic."** Use synthetic data, or properly anonymized data approved by your organization.

---

## 5. AI-assisted automation development

AI speeds up automation in three main ways:

1. **Record, then refine.** Record a flow with Playwright's codegen (`playwright codegen <url>`), then ask a model to refactor it into your Page Object Model (Week 5) and replace brittle selectors with role-based locators.
2. **Manual steps → code.** Paste a reviewed manual test case and ask for a pytest + Playwright test using your conventions.
3. **Boilerplate.** Fixtures, `conftest.py` setup, parametrization tables, and API client wrappers.

```text
Refactor this recorded Playwright script into a Page Object Model:
- Create a LoginPage class with methods login(email, password) and error_text()
- Use get_by_role / get_by_label locators only
- Keep the test file free of raw locators
- Python, sync API, pytest-playwright fixtures
<paste recorded script here>
```

**Code review rules for AI-written automation**

- Run it. Code that "looks right" often fails on the first locator.
- Check every locator against the real page in the Playwright Inspector.
- Reject hard-coded waits (`time.sleep`). Playwright auto-waits (Week 4).
- Check that assertions are *meaningful*. A test that only asserts the page loaded proves nothing.
- Keep it consistent with your framework. AI does not know your team's patterns unless you show them.

---

## 6. Human validation of AI output

Every AI artifact in this course goes through the same three-step check before it is trusted:

```mermaid
flowchart LR
    A[AI draft] --> B[Step 1: Automated checks<br/>parses? rules met?]
    B --> C[Step 2: Human review<br/>correct? complete? relevant?]
    C --> D[Step 3: Execute / apply<br/>does it actually work?]
    D --> E[Accepted artifact]
    B -- fail --> F[Re-prompt or fix]
    C -- fail --> F
    D -- fail --> F
```

| Check | Question | Example |
|---|---|---|
| **Correctness** | Is it true against the requirement? | Expected result matches the spec |
| **Completeness** | Is anything missing? | All criteria and boundaries covered |
| **Relevance** | Is anything invented? | No features beyond the story |
| **Executability** | Does it run? | Code passes, data loads, locators resolve |
| **Traceability** | Can we link it to a source? | Each case maps to a criterion ID |

Record what you changed. If you keep fixing the same issue, improve the prompt rather than the output.

---

## 7. Responsible use of AI in QE

Responsible use here means **day-to-day usage hygiene**: practices every tester follows whenever they use an AI tool.

| Practice | What it means in practice |
|---|---|
| **Protect data** | No credentials, PII, customer data, or secrets in prompts |
| **Respect confidentiality** | Use only company-approved AI tools for proprietary code and requirements |
| **Stay accountable** | You own what you commit or report, not the model |
| **Be transparent** | Follow your team's policy on disclosing AI-assisted work |
| **Mind licensing** | Generated code may resemble licensed code. Follow your organization's policy |
| **Avoid over-reliance** | Keep the skills to do the work without AI, and keep reviewing |
| **Keep a trail** | Save the prompts that produced important artifacts so results can be reproduced |

> Testing AI systems *for* bias, fairness, and harmful content is a separate discipline covered in Week 11.

---

## Use cases

- **Sprint refinement:** run new stories through an ambiguity-review prompt and bring the questions to the refinement meeting.
- **Regression gap fill:** give a model your existing test titles and the changed requirement, and ask what is no longer covered.
- **Edge-case data packs:** generate tricky strings once, review them, then commit them as a reusable fixture file.
- **Script modernization:** convert legacy recorded scripts to POM with role-based locators, then review each one.

---

## Key takeaways

- AI can assist **every STLC phase**, but humans still decide.
- Requirements review is one of the **highest-value** uses: it catches defects before code exists.
- Generated test cases and data are **drafts**. Check them with a checklist and with code.
- AI-written automation must be **run, reviewed, and kept consistent** with your framework.
- Responsible use starts with **never sending sensitive data** to unapproved tools.

### Check your understanding

1. Which STLC phase gives the biggest return from AI-assisted review, and why?
2. A model gives 12 test cases, all happy paths. What do you change in the prompt?
3. Name three things you must never paste into a public AI tool.

---

## Sources & further reading (optional)

- ISTQB — *Certified Tester AI Testing (CT-AI)* syllabus: https://istqb.org/certifications/certified-tester-ai-testing-ct-ai/
- NIST — *AI Risk Management Framework*: https://www.nist.gov/itl/ai-risk-management-framework
- GitHub — *Responsible use of GitHub Copilot features*: https://docs.github.com/en/copilot/responsible-use
- Playwright (Python) — *Test generator (codegen)*: https://playwright.dev/python/docs/codegen
- Faker — Python library docs: https://faker.readthedocs.io/en/master/
