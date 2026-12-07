# Requirements Analysis Agent

> **Goes with:** Lecture 03 (*From Requirements to Test Cases*), Topic 1, handout `03-from-requirements-to-test-cases.md`. **Folder:** `week09/03-from-requirements-to-test-cases/`. **Files:** `requirements.py` (built in the lecture); `analyst.md`, `agents.py` (starter); `findings_review_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a requirements analysis agent does, and why it runs before any test is designed.
- **Classify** an acceptance criterion's problem with the four finding types.
- **Tell** which of the analyst's rules code can check, and which only a person can.
- **Explain** the two new final states, CLEAR and WAITING_FOR_PO, in `requirements.py`.
- **Review** an analyst's findings as a person: real gap, or over-careful?

## Why This Matters

On Monday, your designer met US-311, *"Search results should appear fast."* It did the right thing: it wrote no test cases and asked a question. But it only found the gap **while designing tests**. On a real team, by then a tester has planned the work, a developer may have built the feature, and the question arrives late.

The cheapest moment to find a gap in a requirement is **before anyone works from it**. A gap found by reading costs one question to the product owner (PO). The same gap found after the tests are written costs a rewrite; found in production, it costs a bug report and an unhappy customer. That's the idea of **shift left** you met earlier in the course: move checking to the start. A **requirements analysis agent** does that reading for every story, every sprint.

## The Concept

### 1. What a requirements analysis agent is

A **requirements analysis agent** reads one user story and finds the acceptance criteria a tester **couldn't test as written**. For each one it writes a **finding**: which AC, what kind of problem, and **one question** for the PO. It never answers its own questions. Deciding what the product should do is the PO's job.

**Analogy: a proofreader with a red pen.** A good proofreader doesn't rewrite your essay. They circle a sentence and write in the margin: *"Which year do you mean here?"* You answer, and you fix it. The analyst is that proofreader for stories.

### 2. Four kinds of problem

Rule A2 in `analyst.md` gives every finding one **type**:

| Type | Means | Example in your `stories/` folder |
|---|---|---|
| `vague` | No measurable value | US-311 AC1: results appear **fast** (how fast?) |
| `missing_value` | A number or message is missing | "Show an error" (which message?) |
| `ambiguous` | Could mean two different things | US-313 AC1: **track** an order (status only, or full history?) |
| `incomplete` | Says what, not what happens | US-205 AC4: only one coupon per order (and if a second is entered?) |

A useful test for any criterion: **could two testers write different expected results from it?** If yes, it's a finding. "Fast" gives one tester 1 second and another 5. "Track" gives one a status line and another a delivery timeline.

### 3. Where it sits in the chain

The analyst runs **first**, on the original story, before the designer you built on Monday:

```text
stories/US-311.json ──► analyst ──► check_findings ──► no findings? ──► CLEAR (ready to design)
                                     (A1–A3)        └─ findings?    ──► WAITING_FOR_PO (questions)
```

Two new final states join the ones from Monday:

| State | Meaning | Who acts next |
|---|---|---|
| **CLEAR** | The analyst found nothing to ask | Nobody: the story can go to design |
| **WAITING_FOR_PO** | The analyst has questions | The PO answers them |
| **FAILED** | The analyst's reply broke a rule (gate) | Whoever maintains `analyst.md` |
| **WAITING** | No AI mode is on, so a prompt was saved | You: paste it into Claude, or turn a mode on |

Notice that WAITING_FOR_PO already existed on Monday, set by the designer's `needs_clarification`. Now the question is asked **earlier**, by an agent whose only job is asking.

### 4. The instructions

`analyst.md` is an instruction file in the same shape as Week 8's: a role, numbered rules, and a locked output format. The rules are the heart of it:

```text
- [A1] Only report problems in the acceptance criteria you are given, using their ids (AC1, AC2, ...).
- [A2] Give each finding one type:
  vague (no measurable value, e.g. "fast"), missing_value (a number or message is missing),
  ambiguous (could mean two different things), incomplete (says what, but not what happens).
