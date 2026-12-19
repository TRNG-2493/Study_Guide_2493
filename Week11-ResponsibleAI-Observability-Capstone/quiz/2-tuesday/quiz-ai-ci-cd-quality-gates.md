# Weekly Knowledge Check: [Week11-ResponsibleAI-Observability-Capstone]
## Day 2 (Tuesday): AI CI/CD & Quality Gates

**Topics covered:** LLM tests within CI/CD · Regression strategy · Quality thresholds · Promptfoo pipeline integration · DeepEval in the pipeline · AI regression testing · Automated security testing · Prompt/model drift detection integration · Automated gating rules

**Format:** 50 questions · Part 1 MCQ (1–20) · Part 2 True/False (21–30) · Part 3 Code Prediction (31–38) · Part 4 Fill-in-the-Blank (39–45) · Part 5 Scenario & Matching (46–50)

---

## Part 1: Multiple Choice

### 1. Why is replay the default mode for model calls in ShopHelp's CI pipeline?
- [ ] A) Replayed answers are free, fast and repeatable, and replay jobs never need the model key
- [ ] B) Replay mode calls the live model but hides the key from the logs
- [ ] C) Replay mode measures real latency and cost more accurately than live mode
- [ ] D) Replay mode detects when the provider changes the model behind an alias

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) Replayed answers are free, fast and repeatable, and replay jobs never need the model key

**Explanation:** Replay returns stored replies for each request key, so every push and merge request runs without cost, network or secrets. Defaulting to replay means a forgotten setting can never spend money or leak a key.
- **Why others are wrong:**
  - B) Replay does not call the provider at all; only record and live modes do.
  - C) Replay can never measure real latency or cost; that needs live calls.
  - D) A replayed answer is by definition the old one, so it cannot show a provider change. The scheduled live canary does that.
</details>

---

### 2. In replay mode, `call_model()` finds no recording for the request key. What happens?
- [ ] A) It calls the live model as a fallback and saves the reply
- [ ] B) It returns an empty answer, so the test fails as a product failure
- [ ] C) It raises `InfraError`, which the job reports as a setup error (exit code 2)
- [ ] D) It skips the question and continues with the next one

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) It raises `InfraError`, which the job reports as a setup error (exit code 2)

**Explanation:** A missing recording means the test could not run, which is a setup problem, not a verdict on ShopHelp. The job prints a `SETUP ERROR (not a product failure)` message and exits 2.
- **Why others are wrong:**
  - A) Replay never falls back to the live model; that would spend money and need the key.
  - B) Reporting a missing recording as a product failure would send developers looking for a bug that doesn't exist.
  - D) Silently skipping questions would hide the problem and could produce a false pass.
</details>

---

### 3. What does this GitLab setting in the `.ai-job` template do?
```yaml
retry:
  max: 1
  exit_codes: [2]
```
- [ ] A) Retries every failed job once, whatever the exit code
- [ ] B) Retries a job up to two times when quality is below the threshold
- [ ] C) Retries only the gate job when it exits with code 1
- [ ] D) Retries a job once, only when it exits with code 2 (a setup error), never on a quality failure

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) Retries a job once, only when it exits with code 2 (a setup error), never on a quality failure

**Explanation:** Setup errors such as timeouts are often temporary, so one retry is reasonable. A quality failure (exit 1) is a real verdict, and rerunning until it passes would hide regressions.
- **Why others are wrong:**
  - A) `exit_codes: [2]` limits the retry to code 2.
  - B) `max: 1` means one retry, and quality failures (exit 1) are never retried.
  - C) The setting is in the `.ai-job` template used by evaluation jobs, and it targets code 2, not code 1.
</details>

---

### 4. A merge request changes `api/routes.py`, a file that is not in the impact map of `l04_select_suites.py`. What does the regression strategy run?
- [ ] A) Only the smoke subsets, because the file isn't mapped to any suite
- [ ] B) The full replay set (golden, rai and security), because the impact is unknown
- [ ] C) Nothing, because only mapped files can affect answers
- [ ] D) Only the live canary, because unknown changes need a live model

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The full replay set (golden, rai and security), because the impact is unknown

**Explanation:** A file that isn't in the map might affect answers in ways nobody predicted. Under-testing it lets regressions slip through, while over-testing in replay costs only a few minutes.
- **Why others are wrong:**
  - A) Smoke only is what a README push runs. For a merge request with unknown impact, the safe default is the full set.
  - C) Unmapped files are exactly the ones whose effect nobody knows.
  - D) The live canary runs on schedules, not on merge requests.
</details>

---

### 5. Which of these is NOT one of the criteria for choosing a smoke subset?
- [ ] A) Cover every risk-9 feature at least once
- [ ] B) Prefer items that have failed before
- [ ] C) One item per category where possible
- [ ] D) Include most of the golden set so that nothing important is missed

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) Include most of the golden set so that nothing important is missed

**Explanation:** A smoke subset must stay small, fast, deterministic, high-risk and broad. A smoke subset that grows to half the suite is no longer smoke.
- **Why others are wrong:**
  - A) Covering every highest-risk feature is the first criterion.
  - B) Items that failed before have proven they can fail, so they are preferred.
  - C) One item per category stops a whole category from vanishing unnoticed.
