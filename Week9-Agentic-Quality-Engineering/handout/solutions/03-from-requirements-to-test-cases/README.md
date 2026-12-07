# Lecture 03 Solution: From Requirements to Test Cases

These are the finished `requirements.py` and `coverage.py`, with every `YOUR PART` block filled in. Compare them with yours **after** you've tried the lecture yourself. To run them, copy them into your `03-from-requirements-to-test-cases` folder.

## What We Achieved

Until Lecture 02, the designer did its best with whatever story it got, and a vague story could only produce a question. After Lecture 03:

- **Requirements are checked before any test is designed.** The analyst agent finds untestable criteria and writes one question per gap; its gate checks every finding's shape.
- **Agents ask; people decide.** The analyst never answers its own questions, and the enhancer may only use the product owner's answers.
- **Invented requirements are caught.** The enhancer's gate checks the rewrite against its sources: same AC ids, no number nobody gave, no change the PO didn't ask for.
- **Stories have versions.** The improved story is a new file, `stories_v2/`, and every design records which version it was made from.
- **Coverage is visible.** A table, worked out by code, shows how every AC is covered: by test cases, by a question only, or not at all.

## What Each Part Does

| Topic | Where | What was added | Why (the AI reason) |
|---|---|---|---|
| 1. Analysis agent | `check_findings()` in `requirements.py` | A1 real AC id; A2 one of four finding types; A3 a question for the PO | An LLM spots vague wording well, but must only ask: a guessed answer becomes a hallucinated requirement |
| 2. Enhancement agent | `check_rewrite()` in `requirements.py` | E3: a criterion the PO didn't answer about is unchanged (E1, E2 ready-made) | An LLM "improves" more than asked. Everything in the rewrite must be traceable to the old story or the PO's answers |
| 3. Design agent | `coverage.py` | Each AC is covered by test cases, a question only, or NOT COVERED | Better input gives better AI output; coverage is worked out by code, not taken from the agent's own summary |

## Expected Output

In **offline mode** (exactly). In Claude Code mode the wording and number of questions can differ; look for the same states and a sensible question about "fast".

`python requirements.py analyse`:

```text
US-205 | WAITING_FOR_PO | AC4: When a shopper enters a second coupon, what happens to the first one, and what message is shown?
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
US-312 | CLEAR | every criterion can be tested
US-313 | WAITING_FOR_PO | AC1: What exactly should a guest see after entering a valid order number?
US-315 | CLEAR | every criterion can be tested
```

`python requirements.py`:

```text
US-205 | IMPROVED | stories_v2/US-205.json
US-311 | IMPROVED | stories_v2/US-311.json
US-312 | CLEAR | every criterion can be tested
US-313 | WAITING_FOR_PO | AC1: What exactly should a guest see after entering a valid order number?
US-315 | CLEAR | every criterion can be tested
```

`python coverage.py`:

```text
US-205 v2 | coverage:
  AC1: TC-205-01, TC-205-05
  AC2: TC-205-02
  AC3: TC-205-03
  AC4: TC-205-04
US-311 v2 | coverage:
  AC1: TC-311-01
```

## Every Gate, Seen Working

| Gate rule | How you saw it |
|---|---|
| A2 (analyst) | US-311's finding type changed to `unclear` → `FAILED | analyst: A2: AC1 has type 'unclear'` |
| E3 (enhancer) | US-205's AC1 changed without a PO answer → `FAILED | enhancer: E3: AC1 was changed, ...` |
| E2 (enhancer) | Practice mode: US-311 with "10,000 products" → `FAILED | enhancer: E2: AC1 has the number 10,000, which nobody gave` |

## Next

Lecture 04 starts from US-205's v2 design (`designs/US-205-v2.json`) and turns its test cases into test data and Playwright scripts.
