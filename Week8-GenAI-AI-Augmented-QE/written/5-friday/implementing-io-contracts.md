# Implementing IO Contracts

> **Goes with:** Lecture 09, *Build the Agent*, Topic 3 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** each of the four steps in `check_reply`, and why they run in that order.
- **Trace** a sample reply through the checker and predict its output.
- **Explain** how the three lists `story_acs`, `covered` and `asked` check R2 and R4.
- **Identify** what the checker can't see, and which layer catches it instead.
- **Test** the checker with replies you design to break one rule.

## Why This Matters

On Thursday you checked two replies against R1–R5 by hand. It took a few minutes each, and people disagree about R4 surprisingly often. Now imagine forty replies, and then forty more after every change to the instructions.

`check_reply.py` does the same checks in milliseconds, and gives the **same answer every time** for the same reply. That second part matters most: in Lecture 10 you compare v1 with v1.1, and a fair comparison needs a judge that never changes its mind. The checker is that judge for the R rules. Knowing exactly what it checks, and what it doesn't, is what stops you trusting a PASS too much.

## The Concept

### 1. The shape of the checker

```text
reply text ─► find the JSON ─► required fields ─► rules R1–R5 ─► list of problems
                  │                  │
              stop if none     stop if any missing
```

`check_reply(story, reply_text)` returns a **list of problems**. An empty list means PASS. It's one function, reused by Lecture 10's runner.

**Analogy: a passport gate.** First: is this a passport at all? Then: are the required pages there? Only then: does the photo match, is it in date, is this the right person? If there's no passport, nobody checks the photo.

### 2. Step 1: find and read the JSON

```python
    start, end = reply_text.find("{"), reply_text.rfind("}")
    if start == -1 or end == -1:
        return ["Not JSON: no { ... } found in the reply"]
    try:
        reply = json.loads(reply_text[start:end + 1])
    except json.JSONDecodeError as err:
        return [f"Not valid JSON: {err.msg}"]
```

This is **defensive parsing** (Lecture 03). AIs often add "Here are the test cases:" or a ```` ```json ```` fence. Keeping only the text from the **first** `{` to the **last** `}` ignores all of that. With the sample US-205 reply, the friendly line and the fences simply disappear.

Two other results you'll meet:

| Reply | Result |
|---|---|
| "Sorry, I cannot help with that." | `Not JSON: no { ... } found in the reply` |
| A reply cut off halfway | `Not valid JSON: Expecting ',' delimiter` |

The `try/except` turns a crash into a problem in the list, so one broken reply never stops the whole run.

### 3. Step 2: required fields

```python
    missing = [field for field in REQUIRED if field not in reply]
    if missing:
        return [f"Missing field: {field}" for field in missing]
```

Every missing field is listed, then the checker **stops**, because the rules below need those fields. A reply without `story_id` or `status` gets exactly `Missing field: story_id` and `Missing field: status`, and nothing else. An **empty** list such as `"test_cases": []` is present, so it passes, as the contract says.

### 4. Step 3: R1–R4 with three lists

```python
    story_acs = [ac["id"] for ac in story["acceptance_criteria"]]   # e.g. AC1, AC2, AC3, AC4
    covered = []                                                     # AC ids used by the test cases
    for tc in reply["test_cases"]:
        for ac in tc.get("ac_ids", []):
            if ac not in covered:
                covered.append(ac)
    asked = []                                                       # AC ids the questions start with
    for question in reply["open_questions"]:
        asked.append(question.split(":")[0].strip())
```

Everything after this is a question about these lists:

| Rule | Question | Code |
|---|---|---|
| **R1** | Same story? | `reply["story_id"] != story["story_id"]` |
| **R2** | Used but not in the story? | `ac in covered` and `ac not in story_acs` → invented |
| **R3** | Too many? | `len(reply["test_cases"]) > story["max_cases"]` |
| **R4** | In the story but neither covered nor asked? | `ac not in covered and ac not in asked` → forgotten |

`asked` relies on the contract's format: a question must **start with** the AC id and a colon. `"AC4: What…".split(":")[0]` gives `AC4`. "What about AC4?" gives the whole sentence, so the checker still reports `R4: AC4 has no test case and no open question`. The format in the contract isn't decoration; the code depends on it.

### 5. Step 4: R5

```python
    for tc in reply["test_cases"]:
        result = tc.get("expected_result", "").lower()
        for word in VAGUE_WORDS:
            if word in result:
                problems.append(f"R5: {tc.get('id', '?')} has a vague expected result")
                break
    return problems
```

`.lower()` makes "Works" and "works" the same; `break` reports each test case once. `in` looks for the text **anywhere**, so it's a simple word search, not understanding. "The Fireworks banner is shown" is reported as vague, because "works" is inside "Fireworks". When the checker and the story disagree, read the reply.

### 6. Tracing the sample replies

```text
FAIL
 - R3: 6 test cases, maximum is 5
 - R4: AC4 has no test case and no open question