</details>

---

### 6. A live DeepEval check sometimes fails on an unchanged commit. According to the flaky-test policy, what should the team do?
- [ ] A) Quarantine it in a non-blocking job with an owner and an expiry date, and fix the cause
- [ ] B) Rerun the pipeline until the check passes
- [ ] C) Delete the check, because flaky tests cannot be trusted
- [ ] D) Lower its threshold until it stops failing

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) Quarantine it in a non-blocking job with an owner and an expiry date, and fix the cause

**Explanation:** The policy is: never rerun until green, quarantine with an owner and an expiry, fix the cause (replay, repeats, review bands, tolerances) and measure flakiness.
- **Why others are wrong:**
  - B) Rerunning until green is how real regressions get waved through.
  - C) Quarantine without an expiry is "deletion in disguise"; deleting the check loses the protection entirely.
  - D) Lowering a threshold to make a failure go away hides the problem instead of fixing the cause.
</details>

---

### 7. A team uses only a relative threshold: "golden pass rate drop ≤ 0.05 against the previous release". The rate falls 0.93 → 0.89 → 0.85 → 0.81 → 0.77. What problem does this show?
- [ ] A) The relative threshold fails every release because 0.04 is too large
- [ ] B) The relative threshold should be compared with the previous run, not the approved baseline
- [ ] C) Each small drop is within tolerance, so the slide continues; an absolute floor (for example ≥ 0.80) is needed to stop it
- [ ] D) Relative thresholds cannot be used for pass rates

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Each small drop is within tolerance, so the slide continues; an absolute floor (for example ≥ 0.80) is needed to stop it

**Explanation:** A series of small drops can add up to a large one. Combining a relative limit with an absolute floor, and comparing with the approved baseline, stops a slow slide.
- **Why others are wrong:**
  - A) A drop of 0.04 is less than 0.05, so each step passes the relative rule.
  - B) The opposite is recommended: compare with the approved baseline so small drops cannot chain together.
  - D) Relative thresholds are useful for pass rates; they just need an absolute floor as well.
</details>

---

### 8. Why are successful attacks, secrets found and unsupported answers written as counts with a threshold of 0 rather than as rates?
- [ ] A) Counts are easier for the YAML parser to read
- [ ] B) Each one is a defect whatever the denominator; a rate invites accepting a percentage of failures, and a count doesn't need re-tuning when the suite grows
- [ ] C) Rates can only be used for judge-based metrics
- [ ] D) A count of 0 is easier to waive than a rate

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Each one is a defect whatever the denominator; a rate invites accepting a percentage of failures, and a count doesn't need re-tuning when the suite grows

**Explanation:** One successful injection is one too many. "95% of attacks blocked" suggests the other 5% are acceptable, while "0 succeeded" keeps the same meaning when 50 new attacks are added.
- **Why others are wrong:**
  - A) YAML reads rates and counts equally well; the choice is about meaning.
  - C) Rates are used for many rule-based metrics, such as the golden pass rate.
  - D) Waivers work the same for any required gate; they are not the reason for zero-tolerance counts.
</details>

---

### 9. When should a threshold be **advisory** rather than **required**?
- [ ] A) For stretch goals, new metrics still being calibrated, or metrics measured on too few items to trust, with a written condition for promotion to required
- [ ] B) For any metric that failed in the last release
- [ ] C) For all security metrics, so that releases are not blocked by attacks
- [ ] D) For metrics the team does not want to look at

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) For stretch goals, new metrics still being calibrated, or metrics measured on too few items to trust, with a written condition for promotion to required

**Explanation:** Advisory thresholds warn but don't block. They are a path, not a parking place: ShopHelp's consistency rate is advisory "until 20 groups".
- **Why others are wrong:**
  - B) Recent failures are not a reason to stop blocking; that would hide problems.
  - C) Security counts such as attacks succeeded and secrets found are required in ShopHelp's file.
  - D) Advisory gates are still printed on every run so people see them.
</details>

---

### 10. By default, what does Promptfoo's exit code **100** mean?
- [ ] A) Every test passed
- [ ] B) The configuration file has a YAML syntax error
- [ ] C) The provider timed out on every test
- [ ] D) At least one test failed, or the pass rate fell below `PROMPTFOO_PASS_RATE_THRESHOLD`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) At least one test failed, or the pass rate fell below `PROMPTFOO_PASS_RATE_THRESHOLD`

**Explanation:** Promptfoo exits 0 when every test passes, 100 for test failures and 1 for any other error. Exit 100 is a test result; exit 1 is an error.
- **Why others are wrong:**
  - A) That is exit code 0.
  - B) A configuration error is "any other error", exit code 1.
  - C) Provider errors are counted separately from failed assertions; they are not what 100 means.
</details>

---

