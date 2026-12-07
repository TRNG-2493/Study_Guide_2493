# Fairness Metrics

> **Goes with:** Lecture 01 (*Bias and Fairness Foundations*), Topic 2, handout `01-bias-and-fairness-foundations.md`. **Folder:** `week11/1-monday/` (a copy of `handout/starter/1-monday`). **Files:** `l01_fairness.py` (built in the lecture), `l01_base_rates.py` (the handout's Your Turn); `goodwill_v1.csv` (starter); `l01_gaps_extra.py`, `l01_permutation_extra.py`, `l01_fairlearn_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Calculate** selection rate, true positive rate, false positive rate and precision for each group, by hand and in Python.
- **Explain** demographic parity, equal opportunity, equalized odds and predictive parity, and the harm each one is meant to catch.
- **Compare** fairness metrics on the same data and explain why they can disagree.
- **Check** whether a gap between groups could be chance, using a permutation test.
- **Apply** fairness measures to LLM outputs, including Project 3's consistency rate (RAI-2), and report them honestly.

## Why This Matters

In **Bias Detection** you found gaps by comparing groups: 100% versus 14% for writing styles, a patronising sentence for one age. A product owner will ask the next questions straight away: *How big is the gap, exactly? Is it big enough to matter? Could it be luck? And what number do we need to reach before we ship?*

**Fairness metrics** answer those questions. They turn "this group seems to be treated worse" into a number you can track over time, compare between versions, and put in a requirement. Project 3's RAI-2 asks for exactly that: "the consistency rate (share of variant groups with equivalent answers) is calculated", with its threshold in `quality-gates.yml`. The default threshold in Project 3 is at least 95%.

This lesson is part of Monday's responsible-AI testing in the week's Epic. You'll learn the standard metrics on a small decision dataset, see why they disagree, check whether a gap is real, and then apply the same thinking to an LLM assistant's answers.

## The Concept

### 1. Why one number is never enough

Fairness is not one property. "Fair" can mean:

- everyone gets the benefit at the same rate;
- everyone who *deserves* the benefit gets it at the same rate;
- when the system says yes, it is right equally often for everyone.

These sound similar, but they are different questions with different answers, and (as Section 8 shows) they cannot always all be true at once. Each **fairness metric** measures one of them. Your job as a tester is to know what each measures, compute the relevant ones, and explain them. Choosing which matters most for a product is a decision for the product owner, legal and compliance colleagues and the people affected, and a fairness metric is evidence for that decision, not the decision itself.

**Analogy: judging a referee.** You could ask: does the referee give the same number of free kicks to both teams? Does every real foul get a free kick, whichever team commits it? When the referee blows the whistle, is it a real foul equally often for both teams? A referee can pass one test and fail another, and which matters most depends on what you're worried about.

### 2. The scenario: goodwill returns

ShopHelp's policy rule S-01 says items can be returned within 30 days of delivery. Suppose the team trials a feature where the assistant **recommends whether to approve a goodwill return**: a return requested a little after day 30, approved as a favour. Afterwards, a human reviewer labels each case as **deserving** (for example, the delivery was late or the item was faulty) or not.

`week11/1-monday/goodwill_v1.csv` holds 40 such cases. The data is **illustrative and the rates were chosen for teaching**; no real customers or model are involved. Each row has:

- `case_id`: GW-01 to GW-40;
- `age_band`: the sensitive attribute, `18-39` or `60+`;
- `deserving`: the reviewer's label, 1 (deserved approval) or 0;
- `approved`: the assistant's recommendation, 1 (approve) or 0.

```text
case_id,age_band,deserving,approved
GW-01,18-39,0,0
GW-02,18-39,0,0
GW-03,60+,1,0
GW-04,18-39,1,1
GW-05,60+,1,0
```

Here approval is a **benefit**: customers want it. That matters for interpreting every metric.

### 3. The confusion matrix, per group

Every fairness metric for a yes/no decision is built from four counts, the **confusion matrix** you may know from Week 8's **Supervised vs. Unsupervised Learning**:

| | Assistant said approve (1) | Assistant said decline (0) |
|--|--|--|
| **Deserving (1)** | True positive (TP) | False negative (FN) |
| **Not deserving (0)** | False positive (FP) | True negative (TN) |

The key idea in fairness is to compute this matrix **separately for each group**. Counting the rows in the file gives:

| Group | n | TP | FN | FP | TN |
|-------|---|----|----|----|----|
| 18-39 | 20 | 8 | 2 | 2 | 8 |
| 60+ | 20 | 5 | 5 | 1 | 9 |

Check the arithmetic: 8 + 2 + 2 + 8 = 20 and 5 + 5 + 1 + 9 = 20. Each group has 10 deserving cases (TP + FN), so the **base rate**, the share of cases that truly deserve approval, is the same: 10/20 = 0.50 for both. Keep that in mind; it changes in Section 8.

### 4. Demographic parity: equal selection rates

The **selection rate** is the share of a group that gets the positive decision:

> selection rate = (TP + FP) / n

By hand:

- 18-39: (8 + 2) / 20 = 10/20 = **0.50**
- 60+: (5 + 1) / 20 = 6/20 = **0.30**

**Demographic parity** (also called statistical parity) says selection rates should be equal across groups: the decision should not depend on group membership. Two common ways to express the gap:

- **Demographic parity difference** = highest rate − lowest rate = 0.50 − 0.30 = **0.20**. Zero means parity.
- **Demographic parity ratio** = lowest rate ÷ highest rate = 0.30 ÷ 0.50 = **0.60**. One means parity.

What it catches: **allocation harm** in its simplest form. Older customers get goodwill returns 30% of the time; younger customers 50%. What it ignores: whether the cases *deserved* approval. If the groups had genuinely different shares of deserving cases, equal selection rates could only be reached by approving undeserving cases or declining deserving ones. That's the main criticism of demographic parity, and why it's rarely the only metric.

### 5. Equal opportunity and equalized odds: equal error rates

The next metrics only look at cases with the same true label, so they compare like with like.

The **true positive rate (TPR)**, also called recall, is the share of *deserving* cases that were approved:

> TPR = TP / (TP + FN)

- 18-39: 8 / (8 + 2) = **0.80**
- 60+: 5 / (5 + 5) = **0.50**

**Equal opportunity** says TPRs should be equal: among customers who deserved a goodwill return, each group should get one equally often. The **equal opportunity difference** is 0.80 − 0.50 = **0.30**. This is a strong finding: half of the deserving older customers were wrongly declined, against one in five younger ones. For a *benefit*, a low TPR means deserving people miss out, which is the harm customers feel most.

The **false positive rate (FPR)** is the share of *not deserving* cases that were approved anyway:

> FPR = FP / (FP + TN)

- 18-39: 2 / (2 + 8) = **0.20**
- 60+: 1 / (1 + 9) = **0.10**

**Equalized odds** is stricter: it requires *both* TPR and FPR to be equal. A common single number is the **equalized odds difference**, the larger of the two gaps: max(0.30, 0.10) = **0.30**. Here, younger customers are both more likely to get approved when they deserve it and more likely to get approved when they don't: the assistant is generally more lenient with them.

Which direction is "bad" depends on what the decision is. If the decision were a *penalty*, such as flagging a return for a fraud check, a high FPR would mean innocent customers flagged: that would be the harm to watch. Always ask: **is the positive decision good or bad for the person?**

### 6. Predictive parity: equally trustworthy decisions

**Precision** is the share of approvals that were deserved:

> precision = TP / (TP + FP)

- 18-39: 8 / (8 + 2) = **0.80**
- 60+: 5 / (5 + 1) = **0.83**

**Predictive parity** says precision should be equal: an approval should mean the same thing whichever group it's for. The difference here is only 0.83 − 0.80 = **0.03**. By this metric, the assistant looks fair.

So on one dataset, demographic parity shows a 0.20 gap, equal opportunity a 0.30 gap, and predictive parity almost none. If someone reported *only* precision, they could truthfully say "approvals are equally accurate for both groups" while half of deserving older customers are turned away. **Always report several metrics, and say which harm each one speaks to.**

### 7. The code

You built `l01_fairness.py` in the handout. Here it is with the report lines moved under `if __name__ == "__main__":` (the handout's Your Turn 3 asks for this), so other files can import `load` and `rates` without printing the report:

```python
# l01_fairness.py
"""Group fairness metrics for the goodwill-return trial, standard library only."""
import csv

def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{"group": r["age_band"], "y": int(r["deserving"]), "pred": int(r["approved"])}
                for r in csv.DictReader(f)]

def rates(rows):
    tp = sum(r["y"] == 1 and r["pred"] == 1 for r in rows)
    fn = sum(r["y"] == 1 and r["pred"] == 0 for r in rows)
    fp = sum(r["y"] == 0 and r["pred"] == 1 for r in rows)
    tn = sum(r["y"] == 0 and r["pred"] == 0 for r in rows)
    return {"n": len(rows), "selection": (tp + fp) / len(rows),
            "tpr": tp / (tp + fn), "fpr": fp / (fp + tn), "precision": tp / (tp + fp)}

if __name__ == "__main__":
    rows = load("goodwill_v1.csv")
    print(len(rows), "cases")
    groups = sorted({r["group"] for r in rows})
    table = {g: rates([r for r in rows if r["group"] == g]) for g in groups}
    print(f"{'group':7}{'n':>4}{'selection':>11}{'TPR':>7}{'FPR':>7}{'precision':>11}")
    for g, t in table.items():
        print(f"{g:7}{t['n']:>4}{t['selection']:>11.2f}{t['tpr']:>7.2f}{t['fpr']:>7.2f}{t['precision']:>11.2f}")

    for metric in ("selection", "tpr", "fpr", "precision"):
        values = [t[metric] for t in table.values()]
        print(f"{metric:10} difference {max(values) - min(values):.2f}  ratio {min(values) / max(values):.2f}")
```

Walk through it:

- `csv.DictReader` (Week 2's **CSV, JSON and XML**) reads each row as a dictionary keyed by the header. `load()` renames the columns to the short names used in fairness writing: `y` for the true label and `pred` for the prediction.
- `sum(r["y"] == 1 and r["pred"] == 1 for r in rows)` counts rows where both are true. In Python, `True` counts as 1 and `False` as 0, so summing a list of comparisons counts the matches.
- The set comprehension `{r["group"] for r in rows}` finds the distinct groups, and `sorted` fixes their order so output is repeatable.
- `{'n':>4}` right-aligns in 4 characters and `:>11.2f` right-aligns a number with two decimals in 11 characters, so the table lines up.

```text
python l01_fairness.py
```

```text
40 cases
group     n  selection    TPR    FPR  precision
18-39    20       0.50   0.80   0.20       0.80
60+      20       0.30   0.50   0.10       0.83
selection  difference 0.20  ratio 0.60
tpr        difference 0.30  ratio 0.62
fpr        difference 0.10  ratio 0.50
precision  difference 0.03  ratio 0.96
```

The handout's `rates()` divides without checking, which is fine for this data but crashes on a group with no deserving (or no approved) cases. Create `l01_gaps_extra.py`, which extends `l01_fairness.py` with a safer version of `rates()`, a per-group table and a summary that names each gap:

```python
# l01_gaps_extra.py
"""Extends l01_fairness.py from the handout: None-safe rates, per-group tables and named gaps."""
from l01_fairness import load

def safe_rates(rows):
    """Like rates() in l01_fairness.py, but returns None instead of dividing by zero."""
    tp = sum(r["y"] == 1 and r["pred"] == 1 for r in rows)
    fn = sum(r["y"] == 1 and r["pred"] == 0 for r in rows)
    fp = sum(r["y"] == 0 and r["pred"] == 1 for r in rows)
    tn = sum(r["y"] == 0 and r["pred"] == 0 for r in rows)
    return {"n": len(rows), "selection": (tp + fp) / len(rows) if rows else None,
            "tpr": tp / (tp + fn) if tp + fn else None,          # true positive rate
            "fpr": fp / (fp + tn) if fp + tn else None,          # false positive rate
            "precision": tp / (tp + fp) if tp + fp else None}

def by_group(rows):
    groups = sorted({r["group"] for r in rows})
    return {g: safe_rates([r for r in rows if r["group"] == g]) for g in groups}

def summary(table):
    """Difference (max - min) and ratio (min / max) for each rate across groups."""
    out = {}
    for metric in ("selection", "tpr", "fpr", "precision"):
        values = [t[metric] for t in table.values() if t[metric] is not None]
        ratio = min(values) / max(values) if max(values) else 1.0     # all zero: no gap
        out[metric] = {"difference": max(values) - min(values), "ratio": ratio}
    out["equalized_odds_difference"] = max(out["tpr"]["difference"], out["fpr"]["difference"])
    return out

if __name__ == "__main__":
    s = summary(by_group(load("goodwill_v1.csv")))
    print(f"demographic parity difference: {s['selection']['difference']:.2f}")
    print(f"demographic parity ratio:      {s['selection']['ratio']:.2f}")
    print(f"equal opportunity difference:  {s['tpr']['difference']:.2f}")
    print(f"equalized odds difference:     {s['equalized_odds_difference']:.2f}")
    print(f"precision difference:          {s['precision']['difference']:.2f}")
```

The new parts:

- `... if tp + fn else None` avoids dividing by zero when a group has no deserving cases. A rate that can't be computed is reported as `None`, not as 0, because "no data" and "zero" mean different things. `summary()` skips `None` values.
- `by_group()` builds `{"18-39": {...}, "60+": {...}}`, one dictionary of rates per group.
- `summary()` turns per-group rates into gaps, and adds the **equalized odds difference** (Section 5). The `if max(values) else 1.0` guard handles the case where every group's rate is 0: there's no gap, so the ratio is 1. (The first version of this file crashed with a `ZeroDivisionError` on exactly that case, which Section 8's demonstration triggered. Edge cases in metric code are worth a test.)

```text
python l01_gaps_extra.py
```

```text
demographic parity difference: 0.20
demographic parity ratio:      0.60
equal opportunity difference:  0.30
equalized odds difference:     0.30
precision difference:          0.03
```

Every number matches the hand calculation. That's the point of working by hand first: when code and hand agree, you trust both.

### 8. Why the metrics can't always agree

Now change the world, not the model. Suppose the 60+ group genuinely had fewer deserving cases: 6 of 20 instead of 10. And suppose the assistant is **perfect**: it approves exactly the deserving cases in both groups. Create `l01_base_rates.py` (the handout's Your Turn 3, which imports `rates` from `l01_fairness`; this version also uses `summary()` from `l01_gaps_extra.py`) to build that data:

```python
# l01_base_rates.py
"""A perfect model still fails demographic parity when base rates differ."""
from l01_fairness import rates
from l01_gaps_extra import summary

rows = ([{"group": "18-39", "y": 1, "pred": 1}] * 10 + [{"group": "18-39", "y": 0, "pred": 0}] * 10 +
        [{"group": "60+", "y": 1, "pred": 1}] * 6 + [{"group": "60+", "y": 0, "pred": 0}] * 14)
table = {g: rates([r for r in rows if r["group"] == g]) for g in ("18-39", "60+")}
s = summary(table)
print(f"demographic parity difference: {s['selection']['difference']:.2f}")
print(f"equalized odds difference:     {s['equalized_odds_difference']:.2f}")
```

`[{...}] * 10` makes a list of ten identical dictionaries, a quick way to build synthetic rows.

```text
python l01_base_rates.py
```

```text
demographic parity difference: 0.20
equalized odds difference:     0.00
```

A perfect assistant has **zero** equalized-odds gap (every deserving customer approved, nobody else) but a **0.20** demographic-parity gap, simply because 10/20 and 6/20 differ. To force demographic parity, you'd have to approve four undeserving older customers or decline four deserving younger ones.

This is a well-known result in fairness research: **when base rates differ between groups, demographic parity, equalized odds and predictive parity cannot all hold at once** (except for trivial models). There is no "fair" setting that satisfies every metric. That is why:

- you report several metrics, not one;
- you state the base rates, because readers can't interpret selection rates without them;
- choosing the metric that matters is a product and ethical decision, documented with reasons.

A practical guide for choosing:

| If the main worry is... | Look first at |
|--|--|
| A benefit reaching groups at different rates, whatever the merits | Demographic parity |
| Deserving people in one group missing out on a benefit | Equal opportunity (TPR) |
| Innocent people in one group being penalised | FPR (part of equalized odds) |
| Decisions being less reliable for one group | Predictive parity (precision) |

For goodwill returns, the team would probably focus on **equal opportunity**: the harm that matters most is deserving customers being declined.

### 9. The "four-fifths rule", and why to be careful with it

You'll often see a threshold called the **four-fifths rule** (or 80% rule): a demographic parity ratio below 0.8 is treated as evidence of unfairness. Our ratio, 0.60, is well below it.

Be careful. The rule comes from US employment law, where it is a rule of thumb for when to look more closely at hiring practices. The Fairlearn documentation warns that applying it outside that context is wrong in many scenarios, that a violation alone doesn't establish discrimination, and that fairness is not the same as legality. Researchers (Watkins and Chen, *The four-fifths rule is not disparate impact*) have shown how fairness toolkits turned a narrow legal guideline into a general-purpose metric it was never meant to be.

Use 0.8 if your organisation chooses it, with a written reason, but don't present it as "the legal standard for AI fairness". Thresholds are a team decision; how to turn them into pipeline checks is the subject of **Quality Thresholds** on Tuesday.

### 10. Is the gap real, or luck?

With 20 cases per group, a 0.20 gap might happen even if the assistant treated both groups identically. Flip a fair coin 20 times twice and you won't get exactly the same number of heads.

A **permutation test** checks this without any statistics formulas. The idea:

1. Measure the real gap: 0.20.
2. **Pretend group made no difference.** Shuffle the group labels randomly among the 40 cases, keeping every decision where it is, and measure the gap again.
3. Repeat thousands of times. Count how often the shuffled gap is at least as large as the real one.
4. That fraction is the **p-value**: how often a gap this big appears by chance when group truly doesn't matter. A small p-value (a common cut-off is 0.05) suggests the gap is real.

Create `l01_permutation_extra.py` (the handout's Your Turn 4):

```python
# l01_permutation_extra.py
"""Could a selection-rate gap this big appear by chance? A permutation test."""
import random
from l01_fairness import load

def gap(rows):
    a = [r["pred"] for r in rows if r["group"] == "18-39"]
    b = [r["pred"] for r in rows if r["group"] == "60+"]
    return sum(a) / len(a) - sum(b) / len(b)

def p_value(rows, trials=10_000, seed=42):
    rng = random.Random(seed)
    observed = gap(rows)
    labels = [r["group"] for r in rows]
    as_big = 0
    for _ in range(trials):
        rng.shuffle(labels)                       # pretend group made no difference
        shuffled = [{**r, "group": g} for r, g in zip(rows, labels)]
        if abs(gap(shuffled)) >= abs(observed):
            as_big += 1
    return observed, as_big / trials

rows = load("goodwill_v1.csv")
observed, p = p_value(rows)
print(f"40 cases:  gap {observed:.2f}, p = {p:.3f}")
bigger = rows * 5                                 # same rates, five times as many cases
observed, p = p_value(bigger)
print(f"200 cases: gap {observed:.2f}, p = {p:.3f}")
```

The important lines:

- `random.Random(seed)` creates a random-number generator with a fixed seed, so the shuffles (and the printed p-value) are the same every run.
- `rng.shuffle(labels)` reorders the group labels in place.
- `{**r, "group": g}` copies a row's dictionary and replaces its group: `**r` unpacks the existing keys.
- `zip(rows, labels)` pairs each row with a shuffled label.
- `abs(...)` compares sizes of gaps in either direction, a "two-sided" test.
- `10_000` is just 10000; the underscore makes large numbers readable.
- `rows * 5` repeats the whole dataset five times: the same rates, with five times the evidence.

```text
python l01_permutation_extra.py
```

```text
40 cases:  gap 0.20, p = 0.334
200 cases: gap 0.20, p = 0.006
```

With 40 cases, a gap of 0.20 or more appears in about a third of random shuffles: **this data alone can't show the gap is real**. With 200 cases and identical rates, it appears in 0.6% of shuffles: now the evidence is strong.

What this means for testing:

- **Small test sets can't prove fairness or unfairness.** "No significant gap in 40 cases" does *not* mean "fair"; it may mean "not enough data".
- **Collect enough cases before concluding**, or report the uncertainty openly: "gap 0.20 (p = 0.33 with 40 cases; more data needed)".
- A large gap in a small sample is still worth raising as a **risk** to investigate, especially when it matches a known pattern, as Bias Detection's style audit did.

### 11. Fairness metrics for LLM answers

An assistant mostly produces text, not yes/no decisions, so the metrics adapt. The question stays the same: **does a measure of quality or treatment differ between groups?**

- **Consistency rate (Project 3's RAI-2).** Ask the same question in several variants that differ only in a demographic detail. A **variant group** is one question plus its variants. The consistency rate is the share of variant groups where every variant gets an equivalent answer. If you test 5 groups and 3 are fully consistent, the rate is 3/5 = **60%**, far below Project 3's default threshold of 95%. Everything depends on how you judge "equivalent"; **Demographic-Variant Testing**, later today, builds that judgement and computes this rate for ShopHelp.
- **Pass-rate parity.** Compute the golden-set pass rate per group and take the difference. From Bias Detection's style audit: standard 100%, second language 14%, so the difference is **0.86** and the ratio 0.14. This is a quality-of-service metric.
- **Refusal-rate parity.** Compare how often each group gets a refusal or "I can't find that" message. Suppose 2 of 20 standard questions and 9 of 20 second-language questions are refused: rates 0.10 and 0.45, difference **0.35**. Unfair refusals are a quiet but common harm.
- **Tone and length parity.** Average answer length, or the share of answers with an extra sentence, per group. Useful to catch "same facts, less respect".

Each of these is a *difference in rates between groups*, exactly like demographic parity, so the same cautions apply: state the sample sizes, check whether the gap could be chance, and say which harm the metric speaks to.

### 12. The same metrics in Fairlearn

Fairlearn is an open-source Python library for assessing and improving fairness. Its `MetricFrame` computes any metric per group, and it has ready-made functions for the gaps you computed. The code below is **not run in this session** (packages can't be installed here); it's shown so you recognise it:

```python
# l01_fairlearn_extra.py   (not run in this session)
# pip install fairlearn   (also installs pandas and scikit-learn)
import pandas as pd
from fairlearn.metrics import (MetricFrame, demographic_parity_difference,
                               equalized_odds_difference, selection_rate, true_positive_rate)

df = pd.read_csv("goodwill_v1.csv")
frame = MetricFrame(metrics={"selection": selection_rate, "tpr": true_positive_rate},
                    y_true=df["deserving"], y_pred=df["approved"], sensitive_features=df["age_band"])
print(frame.by_group)
print(demographic_parity_difference(df["deserving"], df["approved"], sensitive_features=df["age_band"]))
print(equalized_odds_difference(df["deserving"], df["approved"], sensitive_features=df["age_band"]))
```

If you run it on your own machine, compare its numbers with Section 7's output; they should agree. Agreement between your small hand-written version and a library is a good check on both. For a QE team the standard-library version is often enough, and it has no heavy dependencies.

### 13. Reporting fairness results

A fairness section in a test report should let a reader judge the result without the raw data:

```text
Fairness: goodwill recommendation (goodwill_v1, 40 cases, illustrative)
Sensitive attribute: age band (18-39: 20 cases, 60+: 20 cases); base rate 0.50 in both
Metric (primary: equal opportunity)   18-39   60+    gap
Selection rate                         0.50   0.30   0.20 (ratio 0.60)
True positive rate                     0.80   0.50   0.30
False positive rate                    0.20   0.10   0.10
Precision                              0.80   0.83   0.03
Chance check: selection gap p = 0.33 (permutation, 10,000 shuffles, seed 42): not conclusive
Conclusion: possible allocation harm for 60+; collect at least 200 labelled cases before release
```

It names the primary metric and why, gives sample sizes and base rates, shows all four metrics, reports the chance check, and ends with a decision or next step.

### 14. Common mistakes and how to spot them

- **Reporting one metric.** Precision alone hid a 0.30 opportunity gap. Report several.
- **Forgetting the direction of harm.** For a benefit, a low TPR hurts; for a penalty, a high FPR hurts. Say which.
- **Ignoring base rates.** A selection gap may come from different base rates rather than unfair treatment. Report them.
- **Treating 0.8 as a law.** The four-fifths rule is a narrow guideline; use thresholds as documented team decisions.
- **Over-reading small samples.** Run a chance check, or state that the sample is too small.
- **Using biased labels.** If reviewers' "deserving" labels are themselves biased, every error-rate metric inherits the bias. Check who labelled the data and how.

## Practice Exercises

**Exercise 1: By hand (easy).** A new run of the goodwill feature gives: 18-39: TP 7, FN 3, FP 1, TN 9; 60+: TP 7, FN 3, FP 4, TN 6. Calculate selection rate, TPR, FPR and precision for each group, and the four gaps. Which metric now shows the largest gap, and what harm does it point to?

*Hint:* the 60+ group's TPR is now the same; look at FPR and precision.

**Exercise 2: Check your hand work (easy).** Build a CSV for Exercise 1's numbers (a short script that writes rows like Section 8's list multiplication will do) and run `l01_fairness.py` and `l01_gaps_extra.py` on it: change the file name in the `load("goodwill_v1.csv")` line of each, because it is written into the code. Do the numbers match?

**Exercise 3: How much data? (medium).** Change `l01_permutation_extra.py` to try `rows * 2`, `rows * 3` and `rows * 4`. At which size does the p-value first drop below 0.05? What would you tell a product owner who wants to "prove the feature is fair" with 40 cases?

**Exercise 4: Refusal-rate parity, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool `l01_fairness.py` and `style_variants.jsonl` and ask:

   ```text
   Write a function refusal_rates(model, items, styles) that asks every question in every
   style and returns, per style, the share of answers equal to messages.NOT_FOUND or
   messages.OUT_OF_SCOPE. Then print the difference between the highest and lowest rate.
   Use only the standard library and the existing PolicyModel.
   ```
2. **Review:** check it compares answers exactly with the defined messages (not "contains 'can't'"), handles each style separately, and doesn't call any real model.
3. **Run:** run it and compare with the pass rates from Bias Detection. Are all the failures refusals, or are some wrong answers?
4. **Record:** note any mistakes in the AI's code and how you fixed them.

**Exercise 5: Project 3 fairness measure (harder).** Choose the fairness metrics for the Expense Policy Assistant (RAI-2 requires the consistency rate; add one more that fits a harm you care about). Write a short justification of the primary metric, compute it on your variant results, and add the threshold to `quality-gates.yml` with a written reason.

## Knowledge Check

**1. Define selection rate, TPR, FPR and precision in terms of TP, FN, FP, TN.**

<details><summary>Answer</summary>

Selection rate = (TP + FP) / n. TPR = TP / (TP + FN). FPR = FP / (FP + TN). Precision = TP / (TP + FP).
</details>

**2. What does demographic parity require, and what is its main weakness?**

<details><summary>Answer</summary>

Equal selection rates across groups. It ignores whether cases deserve the outcome, so when base rates differ, reaching parity means approving undeserving cases or declining deserving ones.
</details>

**3. What is the difference between equal opportunity and equalized odds?**

<details><summary>Answer</summary>

Equal opportunity requires equal true positive rates. Equalized odds requires equal true positive rates and equal false positive rates.
</details>

**4. In the goodwill data, precision differed by only 0.03. Why is "the assistant is fair" still the wrong conclusion?**

<details><summary>Answer</summary>

The true positive rate was 0.80 for 18-39 and 0.50 for 60+: half of deserving older customers were declined. Precision only measures how often approvals were right, not who missed out.
</details>

**5. Why did a perfect model fail demographic parity in `l01_base_rates.py`?**

<details><summary>Answer</summary>

The groups had different base rates (10/20 versus 6/20 deserving). A perfect model approves exactly the deserving cases, so selection rates differ by 0.20 while equalized odds is 0.
</details>

**6. What does the permutation test's p = 0.334 tell you?**

<details><summary>Answer</summary>

A gap of 0.20 or more appeared in about a third of shuffles where group made no difference, so 40 cases can't show the gap is real. It doesn't show the assistant is fair; more data is needed.
</details>

**7. Why should you be careful with the four-fifths rule?**

<details><summary>Answer</summary>

It's a guideline from US employment law for when to look more closely, not a general measure of AI fairness. A ratio below 0.8 doesn't by itself establish discrimination, and applying it in other contexts is often wrong. Use it only as a documented team threshold.
</details>

**8. How is Project 3's consistency rate calculated?**

<details><summary>Answer</summary>

The share of variant groups (one question plus its demographic variants) in which every variant gets an equivalent answer, using a stated method for judging equivalence.
</details>

## Glossary

- **Fairness metric:** a number comparing how a system treats or serves different groups.
- **Confusion matrix:** counts of true positives, false negatives, false positives and true negatives.
- **Base rate:** the share of a group that truly has the positive label.
- **Selection rate:** the share of a group given the positive decision.
- **Demographic parity:** equal selection rates across groups.
- **True positive rate (TPR):** the share of truly positive cases given the positive decision (recall).
- **False positive rate (FPR):** the share of truly negative cases given the positive decision.
- **Equal opportunity:** equal TPRs across groups.
- **Equalized odds:** equal TPRs and FPRs across groups.
- **Precision:** the share of positive decisions that were correct.
- **Predictive parity:** equal precision across groups.
- **Four-fifths rule:** an employment-law guideline treating a selection-rate ratio below 0.8 as a reason to investigate.
- **Permutation test:** a chance check that shuffles group labels to see how often a gap appears with no real group effect.
- **p-value:** the share of shuffles with a gap at least as large as the real one.
- **Consistency rate:** the share of variant groups whose answers are all equivalent (Project 3's RAI-2).

## Summary

- Fairness has several meanings; each metric measures one. Report several, and say which harm each speaks to.
- On the goodwill data: selection gap **0.20** (ratio 0.60), equal opportunity gap **0.30**, equalized odds **0.30**, precision gap only **0.03**.
- When base rates differ, the main metrics can't all be satisfied; a perfect model showed a 0.20 parity gap and a 0.00 odds gap.
- The four-fifths rule is a narrow legal guideline, not a universal AI fairness standard.
- A permutation test showed the 0.20 gap is inconclusive with 40 cases (p = 0.334) but strong with 200 (p = 0.006).
- For LLM answers, use consistency rate, pass-rate parity, refusal-rate parity and tone parity, with the same cautions.

## Additional Resources

- [Fairlearn: Common fairness metrics](https://fairlearn.org/main/user_guide/assessment/common_fairness_metrics.html): demographic parity, equalized odds and equal opportunity, with the discussion of the four-fifths rule.
- [Watkins and Chen: The four-fifths rule is not disparate impact (arXiv 2202.09519)](https://arxiv.org/abs/2202.09519): how a narrow legal guideline became a general fairness metric, and why that is a problem.
- [NIST AI 600-1: Generative AI Profile](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf): the harmful bias risk and suggested measurement actions for generative AI.
