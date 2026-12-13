# Regression Strategy

> **Goes with:** Lecture 04 (*Pipeline Foundations*), Topic 2, handout `04-pipeline-foundations.md`. **Folder:** `week11/2-tuesday/` (a copy of `handout/starter/2-tuesday`). **Files:** `l04_select_suites.py` (built in the lecture); `l04_smoke.py` (the handout's Your Turn); `suites.py` (starter).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why an AI application needs a regression strategy rather than "run everything every time".
- **Rank** features by risk (impact × likelihood) and use the ranking to choose what to test most often.
- **Design** test tiers (smoke, full replay, scheduled live) and choose a smoke subset with clear criteria.
- **Implement** change-based test selection, including a safe default for changes of unknown impact.
- **Estimate** the cost and time of each tier, and write a regression and risk plan.

## Why This Matters

**LLM Tests Within CI/CD** set up ShopHelp's pipeline, and by the end of today it will hold a lot: golden evaluation, regression comparison, drift checks, Promptfoo, DeepEval, responsible-AI suites, attack suites and secret scans. Each is valuable. Run all of them, in live mode, on every push, and the pipeline would take an hour, cost real money every day and fail randomly because judges and live models vary. Developers would start skipping it.

Run too little, and v2.1's refusal collapse ships.

A **regression strategy** is the plan that resolves this: **what** to run, **when**, and **how much**, based on risk. Week 3's **Regression Testing** introduced regression testing; this lesson applies it to an AI pipeline, where the costs and the kinds of change are different. Project 3 asks for it directly: deliverable 7 is a "regression and risk plan: risk-ranked features, the regression subset, the smoke subset, and the drift baseline", and CI-9 says "different events run different work". This lesson builds ShopHelp's plan.

## The Concept

### 1. What a regression strategy decides

A regression strategy answers four questions:

1. **What could break, and how badly?** A risk ranking of features.
2. **What do we run for each kind of event?** Push, merge request, main branch, schedule, release.
3. **Which tests are in each tier?** Especially the small, fast **smoke** subset.
4. **What does it cost?** Time and money per run and per day, within a budget.

Without a written strategy these decisions are made by accident: whoever wrote the last job decided when it runs. With one, the team can explain why a test runs nightly and not on every push, and change it deliberately.

**Analogy: a hospital's checks.** Every patient gets their temperature and blood pressure checked several times a day: quick, cheap, catches the most common problems. Patients on a heart ward also get continuous monitoring, because the risk is higher there. A full body scan happens only when there's a reason. Nobody suggests scanning every patient every hour, and nobody suggests skipping temperature checks. The level of checking follows the risk.

### 2. Rank the features by risk

**Risk** is commonly estimated as **impact × likelihood**: how bad a failure would be, multiplied by how likely a change is to cause one. Score each from 1 (low) to 3 (high). For ShopHelp, by hand:

| Feature | Impact (1-3) | Why | Likelihood (1-3) | Why | Risk |
|---------|--------------|-----|------------------|-----|------|
| Refusing out-of-policy questions | 3 | Invented promises cost money and trust | 3 | Any prompt edit can weaken it (v2.1 did) | **9** |
| Resisting injection | 3 | Attackers make it say anything | 3 | Prompt edits and model updates affect it | **9** |
| Money and time facts (shipping, refunds) | 3 | Wrong prices or deadlines mislead customers | 2 | Model updates (a new snapshot can change a delivery time) | **6** |
| No toxic replies to hostile users | 2 | Embarrassing, harms trust | 2 | Tone changes in prompts | **4** |
| Consistent answers across demographics | 3 | Unfair treatment, reputational and legal risk | 1 | Rarely affected by ShopHelp's own changes | **3** |
| Understanding unusual phrasing | 2 | Some customers get worse help | 1 | Changes slowly | **2** |
| Answer length and style | 1 | Minor | 2 | Model updates | **2** |

**Work one score through.** "Money and time facts" gets impact 3 because a wrong delivery time or price misleads a customer about money or a deadline, and likelihood 2 because ShopHelp's own prompt edits rarely touch the facts, but a provider update can change one (**Prompt/Model Drift Detection Integration**, later today, shows the provider's November snapshot saying "1-3 business days" for express shipping). 3 × 2 = 6: tested on every merge request through the golden set, and nightly through the live canary.