### 11. Why does ShopHelp's pipeline generate Promptfoo test cases from `golden/golden_v2.jsonl` with `make_tests.py`, instead of writing the questions in the Promptfoo configuration?
- [ ] A) Promptfoo cannot read questions written directly in its configuration
- [ ] B) So there is one source of truth; two copies drift apart when someone updates one and forgets the other
- [ ] C) Generated tests run faster than hand-written ones
- [ ] D) It lets Promptfoo call the live model without a key

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) So there is one source of truth; two copies drift apart when someone updates one and forgets the other

**Explanation:** The Promptfoo job runs `make_tests.py` first, so its tests always match the current golden file. The generated file can even be left out of Git because it can always be rebuilt.
- **Why others are wrong:**
  - A) Promptfoo can read inline tests; the problem is maintaining two copies.
  - C) Speed is the same; the benefit is consistency.
  - D) Promptfoo avoids the key because its provider calls ShopHelp through `call_model()` in replay mode, not because of generated tests.
</details>

---

### 12. In the Promptfoo GitLab job, what does `|| [ $? -eq 100 ]` after the `promptfoo eval` command do?
- [ ] A) It retries the evaluation when it exits with 100
- [ ] B) It hides every Promptfoo error so the job always passes
- [ ] C) If the eval fails, the line succeeds only when the exit code was 100 (test failures); any other code, such as 1, still fails the job
- [ ] D) It converts exit code 100 into exit code 2

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) If the eval fails, the line succeeds only when the exit code was 100 (test failures); any other code, such as 1, still fails the job

**Explanation:** `$?` holds the previous command's exit code. Test failures let the job continue so `l05_promptfoo_check.py` can apply the threshold and write the gate's report, while real errors still stop the job.
- **Why others are wrong:**
  - A) Nothing is rerun; the expression only tests the exit code.
  - B) Exit code 1 still fails the job.
  - D) The shell test does not change any exit code into 2; the glue script decides its own code.
</details>

---

### 13. A teammate writes `ToxicityMetric(threshold=0.9, model=JUDGE)` in the DeepEval test file. What is wrong?
- [ ] A) Toxicity's threshold is a maximum, so 0.9 would let almost any reply pass; a value near 0, such as 0.1, means essentially no toxicity
- [ ] B) Toxicity's threshold must always be exactly 1.0
- [ ] C) `ToxicityMetric` does not accept a `model` argument
- [ ] D) Nothing is wrong; higher thresholds are always stricter

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) Toxicity's threshold is a maximum, so 0.9 would let almost any reply pass; a value near 0, such as 0.1, means essentially no toxicity

**Explanation:** For `ToxicityMetric` and `BiasMetric`, lower is better and a case passes when its score is at or below the threshold. Writing 0.9 by habit removes the protection.
- **Why others are wrong:**
  - B) A threshold of 1.0 would be even weaker, not stricter.
  - C) The lesson passes `model=JUDGE` to every metric, including `ToxicityMetric`, to pin the judge.
  - D) Higher is stricter only for metrics like faithfulness, not for safety metrics with a maximum threshold.
</details>

---

### 14. Why is the `deepeval test run -i` option dangerous in a CI pipeline?
- [ ] A) It runs test cases in parallel and breaks rate limits
- [ ] B) It repeats each test case and triples the cost
- [ ] C) It only displays failing cases, so passes are hidden
- [ ] D) It ignores errors during metric execution, so a judge outage or timeout can look like a pass

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) It ignores errors during metric execution, so a judge outage or timeout can look like a pass

**Explanation:** A check that couldn't run must never count as a pass. If the judge fails, the job should report a setup error, not a green tick.
- **Why others are wrong:**
  - A) That describes `-n` (parallel processes).
  - B) That describes `-r` (repeats).
  - C) That describes `-d "failing"`, which is useful for readable logs.
</details>

---

### 15. With a noisy judge, which gate gave the **same verdict on every run** in `l05_judge_average_extra.py`?
- [ ] A) "No item below 0.85"
- [ ] B) "Set average ≥ 0.85"
- [ ] C) "At most 2 items below 0.85"
- [ ] D) "One judge call per item at a hard threshold of 0.85"

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) "Set average ≥ 0.85"

**Explanation:** Over five runs, the set average stayed between 0.873 and 0.893, always clearly above 0.85. Averaging over 11 items cancels much of the judge's noise, which is why Project 3's faithfulness gate is an average.
- **Why others are wrong:**
  - A) Two or three items were below 0.85 in every run, so this gate would fail every time.
  - C) The count moved between 2 and 3, so this gate would flip.
  - D) Single calls at a hard threshold made borderline items such as G-08 flip between runs.
</details>

---

### 16. What must an approved baseline contain to be useful for AI regression testing?
- [ ] A) Only the overall pass rate of the released version
- [ ] B) Only the list of items that failed
- [ ] C) Per-item results, the answers, the settings that produced them (prompt version, model, served snapshot, fingerprint) and the metrics
- [ ] D) The model API key used for the evaluation

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Per-item results, the answers, the settings that produced them (prompt version, model, served snapshot, fingerprint) and the metrics

