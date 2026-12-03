# Agent Testing and Refinement

> **Goes with:** Lecture 10, *Run and Improve the Agent*, Topic 4 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Count** failures by rule from the script results and the human review.
- **Write** targeted, checkable changes to the instructions, each tied to a failure.
- **Create** a new version with a changelog, without touching the old one.
- **Compare** two versions fairly, and read the comparison with both layers in mind.
- **Explain** why one good run proves little, and what would prove more.

## Why This Matters

You now have evidence: `results_v1.md` from the script and `review_v1.md` from your own review. The tempting next step is to rewrite the instructions "to be better", all at once, and see what happens. That's how agents get worse without anyone knowing why.

**Refinement** is the same loop you use for software: test, analyse, fix, retest. Measure the current version, find the most common failures, make one targeted change per failure, save it as a new version, and rerun the same stories. When it works, you can show **what** improved and **why**. When it doesn't, you can undo exactly one change.

## The Concept

### 1. The loop

```text
measure (v1) ─► count failures by rule ─► targeted changes ─► v1.1 + changelog ─► rerun the same stories ─► compare
     ▲                                                                                                        │
     └────────────────────────────────────────── repeat ◄─────────────────────────────────────────────────────┘
```

Comparing **fairly** means changing **only** the instructions: same stories, same `examples.txt`, same checker, same human checklist.

**Analogy: a cooking test.** To find out whether less salt makes the soup better, you change the salt and nothing else: same pot, same vegetables, same tasters. Change the salt and the stock at once, and you'll never know which one they liked.

### 2. Error analysis: read, then count

Group every problem from **both** layers by rule. With the sample replies:

| Rule broken | Stories | Count |
|---|---|---|
| H1 (invented) | US-205, US-311 | 2 |
| R3 (too many) | US-205 | 1 |
| R4 (forgotten AC) | US-205 | 1 |
| R5 (vague) | US-312 | 1 |
| H3 (message not copied) | US-312 | 1 |
| H4 (should have asked) | US-311 | 1 |

H1 is the most common, and it came from the **human** layer. A count from the script alone would have missed both of its cases. This is why Topic 1 asked you to record a rule ID for every problem: now they can be counted.

### 3. Targeted changes

Each change targets a failure you actually saw, and stays checkable:

| Failure | Change in `instructions_v1.1.md` |
|---|---|
| H1: lowercase codes, "2 seconds" | H1 now names examples: "(for example time limits, or whether codes are case-sensitive)" |
| R3: 6 test cases, max 5 | "Count them before you reply." |
| R5: "works as expected" | **New** in the instructions: `[R5] Expected results state an exact value or message...` |
| R4: AC4 forgotten | "Every acceptance criterion needs at least one test case OR an open question… check each AC id in turn." |
| H4: no "needs_clarification" | **New** in the instructions: `[H4] If a criterion has no measurable value… Set status to "needs_clarification"` |

Two of these, R5 and H4, are rules that were checked from the start but never stated. Lecture 09 left them out on purpose. Now you've seen the cost, and the fix is to tell the agent what it's judged on.

There's no change for H3. US-312's paraphrased message and its vague result were the **same** test case; the R5 rule ("state an exact value or message") targets both.

### 4. New version, never an edit

Copy `instructions_v1.md` to `instructions_v1.1.md`, set line 2 to `Version: v1.1`, and make the changes in the copy. Then write the reason down:

```text
# CHANGELOG - TestCaseDesigner instructions

## v1.1
- H1: added examples of things not to invent. Reason: US-205 invented lowercase codes, US-311 invented "2 seconds" (H1).
- R3: "Count them before you reply." Reason: US-205 had 6 test cases, maximum 5 (R3).
- R5 (new in the instructions): no vague words in expected results. Reason: US-312 (R5).
- R4: every AC needs a test case or a question. Reason: US-205 forgot AC4 (R4).
- H4 (new in the instructions): no measurable value means needs_clarification. Reason: US-311 (H4).

## v1
- First version.
```

Every line says **what** changed and **which failure** caused it, using the same rule IDs as everywhere else. Six months from now, someone wondering why H1 mentions case-sensitivity can find the answer in one line.

### 5. Rerun and compare

`python run_agent.py v1.1` builds `prompts/v1.1/` from the new instructions. Every story is WAITING until you run its prompt in a new chat and save the reply in `replies/v1.1/`. Then:

```bash
python run_agent.py v1 v1.1
```

With the sample replies, the end of the output reads:

```text
# Results v1.1

| Story | Result | Details |
|---|---|---|
| US-205 | PASS | - |
| US-311 | PASS | - |
| US-312 | PASS | - |
| US-313 | PASS | - |

v1: 2 PASS
v1.1: 4 PASS
```

One honest note: the handout has you **copy** the v1 reply for US-313 into `replies/v1.1/`, because no v1.1 changes were aimed at it. That's a shortcut. That row was never produced by v1.1, so for a strict comparison, run US-313's v1.1 prompt in a new chat too.

### 6. Read the comparison with both layers

"2 PASS → 4 PASS" is the **script's** view. Your human review of v1 showed only **one** of those two v1 passes was really acceptable: US-313. US-311 passed with an invented value. So the real v1 score was 1 of 4.

