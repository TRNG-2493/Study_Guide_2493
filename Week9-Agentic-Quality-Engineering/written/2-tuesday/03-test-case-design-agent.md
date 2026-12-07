# Test Case Design Agent

> **Goes with:** Lecture 03 (*From Requirements to Test Cases*), Topic 3, handout `03-from-requirements-to-test-cases.md`. **Folder:** `week09/03-from-requirements-to-test-cases/`. **Files:** `coverage.py` (built in the lecture); `instructions_v1.1.md`, `check_reply.py` (starter); `stale_check_extra.py`, `boundaries_extra.py`, `step_vocabulary_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why the same designer writes a better design from an improved (v2) story.
- **Read** a coverage table and spot a gap: "question only" or "NOT COVERED".
- **Explain** the stale design trap, and how recording the story version exposes it.
- **Apply** boundary value analysis by hand to a story's thresholds.
- **Review** a generated design for what the gate can't check.

## Why This Matters

You've used the **test case design agent** since Week 8: TestCaseDesigner, with `instructions_v1.1.md`, `examples.txt` and the R1–R5 gate in `check_reply.py`. Nothing about it changes today. What changes is **what it designs from**.

On Monday, the designer could only ask about US-311 ("fast") and could only ask about US-205's AC4 (a second coupon). Every question was a test that didn't exist. After lessons 01 and 02, both stories have a v2 whose criteria can be tested. The point of this lesson: **a design is only as good as the requirement it came from**, and a pipeline must show you, AC by AC, whether the design really covers it.

## The Concept

### 1. Better input, better design

| | Monday (v1) | Today (v2) |
|---|---|---|
| US-311 AC1 | "fast": no test cases, one question | "within 2 seconds": TC-311-01 |
| US-205 AC4 | "only one coupon": question only | "shows *Only one coupon per order*, first stays applied": TC-205-04 |

The designer didn't get smarter. It got a criterion with a number and a message in it. The fastest way to improve an AI's test design is often to **improve its input**, not its instructions.

**Analogy: a builder and a drawing.** Give a good builder a sketch that says "a big window", and they'll ask how big, or guess. Give them a drawing that says "1.2 m by 1.5 m", and they build it. The builder didn't change; the drawing did.

### 2. The design step: `coverage.py`

`coverage.py` runs the designer on every story in `stories_v2/`. Its core reuses everything from Lectures 01 and 02:

```python
    sid, version = story["story_id"], story["version"]

    reply = ask_json("designer", DESIGNER, designer_input(story), f"{sid}-{version}")
    if reply is None:
        print(f"{sid} {version} | WAITING | paste prompts/designer/{sid}-{version}.txt into Claude")
        continue
    problems = check_reply(story, reply)
    if problems:
        print(f"{sid} {version} | FAILED | " + "; ".join(problems))
        continue
    design = read_json(reply)
    design["story_version"] = version            # record which version it was made from
    save(sid, f"1-design-{version}", design)
```

- `designer_input`, `check_reply`, `ask_json` and `save` are the same functions as on Monday.
- The **case id** is `US-205-v2`, not `US-205`. So the v2 reply is saved as `replies/designer/US-205-v2.txt`, next to Monday's, never over it.
- The design is saved as `runs/US-205/1-design-v2.json`, with `"story_version": "v2"` inside.

### 3. The coverage table

After the gate, `coverage.py` prints one line per **acceptance criterion**:

```python
    for ac in story["acceptance_criteria"]:
        tcs = [tc["id"] for tc in design["test_cases"] if ac["id"] in tc["ac_ids"]]
        asked = [q for q in design["open_questions"] if q.startswith(ac["id"] + ":")]
        covered_by = ", ".join(tcs) or ("question only" if asked else "NOT COVERED")
        print(f"  {ac['id']}: {covered_by}")
```

In offline mode:

```text
US-205 v2 | coverage:
  AC1: TC-205-01, TC-205-05
  AC2: TC-205-02
  AC3: TC-205-03
  AC4: TC-205-04