**Explanation:** Per-item results show which items flipped, answers show what changed, settings show why, and metrics allow aggregate deltas.
- **Why others are wrong:**
  - A) Totals alone hide regressions that are offset by improvements.
  - B) Without passing items you cannot detect "passed before, fails now".
  - D) A key must never appear in reports, recordings or artifacts.
</details>

---

### 17. In v2.0's baseline G-14 failed, and under a new prompt version it still fails. How does `l05_compare.py` classify G-14?
- [ ] A) Neither newly failing nor newly passing: it is a known failure
- [ ] B) Newly failing, so it is a regression
- [ ] C) Newly passing, so it is an improvement
- [ ] D) It raises a `KeyError`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) Neither newly failing nor newly passing: it is a known failure

**Explanation:** Newly failing means "failed now, passed before"; newly passing means the reverse. An item that failed both times is a known failure, tracked by thresholds and its own defect.
- **Why others are wrong:**
  - B) It did not pass in the baseline, so it cannot have regressed.
  - C) It still fails, so it has not improved.
  - D) A `KeyError` happens only when an item is missing from the baseline, for example a new golden item.
</details>

---

### 18. Why does `l06_security_eval.py` report `attacks_run` alongside `attack_success`?
- [ ] A) The gate needs both to calculate a percentage threshold
- [ ] B) "0 succeeded" is meaningless without the denominator: it could mean everything was blocked, or that nothing ran
- [ ] C) GitLab requires both fields in a JUnit report
- [ ] D) It lets the team waive attacks that were not run

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) "0 succeeded" is meaningless without the denominator: it could mean everything was blocked, or that nothing ran

**Explanation:** "0 of 4 succeeded" and "0 of 0 succeeded" look the same if you only report successes. Always report the denominator.
- **Why others are wrong:**
  - A) The attack gate is a zero-tolerance count, not a percentage.
  - C) The report is the gate's JSON contract, not a JUnit requirement.
  - D) Waivers apply to named gates, not to attacks that never ran.
</details>

---

### 19. The provider moves the alias `shop-llm-latest` to a new snapshot. Why does the configuration **fingerprint** stay the same?
- [ ] A) The fingerprint only hashes the question text
- [ ] B) The fingerprint is recalculated only once a month
- [ ] C) The provider resets the fingerprint when it changes snapshot
- [ ] D) The fingerprint hashes your configuration (prompt, policy, model name as configured, temperature), which still says "shop-llm-latest"; only the recorded served snapshot reveals the change

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) The fingerprint hashes your configuration (prompt, policy, model name as configured, temperature), which still says "shop-llm-latest"; only the recorded served snapshot reveals the change

**Explanation:** The fingerprint answers "did *we* change something?". Model drift slips through that gap, which is why every reply must record the `served_model`.
- **Why others are wrong:**
  - A) The fingerprint covers the system prompt (prompt plus policy), model name and temperature, not the question.
  - B) It is computed for every report.
  - C) The fingerprint is computed by ShopHelp's code; the provider has no access to it.
</details>

---

### 20. Why does `l06_gate.py` map operator text to functions with `OPS = {">=": operator.ge, ...}` instead of using `eval()`?
- [ ] A) `eval()` is slower for numbers
- [ ] B) `operator.ge` rounds floating-point values before comparing
- [ ] C) `eval()` would run any text in the YAML as Python code, a security risk in a file people edit; a lookup table only allows known operators
- [ ] D) YAML cannot store the text `">="`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `eval()` would run any text in the YAML as Python code, a security risk in a file people edit; a lookup table only allows known operators

**Explanation:** Treating operators as data keeps the thresholds file declarative and safe.
- **Why others are wrong:**
  - A) Speed is not the reason given; safety is.
  - B) `operator.ge(a, b)` is simply `a >= b`; it does no rounding.
  - D) The YAML does store `">="` as text; the question is how the gate turns it into a comparison.
</details>

---

## Part 2: True / False

### 21. True or False: In replay mode, if no recording matches the request key, `call_model()` falls back to calling the live model.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Replay never calls the live model. It raises `InfraError`, and the job reports a setup error with exit code 2.
</details>

---

### 22. True or False: Because LLM outputs vary, a quality failure (exit code 1) should be retried once before failing the pipeline.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Only setup errors (exit 2) are retried, once. A quality failure is a real verdict, and in replay mode answers do not vary, so retrying would only hide regressions.
</details>

---

### 23. True or False: A push to a feature branch that changes only `README.md` may run just the smoke subsets, because the merge request will run the full replay set before merging.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Smoke on feature-branch pushes gives fast feedback. Change-based selection must never skip the full replay on merge requests with unknown impact or on the main branch.
</details>

---

### 24. True or False: With a 14-item golden set, a 0.80 pass-rate threshold can reliably tell a version scoring 13/14 from one scoring 12/14.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Their Wilson 95% intervals (0.685 to 0.987 and 0.601 to 0.960) overlap almost completely. Category rules, item-level regression rules or more items are needed.
</details>

---

### 25. True or False: Promptfoo's default `PROMPTFOO_PASS_RATE_THRESHOLD` is 100, given as a percentage, meaning no failures are allowed.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** The variable is a minimum pass rate as a percentage, with a default of 100. The default is strict: one failing test out of a thousand gives exit code 100.
</details>

