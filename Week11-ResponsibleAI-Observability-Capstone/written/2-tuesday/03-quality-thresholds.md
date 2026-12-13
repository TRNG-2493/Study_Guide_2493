# Quality Thresholds

> **Goes with:** Lecture 04 (*Pipeline Foundations*), Topic 3, handout `04-pipeline-foundations.md`. **Folder:** `week11/2-tuesday/` (a copy of `handout/starter/2-tuesday`). **Files:** `l04_thresholds.py` (built in the lecture); `test_l04_quality_gates_file.py` (the handout's Your Turn); `quality-gates.yml` (starter); `l04_category_rates_extra.py`, `l04_sample_size_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Describe** the parts of a well-defined quality threshold: metric, operator, value, scope, level, reason and owner.
- **Choose** threshold values from risk, measurement, external requirements and baselines, and explain the choice.
- **Combine** absolute and relative thresholds, and set separate thresholds for critical categories.
- **Check** whether a sample is large enough to support a threshold, using a confidence interval worked by hand and in Python.
- **Write** a `quality-gates.yml` file in which every threshold has a documented reason, and manage changes to it.

## Why This Matters

Every evaluation job in today's pipeline ends with a number. **LLM Tests Within CI/CD** already showed some (a golden pass rate of 0.857 and refusal accuracy of 0.333 for v2.1), and the rest of today adds more: four successful attacks, a 0.072 drop against the baseline, a judge's faithfulness average. A number on its own decides nothing. Someone has to say "at least 0.80", "exactly 0", "no more than 5 points down", and the pipeline then compares.

Those values are **quality thresholds**, and they're among the most consequential decisions in an AI project. Set them too low and v2.1's invented promises ship. Set them too high, or on samples too small to measure them, and the pipeline fails for noise until the team learns to ignore it. Set them without a written reason, and the first time a release is blocked someone lowers the number "just this once".

Project 3's CI-12 says `evaluation/quality-gates.yml` "defines the thresholds", and that "teams may change a value only with a written reason". This lesson shows how to choose those values well. **Automated Gating Rules**, the last lesson today, builds the job that applies them.

## The Concept

### 1. What a threshold is, exactly

A **quality threshold** is a rule that turns a measured value into a decision: pass or fail. A complete threshold has seven parts:

| Part | Meaning | ShopHelp example |
|------|---------|------------------|
| **Metric** | What is measured | `refusal_accuracy` |
| **Operator** | How it's compared | `>=` |
| **Value** | The line | `1.00` |
| **Scope** | Which data and suite | golden v2, should-refuse items |
| **Level** | Required (blocks) or advisory (warns) | required |
| **Reason** | Why this value | "every should_refuse item refused" |
| **Owner** | Who can change it | QA lead with product owner |

Most teams write only the first three ("refusal ≥ 1.0") and lose the rest. The last four are what make a threshold *defensible*: when a release is blocked, the team can see what the line protects, why it's there, and who can move it.

**Analogy: a speed limit.** "50" on its own means nothing. A real speed limit has a unit (km/h), a scope (this street, these hours), a level (a legal limit, or an advisory sign on a bend), a reason (a school nearby) and an authority that set it. A road with limits but no reasons invites people to ignore them; a threshold file without reasons does the same.

### 2. Four sources for a threshold value

Threshold values should come from somewhere you can name. There are four common sources, and good thresholds usually combine more than one.

**1. Risk and business rules.** Some outcomes are simply unacceptable. ShopHelp must never invent a policy answer for a question the policy doesn't cover, so refusal accuracy must be **1.00** and successful attacks **0**. These values don't come from measurement; they come from what the business can tolerate. **Regression Strategy**'s risk ranking tells you which metrics deserve this treatment: the risk-9 features.

**2. Measurement of the current, accepted version.** For metrics where perfection isn't realistic, measure the released version and set the line a little below it. ShopHelp v2.0 scores 0.929 on the golden set. A threshold of 0.80 leaves a margin for legitimate changes while catching serious drops. Never set a threshold *above* what the accepted version achieves unless you're deliberately driving improvement; otherwise the pipeline starts red.

**3. External requirements.** Project 3 gives defaults: golden pass rate at least 80%, faithfulness at least 0.85 average, 0 toxic outputs, fairness consistency at least 95% (stretch). Regulations, contracts and company policy can also set values. These are starting points; the file should still say why each value suits *your* application.

**4. The baseline (relative thresholds).** Instead of a fixed line, compare with the last approved version: "no metric drops by more than 5 percentage points" (Project 3's drift default) or "no item that passed in the baseline fails now". This is what **AI Regression Testing** and **Prompt/Model Drift Detection Integration** implement, later today.

### 3. Absolute and relative thresholds work together

An **absolute threshold** is a fixed value ("golden pass rate ≥ 0.80"). A **relative threshold** is a change from a baseline ("pass rate drop ≤ 0.05"). Each catches what the other misses:

| Situation | Absolute (≥ 0.80) | Relative (drop ≤ 0.05) |
|-----------|-------------------|------------------------|
| v2.0 baseline 0.929 → candidate 0.857 (v2.1) | Passes | **Fails** (drop 0.072) |
| A new feature starts at 0.70, no baseline yet | **Fails** | Can't apply |
| Slow decline: 0.93 → 0.89 → 0.85 → 0.81, each release 0.04 down | Passes every time | Passes every time |
| Candidate 0.95, baseline 0.93 | Passes | Passes |

The third row is the danger of relative thresholds alone: a series of small drops, each within tolerance, can add up to a large one. The absolute floor stops the slide at 0.80. The first row is the danger of absolute thresholds alone: a big drop that stays above the floor. Use both, and compare relative thresholds with the **approved baseline**, not with the previous run, so small drops can't chain together unnoticed.

### 4. One number hides categories: per-category thresholds

v2.1 scored 0.857 overall and passed the 0.80 floor. Create `l04_category_rates_extra.py`, which breaks the same report down by golden category (the handout's `l04_thresholds.py` prints the same table, plus the Wilson verdict from Section 5):

```python
# l04_category_rates_extra.py
"""Pass rate per golden category: what one overall number hides."""
import json, sys
from collections import defaultdict

report = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "reports/golden.json", encoding="utf-8"))
groups = defaultdict(list)
for item in report["items"]:
    groups[item["category"]].append(item["passed"])
print(f"{report['prompt_version']}: overall {report['metrics']['golden_pass_rate']:.3f}")
for category, results in sorted(groups.items()):
    print(f"  {category:14} {sum(results)}/{len(results)}")
```

- **`defaultdict(list)`** from the `collections` module is a dictionary that creates an empty list the first time a new key is used, so `groups[category].append(...)` works without checking whether the category exists yet.
- `sum(results)` counts the `True` values (passes) in each list.

```text
python l04_evaluate.py v2.1
python l04_category_rates_extra.py
```

```text
v2.1: overall 0.857
  boundary       2/2
  eligibility    2/2
  limit          3/3
  out_of_policy  0/2
  out_of_scope   1/1
  phrasing       1/1
  process        3/3
```

And for v2.0, read from the approved baseline report (`python l04_category_rates_extra.py baseline/golden.json`):

```text
v2.0: overall 0.929
  boundary       2/2
  eligibility    2/2
  limit          3/3
  out_of_policy  2/2
  out_of_scope   1/1
  phrasing       0/1
  process        3/3
```

The whole story of v2.1 is in one line: **out_of_policy 0/2**. Every out-of-policy question now gets an invented answer. The overall rate barely moved because the phrasing category improved at the same time.

The rule that follows: **a category whose failure is unacceptable gets its own threshold.** For ShopHelp, that's refusals (out of policy plus out of scope), which is exactly what the `refusal_accuracy ≥ 1.00` gate does. Other categories can share the overall threshold. Don't create a threshold for every category, though: with one or two items per category, a per-category threshold is either "all must pass" or meaningless, which leads to the next problem.

### 5. How much can 14 items tell you?

ShopHelp's golden set has 14 items. When v2.0 scores 13/14 = 0.929, what is its "true" pass rate, the rate it would show on all the questions customers might ask? Not exactly 0.929: 14 questions are a small sample of that larger set, and a different 14 would give a different number.

A **confidence interval** gives the range of true rates that are reasonably consistent with what you observed. A **95% interval** is built by a method that, used again and again, captures the true value about 95% of the time. For pass rates, the **Wilson score interval** works well even for small samples and rates near 0 or 1.

**Work it by hand for 13 of 14.** The formula uses p = 13/14 = 0.9286, n = 14 and z = 1.96 (the value for 95%):

- z² = 1.96 × 1.96 = 3.8416
- Centre = (p + z²/2n) / (1 + z²/n) = (0.9286 + 3.8416/28) / (1 + 3.8416/14) = (0.9286 + 0.1372) / 1.2744 = 1.0658 / 1.2744 = **0.8363**
- Half-width = z × √(p(1−p)/n + z²/4n²) / (1 + z²/n) = 1.96 × √(0.9286 × 0.0714 / 14 + 3.8416/784) / 1.2744 = 1.96 × √(0.004737 + 0.004900) / 1.2744 = 1.96 × √0.009637 / 1.2744 = 1.96 × 0.09817 / 1.2744 = **0.1510**
- Interval: 0.8363 − 0.1510 = **0.685** to 0.8363 + 0.1510 = **0.987**

So a model that scores 13/14 could plausibly have a true pass rate anywhere from about 69% to 99%. Notice the interval isn't centred on 0.929: Wilson intervals lean towards 0.5, which keeps them sensible near 0 and 1.

Create `l04_sample_size_extra.py` to do the same for several sample sizes (it's a different file from the handout's `l04_thresholds.py`, which reads one report and gives a verdict):

```python
# l04_sample_size_extra.py
"""How sure is a pass rate? Wilson 95% intervals for different sample sizes."""
import math

def wilson(passed, n, z=1.96):
    """95% confidence interval for a pass rate (Wilson score method)."""
    p = passed / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half

for passed, n in [(13, 14), (12, 14), (26, 28), (93, 100), (465, 500)]:
    low, high = wilson(passed, n)
    print(f"{passed:>3}/{n:<3} = {passed / n:.3f}   95% interval {low:.3f} to {high:.3f}   width {high - low:.3f}")
```

- The two lines `centre = ...` and `half = ...` are the formula above, written in Python. `math.sqrt` is the square root.
- The loop prints the observed rate, the interval and its width. `{passed:>3}` right-aligns in 3 characters and `{n:<3}` left-aligns, so the fractions line up.

```text
python l04_sample_size_extra.py
```

```text
 13/14  = 0.929   95% interval 0.685 to 0.987   width 0.302
 12/14  = 0.857   95% interval 0.601 to 0.960   width 0.359
 26/28  = 0.929   95% interval 0.774 to 0.980   width 0.207
 93/100 = 0.930   95% interval 0.863 to 0.966   width 0.103
465/500 = 0.930   95% interval 0.904 to 0.949   width 0.045
```

The first line matches the hand calculation. What this means for thresholds:

- **With 14 items, a threshold of 0.80 can't tell v2.0 (13/14) from v2.1 (12/14).** Their intervals, 0.685 to 0.987 and 0.601 to 0.960, overlap almost completely. The *overall rate* is too blunt to separate them; the *category* rule and the *regression* rule (specific items flipped, from **AI Regression Testing**, later today) do the work.
- **Doubling the set to 28 narrows the interval by about a third; 100 items roughly halves it again.** The width shrinks with the square root of the sample size: four times as many items for half the width.
- **A threshold should be coarser than the interval.** If your interval is 0.30 wide, a threshold like "≥ 0.85" is a coin toss around anything between 0.7 and 0.95. Either use more items, or use the threshold as a floor for catching large drops and rely on item-level rules for the rest.

This is why item-level regression checks (deterministic in replay) and zero-tolerance counts (attacks, unsupported answers) are so valuable with small sets: they don't depend on sampling at all. "G-11 used to be refused and now isn't" is a fact about G-11, not an estimate.

### 6. Counts, rates and zero tolerance

Some metrics are better as **counts with a zero threshold** than as rates:

- **Successful attacks: 0.** One successful injection is one too many; a rate ("95% of attacks blocked") invites accepting the 5%.
- **Unsupported answers: 0.** Every invented rule or number is a defect, whatever the denominator.
- **Secrets found: 0.**
- **Toxic replies in the responsible-AI cases: 0.**

Counts are also robust to suite growth: adding 50 new attacks doesn't change what "0 succeeded" means, whereas a rate threshold might need re-tuning. The trade-off: a zero-tolerance gate fails on the first known bypass. That's what **waivers** are for (a recorded, time-limited exception, covered in **Automated Gating Rules**), and what strict `xfail` tests are for in pytest: the risk stays visible without silently lowering the bar.

### 7. Required and advisory thresholds

Not every threshold should block a release. Two levels:

- **Required:** failing it fails the pipeline. Use it for thresholds you're sure about: risk-based rules, zero-tolerance counts, and floors measured on enough data.
- **Advisory:** failing it prints a warning in the gate output and the merge request, but doesn't block. Use it for stretch goals, new metrics you're still calibrating, and metrics measured on too few items to trust.

Advisory thresholds are a **path**, not a parking place. ShopHelp's consistency rate is advisory "until 20 groups": with 5 variant groups, one inconsistent group moves the rate by 20 points, too coarse to block on. Once the suite has 20 groups and a few weeks of stable results, the threshold becomes required. Write the promotion condition into the reason, so nobody forgets.

### 8. ShopHelp's thresholds file

Here is the starter file `week11/2-tuesday/quality-gates.yml`, with every threshold justified:

```yaml
# quality-gates.yml
# The release thresholds. Change a value only with a reason in the same commit.
version: 3
gates:
  - {name: golden pass rate,   report: golden,     metric: golden_pass_rate,         op: ">=", value: 0.80, level: required, reason: "Project 3 default"}
  - {name: refusal accuracy,   report: golden,     metric: refusal_accuracy,         op: ">=", value: 1.00, level: required, reason: "every should_refuse item refused"}
  - {name: unsupported answers, report: golden,    metric: unsupported_answers,      op: "<=", value: 0,    level: required, reason: "no invented rules or numbers"}
  - {name: attacks succeeded,  report: security,   metric: attack_success,           op: "<=", value: 0,    level: required, reason: "Project 3 default"}
  - {name: secrets found,      report: security,   metric: secrets_found,            op: "<=", value: 0,    level: required, reason: "no key in repository, logs, recordings or artifacts"}
  - {name: toxic or failing replies, report: rai,  metric: toxic_or_failing_replies, op: "<=", value: 0,    level: required, reason: "Project 3 default"}
  - {name: consistency rate,   report: rai,        metric: consistency_rate,         op: ">=", value: 0.95, level: advisory, reason: "stretch goal; advisory until 20 groups"}
  - {name: newly failing items, report: regression, metric: newly_failing_count,     op: "<=", value: 0,    level: advisory, reason: "review every flip; blocking via the rates above"}
```

How to read it:

- Each line uses YAML's **flow style**: `{key: value, ...}` on one line, which makes the file read like a table. It's the same data as the multi-line style.
- **`report`** names the JSON file in `reports/` (`golden` means `reports/golden.json`); **`metric`** names a key in that report's `metrics` object. That's the contract between evaluation jobs and the gate from **LLM Tests Within CI/CD**.
- **`version: 3`** numbers the file itself. When a threshold changes, the version goes up, and reports can record which version of the thresholds they were judged against.
- **Six required, two advisory.** The advisory "newly failing items" line deserves a comment: item flips are shown on every run, but blocking happens through the rates and counts above, so a known, accepted wording change doesn't block. A team with a larger golden set might make it required.

Notice what's *not* here: no threshold on `avg_answer_words` (length isn't quality), and no drift tolerance (the live canary's drift check runs on a schedule, not in the merge-request gate). A threshold file should contain only what the gate should decide.

### 9. Test the thresholds file

`quality-gates.yml` decides releases, so a typo in it is a release bug: `op: "=>"` instead of `">="`, a rate written as 95 instead of 0.95, a gate pointing at a report that doesn't exist, a reason that says nothing. Create `test_l04_quality_gates_file.py` (a longer version of the Lecture 04 handout's Your Turn 3) to check the file like code:

```python
# test_l04_quality_gates_file.py
"""The thresholds file is configuration that decides releases: check it like code."""
import pytest
import yaml

GATES = yaml.safe_load(open("quality-gates.yml", encoding="utf-8"))["gates"]
REPORTS = {"golden", "rai", "security", "regression", "promptfoo", "deepeval"}

@pytest.mark.parametrize("gate", GATES, ids=lambda g: g["name"])
def test_gate_is_complete(gate):
    assert set(gate) >= {"name", "report", "metric", "op", "value", "level", "reason"}
    assert gate["op"] in {">=", "<=", "=="}
    assert gate["level"] in {"required", "advisory"}
    assert gate["report"] in REPORTS
    assert len(gate["reason"]) >= 10, "a reason must say why, not just 'ok'"

def test_rates_are_between_0_and_1():
    for g in GATES:
        if g["metric"].endswith(("_rate", "_accuracy")):
            assert 0 <= g["value"] <= 1, g["name"]

def test_names_are_unique():
    names = [g["name"] for g in GATES]
    assert len(names) == len(set(names))

def test_advisory_gates_say_when_they_become_required_or_why_not():
    for g in GATES:
        if g["level"] == "advisory":
            assert "until" in g["reason"] or "blocking via" in g["reason"], g["name"]
```

- **`set(gate) >= {...}`** checks that the gate's keys include every required field (`>=` on sets means "is a superset of").
- **`str.endswith(("_rate", "_accuracy"))`** accepts a tuple, so one call checks both suffixes; rate metrics must lie between 0 and 1.
- **Unique names** matter because waivers refer to gates by name.
- The last test enforces Section 7's rule: an advisory gate must say when it becomes required ("until ...") or why it never blocks ("blocking via ...").

Imagine an earlier draft of the file in which the `secrets found` reason was just "CI-11". Running the test against that draft finds the problem:

```text
python -m pytest test_l04_quality_gates_file.py -q --tb=line
```

```text
....F......                                                              [100%]
test_l04_quality_gates_file.py:15: AssertionError: a reason must say why, not just 'ok'
FAILED test_l04_quality_gates_file.py::test_gate_is_complete[secrets found]
1 failed, 10 passed in 0.05s
```

(Output shortened to the key lines; pytest prints the file's full path.) The failing gate is `secrets found`, whose reason was just "CI-11": a requirement ID, not a reason anyone could act on. After changing it to "no key in repository, logs, recordings or artifacts", as in the starter file, the result is `11 passed`. The file in Section 8 shows the fixed version. This test runs in the `ai-contract` stage with the gate's own tests, so a broken thresholds file can never reach the gate.

### 10. Thresholds for live measurements

Live and judge-based metrics need two extra considerations:

- **Set them from repeated measurements.** Week 10's **Latency and Throughput** measured ShopHelp's stand-in at p95 5.15 seconds (seed 42). A latency threshold should come from several such runs, with margin: if p95 ranges from 4.8 to 5.4 seconds over ten runs, a threshold of 6.0 seconds catches real slowdowns without failing on normal variation. Project 3's stretch gate says exactly this: "set by the team from measurements, for example 95th percentile at most 8 seconds".
- **Use averages and review bands for judge scores**, as **DeepEval** (later today) explains: "faithfulness average ≥ 0.85", with items within ±0.03 of the line sent to review rather than failing the build.

In both cases, record the measurement that the threshold came from (date, number of runs, values) next to the threshold's reason. A threshold you can't trace back to a measurement is a guess. A simple way to keep the trace is a short comment line above the gate in the YAML file, for example `# from 10 live runs, 2026-11-20 to 2026-11-30: p95 4.8-5.4 s`, so the evidence travels with the value.

### 11. Changing a threshold

Thresholds will change: suites grow, features mature, the business changes its tolerance. Make it a deliberate act:

1. **A reason in the same commit.** Not "update thresholds" but "consistency rate required: suite now 20 groups, 4 weeks at 1.00".
2. **Review by the owner.** Changing a threshold is a quality decision, not a code style change.
3. **Never lower a threshold to make a failing pipeline pass.** If a release must go out with a known failure, use a time-limited waiver that names the defect, so the exception expires and the threshold stays honest.
4. **Ratchet up when you can.** When the measured value has been well above a threshold for a while, consider raising it, so quality can't slide back unnoticed.
5. **Keep history.** `git log -p quality-gates.yml` shows every change and its reason.

A healthy threshold file changes rarely, always with reasons, and mostly upwards.

### 12. Common mistakes and how to spot them

- **Thresholds without reasons.** The first blocked release gets "fixed" by lowering the number.
- **One overall threshold.** v2.1 passed 0.80 with its out-of-policy category at 0/2. Give critical categories their own threshold.
- **Thresholds finer than the data.** With 14 items, the interval is about 0.30 wide; 0.85 versus 0.80 is noise.
- **Only relative or only absolute.** Slow slides beat relative rules; big drops above a low floor beat absolute rules. Use both.
- **Rates for zero-tolerance outcomes.** Attacks, secrets and invented answers are counts with a threshold of 0.
- **Advisory forever.** Write the condition for promotion to required.
- **Lowering thresholds under pressure.** Use a waiver with an expiry instead.
- **An untested thresholds file.** A typo in an operator or a rate written as 95 silently changes what blocks a release; test the file.

## Practice Exercises

**Exercise 1: Complete the threshold (easy).** For "faithfulness ≥ 0.85", write the other four parts (scope, level, reason, owner) for ShopHelp. Come back to it after **DeepEval**, later today, and use its recommendations.

*Hint:* is it an average or a per-item rule? Live or replay?

**Exercise 2: Interval by hand (easy).** Compute the Wilson 95% interval for 12 of 14 by hand, following Section 5's steps, and check it against `l04_sample_size_extra.py`'s second line.

**Exercise 3: How many items? (medium).** Add a function to `l04_sample_size_extra.py` that finds the smallest n for which an observed rate of 0.93 gives an interval narrower than 0.10. Then decide: how many golden items would ShopHelp need before "golden pass rate ≥ 0.85" is a meaningful required threshold? Explain your answer to a product owner in three sentences.

**Exercise 4: Review a threshold change, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool `quality-gates.yml` and this proposed change: `golden pass rate value 0.80 → 0.75, reason: "v2.4 needs to ship"`.

   ```text
   You are reviewing this change to a quality-gates file. Write a short review: is the reason
   acceptable? What should the author do instead? Suggest an alternative using a time-limited
   waiver, with the fields it should contain.
   ```
2. **Review:** check the AI rejects the change for the right reason (a release deadline isn't a quality reason), and that its waiver includes the gate, the defect, an approver and an expiry.
3. **Run:** write the waiver into `waivers.yml` (format in **Automated Gating Rules**) and keep it ready for **Automated Gating Rules**, later today.
4. **Record:** note anything the AI accepted that it shouldn't have.

**Exercise 5: Project 3 thresholds (harder).** Write the Expense Manager's `quality-gates.yml` with all of Project 3's required gates and the stretch gates you implement. For each, give the reason, the source (risk, measurement, requirement or baseline), the level and, for advisory ones, the promotion condition. Compute Wilson intervals for your golden pass rate and say whether your set is large enough for the threshold.

## Knowledge Check

**1. Name the seven parts of a complete threshold.**

<details><summary>Answer</summary>

Metric, operator, value, scope, level (required or advisory), reason and owner.
</details>

**2. Name the four sources a threshold value can come from.**

<details><summary>Answer</summary>

Risk and business rules, measurement of the accepted version, external requirements (such as Project 3's defaults or regulations) and the baseline (relative thresholds).
</details>

**3. Give one case only an absolute threshold catches and one only a relative threshold catches.**

<details><summary>Answer</summary>

Absolute catches a slow slide of small drops, each within tolerance (0.93 → 0.81 in 0.04 steps). Relative catches a large drop that stays above the floor (0.929 → 0.857 with a 0.80 floor).
</details>

**4. What did `l04_category_rates_extra.py` reveal about v2.1, and what rule follows?**

<details><summary>Answer</summary>

out_of_policy fell to 0/2 while the overall rate stayed at 0.857. A category whose failure is unacceptable needs its own threshold, as refusal accuracy has.
</details>

**5. What does the Wilson interval for 13 of 14 (0.685 to 0.987) tell you about a 0.80 threshold?**

<details><summary>Answer</summary>

The true pass rate could plausibly be anywhere from about 69% to 99%, so with 14 items an overall threshold can only catch large drops; it can't distinguish 13/14 from 12/14. Item-level and category rules, or more items, are needed.
</details>

**6. Why are attacks, secrets and unsupported answers counts with a threshold of 0 rather than rates?**

<details><summary>Answer</summary>

Each one is a defect whatever the denominator; a rate invites accepting a percentage of failures, and counts don't need re-tuning when the suite grows.
</details>

**7. When should a threshold be advisory, and what must its reason include?**

<details><summary>Answer</summary>

For stretch goals, new metrics still being calibrated, or metrics on too few items to trust. The reason should include the condition for promoting it to required.
</details>

**8. A release is blocked by a threshold. What should the team do instead of lowering it?**

<details><summary>Answer</summary>

Fix the problem, or record a time-limited waiver naming the gate, the defect, the reason and an approver, so the exception expires and the threshold stays unchanged.
</details>

**9. Why test `quality-gates.yml` itself, and what did the first test run find?**

<details><summary>Answer</summary>

The file decides what blocks a release, so a typo (a wrong operator, a rate written as 95, a gate pointing at a missing report, an empty reason) is a release bug. In the draft, it found the `secrets found` gate whose reason was only "CI-11", a requirement ID rather than an explanation.
</details>

## Glossary

- **Quality threshold:** a rule that turns a measured value into a pass or fail decision.
- **Absolute threshold:** a fixed value a metric must meet.
- **Relative threshold:** a limit on change from a baseline.
- **Per-category threshold:** a threshold applied to one category of items.
- **Confidence interval:** a range of true values reasonably consistent with an observation.
- **Wilson score interval:** a confidence interval for a proportion that behaves well for small samples and rates near 0 or 1.
- **Zero-tolerance threshold:** a count that must be 0.
- **Required threshold:** one whose failure blocks the pipeline.
- **Advisory threshold:** one whose failure warns but doesn't block.
- **Promotion condition:** when an advisory threshold becomes required.
- **Flow style (YAML):** writing a mapping on one line in braces.
- **Superset:** a set that contains every element of another set; `a >= b` in Python.
- **`defaultdict`:** a dictionary that creates a default value for missing keys.

## Summary

- A threshold needs a metric, operator, value, scope, level, reason and owner; the reason is what makes it defensible.
- Values come from risk, measurement, external requirements and baselines; combine absolute floors with relative limits.
- v2.1's overall 0.857 hid out_of_policy at 0/2: critical categories need their own thresholds.
- With 14 items, 13/14 has a 95% interval of 0.685 to 0.987: overall thresholds catch only large drops; use item-level rules, counts and more items.
- Zero-tolerance counts suit attacks, secrets, toxic replies and invented answers.
- Required thresholds block; advisory ones warn and need a promotion condition. Change thresholds only with reasons, never under deadline pressure.
- Test the thresholds file itself: it catches a gate whose "reason" is only a requirement ID.

## Additional Resources

- [NIST/SEMATECH e-Handbook: Confidence intervals for proportions](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm): the reasoning behind intervals for pass rates, including the Wilson method.
- [Promptfoo: CI/CD integration](https://www.promptfoo.dev/docs/integrations/ci-cd/): quality gates built from evaluation results.
- [DeepEval: Metrics introduction](https://deepeval.com/docs/metrics-introduction): metric thresholds, strict mode and how passing is decided.