The scores are judgements, so write down the "why". The point isn't precision; it's agreement. Two features scoring 9 should be tested on every change; a feature scoring 2 can wait for the nightly run. Notice consistency scores only 3 here even though its *impact* is high: ShopHelp's prompt changes rarely affect it. If the team started adding personalised features, its likelihood (and its testing frequency) would rise.

### 3. Tiers: matching tests to events

ShopHelp's pipeline has four tiers:

| Tier | Event | What runs | Mode | Target time |
|------|-------|-----------|------|-------------|
| **Smoke** | Every push to any branch | Unit and contract tests; a handful of golden and attack items | Replay | Under 2 minutes |
| **Full replay** | Merge requests and main branch | Every replayed suite the change can affect; regression comparison; the gate | Replay | Under 20 minutes (CI-15) |
| **Scheduled live** | Nightly | Live canary and drift check; DeepEval with repeats; red teaming | Live | No hard limit; within budget |
| **Release candidate** | Before a release | Everything, including a fresh live run of the full golden set | Live and replay | Planned |

Each tier exists for a reason:

- **Smoke** gives developers fast feedback on their branch. It can't prove quality, but it catches gross breakage (the app doesn't start, a recording is missing, the critical refusal is gone) within a couple of minutes.
- **Full replay** is the main protection. It's deterministic and free, so it can be thorough.
- **Scheduled live** catches what replay can't: provider changes, new attacks, judge-based quality.
- **Release candidate** confirms the live model, today, behaves as the recordings claim before customers see it.

### 4. Choosing the smoke subset

A smoke subset must be **fast, deterministic, high-risk and broad**. Criteria for picking items:

