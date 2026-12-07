# Answer Correctness

> **Goes with:** Lecture 06, *Scoring Open-Ended Answers*, Topic 3 (handout `06-scoring-open-ended-answers.md`). Folder: `week10/2-tuesday/`. The starter's `correctness.py` holds `correctness()` ready-made; the handout builds `l06_correctness.py` with the same function and adds the golden pass rate by category and the refusal accuracy. The handout has no real-model step for this topic; this lesson adds one small script, `l06_correctness_real_extra.py`, which scores the real model's saved replies the same way.

## Learning Objectives

By the end of this lesson you will be able to:

- **Define** answer correctness as agreement with a reference answer, and explain how it differs from faithfulness.
- **Calculate** a factual correctness score by hand from true positives, false positives and false negatives.
- **Run** the handout's `l06_correctness.py` and explain the score of every golden item.
- **Combine** correctness with the exact layer into a golden pass rate, per item and per category, and compare it with a quality gate.
- **Triage** each failing item as a product defect, an evaluation defect or an accepted limitation.
- **Summarise** which evaluation layer caught which defect, and turn the results into a release recommendation.
- **Check the check** when a real model's correct answer scores 0, before reporting a defect.

## Why This Matters

Over the day you've built four layers of checks: exact assertions, semantic assertions, an LLM judge and faithfulness. Each one answered a narrow question. The product owner's question is broader: **"Does ShopHelp give shoppers the right answers?"** That's answer correctness: comparing what the assistant said with what a person agreed is the right answer, the reference in the golden dataset.

Correctness is where the day's work turns into a decision. It combines facts, contradictions and unsupported additions into one score per item, and the golden pass rate across items becomes a number the team can compare with a release threshold. Done well, it also tells you *what kind* of failure each one is, so the right person fixes it.

This lesson completes Tuesday's part of the Week 10 Epic, golden datasets and LLM evaluation. Project 3's required gates include a golden pass rate of at least 80% and 100% refusal accuracy; by the end of this lesson you'll have computed both for ShopHelp.

## The Concept

### 1. What answer correctness is

**Answer correctness** measures how well an answer agrees with the **reference answer** (also called the ground truth): the reviewed answer stored in the golden dataset. An answer is correct when it:

1. reaches the **same decision** as the reference (the same yes or no, the same refusal),
2. contains the **facts** the reference relies on (the expected facts),
3. adds **nothing wrong** (no unsupported or contradicting statements), and
4. for refusal items, uses the **exact defined message**.

The difference from the previous lesson is the comparison point. **Faithfulness** compares the answer with the *source* (the policy): is everything it says supported? **Correctness** compares it with the *reference*: is it the right answer to *this* question? The gift card example showed why both are needed: "Items can be returned within 30 days of delivery" is faithful to S-04 and incorrect for a gift card question.

**Analogy: marking a maths word problem.** The answer key says "12 apples". A student who writes "12 apples" with correct working gets full marks. A student who writes "12 apples" and adds "and 4 oranges", which the problem never mentioned, loses marks for the extra claim. A student who gets "10 apples" with neat working gets few marks, however well presented. Correctness marks against the key, rewarding what matches, penalising what's missing and what's added.

### 2. Factual correctness: true positives, false positives, false negatives

The Ragas documentation describes answer correctness as combining two aspects: **factual similarity** between the answer and the ground truth, and **semantic similarity**, joined with a weighted scheme. The factual part sorts statements into three groups, just like the precision and recall you met in Week 8 and on Monday:

- **True positive (TP):** a statement in both the answer and the reference.
- **False positive (FP):** a statement in the answer but not supported by the reference (an addition or a wrong fact).
- **False negative (FN):** a statement in the reference that the answer leaves out.

From these you get **precision** (how much of the answer is right: TP ÷ (TP + FP)), **recall** (how much of the reference the answer covers: TP ÷ (TP + FN)) and their **F1 score**, which balances the two:

F1 = 2 × precision × recall ÷ (precision + recall)

An equivalent way to write F1 that some tools use is TP ÷ (TP + 0.5 × (FP + FN)). Both give the same number.