US-311 v2 | coverage:
  AC1: TC-311-01
```

Two details make this table trustworthy:

- **The rows come from the story**, not from the design. If the design forgot an AC, the row still appears, as `NOT COVERED`. A table built from the design's test cases could never show what's missing.
- **"question only" is a gap too.** R4 accepts an open question instead of a test, which is right for a vague story. But in a v2 story every criterion should be testable, so a "question only" row tells you exactly where to look.

`or` picks the first value that isn't empty: the test case list if there is one, otherwise "question only" or "NOT COVERED".

### 4. The stale design trap

Here's a subtle problem. Take **Monday's** design for US-205 (made from v1, with AC4 as an open question) and check it against the **v2** story. In a test, `check_reply` returned **no problems**: R4 is satisfied because AC4 has a question. Yet that question has been answered. The design asks about something already decided, and has no test for the decision.

This is a **stale output**: correct for the input it was made from, wrong for the input you have now. Rule checks can't see it, because a rule only looks at the design and the story **you hand it**.

The fix is the line marked in Section 2: `design["story_version"] = version`. Once every design says which version it came from, one comparison finds stale designs: if a design's `story_version` isn't the story's current `version`, make it again.

### 5. Saved replies and changed stories

`ai.py` reuses a reply from `replies/` when one exists for the same case id. That saves usage, and it's why a second run is instant. But it has a catch: if you **edit** `stories_v2/US-311.json` ("2 seconds" → "3 seconds") and run again, the designer isn't asked again. The old reply, written for "2 seconds", is reused, and it still passes the gate.

The case id `US-311-v2` names the version, not the **content**. A real pipeline would use a new version number for every change (v3), or include a fingerprint of the story in the id. In class, the simple fix is: delete the reply file to ask again.

### 6. Boundary values, by hand

The v2 design for US-205 tests the threshold "$50.00 or more" at **$50.00** (TC-205-01) and **$49.99** (TC-205-02). That's **boundary value analysis** (BVA) from Week 3:

- The partitions are "under $50.00" (no discount) and "$50.00 or more" (discount).
- The boundary value is **$50.00**, the lowest value that gets the discount.
- Its closest neighbour in the other partition is **one cent** less: **$49.99**.

For US-312's "10 or more items", counts are whole numbers, so the neighbour of 10 is **9**. The unit of "closest" matters: a test at $49.00 is in the right partition but isn't the neighbour, so it can miss an off-by-one-cent bug.

### 7. Choosing a technique for each criterion

A good design uses the technique that fits each criterion. US-205's four ACs show four different ones:

| Criterion | Pattern | Technique | Test case |
|---|---|---|---|
| AC1, AC2: $50.00 or more | A threshold | Boundary value analysis | TC-205-01, TC-205-02 |
| AC3: unknown codes | Valid and invalid inputs | Equivalence partitioning | TC-205-03 |
| AC4: a second coupon | Depends on what happened before | State transition | TC-205-04 |
| AC1: a normal order | A typical value | Positive case | TC-205-05 |

The designer's instructions and examples steer it towards these. The gate checks only the contract (R1–R5): it can't tell whether a boundary is on the right side. That's for the review in Section 10.

### 8. `max_cases`: a budget forces choices

US-205 allows 5 test cases. The v2 design uses all 5. A 3-value BVA (adding $50.01) would need a sixth. When the budget is tight: **keep the boundaries** (they find the most bugs per test), **merge positives**, and **prefer an open question to a weak test**. If a story truly needs more, the PO can raise `max_cases`. Choosing $100.00 over $50.01 is a reviewer's discussion, not a defect.

### 9. Steps are for the next agents too

From Lecture 04 on, the designer's steps are read by **agents and code**, not only people. The data planner reads "Add items totalling $49.99" to find the subtotal; the script writer turns "Enter SAVE10" and "Click Apply" into Playwright actions. So steps should use a **small, consistent vocabulary**: `Add items totalling $NN.NN`, `Enter CODE`, `Click Apply`. "Add a typical cart" can't be automated by anyone. This is the same idea as Week 6's Cucumber step definitions: plain-language steps on one side, code on the other.

### 10. Reviewing a design as a person

Keep using your Week 8 review checklist for TestCaseDesigner's output. In a chain, add three questions:

1. **Does each test use the PO's decision?** TC-205-04 should expect "Only one coupon per order" **and** SAVE10 still applied, the two facts from the PO's answer.
2. **Is each expected result right?** "SAVE10 on $49.99: total $44.99" would be a boundary test with a wrong answer, worse than none. Lecture 04 adds a code check for totals.
3. **Can the steps be automated as written?** Look for steps outside the vocabulary.

### 11. Worked example: finding stale designs with code

Section 4 described the stale design trap. This lesson-only script shows it, then finds every stale design in your trail. To have both kinds of design in `runs/`, first run the Lecture 02 chain and then `coverage.py`, both offline, in your `03-from-requirements-to-test-cases` folder:

```bash
python chain.py
python coverage.py
```

`chain.py` designs from `stories/` (v1) and saves `runs/<story>/1-design.json`; `coverage.py` designs from `stories_v2/` and saves `runs/<story>/1-design-v2.json`. Then:

```python
# stale_check_extra.py - find designs made from an older version of their story
# Run python chain.py and python coverage.py first (offline), so runs/ has both kinds of design.
import glob
import json
import os