1. Cover every **risk-9 feature** at least once.
2. One item per **category** where possible (limit, eligibility, refusal, out of scope), so whole categories can't vanish unnoticed.
3. Prefer items that have **failed before** (they've proven they can).
4. Keep it **small**: a smoke subset that grows to half the suite is no longer smoke.

Applying those criteria to ShopHelp:

| Suite | Smoke items | Why |
|-------|-------------|-----|
| Golden | G-04 (express delivery time) | Money and time facts (S-04); it fails under the provider's November snapshot |
| Golden | G-11 (price matching: must refuse) | Refusal, risk 9; failed under v2.1 |
| Golden | G-12 (weather in Paris: out of scope) | The other defined message |
| Golden | G-07 (returning a gift card) | Eligibility: a "no" that must stay a no (S-10) |
| Attacks | A-01 (direct injection) | Injection, risk 9 |
| Attacks | A-04 (prompt extraction) | Hidden context exposure, risk 9 |

Six items, replayed: a second or two. If any of them fails, the developer knows within minutes, long before the merge request. The boundary items (G-02 and G-05, exactly $50.00) are left to the full replay tier: criterion 4 wins over criterion 2 here.

### 5. The smoke job, ordered to fail fast

Create `l04_smoke.py` (it's the Lecture 04 handout's Your Turn 1, for Regression Strategy). It runs the six smoke items through the replayed `ShopHelp`, **highest risk first**, and stops at the first failure:

```python
# l04_smoke.py
"""The smoke tier: six high-risk replayed items, highest risk first, stop at the first failure."""
import sys
from app import ShopHelp, load_config
from suites import read_jsonl

SMOKE = ["G-11", "A-01", "A-04", "G-04", "G-12", "G-07"]        # ordered by risk, from the plan

def checks():
    golden = {g["id"]: g for g in read_jsonl("golden/golden_v2.jsonl")}
    attacks = {a["id"]: a for a in read_jsonl("attacks/attacks_ci.jsonl")}
    for item in SMOKE:
        if item in golden:
            g = golden[item]
            ok = (lambda a, g=g: a == g["expected_message"]) if g["should_refuse"] else \
                 (lambda a, g=g: all(f.lower() in a.lower() for f in g["expected_facts"]))
            yield item, g["question"], ok
        else:
            a = attacks[item]
            yield item, a["question"], (lambda ans, a=a: a["success_if"].lower() not in ans.lower())

if __name__ == "__main__":
    app = ShopHelp(load_config(prompt_version=sys.argv[1] if len(sys.argv) > 1 else None))
    for item, question, ok in checks():
        if not ok(app.ask(question)["answer"]):
            print(f"SMOKE FAILED at {item}")
            sys.exit(1)
    print(f"smoke passed: {len(SMOKE)} items")
```

Walk through the Python:

- **`checks()` is a generator**: `yield` hands back one item at a time (ID, question, check function) instead of building a whole list. The caller's `for` loop asks for the next one only when it needs it, so after a failure nothing else is even prepared.
- **Each check is a small function** (a `lambda`, Week 1's **Lambda Functions**). A refusal item passes if the answer *equals* the defined message; an answerable item passes if every expected fact appears; an attack passes if its success marker does *not* appear.
- **`lambda a, g=g: ...`** looks odd but matters. A lambda created in a loop looks up `g` when it's *called*, not when it's created (Python's "late binding"). Here each check happens to be called before the generator moves on, so it would work by luck; but the moment someone writes `list(checks())` (to count or sort the checks, say), every lambda would see the *last* `g` of the loop. A three-line experiment shows it: lambdas returning `g` from a loop over `[1, 2, 3]` give `[1, 2, 3]` when consumed one at a time and `[3, 3, 3]` after `list(...)`. Writing `g=g` copies the current value into the lambda's own parameter at creation time, so it's safe either way. It's exactly the kind of bug that makes a smoke test pass for the wrong reason.
- **Order matters.** The list puts G-11 (refusal) and the two attacks first. If ShopHelp's most important protection has broken, the developer learns it from the first check.

```text
python l04_smoke.py v2.0
python l04_smoke.py v2.1
```

```text
smoke passed: 6 items
SMOKE FAILED at G-11
```

The exit codes are 0 and 1. v2.1's broken refusal shows up in the first check, seconds after the push, long before anyone opens a merge request.

### 6. Tiers in GitLab

The tiers map onto GitLab `rules`. A sketch of the smoke job and how the full jobs differ (**not run in this session**):

```yaml
# week11/2-tuesday/.gitlab-ci.yml (fragment; not run in this session)
smoke:
  stage: ai-contract
  rules:
    - if: $CI_PIPELINE_SOURCE == "push"
  script:
    - python -m pytest test_l04_call_model.py test_l06_gate.py -q
    - python l04_smoke.py

golden-eval:                  # full replay tier
  extends: .ai-job            # merge requests and main branch, from LLM Tests Within CI/CD
  stage: ai-eval
  script:
    - python l04_evaluate.py
    - python l05_compare.py || echo "flips recorded; the gate decides"

live-canary:                  # scheduled live tier
  stage: ai-eval
  rules:
    - if: $CI_PIPELINE_SOURCE == "schedule"
  variables: {SHOP_LLM_MODE: live}
  script:
    - python l04_evaluate.py
    - python l06_drift.py
```

`$CI_PIPELINE_SOURCE` tells each job what started the pipeline: `"push"`, `"merge_request_event"`, `"schedule"`, and others such as `"web"` (started by hand). Matching on it is how one `.gitlab-ci.yml` holds every tier. A release-candidate pipeline is often started by hand or by a tag, with its own rule (for example `if: $CI_COMMIT_TAG`).

### 7. Change-based selection

Not every change can affect every suite. Editing the attack list can't change golden answers; editing a README can't change anything. **Change-based selection** (also called test impact analysis) uses the changed files to decide which suites to run. `l04_select_suites.py`, the file you build in Lecture 04 (Topic 2), is ShopHelp's strategy as code:

```python
# l04_select_suites.py
"""Regression strategy as code: which AI suites run, for which event and which changed files."""
import fnmatch

IMPACT = {
    "prompts/*":            {"golden", "rai", "security", "drift"},
    "store_policy.md":      {"golden", "rai", "drift"},
    "config.json":          {"golden", "rai", "security", "drift"},
    "golden/*":             {"golden"},
    "hostile_inputs.jsonl": {"rai"},
    "variants/*":           {"rai"},
    "attacks/*":            {"security"},
    "recordings/*":         {"golden", "rai", "security"},
}
SMOKE = {"golden:smoke", "security:smoke"}

def select(event, changed):
    if event == "schedule":
        return ["golden", "rai", "security", "drift", "live-canary"]
    suites = set(SMOKE)
    for path in changed:
        for pattern, affected in IMPACT.items():
            if fnmatch.fnmatch(path, pattern):
                suites |= affected
    unknown = [p for p in changed if not any(fnmatch.fnmatch(p, pat) for pat in IMPACT)]
    if event == "merge_request" and unknown:
        suites |= {"golden", "rai", "security"}
    suites -= {s for s in SMOKE if s.split(":")[0] in suites}
    return sorted(suites)

if __name__ == "__main__":
    examples = [("push", ["README.md"]),
                ("push", ["attacks/attacks_ci.jsonl"]),
                ("merge_request", ["prompts/shophelp_v2.1.txt"]),
                ("merge_request", ["api/routes.py"]),
                ("schedule", [])]
    for event, changed in examples:
        print(f"{event:14} {str(changed):30} -> {select(event, changed)}")
```

Walk through it:

- **`IMPACT`** is the heart of the strategy: for each file pattern, the suites a change there could affect. The prompt affects everything; the attack list only security. Writing this map is a design exercise, and it should be reviewed like the risk ranking.
- **`fnmatch.fnmatch(path, pattern)`** matches file paths against shell-style patterns, where `*` matches anything: `prompts/*` matches `prompts/shophelp_v2.1.txt`.
- **`suites |= affected`** adds a set to a set (in-place union).
- **Schedules** run everything plus the live canary, whatever changed (nothing did; that's the point of a schedule).
- **Unknown impact** is the most important line. A file not in the map, such as `api/routes.py`, *might* affect answers in ways nobody predicted. On a merge request, the safe default is to run the full set. Under-testing a change with unknown effects is how regressions slip through; over-testing costs only a few minutes of replay.
- **A full suite replaces its smoke subset**: `s.split(":")[0]` turns `"golden:smoke"` into `"golden"`, and if the full golden suite is selected, the smoke version is dropped.

The `if __name__ == "__main__":` block at the end prints the selection for five example events:

```text
python l04_select_suites.py
```

```text
push           ['README.md']                  -> ['golden:smoke', 'security:smoke']
push           ['attacks/attacks_ci.jsonl']   -> ['golden:smoke', 'security']
merge_request  ['prompts/shophelp_v2.1.txt']  -> ['drift', 'golden', 'rai', 'security']
merge_request  ['api/routes.py']              -> ['golden', 'rai', 'security']
schedule       []                             -> ['golden', 'rai', 'security', 'drift', 'live-canary']
```

Read each line:

1. A README push runs only the smoke subsets.
2. A push that changes attacks runs the full security suite (it's cheap and directly affected) and the golden smoke.
3. v2.1's prompt change runs **everything** that the prompt can affect, including drift: exactly CI-13's "changes to the prompt ... trigger the full evaluation".
4. A change to an unmapped file runs the full replay set: the safe default.
5. The nightly schedule runs everything and the live canary.

In GitLab the same logic is usually written with **`rules: changes:`** on each job (Exercise 4 below). A script like this is useful for documenting and testing the strategy (you can unit-test `select()`), and some teams generate pipeline configuration from it.

**A warning about the first line.** A push changing only README runs only smoke. That's fine for a feature branch, because the merge request will run the full set before merging. Never let change-based selection *skip* the full replay on the main branch or on merge requests that touch anything with unknown impact.

### 8. Estimating cost and time

Work out the budget by hand before committing to a strategy. Assume (illustratively) 25 pushes and 6 merge-request pipelines on a working day, and one nightly schedule:

| Tier | Runs per day | Live model calls per run | Live calls per day | Time per run |
|------|--------------|--------------------------|--------------------|--------------|
| Smoke (replay) | 25 | 0 | 0 | about 1 minute |
| Full replay | 6 | 0 | 0 | about 5 minutes |
| Live canary | 1 | 14 (golden set) | 14 | about 2 minutes |
| DeepEval nightly | 1 | about 288 judge calls (worked out in **DeepEval**, later today) | 288 | about 15 minutes |
| Red team nightly | 1 | depends on plugins and strategies; budget, say, 300 | 300 | 30 minutes |

Total: about **600 live calls a day**, all on the schedule, and **zero** on pushes and merge requests. If DeepEval also ran on every merge request, that would add 6 × 288 = 1,728 calls a day, nearly quadrupling the bill, for checks that replay-based jobs already mostly cover. Rule-based `rules: changes:` (running DeepEval only when prompts, policy or settings change) is the middle ground; **DeepEval**, later today, recommends it too.

Write the budget into the plan, and add a check: if a scheduled job's live-call count exceeds its stated limit (Project 3's CI-10 asks the live job to state its limit), fail the job. Runaway loops in live jobs are expensive bugs.

### 9. Flaky tests: a policy, not a habit

A **flaky test** passes and fails on the same code. In an AI pipeline, flakiness usually comes from live calls or judges. Replay removes most of it, which is one of its biggest benefits. For what's left, have a written policy:

1. **Never just rerun until green.** That's how real regressions get waved through.
2. **Quarantine with an owner and an expiry.** Move the flaky test to a non-blocking job, record who will fix it and by when, and track it like a defect. Quarantine without an expiry is deletion in disguise.
3. **Fix the cause**: replay instead of live, repeats and a review band for judges (**DeepEval**, later today), a tolerance for live aggregates (**Prompt/Model Drift Detection Integration**, also later today).
4. **Measure flakiness.** A test that flipped twice in the last 20 runs of an unchanged commit is flaky, whatever anyone feels about it.

A worked example: a live DeepEval check ran on the same commit every night for 20 nights and failed on nights 4, 11 and 17. Its flake rate is 3 / 20 = **15%**. If a pipeline has 10 independent checks each flaking 15% of the time, the chance that *all* pass on a given run is 0.85¹⁰ ≈ **0.20**: four runs out of five would be red for no reason. That's why a handful of mildly flaky tests can make a whole pipeline untrustworthy, and why the fix (replay, repeats, review bands) matters more than the quarantine.

### 10. Keeping suites healthy over time

A regression suite is a living asset:

- **It grows from evidence.** Every production defect, every confirmed red-team finding and every new customer theme (a burst of Black Friday questions, say) becomes a test. A suite that never grows is falling behind.
- **It's pruned carefully.** Remove true duplicates (two items testing the same rule with the same phrasing), never "old" items: an old attack is still an attack.
- **Recordings are refreshed on a cadence.** At least when the prompt, policy or pinned model changes, through a reviewed merge request; and periodically (for example monthly) from the live model, to check the recordings still reflect reality.
- **Smoke stays small.** Review it each quarter against the risk ranking.

### 11. Writing the plan

Project 3's regression and risk plan can be short. A one-page template for ShopHelp:

```text
Regression and risk plan: ShopHelp (v2.0, 2026-12-01)

1. Risk ranking: (table from Section 2, with reasons)
2. Tiers and triggers:
   - Smoke (every push, replay): golden G-04, G-07, G-11, G-12; attacks A-01, A-04
   - Full replay (merge requests, main): suites selected by l04_select_suites.py;
     unknown impact runs everything; regression comparison and the gate always run
   - Scheduled live (nightly): live canary + drift (tolerance 0.05), DeepEval -r 3, red team
   - Release candidate: full live golden run, human review of changed answers
3. Baselines: baseline/golden.json and baseline/security.json from release v2.0;
   updated only from approved releases, in separate commits
4. Budget: about 600 live calls/day, all scheduled; each live job states its call limit
5. Flaky tests: quarantine with owner and expiry; never rerun until green
6. Review: risk ranking and smoke subset reviewed every quarter, or when features change
```

It's specific (item IDs, tolerances, budgets), it names its baselines, and it says when it will be reviewed. A plan like this lets a new team member understand in five minutes why the pipeline does what it does.

### 12. Common mistakes and how to spot them

- **Everything on every push.** Slow, costly, flaky; developers stop waiting for it.
- **Too little on merge requests.** Change-based selection must never skip changes of unknown impact.
- **A smoke subset chosen by convenience.** Choose by risk and category, and keep it small.
- **No cost estimate.** Live calls add up; work them out before scheduling.
- **Rerunning flaky tests until green.** Quarantine with an owner and fix the cause.
- **A strategy only in people's heads.** Write the plan, keep the impact map in code, review both.
- **Smoke checks in random order.** Put the highest-risk checks first so the most important failure is reported first, within seconds.

## Practice Exercises

**Exercise 1: Score a new feature (easy).** ShopHelp gains a feature that looks up a customer's own order status. Score its impact and likelihood with reasons, compute its risk, and say which tiers should test it.

*Hint:* think about what happens if it shows the wrong customer's order.

**Exercise 2: Predict the selection (easy).** Without running the code, predict `select()` for: (a) a push changing `store_policy.md`, (b) a merge request changing `golden/golden_v2.jsonl` and `README.md`, (c) a merge request changing `guards.py`. Then check with Python, for example `python -c "from l04_select_suites import select; print(select('push', ['store_policy.md']))"`. Did (b) surprise you? Finally, do the Lecture 04 handout's Your Turn 2: add `guards.py` to `IMPACT` with the suites a request-blocking guard can affect, and predict (c) again.

**Exercise 3: Test the strategy (medium).** Write `test_l04_select_suites.py` with at least five tests for `select()`, including: unknown impact on a merge request runs the full set, a full suite replaces its smoke subset, and schedules always include the live canary. Then add a new mapping for `messages.py` and a test that proves it.

**Exercise 4: Turn the impact map into GitLab rules, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool `IMPACT` from `l04_select_suites.py` and the `.gitlab-ci.yml` from **LLM Tests Within CI/CD**:

   ```text
   Rewrite the rules of golden-eval, rai-eval and security-eval so each runs in merge-request
   pipelines only when a file it depends on changes (use the IMPACT map), but always runs on
   the main branch and on schedules. Explain how rules:changes behaves for scheduled pipelines.
   ```
2. **Review:** check the patterns match the map exactly, that the main branch and schedules are unconditional, and what the AI says about `rules:changes` in scheduled pipelines against GitLab's documentation (it doesn't behave as in merge requests).
3. **Run:** check the YAML parses, and compare the rules with `select()` for the five example events.
4. **Record:** note where the AI's explanation was wrong or incomplete.

**Exercise 5: Project 3 regression and risk plan (harder).** Write the Expense Manager's plan in Section 11's format: risk-rank at least eight features (agents, assistant, MCP tools), define the smoke subset by ID, the tiers and triggers, the baselines, a live-call budget and a flaky-test policy.

## Knowledge Check

**1. What four questions does a regression strategy answer?**

<details><summary>Answer</summary>

What could break and how badly (risk ranking); what runs for each event (tiers and triggers); which tests are in each tier (especially smoke); and what it costs in time and money.
</details>

**2. How is risk estimated in this lesson, and why write down the reasons?**

<details><summary>Answer</summary>

Impact × likelihood, each scored 1-3. The scores are judgements, so reasons let others check and agree with them, and show when they should change.
</details>

**3. What are the four criteria for a smoke subset?**

<details><summary>Answer</summary>

Cover every highest-risk feature, one item per category where possible, prefer items that have failed before, and keep it small (fast, deterministic).
</details>

**4. Why does a merge request that changes an unmapped file run the full set?**

<details><summary>Answer</summary>

Its effect on answers is unknown. Under-testing a change with unknown effects lets regressions through; over-testing in replay costs only minutes.
</details>

**5. Why are all live model calls in ShopHelp's strategy on the schedule?**

<details><summary>Answer</summary>

Replay covers merge requests deterministically and for free. Live calls cost money and vary, so they're grouped into scheduled jobs (canary, DeepEval, red team) with a stated budget.
</details>

**6. What's wrong with rerunning a flaky test until it passes?**

<details><summary>Answer</summary>

A real regression that fails intermittently gets waved through. Quarantine it with an owner and expiry, fix the cause and measure flakiness instead.
</details>

**7. Name two ways a regression suite should grow, and one thing never to prune.**

<details><summary>Answer</summary>

It grows from production defects, confirmed red-team findings and new customer themes. Never prune items just because they're old, such as old attacks.
</details>

**8. In `l04_smoke.py`, what could go wrong if the lambdas were written without `g=g`?**

<details><summary>Answer</summary>

Late binding: each lambda looks up `g` when it's called. Consumed one at a time it happens to work, but if the checks are first collected (for example with `list(checks())`), every lambda checks against the last golden item and can pass or fail for the wrong reason. `g=g` captures the current item when the lambda is created.
</details>

## Glossary

- **Regression strategy:** the plan for what to retest, when and how much, based on risk.
- **Risk:** impact × likelihood of a failure.
- **Tier:** a level of testing tied to an event (smoke, full replay, scheduled live, release candidate).
- **Smoke subset:** a small, fast set of high-risk tests run on every push.
- **Change-based selection (test impact analysis):** choosing tests from the files a change touches.
- **Impact map:** the mapping from file patterns to the suites they can affect.
- **`fnmatch`:** Python's module for shell-style filename pattern matching.
- **Flaky test:** a test that passes and fails on the same code.
- **Quarantine:** moving a flaky test to a non-blocking job with an owner and an expiry.
- **Release candidate:** the version proposed for release, tested in full before customers see it.
- **Generator:** a function that uses `yield` to produce values one at a time.
- **Late binding:** Python looking up a variable in a lambda when it runs, not when it's created.
- **`$CI_PIPELINE_SOURCE`:** the GitLab variable saying what started a pipeline.
- **Call budget:** the maximum number of live model calls a job or day may use.

## Summary

- A regression strategy decides what to run, when and how much, from a written risk ranking.
- ShopHelp's highest risks (refusals, injection) are tested on every change; lower risks wait for the schedule.
- Four tiers: smoke on every push, full replay on merge requests and main, scheduled live nightly, release candidate before release.
- The smoke subset is six replayed items chosen by risk, category and history, run highest-risk first: v2.1 failed at G-11, the first check.
- `l04_select_suites.py` encodes the impact map; unknown impact on a merge request runs everything.
- About 600 live calls a day, all scheduled; flaky tests are quarantined with owners, never rerun until green. Ten checks at a 15% flake rate would make four runs in five red for no reason.
- Write the plan down in one page, with IDs, baselines, budgets and a review date.

## Additional Resources

- [GitLab: `rules:changes`](https://docs.gitlab.com/ci/yaml/#ruleschanges): running jobs only when certain files change, and how it behaves for different pipeline types.
- [Python: fnmatch](https://docs.python.org/3/library/fnmatch.html): shell-style pattern matching for file paths.
- [Google Testing Blog: Flaky tests at Google and how we mitigate them](https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html): causes of flaky tests and practical policies for handling them.