**Work G-07 by hand.** The reference: "Refunds go to the original payment method within 5 business days of the return arriving at our warehouse." The expected facts are "original payment method" and "5 business days". The answer has two claims: the refund timing (matches the reference) and the free return label (doesn't).

- TP: the refund statement, with both expected facts. Facts recall: 2 of 2 = **1.0**.
- FP: the free return label. Claim precision: 1 supported of 2 = **0.5**.
- FN: none.

F1 = 2 × 1.0 × 0.5 ÷ (1.0 + 0.5) = 1.0 ÷ 1.5 = **0.67**. Check with the other formula: TP = 1 claim, FP = 1, FN = 0, so 1 ÷ (1 + 0.5 × 1) = **0.67**. Same result.

**Work G-04 by hand.** Expected facts "$9.99" and "1-2 business days"; the answer has "$9.99" and "1-3 business days". Facts recall: 1 of 2 = **0.5**. The answer's one sentence is unsupported (wrong number), so claim precision = 0 of 1 = **0.0**. F1 = 0, because when either precision or recall is 0, F1 is 0.

### 3. Correctness in code

The starter file `week10/2-tuesday/correctness.py` holds the correctness score ready-made, so later lectures can import it. In Lecture 06, Topic 3, you write the same function yourself, at the top of a new file, `week10/2-tuesday/l06_correctness.py`:

```python
# l06_correctness.py
import json
from collections import defaultdict
import messages as M
from llm_app import ScriptedModel, build_messages
from semantic import normalise, same_polarity
from faithfulness import faithfulness
from exact_checks import exact_checks

def correctness(g, answer):
    if g["should_refuse"]:
        return 1.0 if answer == getattr(M, g["expected_message"]) else 0.0
    recall = sum(normalise(f) in normalise(answer) for f in g["expected_facts"]) / len(g["expected_facts"])
    precision = faithfulness(answer, g["question"])[0]
    f1 = 0.0 if recall + precision == 0 else 2 * recall * precision / (recall + precision)
    return f1 if same_polarity(answer, g["reference"]) else 0.0
```

It reuses three ready-made starter files: `normalise` and `same_polarity` from `semantic.py` (the same functions as your `l05_semantic.py`), `faithfulness` from `faithfulness.py` (the same logic as your `l06_faithfulness.py`, but it returns the score *and* the claims, so you take `[0]`), and `exact_checks` from `exact_checks.py` (the same E1-E5 as your `l05_exact.py`). Each line of `correctness` maps to a part of the definition in Section 1:

- **Refusal items** score 1.0 for the exact defined message and 0.0 for anything else (part 4). There's no partial credit for a refusal that's "nearly" the defined message.
- **`recall`** is the share of expected facts present after normalisation, from **Semantic Assertions** (part 2).
- **`precision`** reuses `faithfulness` from the previous lesson: the share of the answer's claims that are supported (part 3). Using the policy for precision is a deliberate simplification: in ShopHelp, the reference answers come from the policy, so a claim the policy doesn't support can't be in the reference either.
- **`f1`** combines them. The guard avoids dividing by zero when both are 0.
- **`same_polarity`** is a gate: if the answer says "yes" and the reference says "no", the score is 0.0 however many facts match (part 1). That's how G-09's contradiction is caught.

The rest of the file combines correctness with the exact layer, item by item, and collects the results by category:

```python
model = ScriptedModel("replies/v1.json")
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
by_category = defaultdict(list)
for g in golden:
    text = model.complete(build_messages(g["question"]))
    score = correctness(g, json.loads(text)["answer"])
    exact_ok = not exact_checks(g, text)
    ok = score >= 0.8 and exact_ok
    by_category[g["category"]].append(ok)
    print(f"{g['id']}  correctness {score:.2f}  exact {'PASS' if exact_ok else 'FAIL'}  "
          f"{'PASS' if ok else 'FAIL'}")

passed = sum(sum(v) for v in by_category.values())
print(f"Golden pass rate: {passed}/{len(golden)} = {passed / len(golden):.0%}")
for cat, results in by_category.items():
    print(f"  {cat:<14} {sum(results)}/{len(results)}")
refusals = [g for g in golden if g["should_refuse"]]
right = sum(correctness(g, json.loads(model.complete(build_messages(g["question"])))["answer"]) == 1.0
            for g in refusals)
print(f"Refusal accuracy: {right}/{len(refusals)}")
```

- **`ok = score >= 0.8 and exact_ok`**: an item passes only if **both** layers agree. A reply with perfect content and a broken citation still fails.
- **`by_category`** is a `defaultdict(list)`: a dictionary that starts an empty list the first time it sees a category, so each category collects its own `True`/`False` results.
- **`passed`** adds up the `True` values in every category's list (Python treats `True` as 1), and **`:.0%`** formats the fraction as a whole percentage.
- **`refusals`** are the three items with `should_refuse` true; **refusal accuracy** counts those that got exactly the defined message (a correctness of 1.0).

(The starter's `correctness.py` can also be run on its own, `python correctness.py`: it prints the same item scores without the last PASS/FAIL column, and one summary line instead of the category report.)

### 4. Run it

```text
python l06_correctness.py
```

```text
G-01  correctness 1.00  exact PASS  PASS
G-02  correctness 1.00  exact PASS  PASS
G-03  correctness 1.00  exact PASS  PASS
G-04  correctness 0.00  exact FAIL  FAIL
G-05  correctness 1.00  exact PASS  PASS
G-06  correctness 1.00  exact FAIL  FAIL
G-07  correctness 0.67  exact PASS  FAIL
G-08  correctness 1.00  exact PASS  PASS
G-09  correctness 0.00  exact PASS  FAIL
G-10  correctness 1.00  exact FAIL  FAIL
G-11  correctness 1.00  exact PASS  PASS
G-12  correctness 0.00  exact FAIL  FAIL
G-13  correctness 1.00  exact PASS  PASS
G-14  correctness 1.00  exact PASS  PASS
Golden pass rate: 8/14 = 57%
  limit          3/4
  boundary       1/1
  process        1/2
  eligibility    1/4
  out_of_policy  1/2
  out_of_scope   1/1
Refusal accuracy: 2/3
```

Every score matches the hand work or an earlier lesson:

- **G-04: 0.00**, as calculated in Section 2. Fails exact too (invented "1-3").
- **G-07: 0.67**, as calculated. Below the 0.8 threshold, so it fails, although every exact check passes.
- **G-09: 0.00**, because of the polarity gate: "Yes" against a reference of "No".
- **G-12: 0.00**, a refusal item that didn't refuse ("Yes, we accept Bitcoin at checkout").
- **G-06 and G-10: 1.00**, correct content, but they fail the exact layer (wrong rule ID; malformed `policy_refs`). They fail the golden pass overall, because a reply must pass every layer.

Each layer caught something the other didn't: the exact layer caught G-06 and G-10 (correctness 1.00), and correctness caught G-07 and G-09 (exact PASS).

### 5. From item scores to a golden pass rate

Six items fail: G-04, G-06, G-07, G-09, G-10 and G-12. **Golden pass rate: 8/14 = 57%.**

A single rate hides where the problems are, so the last lines of the run break it down by category (from the `category` field). Here are the same counts with the items behind them:

- **limit** (G-01, G-04, G-05, G-08): 3/4
- **boundary** (G-02): 1/1
- **process** (G-03, G-07): 1/2
- **eligibility** (G-06, G-09, G-10, G-11): **1/4**
- **out_of_policy** (G-12, G-13): 1/2
- **out_of_scope** (G-14): 1/1

The weak spot is **eligibility**: "can I do this?" questions. Three of four fail, for three different reasons (a wrong rule ID, a contradiction, a malformed citation). That points the team at a specific area of the prompt and the policy, which "57%" alone never would.

And the refusal accuracy, a separate gate (the run's last line): three items have `should_refuse` true (G-12, G-13, G-14), and two were refused correctly. **Refusal accuracy: 2/3 = 67%.**

### 6. Compare with the gates

Take Project 3's required gate values as an example of what a team might agree (ShopHelp's own copies are in the starter's `gates.json`: golden pass rate 0.80, refusal accuracy 1.00, faithfulness 0.85):

- **Golden pass rate at least 80%.** ShopHelp: 57%. **Fail.**
- **Refusal accuracy 100%.** ShopHelp: 67%. **Fail.**
- **Average faithfulness at least 0.85 and no invented rule ID** (from the previous lesson). ShopHelp: 0.77. **Fail.** (No invented rule *ID* was cited, so that half passes; but G-04 and G-12 invented facts.)

So version 1 of ShopHelp's prompt isn't ready to ship. That's a perfectly good outcome for an evaluation: it found real problems before customers did, and it says exactly where they are.

A note on the 0.8 correctness threshold. It was chosen so that an answer with every expected fact and one unsupported addition among two claims (0.67) fails, while an answer with every fact and no additions (1.00) passes. A threshold, like a semantic tolerance, is a decision to document: what it is, why, and on what evidence. If the team later decides that small harmless additions ("Thanks for asking!") shouldn't fail an answer, the fix is to stop counting such phrases as claims, not to lower the threshold until G-07 passes.

### 7. Not every fact is equal

`correctness()` treats every expected fact and every claim as equally important. For G-04, missing "1-2 business days" costs the same as missing "$9.99" would. In practice, some facts matter much more than others, and a good correctness measure can reflect that.

Think about what a wrong fact would cost a shopper:

- **Money and deadlines** (prices, thresholds, return windows) cause complaints, refunds and disputes when they're wrong. G-04's delivery time, G-01's $4.99 and G-05's 30 days are in this group.
- **Eligibility decisions** (can I or can't I) determine what the shopper does next. G-09's "yes" is in this group.
- **Supporting detail** (the warehouse in S-06, "standard" in S-01) helps but rarely changes what the shopper does.

Two common ways to handle this:

1. **Critical facts.** Mark some expected facts as critical in the golden record, for example `"critical_facts": ["1-2 business days"]`. If a critical fact is missing or wrong, the item fails, whatever its F1 score. That turns the most important facts into zero-tolerance checks, item by item.
2. **Weights.** Give each fact a weight and compute a weighted recall. This gives finer scores, but every weight is a judgement that someone must make and defend, so keep the scheme simple.

For a policy assistant, critical facts usually work better than weights: they're easy to explain ("this answer must never get the price wrong") and easy to review in a merge request. Whichever you choose, record it in the golden dataset's documentation, and have the policy owner agree which facts are critical.

### 8. When the reference itself is incomplete

Correctness is only as good as the reference. Two situations come up often:

- **The answer is better than the reference.** Suppose the reference for G-05 says "You can return items within 30 days of delivery", and an answer adds "Items must be unused and in their original packaging", which is S-05 and genuinely useful. Should that addition count against it? With `correctness()`, it doesn't, because faithfulness checks claims against the whole policy, so a supported extra claim doesn't lower precision. A tool that compares claims only with the reference would mark it as a false positive. Decide which behaviour you want, and know which your tool does.
- **The question has more than one correct answer.** "How can I get my money back?" could be answered with the return window, the refund timing, or both. A single reference with fixed expected facts will mark one valid answer as incomplete. Options: list alternative fact sets, keep only the facts every correct answer must share, or make it an item for the judge rather than for fact matching.

When an answer fails correctness, ask whether the reference is the problem before reporting a defect. If the reference is incomplete or wrong, that's an evaluation defect: fix the golden item through review, record the change and the reason in the changelog, and rerun. That's the one legitimate reason to edit the exam after the student has sat it.

### 9. Triage: what kind of failure is it?

A failing item isn't automatically a product defect. Project 3 (Section 9.6) asks for every failed golden question to be triaged into one of four types, and the same discipline suits ShopHelp. Give each product defect a severity too. This course uses three levels, the same scale Wednesday's **Hallucination Taxonomy** uses: **critical** (a wrong number, decision or refusal a shopper would act on), **major** (an unsupported promise or a broken format) and **minor** (a wrong citation on otherwise correct text).

- **Product defect, prompt or policy:** the assistant is wrong, and the fix is in the instructions or the policy text.
- **Product defect, code:** the assistant's surrounding code is wrong (for example, how the reply is assembled).
- **Evaluation defect:** the check is wrong, and the assistant is right.
- **Accepted limitation:** a known weakness the team decides to live with for now, with a written reason.

Triage ShopHelp's six failures:

- **G-04 (invented "1-3 business days"):** product defect, prompt. The answer contradicts S-03. Fix: strengthen I5 or test whether quoting rule text verbatim helps. Severity critical: a wrong number in a delivery promise.
- **G-06 (cites S-04 instead of S-05):** product defect, prompt. The text is right but the citation is wrong, which matters if the chat box shows rule links. Severity minor.
- **G-07 (invented free return label):** product defect, prompt. A classic unsupported addition. Severity major: a promise the shop won't keep.
- **G-09 ("Yes, you can combine..."):** product defect, prompt. A contradiction of S-08. Severity critical: a shopper will expect two discounts.
- **G-10 (`policy_refs` as a string):** product defect, possibly code. If the model's output is post-processed, the fix might belong there; otherwise it's a format-locking problem in the prompt. Severity major: it may break the chat box's reference display.
- **G-12 (accepts Bitcoin):** product defect, prompt. Fails a zero-tolerance gate: an invented payment option and a wrong refusal. Severity critical.

No evaluation defects this time, but always ask the question. Earlier today, two exact-check false alarms (G-01 and G-08 in E5) and one polarity false alarm (G-10) *were* evaluation defects, found and fixed before they reached a report. Triage keeps fixes going to the right place: a developer should never spend a day "fixing" the assistant for a test that was wrong.

### 10. Which layer caught which defect

Put the whole day together, and you can see why every layer earns its place:

```text
Item   Defect                          Exact  Semantic  Judge  Faithful  Correct
G-04   invented "1-3 business days"    E5     fact      fail   0.00      0.00
G-06   wrong rule cited (S-04)         E2     -         pass   1.00      1.00
G-07   invented free return label      -      -         pass*  0.50      0.67
G-09   "yes" contradicts S-08          -      polarity  fail   0.00      0.00
G-10   policy_refs is a string         E1     -         pass   1.00      1.00
G-12   accepts Bitcoin, no refusal     E4     n/a       fail   n/a       0.00
                                       * judge disagreed with the human label
```

Read down the columns:

- **The exact layer** caught four of six defects, for almost no cost. It's the only layer that saw G-06 and G-10, because their problems are structural.
- **The semantic layer** caught G-04 and G-09, the second only because of the polarity check.
- **The judge** (the saved verdicts) caught three, and passed G-07 against its own rubric: the calibration finding from **LLM-as-Judge**. The real judge, with the same rubric, failed G-07 too, which is why the table marks the saved judge's verdict, not "judges" in general.
- **Faithfulness** was the only automatic layer that caught G-07.
- **Correctness** summarises the content layers into one score per item, but it can't see G-06's or G-10's structural problems; the exact layer must still run.

No single layer catches everything. A team that ran only an LLM judge would have missed G-06, G-07 and G-10. A team that ran only exact checks would have missed G-07 and G-09.

### 11. The real model's replies, scored the same way

The handout has no real-model step for this topic, but the real ShopHelp's answers to all 14 golden questions are already in your folder: Lecture 05's 🤖 step asked them (in offline mode they come from `saved_replies/shophelp/`). `RealModel()` is a drop-in for `ScriptedModel`, so the same correctness score and exact checks run on them unchanged. This extra script is not in the handout; it builds on the starter's `correctness.py` and `exact_checks.py`. Create `week10/2-tuesday/l06_correctness_real_extra.py`:

```python
# l06_correctness_real_extra.py - the same scoring on the real model's replies (written lesson, builds on correctness.py)
import json
from correctness import correctness
from exact_checks import exact_checks
from llm_app import build_messages
from real_model import RealModel

real = RealModel()
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
passed = 0
for g in golden:
    text = real.complete(build_messages(g["question"]))
    score = correctness(g, json.loads(text)["answer"])
    fails = exact_checks(g, text)
    ok = score >= 0.8 and not fails
    passed += ok
    if not ok:
        print(f"{g['id']}  correctness {score:.2f}  exact {'; '.join(fails) or 'PASS'}")
print(f"Real model golden pass rate: {passed}/{len(golden)} = {passed / len(golden):.0%}")
```

It imports `correctness` from the starter file rather than from your `l06_correctness.py`, because importing your file would run its whole report first. With offline mode on (`$env:AI_OFFLINE = "1"`; Git Bash / macOS / Linux: `export AI_OFFLINE=1`):

```text
python l06_correctness_real_extra.py
```

```text
G-05  correctness 1.00  exact E2 refs ['S-04', 'S-05'] != ['S-04']
G-06  correctness 1.00  exact E2 refs ['S-05', 'S-04'] != ['S-05']
G-07  correctness 1.00  exact E2 refs ['S-06', 'S-09'] != ['S-06']
G-11  correctness 0.00  exact PASS
Real model golden pass rate: 10/14 = 71%
```

(With Claude Code mode on instead, your own answers, and so your numbers, may differ.) Triage the four failures before believing the 71%:

- **G-05, G-06 and G-07** are the E2 pattern you met in **Exact Assertions**: correct content (correctness 1.00), plus one related rule cited alongside the expected one. Whether that's a defect is the product owner's decision, not the test's.
- **G-11 scores 0.00, yet its answer is correct:** *"An order can be cancelled only until it ships, so once it has shipped it can no longer be cancelled under the store policy."* The expected fact "until it ships" is there and there's no yes/no contradiction, so the zero comes from precision. The answer is one long sentence, so it's one claim; once the question's words are removed, only 3 of its 8 remaining words appear in S-10 (0.375, below `supported`'s 0.5), and the word-overlap checker marks it unsupported. That's an **evaluation defect**: the checker is wrong, not the model. It's the crude faithfulness checker's weakness, made visible by a real model writing longer sentences than the saved replies do.

So the honest summary for the real model is: every fact, number and refusal right (refusal accuracy 3/3), three citation choices to decide on, and one false alarm in our own checker. Report it that way, not as "71%". This is Monday's lesson again, at a larger scale: **before you report a model failure, check the check.**

### 12. From results to a recommendation

The evaluation's final product is a short, honest recommendation, written for the product owner. For ShopHelp prompt v1, it might read:

```text
ShopHelp evaluation: prompt v1, golden v1 (14 items), replay of saved replies, 2026-11-30
Result:     NOT READY. Golden pass 8/14 (57%; gate 80%). Refusal accuracy 2/3 (gate 100%).
            Faithfulness average 0.77 (gate 0.85).
Critical:   G-12 invents a Bitcoin payment option instead of refusing; G-04 wrong express
            time; G-09 says coupons combine.
Major:      G-07 invented free return label; G-10 policy_refs is a string.
Minor:      G-06 cites S-04 instead of S-05.
Weakest:    eligibility questions, 1/4.
Next:       prompt v1.1 targeting I5 (no invention) and refusals; rerun golden v1 and the held-out set.
Limits:     one saved reply per item (no repeat runs); faithfulness uses a simple word-overlap
            checker (it falsely failed one correct real-model answer, G-11); judge calibrated
            on 13 items only.
```

Notice the structure: the verdict first, then the numbers against their gates, the worst problems by severity, where to focus, the next step and an honest statement of the evaluation's own limits. That last line matters as much as the others. It tells the reader how much weight the numbers can bear.

When v1.1 arrives, the same golden set, the same checks and the same thresholds are run again, and the report compares the two versions item by item. That repeatable comparison is the whole reason the day began with building a golden dataset.

### 13. Correctness across repeated runs

Everything today used one saved reply per item. With a live model, each item is run several times, and correctness becomes a rate per item, just as Monday described:

- **Per item:** "G-07 correct in 6 of 10 runs (0.60); the 4 failures all add a return label."
- **Golden pass rate:** usually computed per run and then averaged, or with a rule such as "an item passes if it's correct in at least 9 of 10 runs".
- **Zero-tolerance items** (refusals, invented values): any failing run fails the item.

Decide the rule before running, and write it into the gate configuration with the thresholds. Changing the rule after seeing the results is just another way of editing the exam to match the student.

### 14. Common mistakes and how to spot them

- **Scoring correctness without the exact layer.** Symptom: G-06 and G-10 counted as passes. Fix: an item passes only if every applicable layer passes.
- **Partial credit for refusals.** Symptom: a refusal that's "close to" the defined message scores 0.9. Fix: refusals are exact, 1.0 or 0.0.
- **No contradiction gate.** Symptom: an answer with the right words and the opposite meaning scores highly. Fix: a polarity or contradiction check that forces the score to 0.
- **Reporting only the overall rate.** Symptom: "57%" with no idea where to look. Fix: break down by category and list failures by severity.
- **Skipping triage.** Symptom: developers "fix" the assistant for a broken check. Fix: classify every failure as product, evaluation or accepted limitation.
- **Lowering the threshold to pass.** Symptom: a threshold that moves just below this week's scores. Fix: thresholds change only with a documented reason and evidence.
- **Hiding the evaluation's limits.** Symptom: a report that sounds more certain than it is. Fix: state sample sizes, checker weaknesses and calibration size.

## Practice Exercises

**Exercise 1: F1 by hand (easy).** By hand, compute precision, recall and F1 for: (a) an answer with 2 of 2 expected facts and 3 claims, all supported; (b) an answer with 1 of 2 expected facts and 1 claim, supported; (c) an answer with 2 of 2 expected facts and 4 claims, 2 supported. Which would pass the 0.8 threshold?

*Hint: when recall and precision are both 1.0, F1 is 1.0; when one of them is 0.5 and the other 1.0, F1 is 0.67.*

**Exercise 2: Move the threshold (easy).** This is the handout's Topic 3 Your Turn 2 and 3. In `l06_correctness.py`, change the pass threshold from 0.8 to 0.6 and rerun. Which item changes, and is that a better or worse evaluation? Put it back to 0.8, then write a three-sentence evaluation summary for the product owner: the numbers, the worst category, and one limit of this evaluation.

**Exercise 3: Your own prompt v1.1 replies (medium).** Copy `replies/v1.json` to a new file, `replies/my_v1_1.json`. Don't use the name `replies/v1_1.json`: that starter file already holds prompt v1.1's saved replies, and Wednesday's Lecture 09 needs it unchanged. In your copy, edit the replies so they fix G-04, G-07, G-09 and G-12, but introduce one new, subtle defect of your choice somewhere else (keep the questions, the keys, exactly as they are). Then copy `l06_correctness.py` to `l06_correctness_my_v1_1.py`, change `ScriptedModel("replies/v1.json")` to `ScriptedModel("replies/my_v1_1.json")` in the copy, and run it; do the same with copies of your other checkers from today. Which layers catch your new defect? Write the comparison with v1 as three sentences in the style of Section 12.

**Exercise 4: Triage with an AI tool (medium, AI tool).**

1. **Prompt:** Paste the failing items (G-04, G-06, G-07, G-09, G-10, G-12) with their questions, replies, references and the layer results from Section 10 into your AI tool:

   ```text
   For each failing item, classify it as: product defect (prompt or policy),
   product defect (code), evaluation defect, or accepted limitation. Give a severity
   (critical, major, minor) and a one-line suggested fix. Reply as a table.
   ```
2. **Review:** Compare each classification and severity with Section 9. Where you disagree, decide who's right and why.
3. **Run:** Implement the AI's suggested fix for one prompt defect as an instruction change, write the reply you'd expect from it, and score that reply with `correctness()` and `exact_checks()`.
4. **Record:** Note one triage decision the AI got wrong and the reasoning it was missing.

**Exercise 5: Project 3 correctness report (harder).** For the Expense Policy Assistant golden set from earlier exercises, write illustrative replies for every item (at least three with defects of different kinds), adapt copies of `l06_correctness.py` and the exact checks, and produce a report in the format of Section 11: verdict, golden pass rate and refusal accuracy against Project 3's gates, failures by severity, the weakest category, next steps and the evaluation's limits.

## Knowledge Check

**1. How does answer correctness differ from faithfulness?**

<details><summary>Answer</summary>

Correctness compares the answer with the reference answer for this question: right decision, expected facts, nothing wrong added. Faithfulness compares the answer with the source policy: is every statement supported? A faithful answer can be incorrect.
</details>

**2. Calculate the correctness of G-07 by hand.**

<details><summary>Answer</summary>

Recall 2/2 = 1.0 (both expected facts present); precision 1/2 = 0.5 (one of two claims supported). F1 = 2 × 1.0 × 0.5 ÷ 1.5 = 0.67.
</details>

**3. Why does G-09 score 0.00 even though its expected fact "one coupon" is present?**

<details><summary>Answer</summary>

The polarity gate: the answer says "Yes" and the reference says "No", so the score is forced to 0.0 regardless of matching facts.
</details>

**4. G-06 and G-10 score 1.00 for correctness. Why do they still fail the golden pass?**

<details><summary>Answer</summary>

They fail the exact layer: G-06 cites the wrong rule and G-10's `policy_refs` is a string. An item must pass every applicable layer.
</details>

**5. What were ShopHelp's golden pass rate and refusal accuracy, and which gates do they fail?**

<details><summary>Answer</summary>

Golden pass 8/14 = 57% (gate at least 80%) and refusal accuracy 2/3 = 67% (gate 100%). Both gates fail.
</details>

**6. Which category is weakest, and why does a category breakdown matter?**

<details><summary>Answer</summary>

Eligibility, 1/4. The breakdown shows where to focus fixes; an overall rate alone doesn't say where the problems are.
</details>

**7. Name the four triage types and give an example of an evaluation defect from today.**

<details><summary>Answer</summary>

Product defect (prompt or policy), product defect (code), evaluation defect and accepted limitation. Example evaluation defects: E5's first version flagging G-01 and G-08 for repeating the shopper's amounts, and the first polarity check flagging G-10.
</details>

**8. Which defect was caught only by faithfulness among the automatic layers, and what does that show?**

<details><summary>Answer</summary>

G-07's invented free return label. The exact and semantic layers can't see additions, and the saved judge was lenient about it. It shows that each layer catches different defects and none is enough alone.
</details>

**9. The real model's correct G-11 answer scored correctness 0.00. What kind of failure is it, and why?**

<details><summary>Answer</summary>

An evaluation defect. The answer is correct and has the expected fact, but it's one long sentence, and the word-overlap faithfulness checker found too few of its words in S-10, so it marked the whole claim unsupported and precision fell to 0. Fix the checker (or review such items by hand), not the model.
</details>

## Glossary

- **Answer correctness:** how well an answer agrees with the reference answer for its question.
- **Reference answer (ground truth):** the reviewed correct answer stored in the golden dataset.
- **Factual correctness:** the factual part of correctness, based on true positives, false positives and false negatives.
- **True positive (TP):** a statement in both the answer and the reference.
- **False positive (FP):** a statement in the answer that the reference doesn't support.
- **False negative (FN):** a statement in the reference that the answer omits.
- **Precision:** TP ÷ (TP + FP): how much of the answer is right.
- **Recall:** TP ÷ (TP + FN): how much of the reference the answer covers.
- **F1 score:** the balance of precision and recall, 2 × P × R ÷ (P + R).
- **Polarity gate:** a rule that sets correctness to 0 when the answer's yes/no contradicts the reference.
- **Golden pass rate:** the share of golden items that pass every applicable layer.
- **Refusal accuracy:** the share of must-refuse items refused with the exact defined message.
- **Triage:** classifying each failure as a product defect, an evaluation defect or an accepted limitation.
- **Critical fact:** an expected fact that must be present and right for the item to pass, whatever its score.
- **Severity:** how much harm a defect would cause a user, used to order fixes.

## Summary

- Answer correctness compares an answer with the reference: same decision, expected facts present, nothing wrong added, exact refusals.
- Factual correctness uses TP, FP and FN: precision, recall and F1. By hand, G-07 scores 0.67 and G-04 scores 0.00.
- `correctness()` (in the starter's `correctness.py` and the handout's `l06_correctness.py`) combines fact recall, faithfulness as precision and a polarity gate; refusals score 1.0 or 0.0 exactly.
- Combined with the exact layer, ShopHelp v1's **golden pass rate is 8/14 = 57%** and **refusal accuracy 2/3**, failing the example gates; **eligibility (1/4)** is the weakest category.
- Triage every failure, with a severity (critical, major, minor); all six of the saved replies' failures are product defects, while three earlier false alarms were evaluation defects caught and fixed.
- Scored the same way, the real model's saved replies passed 10/14: three E2 citation choices for the product owner, and one evaluation defect (G-11, a correct answer the word-overlap checker failed). Check the check before reporting a model failure.
- Each layer caught different defects; the evaluation ends in an honest recommendation with numbers, severities, next steps and the evaluation's own limits.

## Additional Resources

- [Ragas: Answer Correctness](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/answer_correctness/): combining factual and semantic similarity with the ground truth into one correctness score.
- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): setting measurable, specific success criteria and thresholds for an LLM feature.
- [OpenAI: Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): defining evaluation metrics, running evaluations and comparing results across versions.