Repeat the human checklist on v1.1. With the sample replies: US-205 ✓ (no invented test, AC4 is now a question), US-311 ✓ (`needs_clarification`, nothing invented), US-312 ✓ (message copied exactly), US-313 ✓. All four pass **both** layers, so the honest summary is **1 of 4 → 4 of 4**, and the changelog says why.

### 7. One run proves little

AI output varies. Run the same v1.1 prompts again in new chats and you may get a different US-205: perhaps six test cases again, perhaps a new invented rule. One good run shows the change **can** work, not that it **always** does.

To see whether it holds, run v1.1 a second time under a new label (`instructions_v1.1b.md` with `Version: v1.1b`, so the replies go into their own folder) and compare. The more runs agree, the more you can trust the improvement. It's also why the agent always checks every reply and a person always reviews: improvement makes failures rarer, not impossible.

### 8. Don't over-fit

v1.1's H1 mentions "time limits, or whether codes are case-sensitive", exactly the two inventions you saw. That helps with these stories. The next story may invent something else entirely: a currency, a sign-in step, a maximum quantity. Before adding a story-specific example to the instructions, ask whether it teaches a **general** habit or only patches one reply. Your own story from Topic 3 is a good test: it wasn't in the evidence that shaped v1.1.

**An illustrative scenario** (invented for this course): a team improved their agent's instructions six times in a week, each time from one failed reply, with no versions kept. The pass rate went up, then down, then up. Nobody could say which change had helped, because every run had changed several things at once and the old versions were gone. They went back to v1, and restarted the loop one change at a time.

### 9. Common mistakes and how to spot them

- **Editing v1.** Symptom: no baseline to compare. Fix: always copy first; restore v1 from Lecture 09's handout.
- **v1.1 results identical to v1.** You saved the old replies into `replies/v1.1/`. Run the new prompts.
- **Changes without reasons.** Symptom: nobody knows why a rule exists. Fix: a changelog line per change.
- **Trusting the PASS count.** Symptom: "v1 had 2 passes". Fix: repeat the human review for every version.
- **One run as proof.** Fix: run again, and compare the runs.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 4. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat. Never edit `instructions_v1.md` or `instructions_v1.1.md` once they've been run: copy them instead.

**Exercise 1: Count your own (easy, ✍️).** Fill the error-analysis table from **your** AI's `results_v1.md` and `review_v1.md`. Is the most common rule the same as the sample's?

**Exercise 2: Biggest effect (easy, 🤖).** Run v1.1 for US-205 and US-311, then `python run_agent.py v1 v1.1`. Which changelog line made the biggest difference for **your** AI? How do you know?

**Exercise 3: Run it twice (medium, 🤖).** Create `instructions_v1.1b.md` (a copy of v1.1 with `Version: v1.1b`), run every story in new chats, and compare `v1.1` with `v1.1b`. Same results? What does that tell you?

**Exercise 4: One more change (medium, 🤖).** Find one problem v1.1 still has, with your AI or your own story from Topic 3. Write `instructions_v1.2.md` with **one** targeted change, add a changelog entry, and run `python run_agent.py v1 v1.1 v1.2`.

**Exercise 5: General or specific? (harder, ✍️).** Rewrite v1.1's H1 example so it teaches a general habit rather than naming US-205's and US-311's inventions. Predict one story where your wording would work better than v1.1's.

## Knowledge Check

1. What are the steps of the refinement loop?
2. Which rule was broken most often in the sample results, and which layer found it?
3. Why are R5 and H4 added to the instructions in v1.1?
4. What does each changelog line record?
5. The script says v1 had 2 PASS. What was the real number of acceptable v1 replies, and why?
6. Why does one good v1.1 run prove little?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Measure, count failures by rule, make targeted changes, save a new version with a changelog, rerun the same stories, compare (and repeat).
2. H1 (invented), twice; found by the human review.
3. They were checked but never stated, and the v1 replies broke them; the agent should be told what it's judged on.
4. What changed, and which failure (story and rule ID) caused it.
5. One (US-313). US-311 passed the script but invented "2 seconds".
6. AI output varies between runs; the next run may break a rule again.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Refinement** | Improving the agent through measure → analyse → change → retest |
| **Error analysis** | Counting failures by rule to decide what to fix first |
| **Targeted change** | One change aimed at one observed failure |
| **Changelog** | A record of what changed in each version, and why |
| **Fair comparison** | Changing only the instructions; everything else stays the same |
| **Over-fitting** | Fixing the stories you tested in a way that doesn't help the next one |

## Summary

- **Count failures by rule**, from both layers; fix the most common first.
- Make **targeted, checkable changes**, each tied to a failure you saw.
- **Copy, never edit**: a new version plus a **changelog** line for every change.
- **Compare fairly** and read the result with **both layers**: 1 of 4 → 4 of 4, not just 2 → 4.
- **One run proves little**: AI output varies, so the checks and the review stay.

## Additional Resources

- [Anthropic: Define success criteria and build evaluations](https://docs.claude.com/en/docs/test-and-evaluate/define-success): measuring an AI's output against clear criteria.
- [Keep a Changelog](https://keepachangelog.com/en/1.1.0/): a simple, widely used changelog format.