from ai import read_file
from check_reply import check_reply


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def current_story(sid):
    """The newest version of a story: stories_v2/ if it exists, otherwise stories/."""
    path = f"stories_v2/{sid}.json" if os.path.exists(f"stories_v2/{sid}.json") else f"stories/{sid}.json"
    story = load(path)
    return story, story.get("version", "v1")


# 1. Monday's US-205 design (made from v1), checked against the v2 story
v2 = load("stories_v2/US-205.json")
old_reply = read_file("saved_replies/designer/US-205.txt")
print("1. The v1 design of US-205 against the v2 story")
print(f"   check_reply: {check_reply(v2, old_reply) or 'no problems'}")
old = json.loads(old_reply)
for ac in v2["acceptance_criteria"]:
    tcs = [tc["id"] for tc in old["test_cases"] if ac["id"] in tc["ac_ids"]]
    asked = [q for q in old["open_questions"] if q.startswith(ac["id"] + ":")]
    print(f"   {ac['id']}: {', '.join(tcs) or ('question only' if asked else 'NOT COVERED')}")

# 2. Every saved design, compared with the current version of its story
print("2. Saved designs in runs/")
for path in sorted(glob.glob("runs/*/1-design*.json")):
    design = load(path)
    story, current = current_story(design["story_id"])
    made_from = design.get("story_version", "v1")
    verdict = "current" if made_from == current else f"STALE: the story is now {current}"
    print(f"   {path.replace(os.sep, '/')}: made from {made_from} | {verdict}")
```

**What this code does:**

- **Part 1** takes Monday's US-205 reply (made from v1), checks it against the **v2** story with your `check_reply`, and prints the same coverage table as `coverage.py`.
- **Part 2** reads every saved design, works out which version it was made from (`story_version`, or `v1` when the design doesn't say), and compares it with the newest version of its story.

`python stale_check_extra.py` prints:

```text
1. The v1 design of US-205 against the v2 story
   check_reply: no problems
   AC1: TC-205-01, TC-205-02
   AC2: TC-205-03
   AC3: TC-205-04
   AC4: question only
2. Saved designs in runs/
   runs/US-205/1-design-v2.json: made from v2 | current
   runs/US-205/1-design.json: made from v1 | STALE: the story is now v2
   runs/US-311/1-design-v2.json: made from v2 | current
   runs/US-311/1-design.json: made from v1 | STALE: the story is now v2
   runs/US-312/1-design.json: made from v1 | current
   runs/US-313/1-design.json: made from v1 | current
   runs/US-315/1-design.json: made from v1 | current