- [A3] End every finding with ONE question for the product owner, ending with "?".
- [A4] Never answer your own question or suggest a value. The product owner decides.
- [A5] If every criterion is testable, return an empty list of findings.
```

Rule A5 matters more than it looks. Without a clear "nothing to report" answer, an agent tends to find **something** to say about every story, because that looks helpful. An explicit empty list (`"findings": []`) gives it a way out, just as `needs_clarification` gave the designer one.

### 5. The gate: what code can check

Like every agent this week, the analyst's reply passes a **gate** before anything uses it. In `requirements.py`:

```python
def check_findings(story, findings):
    """Gate for the analyst: rules A1-A3 from analyst.md."""
    problems = []
    ac_ids = [ac["id"] for ac in story["acceptance_criteria"]]
    for f in findings:
        if f.get("ac_id") not in ac_ids:
            problems.append(f"A1: {f.get('ac_id')} is not in the story")
        if f.get("type") not in FINDING_TYPES:
            problems.append(f"A2: {f.get('ac_id')} has type {f.get('type')!r}")
        if not f.get("question", "").endswith("?"):
            problems.append(f"A3: {f.get('ac_id')} has no question for the PO")
    return problems
```

It's the same pattern as `check_priorities` on Monday: one `if` per rule, one message per problem, each message starting with the rule ID.

**Code can check A1–A3**: an ID exists, a type is one of four words, a sentence ends with "?". **A4 and A5 need a person.** "Is this question secretly an answer?" and "Is this criterion really testable?" are questions about meaning, and no `if` can answer them. Knowing which rules a gate **can't** check is as important as writing the checks it can.

### 6. Reading the result lines

In offline mode, `python requirements.py analyse` (the analyst only, as in Topic 1) prints:

```text
US-205 | WAITING_FOR_PO | AC4: When a shopper enters a second coupon, what happens to the first one, and what message is shown?
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
US-312 | CLEAR | every criterion can be tested
US-313 | WAITING_FOR_PO | AC1: What exactly should a guest see after entering a valid order number?
US-315 | CLEAR | every criterion can be tested
```

Each WAITING_FOR_PO line carries the question itself, so the PO can answer from the line alone. Look at the US-311 question: it asks for **a unit** ("in seconds"). A question that names the shape of the answer gets a usable answer; "Please clarify AC1" doesn't.

The checked findings are also saved as `runs/<story>/0-findings.json`, the first file of each story's trail.

### 7. What the analyst must not do

Analysis agents fail in predictable ways. Look for these when you read findings:

- **Answering its own question.** "Fast probably means 2 seconds." Written into a finding, a guess becomes a "fact" for every agent after it. That's rule A4.
- **Rewriting the story.** "AC1 should say *within 2 seconds*." That's a proposal, and proposals need the PO. Lesson 02 handles rewriting separately, behind the PO's answers.
- **Inventing criteria.** A finding about "AC5" on a two-AC story. Rule A1 catches it.
- **Flooding.** Ten findings on a four-line story, most trivial ("AC1 doesn't say which currency"). A long list hides the one finding that matters.

**An illustrative scenario** (invented for this course): a team let its analysis agent "improve" stories directly. Within a sprint, three stories had criteria the PO never wrote, including a 30-day refund window that didn't exist. The tests were good tests of a product nobody had asked for. The team changed the agent to **find and ask only**, which is exactly how `analyst.md` is written.

### 8. Reviewing findings as a person

The gate checks that findings are well formed. A person checks that they're **worth asking**. With Claude, the analyst often asks more than the saved replies do. A real run asked whether "10 or more items" in US-312 means 10 units or 10 different products. Is that a gap, or over-care? Four questions help you decide:

1. **Would the answer change a test?** If 10 units of one product and 10 different products behave the same, it doesn't matter. If they don't, it's a real gap.
2. **Is anything important missing?** Read the story yourself. Did the analyst miss something you'd ask?
3. **Is the type right?** Calling a clear criterion `vague` holds up a story for nothing.
4. **Can the PO answer in one line?** "What is the maximum time, in seconds?" can be. "Please clarify the search requirements" can't.

Two minutes per story. It's the cheapest review in the pipeline, because every agent after the analyst works from what it found.

### 9. Is the analyst worth it? Measure it

An analyst costs one call per story. To know whether it pays for itself, ask the PO each sprint to mark each finding **useful** (it changed the story or a test) or **not useful**. **Illustrative numbers** (invented for teaching): 30 stories, 42 findings, 27 marked useful. That's 27 ÷ 42 ≈ 64%. If most of the other 15 are "which currency?" questions on a dollars-only shop, one new line in `analyst.md` fixes it. That's Week 8's refine-and-measure loop, applied to a new agent.

Track **misses** too: gaps a tester found later that the analyst should have raised. A rising number of misses is a reason to review the instructions.

### 10. Worked example: the findings, the gate and a hint

The result lines show one question per story. This lesson-only script shows the findings as a table, tries the gate on findings written by hand, and adds a **hint** for rule A4, the rule code can't check. Run it after the lecture, in your `03-from-requirements-to-test-cases` folder:

```python
# findings_review_extra.py - the analyst's findings as a table, its gate on hand-made findings,
# and a hint (not a gate) for rule A4
import glob
import json
import os

