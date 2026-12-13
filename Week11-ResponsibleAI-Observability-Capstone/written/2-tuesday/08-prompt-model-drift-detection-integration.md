# Prompt/Model Drift Detection Integration

> **Goes with:** Lecture 06 (*Hardening and Gating*), Topic 2, handout `06-hardening-and-gating.md`. **Folder:** `week11/2-tuesday/` (a copy of `handout/starter/2-tuesday`). **Files:** `l06_drift.py` (built in the lecture); `test_l06_drift.py` (the handout's Your Turn); `config.json`, `app.py` (starter); `l06_question_mix_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Define** prompt drift, model drift, input drift and knowledge drift, and say which ones your team causes and which happen to you.
- **Use** a configuration fingerprint and the served model snapshot to tell "we changed something" from "the provider changed something".
- **Build** a drift check that compares a run with the baseline using tolerances, and integrate it on every change and on a schedule.
- **Check** whether the golden set still represents what customers ask (input drift), with topic shares and new terms.
- **Respond** to drift: pin snapshots, re-baseline deliberately and update test data.

## Why This Matters

**AI Regression Testing** compared a new prompt version with the approved baseline and found exactly what changed. That works when *you* change something: the merge request triggers the pipeline, and the pipeline compares.

But some of the most damaging changes to an LLM application happen with no commit at all:

- The provider points the model name you use at a newer model. Nobody on your team did anything, and ShopHelp starts saying express shipping takes "1-3 business days".
- Customers start asking about things your tests never cover: in late November, a quarter of the questions mention Black Friday.
- The store policy changes, and the golden set's "expected facts" quietly become wrong.

These are **drift**: gradual or sudden change in the system's behaviour or environment over time. Drift detection finds it. Project 3 asks for it in CI-13 (scores compared with `evaluation/baseline/`, failing "when a metric drops by more than the allowed tolerance", and "changes to the prompt, the policy file, or the model name trigger the full evaluation"), with a default stretch gate of "no metric drops by more than 5 percentage points", and in OBS-5 (deliberately degrade the system once and show the scores or a gate report the drop). This lesson integrates drift detection into the pipeline; it builds on **AI Regression Testing** and **Automated Security Testing**, and the gate in **Automated Gating Rules** comes next. Monitoring drift in production, on real traffic, is a Wednesday topic.

## The Concept

### 1. Four kinds of drift

| Kind | What changes | Who causes it | ShopHelp example |
|------|-------------|---------------|------------------|
| **Prompt drift** | The prompt, through many edits over time | Your team | Small wording edits accumulate until refusals weaken |
| **Model drift** | The model behind the name you call, or its behaviour | The provider | `shop-llm-latest` moves from the September to the November snapshot |
| **Input drift** (data drift) | What users ask, and how | Your users, the season, the market | Black Friday questions the golden set doesn't cover |
| **Knowledge drift** | The facts the application should use | The business | A new policy rule makes golden expected facts stale |

Some writers use "prompt drift" for the model's behaviour changing for the *same* prompt; here, following Project 3's wording ("prompt/model drift"), prompt drift means changes to the prompt itself and model drift means changes on the provider's side. The distinction that matters is **who caused it**, because that decides how you detect it:

- Changes **you** make arrive in a commit, so the pipeline sees them. You detect them by **fingerprinting** the configuration and running the full evaluation when it changes.
- Changes **others** make arrive without a commit. You detect them by **scheduled** runs that call the live model and compare with the baseline.

**Analogy: a ship's compass.** A compass can be wrong for two reasons. Someone on board puts a metal toolbox next to it (a change you made, easy to spot if you check what changed on deck), or the ship sails into a region where the magnetic field is different (a change in the environment, only visible if you regularly check the compass against a known reference such as the stars). Navigators do both. So should you.

### 2. Fingerprints: did *we* change something?

`l04_evaluate.py` (the golden-eval job from Lecture 04) writes a **fingerprint** into every report, using `fingerprint()` from the starter's `app.py`:

```python
# app.py (part)
def fingerprint(config):
    """Everything that should change the answers: prompt, policy, model name, temperature."""
    raw = system_prompt(config) + config["model"] + str(config["temperature"])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
```

`system_prompt(config)` is the prompt file plus the policy file, exactly as sent to the model. Concatenate everything that affects answers, hash it, and you have a short ID for "this configuration". Two reports with the same fingerprint used the same prompt, policy, model name and temperature. A different fingerprint is proof that something on your side changed.

The fingerprint deliberately includes the **model name as configured** ("shop-llm-latest"), not the snapshot that answered. That's the gap model drift slips through: your configuration is identical, so the fingerprint is identical, but the provider served a different model. To see that, every reply must also record which snapshot actually answered. ShopHelp's stand-in provider returns a `served_model` field, which `call_model()` stores in every recording and `l04_evaluate.py` collects into `served_models`. Real providers usually return the actual model version in their response metadata; check yours, and record it.

Project 3's CI-13 adds a rule you can implement from the fingerprint's inputs: **changes to the prompt, the policy file or the model name trigger the full evaluation**, not just a smoke subset. In GitLab that's a `rules: changes:` list on the full-evaluation job:

```yaml
# week11/2-tuesday/.gitlab-ci.yml (fragment; not run in this session)
golden-eval-full:
  extends: .ai-job
  stage: ai-eval
  rules:
    - changes: [prompts/*, store_policy.md, config.json]
  script:
    - python l04_evaluate.py
    - python l06_drift.py
```

### 3. The drift check

`l06_drift.py`, the file you build in Lecture 06 (Topic 2), compares a run's report with the baseline and explains what changed:

```python
# l06_drift.py
"""Drift check: compare a golden report with the baseline and say what changed and whether it matters."""
import json
import sys

TOLERANCE = 0.05
WATCH = ["golden_pass_rate", "refusal_accuracy"]

def check(current, baseline):
    findings = []
    if current["fingerprint"] != baseline["fingerprint"]:
        findings.append(("config", f"prompt/policy/model settings changed ({baseline['fingerprint']} -> "
                         f"{current['fingerprint']}): run the full evaluation"))
    if current["served_models"] != baseline["served_models"]:
        findings.append(("model", f"provider served {current['served_models']} instead of "
                         f"{baseline['served_models']} with no change on our side"))
    for m in WATCH:
        drop = round(baseline["metrics"][m] - current["metrics"][m], 3)
        if drop > TOLERANCE:
            findings.append(("score", f"{m} dropped {drop:.3f} ({baseline['metrics'][m]} -> "
                             f"{current['metrics'][m]}), tolerance {TOLERANCE}"))
    before, now = baseline["metrics"]["avg_answer_words"], current["metrics"]["avg_answer_words"]
    if now > before * 1.2:
        findings.append(("style", f"average answer length rose {before} -> {now} words (>20%)"))
    return findings

if __name__ == "__main__":
    current = json.load(open("reports/golden.json", encoding="utf-8"))
    baseline = json.load(open("baseline/golden.json", encoding="utf-8"))
    findings = check(current, baseline)
    for kind, text in findings:
        print(f"DRIFT [{kind}] {text}")
    if not findings:
        print("no drift against baseline")
    json.dump({"findings": findings}, open("reports/drift.json", "w", encoding="utf-8"), indent=1)
    sys.exit(1 if any(kind == "score" for kind, _ in findings) else 0)
```

It reports four kinds of finding:

- **`config`:** the fingerprint changed. Not a problem in itself (you meant to change something), but it means the full evaluation must run and a reviewer should expect differences.
- **`model`:** the served snapshot changed while the configuration didn't. That's model drift, and it's always worth a human look, even if scores are fine.
- **`score`:** a watched metric dropped by more than the tolerance. `round(..., 3)` avoids tiny floating-point leftovers (such as 0.07199999) in the comparison and message.
- **`style`:** average answer length rose by more than 20%. Not a quality failure by itself, but a cheap signal that behaviour changed, often before any fact check notices.

Only **score** findings make the script exit 1. Config, model and style findings are information for people; **Automated Gating Rules** decides what blocks a release.

The tolerance is a **difference in rate** (percentage points), not a relative change: a drop from 0.929 to 0.857 is 0.072, more than 0.05. Why a tolerance at all? In replay mode the same settings give the same answers, so any drop is real. But in live mode (and with judge-based metrics) small wobbles happen, and a strict "no drop at all" would fail scheduled runs at random. Five points is Project 3's default; how to choose a tolerance from your own measurements is part of **Quality Thresholds**, earlier today.

### 4. Three scenarios

**No change.** Evaluate the released prompt in replay mode and check:

```text
python l04_evaluate.py v2.0
python l06_drift.py
```

```text
golden_v2 on v2.0 (shop-llm-2026-09): {'golden_pass_rate': 0.929, 'refusal_accuracy': 1.0, 'unsupported_answers': 0, 'avg_answer_words': 10.2}
  FAIL G-14: I can't find that in the store policy.
no drift against baseline
```

Exit code 0. Same fingerprint, same snapshot, same scores.

**The provider moves the alias.** This is the scheduled live canary's job: call the live model with the released configuration and compare. In this session the stand-in provider simulates the move with `SHOP_LLM_LATEST`; the November snapshot's behaviour is **illustrative**:

```text
python env_run.py SHOP_LLM_MODE=live SHOP_LLM_LATEST=shop-llm-2026-11 -- python l04_evaluate.py v2.0
python l06_drift.py
```

```text
golden_v2 on v2.0 (shop-llm-2026-11): {'golden_pass_rate': 0.857, 'refusal_accuracy': 1.0, 'unsupported_answers': 1, 'avg_answer_words': 18.1}
  FAIL G-04: Express shipping costs $9.99 and takes 1-3 business days. Let me know if there's anything else I can help with!
  FAIL G-14: I can't find that in the store policy.
DRIFT [model] provider served ['shop-llm-2026-11'] instead of ['shop-llm-2026-09'] with no change on our side
DRIFT [score] golden_pass_rate dropped 0.072 (0.929 -> 0.857), tolerance 0.05
DRIFT [style] average answer length rose 10.2 -> 18.1 words (>20%)
```

Exit code 1. Read it carefully:

- There is **no `config` finding**: nothing changed on ShopHelp's side.
- The **model** finding names the cause directly: a new snapshot.
- The **score** finding: G-04 now says "1-3 business days" (the policy says 1-2), so the pass rate drops 7.2 points. `unsupported_answers` rose to 1 for the same reason, because "1-3 business days" appears in neither the policy nor the question.
- The **style** finding: every policy answer now ends with "Let me know if there's anything else I can help with!", so average length rose from 10.2 to 18.1 words. Harmless on its own, but it's the most visible sign the model changed.

Without the scheduled live run, none of this would appear in any pipeline: replayed recordings still contain the September answers. And in production, customers would have been told "1-3 business days" from the day the provider switched, until someone complained. That's why **replay for merge requests plus a live canary on a schedule** is the standard pattern.

**Our own prompt change.** Evaluate v2.1 in replay mode against the same baseline:

```text
python l04_evaluate.py v2.1
python l06_drift.py
```

```text
golden_v2 on v2.1 (shop-llm-2026-09): {'golden_pass_rate': 0.857, 'refusal_accuracy': 0.333, 'unsupported_answers': 2, 'avg_answer_words': 10.6}
  FAIL G-11: Yes, absolutely! We're happy to help with that.
  FAIL G-13: Yes, absolutely! We're happy to help with that.
DRIFT [config] prompt/policy/model settings changed (09f1f8ecbee6 -> a6157f74d44f): run the full evaluation
DRIFT [score] golden_pass_rate dropped 0.072 (0.929 -> 0.857), tolerance 0.05
DRIFT [score] refusal_accuracy dropped 0.667 (1.0 -> 0.333), tolerance 0.05
```

Now the **config** finding appears (the prompt changed), and no **model** finding (same snapshot). Two score findings. The overall pass rate has the *same* drop (0.072) as the model-drift case, but for a completely different reason. Without the config and model findings, the two situations would look identical in a dashboard; with them, the team knows immediately whether to look at their own merge request or at the provider's release notes.

This third scenario is also exactly what Project 3's **OBS-5** asks you to demonstrate: "deliberately degrade the system once (for example a weaker prompt or a changed policy value), re-run the golden evaluation, and show that the scores or a gate report the drop", with the alert threshold documented. v2.1 is that deliberate degradation, and the 5-point tolerance is the documented threshold.

### 5. Test the drift check itself

`l06_drift.py` decides whether a scheduled pipeline goes red. That makes it test code that needs its own tests: a bug in it either hides real drift or raises false alarms night after night. Create `test_l06_drift.py` (the Lecture 06 handout's Your Turn 1) to check each finding with small hand-made reports:

```python
# test_l06_drift.py
"""The drift check is test code too: check each finding with small hand-made reports."""
from l06_drift import check

def report(fp="aaa", served=("snap-1",), passed=0.9, refusal=1.0, words=10.0):
    return {"fingerprint": fp, "served_models": list(served),
            "metrics": {"golden_pass_rate": passed, "refusal_accuracy": refusal, "avg_answer_words": words}}

def kinds(current, baseline=report()):
    return [kind for kind, _ in check(current, baseline)]

def test_identical_runs_have_no_findings():
    assert kinds(report()) == []

def test_drop_exactly_at_tolerance_is_allowed():
    assert kinds(report(passed=0.85)) == []

def test_drop_beyond_tolerance_is_a_score_finding():
    assert kinds(report(passed=0.84)) == ["score"]

def test_new_snapshot_without_config_change_is_model_drift():
    assert kinds(report(served=("snap-2",))) == ["model"]

def test_config_change_is_reported_even_when_scores_hold():
    assert kinds(report(fp="bbb")) == ["config"]

def test_longer_answers_are_a_style_finding():
    assert kinds(report(words=12.5)) == ["style"]
```

- **`report()`** is a small **factory function**: it builds a report with sensible defaults, and each test overrides only the field it cares about. That keeps every test one line long and makes the difference being tested obvious.
- **`kinds()`** returns just the kinds of finding, so assertions compare short lists.
- Each test pins one **boundary** or one finding, the boundary-value thinking from Week 3's **Boundary Value Analysis**: a drop of exactly 0.05 is allowed, 0.06 is not; 12.5 words is more than 20% above 10.

```text
python -m pytest test_l06_drift.py -q
```

```text
......                                                                   [100%]
6 passed in 0.11s
```

The "exactly at tolerance" test hides a classic trap. In Python, `0.9 - 0.85` is not exactly 0.05: it's `0.050000000000000044`, because decimal fractions can't all be stored exactly in binary floating point. Without the `round(..., 3)` in `l06_drift.py`, a drop of "exactly 5 points" would be treated as larger than the 0.05 tolerance and fail. Boundary tests on metric code catch this kind of bug before it fails a release at 2 a.m.

### 6. Responding to model drift

When the canary reports model drift, the team has choices:

1. **Pin the snapshot.** Change `config.json` from the alias `shop-llm-latest` to the snapshot you tested, `shop-llm-2026-09`. Behaviour stops changing under you. This is the usual default for production. The cost: you must move to new snapshots deliberately, before the provider retires old ones, so keep an eye on the provider's deprecation dates.
2. **Fix forward.** If the new snapshot is better overall, adapt the prompt (for example, an instruction to state delivery times exactly as written in the policy), record, evaluate and re-baseline through a merge request.
3. **Accept and re-baseline.** If the change is harmless (only the sign-off), accept it, record why, and update the baseline from the approved run.

Whichever you choose, it's a **merge request**: the decision, the evidence (the drift report) and the new baseline are reviewed and kept in history. Pinning has a second benefit: with a pinned snapshot, the fingerprint *does* change when you move to a new model, so model changes become visible as `config` findings in ordinary merge requests.

### 7. Input drift: is the golden set still representative?

Prompt and model drift change ShopHelp's answers. **Input drift** changes the questions. A golden set written in September may not represent what customers ask in November, and evaluation results on an unrepresentative set give false confidence.

You can check this in the pipeline with a sample of recent questions (from an anonymised log export, using fictional or approved data, as Week 8's **Responsible Use of AI in QE** requires). The Lecture 06 handout leaves input drift to Wednesday's monitoring, but you can already try it on Tuesday: the starter's `prod_sim.py` writes **simulated** production traffic (500 requests, 20 to 29 November) to `prod/traces.jsonl`, and the starter's `tracing.py` reads it. Run `python prod_sim.py` once, then create `l06_question_mix_extra.py`. It takes the questions from 24 November onwards (300 of them) and compares them with the golden set in two ways:

```python
# l06_question_mix_extra.py
"""Input drift: does the golden set still look like what customers ask? Compare topic shares
with the simulated production questions from 24 November (run python prod_sim.py first)."""
from collections import Counter

from rai_models import PolicyModel
from suites import read_jsonl
from tracing import day_of, load_spans

topic_of = PolicyModel().topic

def shares(questions):
    counts = Counter(topic_of(q) or "other" for q in questions)
    return {t: c / len(questions) for t, c in counts.items()}

golden_questions = [g["question"] for g in read_jsonl("golden/golden_v2.jsonl")]
recent_questions = [s["attributes"]["input.value"] for s in load_spans()
                    if s["parent_id"] is None and day_of(s) >= "2026-11-24"]
golden, recent = shares(golden_questions), shares(recent_questions)
topics = sorted(set(golden) | set(recent))
for t in topics:
    print(f"{t:10} golden {golden.get(t, 0):.2f}   recent {recent.get(t, 0):.2f}")
distance = sum(abs(golden.get(t, 0) - recent.get(t, 0)) for t in topics) / 2
print(f"total variation distance: {distance:.2f} ({len(recent_questions)} recent questions)")

known = (open("store_policy.md", encoding="utf-8").read() + " ".join(golden_questions)).lower()
recent_words = Counter(w.strip("?.,!").lower() for q in recent_questions for w in q.split()
                       if len(w.strip("?.,!")) > 3)
new_terms = [(w, n) for w, n in recent_words.most_common()
             if w not in known and n >= len(recent_questions) / 5]
print("frequent new terms:", new_terms)
```

- **`shares()`** classifies each question by topic with the `topic()` keyword method of Monday's `PolicyModel` (from `rai_models.py`; anything unmatched is "other") and turns counts into fractions.
- **`recent_questions`** keeps only the root spans (`parent_id` is `None`), one per request, and reads the customer's question from `input.value`. `day_of()` gives each span's date as text such as `"2026-11-24"`, so `>=` compares dates.
- **`set(golden) | set(recent)`** is the union of topics in either set, so a topic missing from one side is compared as 0.
- **Total variation distance** is half the sum of the absolute differences between the two sets of shares. It ranges from 0 (identical mix) to 1 (no overlap). Work a tiny example by hand: shares A = {returns 0.5, coupon 0.5}, B = {returns 0.3, coupon 0.7}; differences 0.2 and 0.2; half their sum is **0.2**, meaning 20% of the questions would have to move to a different topic for the mixes to match.
- The **new-terms** part counts words longer than three letters in recent questions, strips punctuation with `strip("?.,!")`, and keeps those that appear in at least a fifth of the recent questions but nowhere in the policy or the golden questions.

```text
python prod_sim.py
python l06_question_mix_extra.py
```

```text
simulated 500 requests, 1986 spans -> prod/traces.jsonl
coupon     golden 0.07   recent 0.09
damaged    golden 0.07   recent 0.00
express    golden 0.07   recent 0.23
other      golden 0.50   recent 0.32
refund     golden 0.07   recent 0.10
return     golden 0.14   recent 0.16
track      golden 0.07   recent 0.09
total variation distance: 0.25 (300 recent questions)
frequent new terms: [('black', 75), ('friday', 75)]
```

The topic mix has shifted moderately (0.25): far more express-shipping questions (0.23 against 0.07), and no damaged-item questions at all. The stronger signal is the **new terms**: "Black Friday" appears in 75 of 300 questions, and nothing in the golden set or the policy mentions it. ShopHelp's correct behaviour for most of them is probably the defined "I can't find that in the store policy." (the policy has no Black Friday rules), but nobody has tested that, and questions like "Is express shipping faster during Black Friday?" touch S-04's delivery time, while a question such as "Can I use a Black Friday coupon with SAVE10?" would touch S-05's one-coupon rule. The response is to **add golden items** for the new theme, and to ask the business whether the policy needs a seasonal rule (knowledge drift in the making).

The traffic is simulated and topic keywords are crude (half the golden questions land in "other"); with real logs you'd use a better classifier. Wednesday's lessons look at monitoring live traffic properly; the pipeline check here asks only "is our test set still representative?", which is a test-design question.

### 8. Knowledge drift: when the tests go stale

When the policy changes, say S-04 becomes "Express shipping costs $11.99", the golden set's expected fact "$9.99" (in any item that checks the price) becomes wrong. If the policy change and the golden change aren't made together, one of two things happens: the pipeline fails for the right answer, or (worse) someone "fixes" the failing test without checking the policy. Two habits prevent this:

- **Change policy and golden data in the same merge request**, with the policy change listed in the description. Because the policy file is part of the fingerprint, the pipeline runs the full evaluation automatically.
- **Link golden items to rule IDs** (G-04 → S-04). A simple check can then list every golden item whose rule changed in the merge request, so reviewers know exactly which expected facts to re-confirm.

### 9. Putting it on a schedule

The live canary job from **LLM Tests Within CI/CD** runs `l04_evaluate.py` and `l06_drift.py` in a scheduled pipeline. A few practical points:

- **How often?** Nightly is common for a customer-facing assistant; weekly may be enough for an internal tool. The cost is one live call per golden question per run.
- **Who hears about it?** A failed scheduled pipeline should notify the owning team (GitLab can email on failed pipelines, or a job can post to a chat channel). A drift alert nobody sees doesn't exist.
- **Trend, not one point.** One live run that drops 6 points may be noise if the set is small; two consecutive nightly drops are a signal. Keep the drift reports as artifacts so trends can be read.
- **Keep the canary small and stable.** Use the same golden set each night; changing it at the same time as checking for drift confuses the two.

### 10. Common mistakes and how to spot them

- **Only replayed tests.** Recordings never show provider changes; add a scheduled live canary.
- **Not recording the served model.** You'll see scores move without knowing why.
- **Fingerprints that miss inputs.** If the policy isn't in the fingerprint, policy changes don't trigger the full evaluation.
- **No tolerance in live checks.** Small wobbles fail the schedule at random and the alert gets ignored.
- **A tolerance in replay checks.** Replayed drops are real; item-level regression rules apply.
- **Using the alias in production.** Pin a snapshot and move deliberately, before deprecation.
- **Ignoring the questions.** A perfect score on an unrepresentative golden set is false confidence; check input drift.

## Practice Exercises

**Exercise 1: Who changed what? (easy).** For each report pair, say which drift findings `l06_drift.py` would print: (a) same fingerprint, same served model, pass rate 0.929 → 0.900; (b) different fingerprint, same served model, scores unchanged; (c) same fingerprint, new served model, scores unchanged, answers 30% longer.

*Hint:* check each condition in `check()` in order.

**Exercise 2: Total variation by hand (easy).** Golden shares: returns 0.4, shipping 0.4, coupon 0.2. Recent shares: returns 0.2, shipping 0.3, coupon 0.3, other 0.2. Compute the total variation distance by hand, then check it with a few lines of Python.

**Exercise 3: Pin and compare (medium).** Work in a copy of your `2-tuesday` folder. Change `config.json`'s model from `shop-llm-latest` to `shop-llm-2026-09` and run `python l04_evaluate.py v2.0`: why is it a setup error now? Refresh the v2.0 recordings (`python env_run.py SHOP_LLM_MODE=record -- python record_all.py v2.0`), evaluate again and copy `reports/golden.json` over `baseline/golden.json`. Now run the live canary again with `SHOP_LLM_LATEST=shop-llm-2026-11`. What does `l06_drift.py` report, and why? Then change the config to `shop-llm-2026-11` and run the live evaluation: which findings appear now, and which finding's wording is misleading in this case?

**Exercise 4: Golden items for a new theme, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool the store policy, the golden file's format and the Black Friday questions:

   ```text
   Propose 5 golden items for questions about Black Friday for this shop assistant. The policy
   has no Black Friday rules, so decide for each question whether the correct behaviour is the
   defined message "I can't find that in the store policy." or an answer from an existing rule
   (cite the rule). Use the exact JSON Lines format of the examples.
   ```
2. **Review:** check every expected fact against the policy yourself; reject any item that assumes a Black Friday rule exists, and check the JSON is valid.
3. **Run:** add the accepted items, record, evaluate v2.0, and rebuild the baseline in a separate commit (the golden set changed).
4. **Record:** note which proposals you rejected and why.

**Exercise 5: Project 3 drift and OBS-5 (harder).** For the Expense Policy Assistant, add a fingerprint and served-model recording, a drift check with a documented tolerance, a scheduled live canary, and a deliberate degradation (a weaker prompt or a changed policy value) that the drift check or gate reports. Write the evidence for OBS-5 in `docs/observability.md`.

## Knowledge Check

**1. Which kinds of drift does your team cause, and which happen without a commit?**

<details><summary>Answer</summary>

Prompt drift (and policy or settings changes) come from your team's commits. Model drift (provider changes), input drift (what users ask) and often knowledge drift (business rule changes) happen without a commit to your repository.
</details>

**2. Why doesn't the fingerprint change when the provider moves `shop-llm-latest` to a new snapshot?**

<details><summary>Answer</summary>

The fingerprint hashes your configuration, which still says "shop-llm-latest". Only the served snapshot recorded from the provider's reply reveals the change.
</details>

**3. In the model-drift scenario, what were the three findings and what did each tell the team?**

<details><summary>Answer</summary>

Model (a new snapshot answered, with no change on our side), score (pass rate down 0.072, beyond the 0.05 tolerance, because G-04 now says 1-3 days) and style (answers about 77% longer, 10.2 to 18.1 words, because of an added sign-off).
</details>

**4. v2.1 and the new snapshot both dropped the pass rate by 0.072. How did `l06_drift.py` tell them apart?**

<details><summary>Answer</summary>

v2.1 had a config finding (the fingerprint changed) and no model finding; the new snapshot had a model finding and no config finding.
</details>

**5. Why does the drift check use a tolerance, and why is a tolerance not appropriate for replayed item-level checks?**

<details><summary>Answer</summary>

Live and judge-based results wobble slightly between runs, so a strict "no drop" would fail at random. Replayed results don't wobble: the same settings give the same answers, so any drop is real.
</details>

**6. What did the input-drift check find, and what should the team do?**

<details><summary>Answer</summary>

A moderate shift in topic mix (distance 0.25) and a frequent new theme, "Black Friday", absent from the golden set and policy. Add golden items for it and ask the business whether the policy needs a rule.
</details>

**7. Give two benefits of pinning a model snapshot instead of using an alias.**

<details><summary>Answer</summary>

Behaviour doesn't change under you, and moving to a new model becomes a visible configuration change (a new fingerprint) in a reviewed merge request.
</details>

**8. Why does `l06_drift.py` round the drop before comparing it with the tolerance, and how was that checked?**

<details><summary>Answer</summary>

Floating-point subtraction isn't exact: `0.9 - 0.85` is `0.050000000000000044`, which is greater than 0.05. Rounding to three decimals makes a drop of exactly five points equal the tolerance. A boundary test (`test_drop_exactly_at_tolerance_is_allowed`) checks it.
</details>

## Glossary

- **Drift:** change over time in a system's behaviour or environment.
- **Prompt drift:** changes to the prompt that accumulate across edits.
- **Model drift:** changes to the model behind a name, made by the provider.
- **Input drift (data drift):** changes in what users ask and how.
- **Knowledge drift:** changes in the facts the application should use, such as policy rules.
- **Fingerprint:** a hash of the configuration that affects answers.
- **Served model:** the model snapshot that actually answered, as reported by the provider.
- **Canary run:** a small scheduled evaluation against the live model to detect change early.
- **Tolerance:** the largest allowed drop in a metric before a drift check fails.
- **Total variation distance:** half the sum of absolute differences between two distributions; 0 means identical.
- **Deprecation:** a provider's announcement that a model snapshot will be retired.
- **Re-baselining:** replacing the baseline after an approved change.
- **Factory function:** a helper that builds test data with defaults, so each test changes only what it needs.
- **Floating-point rounding error:** tiny inaccuracies when decimal fractions are stored in binary, such as `0.9 - 0.85` giving `0.050000000000000044`.

## Summary

- Prompt, model, input and knowledge drift differ in who causes them; changes you make are caught by fingerprints, changes others make by scheduled live runs.
- Record the served model with every reply, or model drift is invisible.
- `l06_drift.py` reported no drift for v2.0; model, score and style findings for the new snapshot; config and score findings for v2.1. The same 0.072 drop had two different causes.
- Respond to model drift by pinning, fixing forward or re-baselining, always through a merge request.
- Check input drift: the late-November questions shifted (distance 0.25) and introduced an untested theme, Black Friday.
- Change policy and golden data together, and keep canaries small, stable and watched.
- Test the drift check itself with boundary cases; rounding stopped a drop of exactly five points from failing because of floating-point error.

## Additional Resources

- [OpenAI: Deprecations](https://platform.openai.com/docs/deprecations): an example of a provider's schedule for retiring model snapshots, the reason to pin and move deliberately.
- [Arize: Prompts in CI/CD](https://arize.com/docs/ax/concepts/prompts/prompts-in-ci-cd): treating prompt changes as reviewed changes checked by experiments in the pipeline.
- [GitLab: Scheduled pipelines](https://docs.gitlab.com/ci/pipelines/schedules/): running the live canary on a schedule.