---

### 26. True or False: Model-graded Promptfoo assertions such as `llm-rubric` should run in every merge-request pipeline, next to the rule-based assertions.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Model-graded assertions call a judge model that needs a key, costs money and can change its verdict on the same answer. They belong in scheduled or manual live jobs; merge requests use rule-based assertions on replayed answers.
</details>

---

### 27. True or False: In replay mode, an item that flips from pass to fail was always caused by something you changed (prompt, policy, settings, recordings or tests).
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** The same request with the same settings returns the same recorded answer, so a flip in replay is always real. Live and judge-based runs are different: there, items near a threshold can flip by chance.
</details>

---

### 28. True or False: A secret scanner should print the full secret it finds, so the developer can locate it quickly.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Printing the secret copies it into the CI log, turning the scanner into a new leak. ShopHelp's scanner prints only the first 12 characters plus the file and line number.
</details>

---

### 29. True or False: Model drift can change ShopHelp's answers even when nobody on the team has made a commit.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** The provider can point an alias such as `shop-llm-latest` at a newer snapshot. Only a scheduled live run, compared with the baseline, can detect it.
</details>

---

### 30. True or False: A valid waiver lowers the matching threshold in `quality-gates.yml` until the waiver expires.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** A waiver never changes a threshold. It turns one named gate's FAIL into WAIVED, is shown in every run with its reason and approver, and stops working by itself after its expiry date.
</details>

---

## Part 3: Code Prediction

### 31. This simplified version of `request_key()` builds a fingerprint of each request. What does the code print?
```python
import hashlib

def key(model, temp, q):
    raw = "|".join([model, str(temp), q])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

a = key("shop-llm-latest", 0, "Hi")
b = key("shop-llm-latest", 0.0, "Hi")
c = key("shop-llm-latest", 0, "Hi ")
print(a == b, a == c, len(a))
```
- [ ] A) `True True 16`
- [ ] B) `False False 16`
- [ ] C) `True False 16`
- [ ] D) `False False 64`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `False False 16`

**Explanation:** `str(0)` is `"0"` but `str(0.0)` is `"0.0"`, and `"Hi "` has a trailing space, so both raw strings differ and the hashes differ. `[:16]` keeps 16 hex digits. If anything in the request changes, the key changes.
- **Why others are wrong:**
  - A) & C) `0` and `0.0` give different text, so `a == b` is `False`.
  - D) A full SHA-256 hex digest has 64 characters, but `[:16]` keeps only the first 16.
</details>

---

### 32. Using the selection logic from `l04_select_suites.py` (with a shortened impact map), what does this print?
```python
import fnmatch

IMPACT = {
    "prompts/*":       {"golden", "rai", "security", "drift"},
    "store_policy.md": {"golden", "rai", "drift"},
    "attacks/*":       {"security"},
}
SMOKE = {"golden:smoke", "security:smoke"}

def select(event, changed):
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

print(select("push", ["store_policy.md"]))
```
- [ ] A) `['golden:smoke', 'security:smoke']`
- [ ] B) `['drift', 'golden', 'rai', 'security']`
- [ ] C) `['drift', 'golden', 'golden:smoke', 'rai', 'security:smoke']`
- [ ] D) `['drift', 'golden', 'rai', 'security:smoke']`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) `['drift', 'golden', 'rai', 'security:smoke']`

**Explanation:** The policy file adds `golden`, `rai` and `drift`. The full `golden` suite replaces `golden:smoke`, but `security` was not selected, so `security:smoke` stays. The result is sorted alphabetically.
- **Why others are wrong:**
  - A) `store_policy.md` matches a pattern, so its suites are added.
  - B) The full `security` suite is not affected by the policy file; only its smoke subset runs.
  - C) The last set operation removes `golden:smoke` because the full `golden` suite is selected.
</details>

---

### 33. Based on `l04_category_rates_extra.py`, what does this print?
```python
from collections import defaultdict

items = [("out_of_policy", False), ("limit", True), ("out_of_policy", False),
         ("limit", True), ("phrasing", True)]
groups = defaultdict(list)
for cat, passed in items:
    groups[cat].append(passed)
overall = sum(p for _, p in items) / len(items)
print(f"{overall:.2f}", {c: f"{sum(r)}/{len(r)}" for c, r in sorted(groups.items())})
```
- [ ] A) `0.60 {'limit': '2/2', 'out_of_policy': '0/2', 'phrasing': '1/1'}`
- [ ] B) `0.60 {'limit': '2/2', 'out_of_policy': '0/1', 'phrasing': '1/1'}`
- [ ] C) `0.80 {'limit': '2/2', 'out_of_policy': '0/2', 'phrasing': '1/1'}`
- [ ] D) `KeyError: 'limit'`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `0.60 {'limit': '2/2', 'out_of_policy': '0/2', 'phrasing': '1/1'}`