from agents import ANALYST
from ai import read_json
from requirements import check_findings
from retry import ask_json

os.environ["AI_OFFLINE"] = "1"          # saved replies: the same findings every run

STORY_FILES = sorted(glob.glob("stories/*.json"))
HINT_WORDS = ["probably", "should be", "assume", "e.g.", "for example", "such as"]


def a4_hint(question):
    """Words that often mean the analyst suggested an answer. A hint for a person, never a gate."""
    hints = [word for word in HINT_WORDS if word in question.lower()]
    if any(ch.isdigit() for ch in question):
        hints.append("a number")
    return hints


# 1. Every finding, as one table
print("1. Findings (offline)")
print("   story   AC   type        question")
for path in STORY_FILES:
    with open(path, encoding="utf-8") as f:
        story = json.load(f)
    findings = read_json(ask_json("analyst", ANALYST, json.dumps(story, indent=2), story["story_id"]))["findings"]
    if not findings:
        print(f"   {story['story_id']}  -    (none)      CLEAR")
    for finding in findings:
        print(f"   {story['story_id']}  {finding['ac_id']}  {finding['type']:11} {finding['question']}")

# 2. The gate on findings written by hand for US-205
with open("stories/US-205.json", encoding="utf-8") as f:
    us_205 = json.load(f)
HAND_MADE = {
    "an AC that isn't there": {"ac_id": "AC5", "type": "vague", "question": "Which AC5?"},
    "a fifth type": {"ac_id": "AC1", "type": "unclear", "question": "Does 10% include tax?"},
    "a statement, not a question": {"ac_id": "AC4", "type": "incomplete",
                                    "question": "The second coupon should be rejected."},
    "three rules at once": {"ac_id": "AC9", "type": "typo", "question": ""},
    "a hidden answer": {"ac_id": "AC4", "type": "incomplete",
                        "question": "The first coupon should probably stay applied, is that right?"},
}
print("2. check_findings on hand-made findings for US-205")
for name, finding in HAND_MADE.items():
    print(f"   {name}: {check_findings(us_205, [finding]) or 'no problems'}")

# 3. The A4 hint on every question above
print("3. A4 hint (for a person to read, not a gate)")
questions = [f["question"] for f in HAND_MADE.values()] + [
    "What is the maximum time, in seconds, for search results to appear?",
    "Should search results appear within 2 seconds?"]
for question in questions:
    hints = a4_hint(question)
    print(f"   {'CHECK' if hints else 'ok   '} {question or '(empty question)'}" + (f"  [{', '.join(hints)}]" if hints else ""))
```

**What this code does:**

- It imports `check_findings` from your `requirements.py`. That file only runs its loop under `if __name__ == "__main__":`, so importing it is safe: it just loads `PO_ANSWERS`.
- **Part 1** asks the analyst for every story (offline, so from `saved_replies/analyst/`) and prints each finding's AC, type and question.
- **Part 2** runs the gate on five findings written by hand for US-205, each breaking something different.
- **Part 3** runs `a4_hint()` on every question: it flags words that often mean the analyst slipped in an answer ("probably", "should be", "for example") and any digit. It returns words for a person to look at; it decides nothing.

`python findings_review_extra.py` prints:

```text
1. Findings (offline)
   story   AC   type        question
   US-205  AC4  incomplete  When a shopper enters a second coupon, what happens to the first one, and what message is shown?
   US-311  AC1  vague       What is the maximum time, in seconds, for search results to appear?
   US-312  -    (none)      CLEAR
   US-313  AC1  ambiguous   What exactly should a guest see after entering a valid order number?
   US-315  -    (none)      CLEAR