```

**Reading part 1.** The gate says **no problems**: every AC is covered or asked about, so R4 is happy. The coverage table tells the real story: AC4 is still `question only`, although the question was answered two steps ago. That's a stale design that passes every rule.

**Reading part 2.** Two designs are flagged: US-205's and US-311's v1 designs, because both stories now have a v2. The other three v1 designs are current, because US-312, US-313 and US-315 have no v2 yet. One field, `story_version`, turned an invisible problem into a one-line check. On Thursday, a pipeline does this kind of check automatically before reusing anything.

A detail worth noticing: Monday's designs have **no** `story_version` at all, so the script treats them as v1. That's a safe default here, because v1 is the only version that existed on Monday. In general, a missing version should be treated as "unknown, make it again", never as "probably current".

### 12. Worked example: boundaries worked out by code

Section 6 worked out US-205's boundary by hand. This script does it for three stories, with **2-value** BVA (the edge and its closest neighbour) and **3-value** BVA (adding the value just above):

```python
# boundaries_extra.py - boundary values and their closest neighbours, worked out by code
from decimal import Decimal

# story, the rule in its own words, the first value that changes the outcome, the smallest step
LIMITS = [
    ("US-205", "SAVE10 on $50.00 or more", Decimal("50.00"), Decimal("0.01"), "$"),
    ("US-312", "gift wrap for 10 or more items", 10, 1, " items"),
    ("US-315", "up to 5 addresses; a 6th is refused", 6, 1, " addresses"),
]


def show(value, unit):
    return f"${value}" if unit == "$" else f"{value}{unit}"


for sid, rule, edge, step, unit in LIMITS:
    two = [edge - step, edge]                    # 2-value BVA: the edge and its neighbour
    three = [edge - step, edge, edge + step]     # 3-value BVA adds the value just above
    print(f"{sid}: {rule}")
    print(f"   2-value: {', '.join(show(v, unit) for v in two)}")
    print(f"   3-value: {', '.join(show(v, unit) for v in three)}")
```

`python boundaries_extra.py` prints:

```text
US-205: SAVE10 on $50.00 or more
   2-value: $49.99, $50.00
   3-value: $49.99, $50.00, $50.01
US-312: gift wrap for 10 or more items
   2-value: 9 items, 10 items
   3-value: 9 items, 10 items, 11 items
US-315: up to 5 addresses; a 6th is refused
   2-value: 5 addresses, 6 addresses
   3-value: 5 addresses, 6 addresses, 7 addresses
```

A few things to notice:

- **The edge is the first value that changes the outcome.** For US-205 that's $50.00 (the first that gets the discount); for US-315 it's 6 (the first address that's refused). "Up to 5" and "a 6th is refused" describe the same boundary from two sides.
- **The step depends on the unit.** Money moves in cents, so `Decimal("0.01")`; items and addresses move in ones. `Decimal` keeps `50.00 - 0.01` exactly `49.99`, where floats might not (lesson 04 shows why that matters).
- **Compare with the designs.** US-205 v2 tests $49.99 and $50.00 (TC-205-02, TC-205-01). US-312 tests 9 and 10 items. US-315 tests saving a 5th address and a 6th. All three are **2-value BVA**, exactly what the designer's rule H2 asks for ("test the limit and just below it").
- **3-value BVA costs one more test each**: $50.01, 11 items, 7 addresses. With US-205's budget of 5 already used (Section 8), adding $50.01 means dropping something else. That's a reviewer's choice, and now it's a choice made with the numbers in front of you.

### 13. Worked example: which steps can be automated?

Section 9 said steps should use a small, fixed vocabulary. This script checks every saved design against the **cart page's** vocabulary, the three step forms that Lecture 04 automates:

```python
# step_vocabulary_extra.py - which design steps can the cart tests automate as written?
import glob
import re