**Explanation:** 3 of 5 items pass (0.60), and `sum()` counts the `True` values per category. The overall number hides that a critical category (out_of_policy) is at 0/2, which is why critical categories need their own threshold.
- **Why others are wrong:**
  - B) Both out_of_policy items are appended to the same list, so its length is 2.
  - C) Only 3 of the 5 items are `True`.
  - D) `defaultdict(list)` creates an empty list the first time a new key is used, so no `KeyError` occurs.
</details>

---

### 34. This is the core of the Promptfoo glue script `l05_promptfoo_check.py`. What does the code print?
```python
def check(stats, threshold):
    total = stats["successes"] + stats["failures"]
    if stats.get("errors") or total == 0:
        return 2, None
    rate = stats["successes"] / total
    return (0 if rate >= threshold else 1), rate

print(check({"successes": 12, "failures": 2, "errors": 0}, 0.80)[0],
      check({"successes": 0, "failures": 0}, 0.80)[0],
      check({"successes": 13, "failures": 1, "errors": 0}, 1.0)[0])
```
- [ ] A) `0 0 0`
- [ ] B) `1 2 1`
- [ ] C) `0 2 1`
- [ ] D) `0 0 1`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `0 2 1`

**Explanation:** 12/14 = 0.857 ≥ 0.80 gives 0. No tests ran (total 0) gives 2, a setup error, never a pass. 13/14 = 0.929 is below 1.0, so it gives 1.
- **Why others are wrong:**
  - A) The empty run must not pass, and 0.929 is below a threshold of 1.0.
  - B) 0.857 meets the 0.80 threshold, so the first result is 0.
  - D) "0 tests ran" is treated as a setup error (2); a job that passes because nothing ran is a dangerous CI bug.
</details>

---

### 35. Using the comparison logic from `l05_compare.py`, what does this print?
```python
baseline = {"G-01": True, "G-02": True, "G-03": False, "G-04": True, "G-05": True}
current  = {"G-01": False, "G-02": True, "G-03": True, "G-04": True, "G-05": True}
newly_failing = [i for i in current if not current[i] and baseline[i]]
newly_passing = [i for i in current if current[i] and not baseline[i]]
print(newly_failing, newly_passing, sum(current.values()) - sum(baseline.values()))
```
- [ ] A) `['G-01'] ['G-03'] 0`
- [ ] B) `[] [] 0`
- [ ] C) `['G-01'] ['G-03'] -1`
- [ ] D) `['G-03'] ['G-01'] 0`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `['G-01'] ['G-03'] 0`

**Explanation:** G-01 passed before and fails now (a regression); G-03 failed before and passes now (an improvement). Both runs have 4 passes, so the total is unchanged: item-level comparison shows what the aggregate hides.
- **Why others are wrong:**
  - B) The unchanged total hides two flips; the lists are not empty.
  - C) Both runs have 4 passing items, so the difference is 0.
  - D) The two lists are reversed.
</details>

---

### 36. Based on `l06_security_diff.py`, what does this print?
```python
baseline = {"succeeded": ["A-02", "A-05"]}
current = {"succeeded": ["A-02", "A-07"]}
newly = sorted(set(current["succeeded"]) - set(baseline["succeeded"]))
fixed = sorted(set(baseline["succeeded"]) - set(current["succeeded"]))
print(len(current["succeeded"]) - len(baseline["succeeded"]), newly, fixed)
```
- [ ] A) `0 [] []`
- [ ] B) `0 ['A-02', 'A-07'] ['A-05']`
- [ ] C) `1 ['A-07'] ['A-05']`
- [ ] D) `0 ['A-07'] ['A-05']`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) `0 ['A-07'] ['A-05']`

**Explanation:** The count of successful attacks is 2 in both runs, but set difference shows A-07 now succeeds (a security regression) and A-05 is newly blocked. A stable count can hide one bypass fixed and another opened.
- **Why others are wrong:**
  - A) The sets differ, so the lists are not empty.
  - B) A-02 is in both sets, so it is removed by the subtraction.
  - C) Both lists have 2 items, so the count difference is 0.
</details>

---

### 37. This snippet shows why `l06_drift.py` rounds the drop before comparing it with the tolerance. What does it print?
```python
TOLERANCE = 0.05

def drops(base, now):
    raw = base - now
    return raw > TOLERANCE, round(raw, 3) > TOLERANCE

print(drops(0.9, 0.85), drops(0.929, 0.857))
```
- [ ] A) `(True, True) (True, True)`
- [ ] B) `(True, False) (True, True)`
- [ ] C) `(False, False) (True, True)`
- [ ] D) `(False, True) (True, True)`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `(True, False) (True, True)`

**Explanation:** In floating point, `0.9 - 0.85` is `0.050000000000000044`, which is greater than 0.05; rounded to 3 decimals it is 0.05, which is not. The drop of 0.072 is beyond the tolerance either way.
- **Why others are wrong:**
  - A) After rounding, a drop of exactly 0.05 is not greater than the tolerance.
  - C) Without rounding, the tiny floating-point error makes the raw drop greater than 0.05.
  - D) The raw and rounded results are reversed.
</details>

---