```

That's US-205: six test cases, and no test case or question for AC4. The other two:

| Story | Result |
|---|---|
| US-311 | `PASS` |
| US-312 | `FAIL` · R5: TC-312-02 has a vague expected result |

Look again at what passed. US-205's TC-205-05 invents "Lowercase save10 is accepted", and the checker says nothing about it. US-311 invents "within 2 seconds" and gets a clean **PASS**. Neither is a contract problem; both are wrong. That's the reason Lecture 10 adds a human layer.

### 7. What the checker can't see

The handout's checker is short on purpose, and it checks only what it says. Testing it with replies built to break things gave these results:

| Reply | Result | Who catches it |
|---|---|---|
| `"status": "done"` | No problem reported | Nobody yet: a candidate for a new R rule |
| `needs_clarification` **with** test cases | No problem reported | Human review |
| `"expected_result": "Total is $30.00"` for a $100.00 subtotal | No problem reported | H1 (human) |
| An open question starting `AC9:` | No problem reported | Human review |
| Two test cases with the same `id` | No problem reported | Human review |
| `"ac_ids": ["ac1"]` | `R2: ac1 is not in the story (invented)` | The checker (case matters) |
| `"expected_result": null` | **Crash**: `AttributeError` | Nobody: the run stops |

None of these is a reason to distrust the checker. They're a reason to know its edges. Some could become new R rules; others are exactly why H1–H4 exist. The last one shows a real limit of `tc.get("expected_result", "")`: the default only helps when the field is **missing**, not when it's present and `null`.

### 8. Testing the checker itself

The checker is code, so it can have bugs. Test it the way you'd test any function: give it inputs where you know the right answer.

- **Reply A** from Lecture 08 should give exactly four problems: R2, R3, R4, R5. It does.
- **Reply B** should give only R1. It does.
- A reply you design to break **only** R4 should give one line.

**An illustrative scenario** (invented for this course): a team's checker split questions on a dash instead of a colon. Every "AC4: …" question was ignored, so R4 failed on every honest reply. Testers started ignoring R4 failures, and missed the real ones. One test with a known-good reply would have caught it in a minute.

### 9. Common mistakes and how to spot them

- **`IndentationError`.** Steps 2–4 belong **inside** the function (4 spaces); the bottom block doesn't.
- **`Not JSON`.** Only the AI's intro sentence was saved. Fix: save the whole reply.
- **Reading PASS as "correct".** Symptom: US-311 accepted. Fix: PASS means well-formed; Lecture 10 checks meaning.
- **Trusting a check you haven't tested.** Fix: run Reply A and Reply B and compare with your hand results.
- **Adding rules in the runner.** Fix: every rule lives in `check_reply`, so every run uses it.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 3. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat. Back up any file you change and restore it afterwards.

**Exercise 1: Predict, then run (easy, ✍️).** Before running, write what the checker prints for the US-311 and US-312 sample replies. Change the two file names in the bottom block and check.

**Exercise 2: Reply A in code (easy, ✍️).** Save Reply A from Lecture 08 as `replies/v1/test-A.txt` and point the bottom block at it with `stories/US-312.json`. Same four problems as by hand?

**Exercise 3: Break one rule at a time (medium, ✍️).** Copy the US-205 sample reply five times. In each copy, change one thing so it breaks exactly one of R1–R5, and nothing else. Run them all. Did any copy break two rules by accident?

**Exercise 4: A new vague word (medium, ✍️).** Add `"seamlessly"` to `VAGUE_WORDS` and make a reply that uses it. Then write an expected result that contains a vague word inside another word (like "Fireworks"). Is that a real problem? How would you decide?

**Exercise 5: Explain the lists (medium, 🤖).** Paste the `check_reply` function and ask: *"Explain this Python function line by line for a beginner."* Is its explanation of `story_acs`, `covered` and `asked` correct? Did it notice what happens to a question without "AC…:" at the start?

## Knowledge Check

1. In what order does `check_reply` check a reply, and where does it stop early?
2. How does the checker ignore "Here are the test cases:" and code fences?
3. What do `story_acs`, `covered` and `asked` hold?
4. Why does a question like "What about AC4?" still trigger R4?
5. US-311's sample reply passes. Why is it still wrong?
6. Why must the checker give the same result for the same reply every time?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Find the JSON, required fields, R1–R4, R5. It stops if there's no valid JSON, or if any required field is missing.
2. It keeps only the text from the first `{` to the last `}`.
3. The story's AC ids; the AC ids used by the test cases; the AC ids the open questions start with.
4. `asked` takes the text before the first colon, so it gets the whole sentence, not `AC4`.
5. "2 seconds" is invented and the status should be `needs_clarification`; those are H1 and H4, which code doesn't check.
6. So results can be compared fairly between versions, and a change in results means a change in the replies.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **`check_reply`** | The function that checks one reply against the contract and R1–R5 |
| **Defensive parsing** | Keeping only the JSON part of a reply and handling broken JSON safely |
| **`story_acs` / `covered` / `asked`** | The story's AC ids / used by test cases / asked about in questions |
| **PASS** | No problems found: well-formed, not necessarily correct |
| **Deterministic** | Gives the same result for the same input every time |

## Summary

- `check_reply` runs **in order**: JSON, required fields, R1–R4, R5, and stops early when a reply is too broken.
- **Three lists** make R2 and R4 simple `in` / `not in` questions.
- It's **deterministic**, so it can judge versions fairly.
- It checks **only what it says**: invented values, wrong statuses and duplicate IDs pass.
- **Test the checker** with replies whose right answer you know.

## Additional Resources

- [Python documentation: json](https://docs.python.org/3/library/json.html): `json.loads` and `JSONDecodeError`.
- [Python tutorial: Errors and exceptions](https://docs.python.org/3/tutorial/errors.html): how `try` and `except` work.