from ai import read_file, read_json

# The cart page's step vocabulary: each step the next agents (and Lecture 04's code) understand
VOCABULARY = [r"Add items totalling \$\d+\.\d\d", r"Enter [A-Z0-9]+", r"Click Apply"]

for path in sorted(glob.glob("saved_replies/designer/*.txt")):
    design = read_json(read_file(path))
    outside = [(tc["id"], step) for tc in design["test_cases"] for step in tc["steps"]
               if not any(re.fullmatch(pattern, step) for pattern in VOCABULARY)]
    total = sum(len(tc["steps"]) for tc in design["test_cases"])
    name = path.replace("\\", "/").split("/")[-1][:-4]
    print(f"{name}: {total - len(outside)} of {total} steps in the vocabulary")
    for tc_id, step in outside:
        print(f"   {tc_id}: {step}")
```

`python step_vocabulary_extra.py` prints:

```text
US-205-v2: 17 of 17 steps in the vocabulary
US-205: 12 of 12 steps in the vocabulary
US-311-v2: 0 of 4 steps in the vocabulary
   TC-311-01: Open the search page
   TC-311-01: Type "shoes"
   TC-311-01: Press Search
   TC-311-01: Measure the time until results appear
US-311: 0 of 0 steps in the vocabulary
US-312: 0 of 4 steps in the vocabulary
   TC-312-01: Add 10 items to the cart
   TC-312-01: Go to checkout
   TC-312-02: Add 9 items to the cart
   TC-312-02: Go to checkout
US-313: 0 of 6 steps in the vocabulary
   TC-313-01: Open the order tracking page as a guest
   TC-313-01: Enter a valid order number
   TC-313-01: Click Track
   TC-313-02: Open the order tracking page as a guest
   TC-313-02: Enter order number 00000000
   TC-313-02: Click Track
US-315: 0 of 6 steps in the vocabulary
   TC-315-01: Sign in with 4 saved addresses
   TC-315-01: Add a new delivery address
   TC-315-01: Click Save
   TC-315-02: Sign in with 5 saved addresses
   TC-315-02: Add a new delivery address
   TC-315-02: Click Save