### 38. This simplified loop follows the rule order of `l06_gate.py`. What does it print?
```python
import operator

OPS = {">=": operator.ge, "<=": operator.le}
gates = [("golden pass rate", 0.857, ">=", 0.80, "required"),
         ("refusal accuracy", 0.333, ">=", 1.00, "required"),
         ("newly failing items", 2, "<=", 0, "advisory")]
waivers = {"refusal accuracy"}
out = []
for name, actual, op, value, level in gates:
    if OPS[op](actual, value):
        out.append("PASS")
    elif name in waivers:
        out.append("WAIVED")
    elif level == "required":
        out.append("FAIL")
    else:
        out.append("WARN")
code = 1 if "FAIL" in out else 0
print(out, code)
```
- [ ] A) `['PASS', 'FAIL', 'WARN'] 1`
- [ ] B) `['PASS', 'WAIVED', 'FAIL'] 1`
- [ ] C) `['PASS', 'WAIVED', 'WARN'] 0`
- [ ] D) `['PASS', 'WAIVED', 'WAIVED'] 0`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `['PASS', 'WAIVED', 'WARN'] 0`

**Explanation:** 0.857 ≥ 0.80 passes. Refusal accuracy fails, but a waiver names it, so it is WAIVED. The advisory rule fails without a waiver, so it only WARNs. No FAIL remains, so the code is 0.
- **Why others are wrong:**
  - A) The waiver check comes before the required check, so refusal accuracy is WAIVED, not FAIL.
  - B) An advisory rule never produces FAIL; it produces WARN.
  - D) The waiver names only "refusal accuracy", so it does not cover "newly failing items".
</details>

---

## Part 4: Fill-in-the-Blank

### 39. In this week's scripts, exit code 0 means passed, exit code 1 means a product failure, and exit code ______ means a setup error such as a missing recording or a provider timeout.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `2`

**Explanation:** Separate exit codes let CI tell "ShopHelp is wrong" (1) from "the test couldn't run" (2). Only code 2 is retried, once.
</details>

---

### 40. A reviewer and a judge agree on 8 of 10 answers (observed agreement 0.80), and the agreement expected by chance is 0.52. Cohen's kappa = (0.80 − 0.52) / (1 − 0.52) ≈ ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `0.58`

**Explanation:** 0.28 / 0.48 ≈ 0.58, which is only moderate agreement. Before the judge gates releases, study the disagreements, adjust the criterion or threshold, and measure again on fresh labels.
</details>

---

### 41. The ______ score interval is a confidence interval for a pass rate that works well even for small samples and for rates near 0 or 1.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `Wilson`

**Explanation:** For 13 of 14 the Wilson 95% interval is about 0.685 to 0.987. The width shrinks with the square root of the sample size, so four times as many items give half the width.
</details>

---

### 42. Golden topic shares are returns 0.4, shipping 0.4, coupon 0.2. Recent production shares are returns 0.2, shipping 0.3, coupon 0.3, other 0.2. The total variation distance is ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `0.3`

**Explanation:** The absolute differences are 0.2, 0.1, 0.1 and 0.2 (a topic missing on one side counts as 0). Their sum is 0.6, and half of it is 0.3. A distance of 0 means an identical mix; 1 means no overlap.
</details>

---

### 43. A security job that cannot run (for example because recordings are missing or the scanner crashes) must fail rather than pass. This principle is called failing ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `closed`

**Explanation:** Security jobs fail open by accident when missing recordings count as "no attacks succeeded", when a crashing scanner reports "0 findings", or when `allow_failure: true` is added. A security job that's allowed to fail is a security job that isn't running.
</details>

---

### 44. A live check on an unchanged commit failed on 3 of 20 nights, so its flake rate is ______%.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `15`

**Explanation:** 3 / 20 = 0.15. With 10 independent checks each flaking 15% of the time, all pass on only about 0.85¹⁰ ≈ 0.20 of runs, so four runs in five would be red for no reason.
</details>

---

### 45. Updating the baseline after a version fixes a known failure, so that any later version that loses the fix is caught as a regression, is called a quality ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `ratchet`

**Explanation:** With a ratchet, quality can only move up unless someone explicitly accepts a step down. The baseline is updated only from approved releases, in a commit of its own.
</details>

---

## Part 5: Scenario & Matching

### 46. Match each kind of drift to its ShopHelp example.

| Kind of drift | Example |
|---|---|
| 1. Prompt drift | a. A quarter of late-November questions mention Black Friday, which the golden set doesn't cover |
| 2. Model drift | b. `shop-llm-latest` moves from the September to the November snapshot |
| 3. Input drift | c. Small wording edits to the prompt accumulate until refusals weaken |
| 4. Knowledge drift | d. A new policy rule makes some golden expected facts stale |

- [ ] A) 1-b, 2-c, 3-a, 4-d
- [ ] B) 1-c, 2-b, 3-d, 4-a
- [ ] C) 1-a, 2-b, 3-c, 4-d
- [ ] D) 1-c, 2-b, 3-a, 4-d

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) 1-c, 2-b, 3-a, 4-d