2. check_findings on hand-made findings for US-205
   an AC that isn't there: ['A1: AC5 is not in the story']
   a fifth type: ["A2: AC1 has type 'unclear'"]
   a statement, not a question: ['A3: AC4 has no question for the PO']
   three rules at once: ['A1: AC9 is not in the story', "A2: AC9 has type 'typo'", 'A3: AC9 has no question for the PO']
   a hidden answer: no problems
3. A4 hint (for a person to read, not a gate)
   CHECK Which AC5?  [a number]
   CHECK Does 10% include tax?  [a number]
   CHECK The second coupon should be rejected.  [should be]
   ok    (empty question)
   CHECK The first coupon should probably stay applied, is that right?  [probably]
   ok    What is the maximum time, in seconds, for search results to appear?
   CHECK Should search results appear within 2 seconds?  [a number]
```

### 11. Reading parts 1 and 2: what the gate catches

**Part 1** is the analyst's whole output on one screen: three findings, one of each of three types, and two CLEAR stories. No `missing_value` finding appears in the class set. That's fine: the types describe problems, and these five stories happen not to have that one.

**Part 2** shows the gate doing exactly its job:

| Hand-made finding | Problems | What it means |
|---|---|---|
| An AC that isn't there | A1 | The analyst is talking about a criterion the PO never wrote |
| A fifth type | A2 | `unclear` isn't one of the four types, so nothing downstream knows what to do with it |
| A statement, not a question | A3 | "The second coupon should be rejected." gives the PO nothing to answer, and it's also an answer in disguise |
| Three rules at once | A1, A2, A3 | One bad finding can break several rules; the gate reports them all |
| A hidden answer | **none** | It names a real AC, a real type, and ends with "?" |

The last row is the important one. *"The first coupon should probably stay applied, is that right?"* passes every rule the gate checks, yet it breaks A4: it suggests the answer and invites the PO to say yes. A busy PO may well say yes, and a guess becomes a requirement. That's why A4 sits with a person.

### 12. Reading part 3: a hint is not a gate

`a4_hint()` flags the hidden answer ("probably"), which is what you want. Look at what else it flags:

- *"Which AC5?"* and *"Does 10% include tax?"* are flagged only because they contain digits. "10%" comes straight from the story, so the question is fine.
- *"Should search results appear within 2 seconds?"* is flagged for its digit, correctly: the analyst has suggested a value. But change it to *"Should search results appear quickly?"* and the hint is silent, even though it's still a yes/no question that leads the PO.
- The real US-311 question asks for a value **in seconds** without suggesting one, and isn't flagged.

So the hint has **false positives** (flags fine questions) and **false negatives** (misses some bad ones). If you made it a gate, it would stop good findings and still let bad ones through. As a hint, it does something useful: it puts a few questions in front of a person first, with a reason. **Use code to decide when the rule is exact; use it to point a person at likely problems when the rule is about meaning.**

### 13. Worked example: reviewing the four real findings

Section 8 gave four review questions. Here they are applied to the class findings and the two CLEAR stories:

| Story | Finding | Would the answer change a test? | Anything missing? | Verdict |
|---|---|---|---|---|
| US-205 | AC4, `incomplete`: what happens to the first coupon, and which message? | Yes: the expected total and message of the second-coupon test | No | Ask |
| US-311 | AC1, `vague`: maximum time in seconds | Yes: without a number there's no pass/fail | No | Ask |
| US-313 | AC1, `ambiguous`: what exactly a guest sees | Yes: "status only" and "full history" are different expected results | Maybe: what counts as a *valid* order number for a guest? | Ask; consider adding a second question |
| US-312 | none (CLEAR) | | A real Claude run asked: 10 units, or 10 products? | A person decides: is the difference real for this shop? |
| US-315 | none (CLEAR) | | "Up to 5" and "a 6th is refused" agree | CLEAR is right |

Two lessons come out of the table. First, the analyst's questions are **good** here: each one changes a test, and each can be answered in one line. Second, **CLEAR is a judgement too.** An analyst that never asks about US-312 might be right (the shop counts units) or might have missed a real gap. The person reviewing the findings is the only check on what the analyst *didn't* say.

### 14. The analyst and the designer ask the same question

Look back at Monday. The designer's saved US-205 reply ended with an open question: *"AC4: What happens, and what message is shown, when a second coupon is entered?"* Today the analyst asks almost the same thing, earlier. Is one of them wasted?

| | Designer's question (Monday) | Analyst's question (today) |
|---|---|---|
| When | After designing everything else | Before any design |
| What happens next | The story stops as WAITING_FOR_PO with a partial design | The PO answers, the enhancer rewrites, the designer designs **once** |
| Cost of the answer arriving | The design must be made again | Nothing to redo |

The analyst moves the question to where it's cheapest (the "shift left" idea in this lesson's glossary). The designer's R4 rule stays as a safety net: if the analyst misses something, the designer can still ask. Two checks at different points catch more than one, as long as each knows its job.

What does it cost? In offline mode the full Lecture 03 run makes **7** agent calls for `requirements.py` (5 analyst + 2 enhancer) and **2** for `coverage.py`. The analyst is the biggest share, one call per story every run, which is why Section 9's measurement matters.

### 15. Common mistakes and how to spot them

- **Trusting the gate for meaning.** Symptom: "A1–A3 passed, so the findings are fine." Fix: a person reads them for A4 and A5.
- **Letting the analyst rewrite.** Symptom: AC text nobody approved. Fix: find and ask only; rewriting goes through the PO's answers (lesson 02).
- **Questions without a shape.** Symptom: answers the PO can't give in one line. Fix: ask for the unit or the exact message.
- **Never measuring.** Symptom: nobody knows if the findings help. Fix: useful/not useful each sprint, plus misses.
- **Losing the findings.** Symptom: the same question asked again next sprint. Fix: they're saved in `runs/<story>/0-findings.json`.
- **Turning a hint into a gate.** Symptom: good findings rejected because they contain a number from the story. Fix: hints point a person at findings; only exact rules stop them.
- **Reviewing only what was said.** Symptom: a CLEAR story turns out to have a gap. Fix: the reviewer reads the story too, not just the findings.

## Practice Exercises

All exercises use your `03-from-requirements-to-test-cases` folder. Use offline mode (`$env:AI_OFFLINE = "1"`) unless an exercise says 🤖 Claude. Back up any file you change and restore it afterwards.

**Exercise 1: Classify by hand (easy, ✍️).** Give each of these one finding type and one question for the PO: (a) "The page loads quickly."; (b) "Invalid emails show an error."; (c) "Returns are accepted within 30 days." (30 days from what?); (d) "Admins can delete reviews." (and then what does the shopper see?).

**Exercise 2: Read the trail (easy).** After running `python requirements.py`, open `runs/US-311/0-findings.json`. Does the finding break rule A4? How did you decide? Which folders in `runs/` have **no** findings file, and why? (Hint: CLEAR stories still save one, with `[]` inside.)

**Exercise 3: Break the gate (medium).** In `saved_replies/analyst/US-205.txt`, change `"AC4"` to `"AC7"` and delete the `?` at the end of the question. Predict the US-205 line, then run `python requirements.py`. Does the line point at both problems? Restore the file.

**Exercise 4: Over-careful or real? (medium, 🤖 Claude).** With `$env:AI_CLAUDE_CODE = "1"`, run `python requirements.py`. Compare each story's line with the offline checkpoint in Section 6. For every extra question, use Section 8's four questions to decide: real gap, or over-careful? (To ask Claude again for one story, delete its file in `replies/analyst/`.)

**Exercise 5: A check for A4? (harder, ✍️).** A4 says the analyst must never suggest a value. Write, in plain English, one check code **could** do that would catch some A4 breaks (for example, a number in the `problem` text that isn't in the story). Then give one A4 break it would miss.

**Exercise 6: Break the gate by hand (easy).** Add two findings to `HAND_MADE` in `findings_review_extra.py`: one with `"type": "Vague"` (capital V) and one whose question ends with `"?."`. Predict the problems for each, then run it. Should the gate accept a capital letter? Write your answer in one sentence.

**Exercise 7: Improve the hint (medium).** Add three phrases to `HINT_WORDS` that often lead the PO, such as "is it ok if", "should it". Run part 3 again. Did any new false positives appear? Write one more question that the improved hint still misses.

**Exercise 8: A missing_value story (medium, ✍️).** Write a two-criterion story, US-320, where one criterion has a `missing_value` problem and the other is clear. Write the finding you'd expect from the analyst, in the JSON shape from `analyst.md`, and check it with `check_findings` in a lesson-only script.

**Exercise 9: Review a real run (harder, 🤖).** In Claude Code mode, delete `replies/analyst/US-312.txt` and run `python requirements.py`. Fill in a row of Section 13's table for whatever the analyst says. Would you send the question to the PO?

## Knowledge Check

1. What does a requirements analysis agent produce for each problem it finds?
2. Name the four finding types, with one example each.
3. Which of rules A1–A5 can code check, and which need a person?
4. What's the difference between CLEAR and WAITING_FOR_PO, and who acts on each?
5. Why must the analyst never answer its own questions?
6. Why is finding a gap here cheaper than finding it while designing tests?
7. Which hand-made finding passed all of the gate's checks, and why is it still a problem?
8. Why is `a4_hint()` a hint and not a gate?
9. Give an example of a false positive and a false negative for the A4 hint.
10. Why is CLEAR a judgement that a person should review?
11. The designer and the analyst both ask about US-205's AC4. Why keep both?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. A finding: the AC id, a type, a short problem sentence and one question for the PO.
2. `vague` ("fast"), `missing_value` ("show an error": which message?), `ambiguous` ("track an order": status or history?), `incomplete` ("only one coupon per order": and if a second is entered?).
3. Code: A1 (the AC exists), A2 (one of four types), A3 (ends with "?"). A person: A4 (no answers to its own questions) and A5 (empty only when everything is testable).
4. CLEAR: nothing to ask, the story can go to design (nobody acts). WAITING_FOR_PO: the PO answers the questions.
5. A guess written into a finding becomes a "fact" for every agent after it; only the PO decides what the product does.
6. A question before anyone starts costs one answer; a gap found after design costs rewriting test cases (and maybe code).
7. *"The first coupon should probably stay applied, is that right?"* It names a real AC, a real type and ends with "?", but it suggests the answer, which breaks A4.
8. A4 is about meaning. The hint flags fine questions and misses some bad ones, so as a gate it would stop good findings and still let bad ones through; as a hint it points a person at likely problems.
9. False positive: "Does 10% include tax?" (the digit comes from the story). False negative: "Should search results appear quickly?" (leads the PO, no flagged word).
10. A story with no findings might really be clear, or the analyst might have missed a gap (for example, units or products in US-312). Only a person reading the story can tell.
11. The analyst asks before design, when an answer costs nothing to use; the designer's R4 is a safety net for anything the analyst missed.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Requirements analysis agent** | An agent that finds untestable acceptance criteria and asks the PO about them |
| **Finding** | One problem: an AC id, a type, a problem sentence and a question |
| **Finding type** | `vague`, `missing_value`, `ambiguous` or `incomplete` (rule A2) |
| **CLEAR** | Final state: the analyst found nothing to ask |
| **Shift left** | Moving checks to the start of the work, where problems are cheapest to fix |
| **Product owner (PO)** | The person who decides what the product should do |
| **Hint** | A check that points a person at something likely to need review, without deciding anything |
| **False positive / false negative** | A check that flags something fine / misses something wrong |
| **Leading question** | A question that suggests its own answer, such as "should it be X?" |

## Summary

- The analyst reads each story **before design** and turns each gap into **one question** for the PO.
- Four finding types: **vague, missing_value, ambiguous, incomplete**.
- `check_findings` checks **A1–A3** in code; **A4 and A5 need a person**.
- New states: **CLEAR** (go to design) and WAITING_FOR_PO (the PO answers), with the question in the line.
- The analyst **finds and asks**, never rewrites or answers; measure whether its findings are useful.
- The gate catches broken findings (A1–A3); a **hidden answer** passes it, so a person still reads every question, helped by a **hint**.
- **CLEAR is a judgement**: the reviewer reads the story, not only the findings.

## Additional Resources

- [Atlassian: Acceptance criteria](https://www.atlassian.com/work-management/project-management/acceptance-criteria): what makes a criterion testable.
- [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents): keeping each agent's job narrow and its output checkable.