```

**Reading it.** Both US-205 designs use the cart vocabulary for **every** step, so Lecture 04 can turn them into tests without guessing. Every other story uses steps the cart vocabulary doesn't know, which is expected: they're about other pages (search, checkout, order tracking, the address book). Each page needs its own vocabulary and its own locator map before its tests can be generated. That's why Lecture 04 starts with US-205.

**A review finding.** Look at US-311 v2's single test case: *"Measure the time until results appear"*, expecting results *"2 seconds or less after pressing Search"*. Now look at the designer's instructions, `instructions_v1.1.md`: *"No performance, security or accessibility tests."* A response-time limit is a performance requirement, so the designer has broken its own scope, and the gate can't see it (R1–R5 don't mention scope). What should happen?

- Either the scope rule is right, and US-311's AC1 belongs with a performance test (for example a load or timing test written by people, like Week 10's latency checks), not in this functional suite.
- Or the team decides one simple timing check is fine here, and updates the instructions to say so.

Either way, a person decides, and the decision goes into the instructions, not into a quiet exception. This is exactly the kind of problem a design review exists to find.

### 14. Worked example: reviewing US-205 v2's design

Section 10's three chain questions, applied to the real design in `designs/US-205-v2.json`:

| Question | What the design says | Verdict |
|---|---|---|
| Does each test use the PO's decision? | TC-205-04 expects *"Only one coupon per order"* is shown **and** SAVE10 stays applied (total $54.00) | Yes: both facts from the PO's answer |
| Is each expected result right? | $45.00, $49.99 with the message, the message for BOGUS, $54.00, $90.00 | Yes, checked by hand (lesson 04's oracle agrees) |
| Can the steps be automated as written? | 17 of 17 steps in the cart vocabulary (Section 13) | Yes |

One thing the table doesn't show: TC-205-03 (the unknown code BOGUS) expects only the message, not that the total stays $60.00. Is that a gap? A shop that showed the right message but still took 10% off would pass. The data planner in lesson 04 fills in an expected total of $60.00 for it anyway, so the generated test does check the total. But the test case itself is weaker than its test, which is worth one comment in the review.

### 15. Common mistakes and how to spot them

- **Coverage from the design's view.** Symptom: a forgotten AC never appears. Fix: build rows from the story.
- **Stale designs.** Symptom: open questions about answered criteria. Fix: record `story_version` and compare.
- **Reused replies after an edit.** Symptom: the design doesn't change when the story does. Fix: a new version, or delete the reply.
- **Wrong neighbour.** Symptom: boundary tests at $49.00 or 8 items. Fix: one cent or one item away.
- **"question only" ignored.** Symptom: a v2 story with no test for one AC. Fix: read every non-test row.
- **Treating a missing version as current.** Symptom: an old design reused because nothing said it was old. Fix: no version means "make it again".
- **Out-of-scope tests.** Symptom: a performance check inside a functional suite. Fix: compare each test case with the instructions' scope during review.

## Practice Exercises

All exercises use your `03-from-requirements-to-test-cases` folder after Topic 3, in offline mode (`$env:AI_OFFLINE = "1"`) unless stated. Back up any file you change and restore it afterwards.

**Exercise 1: Predict the table (easy, ✍️).** Before running `python coverage.py`, write the coverage table you expect for US-205 v2 and US-311 v2 from the test case titles alone. Then run it and compare.

**Exercise 2: Trace the PO's words (easy).** Open `runs/US-205/1-design-v2.json`. Find `story_version` and TC-205-04. Which words in its expected result came from the PO's answer in `po_answers.json`?

**Exercise 3: Make a gap (medium).** In `saved_replies/designer/US-205-v2.txt`, change TC-205-04's `"ac_ids": ["AC4"]` to `["AC3"]`, and change `"open_questions": []` to `["AC4: Which second coupon code should the test use?"]`. Predict the coverage table, then run it. Does the gate pass? What does the table show that the gate doesn't? Restore the file.

**Exercise 4: Real designs (medium, 🤖 Claude).** Delete `replies/designer/US-205-v2.txt` and `replies/designer/US-311-v2.txt` if they exist, then run `python coverage.py` in Claude Code mode. Is every AC covered by a test? For each test case, which technique from Section 7 does it use?

**Exercise 5: A stale check (harder, ✍️).** Write, in Python or plain English, a check that takes a story and a saved design and reports `STALE` when the design's `story_version` isn't the story's `version` (a design with no `story_version` counts as stale). Run `python chain.py` once, so `runs/US-205/` holds Monday-style `1-design.json` next to `1-design-v2.json`. Which of the two would your check report against `stories_v2/US-205.json`, and why can't `check_reply` find that?

**Exercise 6: Make a design stale (easy).** Change one word in a copy of `stories_v2/US-311.json` and set its `"version"` to `"v3"` (in a spare copy of the folder). Run `python stale_check_extra.py` there. Which designs are flagged now? What would `coverage.py` need before it could design the v3 story (hint: which reply file would `ask_json` look for)?

**Exercise 7: A new limit (medium).** Add a row to `LIMITS` for a story of your own: *"Passwords must be at least 8 characters"*. What is the edge, the step and the unit? Run the script and write the two test cases that 2-value BVA gives.

**Exercise 8: A vocabulary for another page (medium).** Write a vocabulary for US-315's address book (three or four patterns) and run `step_vocabulary_extra.py` with it in a copy. Which steps in the saved US-315 design still fall outside it? Rewrite those steps so they fit.

**Exercise 9: Decide on US-311 (harder, ✍️).** Write the short note a tester would send the team about TC-311-01 and the designer's scope rule (Section 13). Give the two options, your recommendation, and what changes in `instructions_v1.1.md` or in the suite if the team agrees.

## Knowledge Check

1. What changed about the designer today, and what didn't?
2. Why are the coverage table's rows built from the story's criteria?
3. What do "question only" and "NOT COVERED" each mean?
4. What is a stale design, and why can't R1–R5 find it?
5. Why does `coverage.py` use the case id `US-205-v2`?
6. What are the two 2-value BVA tests for "$50.00 or more"?
7. Monday's US-205 design passes `check_reply` against the v2 story. Why is it still wrong?
8. How does `stale_check_extra.py` decide that a design is stale, and how does it treat a design with no version?
9. What are the 2-value boundary tests for US-315, and why do "up to 5" and "a 6th is refused" give the same edge?
10. Why do only the US-205 designs fit the step vocabulary, and what does that mean for Lecture 04?
11. What review finding does US-311 v2's design raise, and why can't the gate see it?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Its input changed (a v2 story with testable criteria); its instructions, examples and gate didn't.
2. So a criterion the design forgot still appears, as NOT COVERED; rows from the design could never show what's missing.
3. "question only": the design asks about the AC but has no test for it. "NOT COVERED": neither a test nor a question.
4. A design made from an older version of the story; the rules only compare it with the story you give them, and it can still satisfy them.
5. So the v2 reply and design are saved separately from v1's, and the case id says which version it was made from.
6. $50.00 (the boundary) and $49.99 (its closest neighbour below).
7. R4 is satisfied by the open question about AC4, but the PO has already answered it: the design has no test for the decision. It was made from v1, so it's stale.
8. It compares the design's `story_version` with the newest version of its story; a design with no version is treated as v1 (safe here, because v1 was the only version when it was made).
9. Saving a 5th address and a 6th. "Up to 5" means 5 is the last allowed value and 6 the first refused, so both describe the same edge from either side.
10. The vocabulary is the cart page's, and only US-205 is about the cart. Lecture 04 can generate tests only for steps it has a vocabulary and locators for, so it starts with US-205.
11. TC-311-01 is a timing (performance) test, but the designer's instructions exclude performance tests. R1–R5 don't check scope, so only a reviewer reading the design against the instructions can see it.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Test case design agent** | The Week 8 TestCaseDesigner, now run on improved stories |
| **Coverage table** | One row per criterion, listing the test cases that check it |
| **Gap** | A criterion covered only by a question, or not at all |
| **Stale design** | A design made from an older version of its story |
| **Boundary value analysis** | Testing at a boundary and its closest neighbour |
| **Step vocabulary** | A small, fixed set of step forms that later agents and code can read |
| **2-value / 3-value BVA** | Testing the edge and its closest neighbour / also the value just above the edge |
| **Edge** | The first value that changes the outcome (for example $50.00 for SAVE10) |
| **Scope rule** | An instruction saying which kinds of tests an agent may write |

## Summary

- The designer is unchanged; a **v2 story** gives it testable criteria, so questions become tests.
- `coverage.py` designs each v2 story, checks it with **R1–R5** and prints a **coverage table** built from the story.
- Recording `"story_version"` exposes **stale designs**, which every rule check misses.
- Saved replies are reused by case id, so **a changed story needs a new version** or a fresh reply.
- Steps use a **small vocabulary**, because from Lecture 04 agents and code read them.
- Record `story_version` and **check for stale designs** with code; work out **boundaries** with code; check steps against a **vocabulary** before automating.
- A design review compares tests with the PO's decisions, the arithmetic, the vocabulary and the instructions' **scope**.

## Additional Resources

- [ISTQB Foundation Level syllabus](https://www.istqb.org/certifications/certified-tester-foundation-level): boundary value analysis, equivalence partitioning and state transition testing.
- [Python `or` on values](https://docs.python.org/3/reference/expressions.html#boolean-operations): how `", ".join(tcs) or ...` picks the first non-empty value.