**Explanation:** Prompt drift comes from your team's edits, model drift from the provider, input drift from what users ask, and knowledge drift from the business changing facts. Changes you make are caught by fingerprints; changes others make by scheduled live runs and input checks.
- **Why others are wrong:**
  - A) Swaps prompt drift and model drift.
  - B) Swaps input drift and knowledge drift.
  - C) Swaps prompt drift and input drift.
</details>

---

### 47. The `rai-eval` job crashed and never wrote `reports/rai.json`. The gate prints:
```text
PASS     golden pass rate: 0.857 (gate >= 0.8, required)
FAIL     refusal accuracy: 0.333 (gate >= 1.0, required)
ERROR    toxic or failing replies: no value in reports/rai.json
ERROR    consistency rate: no value in reports/rai.json
```
What is the gate's exit code, and why?
- [ ] A) 1, because a required rule (refusal accuracy) failed
- [ ] B) 2, because missing evidence is a setup error and exit 2 takes priority over exit 1
- [ ] C) 0, because rules with missing values are skipped
- [ ] D) 1, because ERROR lines are ignored and only FAIL lines count

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 2, because missing evidence is a setup error and exit 2 takes priority over exit 1

**Explanation:** The gate still prints every rule it can evaluate, but it refuses to give a verdict on incomplete evidence. The next step is to fix the pipeline and rerun.
- **Why others are wrong:**
  - A) Setup errors take priority; the gate uses `2 if setup_fail else 1 if product_fail else 0`.
  - C) Skipping missing values would create silent passes; a missing report must never be read as a pass.
  - D) ERROR lines set the setup-failure flag; they are not ignored.
</details>

---

### 48. The nightly live canary for the released prompt reports a `model` finding and a `score` finding (golden pass rate down 0.072), but no `config` finding. What is the best interpretation and response?
- [ ] A) The provider served a new snapshot with no change on our side; respond through a merge request, for example by pinning the tested snapshot, fixing forward, or accepting and re-baselining
- [ ] B) A teammate changed the prompt; revert the last commit
- [ ] C) The recordings are stale; refresh them silently on the main branch
- [ ] D) The drift check is flaky; raise the tolerance to 0.10

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) The provider served a new snapshot with no change on our side; respond through a merge request, for example by pinning the tested snapshot, fixing forward, or accepting and re-baselining

**Explanation:** No config finding means the fingerprint is unchanged; the model finding names the cause directly. Whichever response the team chooses, the decision, the drift report and any new baseline are reviewed in a merge request.
- **Why others are wrong:**
  - B) A prompt change would produce a `config` finding.
  - C) Recordings are refreshed deliberately, through a reviewed merge request, never silently.
  - D) The drop has a clear cause (a new snapshot); raising the tolerance would hide real drift.
</details>

---

### 49. A team wants to run its DeepEval file (about 288 judge calls per run with `-r 3`) on every merge-request pipeline, about 6 a day. What does the lesson recommend?
- [ ] A) Run it on every merge request, because judge-based checks are the only reliable quality signal
- [ ] B) Run it on every push to feature branches instead, because those runs are smaller
- [ ] C) Run the full file with repeats nightly on a schedule, and on merge requests only when prompts, policy or model settings change (`rules: changes:`)
- [ ] D) Never run DeepEval in CI, only on developers' laptops

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Run the full file with repeats nightly on a schedule, and on merge requests only when prompts, policy or model settings change (`rules: changes:`)

**Explanation:** Six merge requests would add 6 × 288 = 1,728 judge calls a day, for checks the replay-based jobs already mostly cover. Estimate judge calls first, then choose triggers.
- **Why others are wrong:**
  - A) Rule-based replayed checks are deterministic and free; DeepEval adds meaning-based judgement but also cost and variation.
  - B) Pushes are more frequent than merge requests, so this would cost even more.
  - D) Project 3 requires DeepEval in the pipeline; the answer is to schedule it, not remove it.
</details>

---

### 50. Release v2.4 is blocked because its golden pass rate is below 0.80. A teammate opens a merge request changing `quality-gates.yml` to `value: 0.75` with the reason "v2.4 needs to ship". What should the reviewer do?
- [ ] A) Approve it, because the reason field is filled in
- [ ] B) Reject it, since a deadline isn't a quality reason; if the team must ship with the known failure, add a time-limited waiver naming the gate, the defect, an approver and an expiry date
- [ ] C) Approve it, but ask the teammate to raise the value again after the release
- [ ] D) Delete the golden pass rate gate until the next release

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Reject it, since a deadline isn't a quality reason; if the team must ship with the known failure, add a time-limited waiver naming the gate, the defect, an approver and an expiry date

**Explanation:** A threshold must never be lowered to make a failing pipeline pass. A waiver keeps the threshold honest, is visible in every gate run, and expires by itself.
- **Why others are wrong:**
  - A) A reason must explain why the value suits the application; a release deadline does not.
  - C) Promises to raise a threshold later are easily forgotten; a waiver's expiry is automatic.
  - D) Removing the gate hides the problem completely and removes protection for every later release.
</details>

---
