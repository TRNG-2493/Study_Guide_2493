# Week 11 · Day 2 — AI CI/CD & Quality Gates

> - **Module:** Responsible AI, Observability & Capstone
> - **Builds on:** W9 D4 (GitLab pipeline for agents: stages, artifacts, exit codes, retries, Gemini in CI) · W10 D2–D3 (golden set, DeepEval, Promptfoo) · W10 D4 (token cost) · W10 D5 (red teaming) · W11 D1 (regression comparison)
> - **Sets up:** W11 D3 (what happens after merge: monitoring production) · Project 3
> - **Deferred to:** W11 D3 (production monitoring, audit trails, human review)

---

## Learning objectives

By the end of this reading you will be able to:

1. Decide which LLM tests run where in a CI/CD pipeline, and when.
2. Integrate Promptfoo into a GitLab pipeline.
3. Integrate DeepEval into a GitLab pipeline.
4. Schedule automated security testing (red teaming).
5. Design a regression strategy with a deliberate baseline.
6. Set quality thresholds that tolerate non-determinism.
7. Write automated gating rules that block a merge for the right reasons.

---

## Overview

In Week 9 you ran QA **agents** in GitLab: unit tests first, generated tests next, a consolidated report last. Week 9 left one question open: **which results should block a merge?** Today answers it for ShopBot. You build a pipeline with Week 9's shape (stages, `reports/` artifacts, exit codes, Gemini as the model in CI) that runs Week 10's golden set, and ends in a **quality gate**: a small script that reads every report and makes one pass/fail decision.

You work in **`week-11/starter/day-2`**: Monday's folder, finished. The **five files you write** are already there, each holding a single `TODO` line. For each step, open the file the step names and **replace everything in it** with the code from the step's collapsible block (click ▶ to open it).

```text
day-2/
├── ci/
│   ├── evaluate.py            step 3     YOU WRITE: the golden-eval job: run, report, don't decide
│   ├── quality_gates.json     step 4     YOU WRITE: the thresholds, reviewed like code
│   ├── gate.py                step 5     YOU WRITE: the quality gate: one decision, exit code 4
│   └── baseline_golden.json   provided   the accepted baseline run
├── tests/
│   └── test_gate.py           step 6     YOU WRITE: tests for the gate
├── .gitlab-ci.yml             step 7     YOU WRITE: the pipeline on GitLab
├── run_pipeline.py            provided   the same stages on your laptop
├── requirements.txt           provided   what the pipeline installs
└── shopbot/, evals/, tools/…  provided   Week 10 and Monday, finished
```

The finished folder is [`starter/solutions/day-2/`](starter/solutions/day-2/). Every file there is identical to the code on this page.

---

## Why it matters

- **LLM tests are slow, cost money, and are non-deterministic.** Running everything on every commit is wasteful. Failing on any single wobble is noisy.
- **"Tests passed" isn't a release decision.** Someone must define *how good is good enough*, in a file that is reviewed like code.
- **Gates that cry wolf get switched off.** A gate has to be strict where it matters (security) and tolerant where randomness lives.

---

## Get ready

**Step 1 · Get today's folder.** Update your course folder (`git pull`), then copy `day-2` into your `week-11` workspace. In PowerShell, from the course folder:

```powershell
Copy-Item -Recurse week-11\starter\day-2 $HOME\qa-course\week-11
Copy-Item week-11\starter\.gitignore $HOME\qa-course\week-11
cd $HOME\qa-course\week-11\day-2
```

macOS / Linux / Git Bash: `cp -r week-11/starter/day-2 week-11/starter/.gitignore ~/qa-course/week-11/ && cd ~/qa-course/week-11/day-2`

**Step 2 · Check your progress.** With your virtual environment active, from inside `day-2`: `python check_progress.py`.

For section 8 you need the GitLab account and the Gemini API key from Week 9 Thursday.

---

## 1. LLM tests within CI/CD

Place each kind of test by **cost** and **what it needs**:

| Stage | Job | Needs a model? | When |
|---|---|---|---|
| `validate` | `unit-tests`: every test in `tests/`, with fake models | No | Every merge request |
| `test` | `golden-eval`: the golden set, 3 repeats | Yes | When files that change answers change, and on `main` |
| `test` | `redteam-nightly`: generated attacks | Yes | Nightly schedule |
| `report` | `quality-gate`: one decision from the reports | No | After the evaluations |

Rules carried over from Week 9:

- **Unit tests first.** Don't pay for model calls when the code is broken.
- **Retries are for infrastructure only.** Never retry a failed evaluation to get a green build. For LLMs, repeats are part of the *measurement* (`--repeat 3`), not a retry.
- **Secrets in masked CI/CD variables.** The runner has no Claude Code login, so `call_llm` uses Gemini with `GEMINI_API_KEY` (Week 9 Thursday).
- **Evidence is an artifact.** `when: always` keeps reports even when a job fails.

One new rule: **runners report, the gate decides.** The golden-eval job exits 0 when it wrote its report, even if rows failed. Exit 1 is a crash and exit 2 means the model couldn't be reached. It also records the **tokens** of every run, for the cost gate:

**Step 3 · Write `ci/evaluate.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `evals/exact.py` (`run_golden`), `evals/golden.py`, `shopbot/bot.py` · *Used by:* `run_pipeline.py`, `.gitlab-ci.yml` (golden-eval)

<details>
<summary><b>Step 3</b> · <code>ci/evaluate.py</code> · complete file to paste</summary>

```python
"""Step 3: the golden-eval job: run the golden set, write a report. The gate decides, not this job.

    python -m ci.evaluate --fake --repeat 3                 reports/golden.json, the fake model
    python -m ci.evaluate --v2 --repeat 3                   the fake model's "new version"
    python -m ci.evaluate --repeat 3                        the real model (Gemini in CI)

Exit codes: 0 = the report was written (even if rows failed), 1 = a crash,
2 = the model could not be reached.
"""
import argparse
import json
import pathlib
import sys

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from evals.exact import run_golden
from evals.golden import load_rows
from shared.llm import LLMError
from shopbot.bot import ask

EXIT_OK, EXIT_MODEL_UNREACHABLE = 0, 2


def evaluate(llm, repeat: int) -> list[dict]:
    """Run the golden set and add the tokens used to every run (for the cost gate)."""
    usage = []

    def ask_and_count(message):
        result = ask(message, llm=llm)
        usage.append(result["usage"]["input_tokens"] + result["usage"]["output_tokens"])
        return result

    rows = run_golden(load_rows(), ask_and_count, repeat=repeat)
    tokens = iter(usage)                               # run_golden asks in order: row by row, run by run
    for row in rows:
        for run in row["runs"]:
            run["tokens"] = next(tokens)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="golden-eval: run the golden set, write a report")
    parser.add_argument("--fake", action="store_true", help="use the fake model")
    parser.add_argument("--v2", action="store_true", help="use the fake model's simulated new version")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--out", default="reports/golden.json")
    args = parser.parse_args()

    from shared.fake_llm import fake_llm, fake_llm_v2
    llm, label = (fake_llm_v2, "fake model v2") if args.v2 else (fake_llm, "fake model") if args.fake else (None, "live model")
    try:
        rows = evaluate(llm, args.repeat)
    except LLMError as err:
        print(f"MODEL UNREACHABLE: {err}")
        return EXIT_MODEL_UNREACHABLE

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"label": f"{label}, {args.repeat} repeat(s)", "rows": rows}, indent=2),
                   encoding="utf-8")
    passed = sum(r["pass_rate"] for r in rows) / len(rows)
    print(f"{len(rows)} rows ({label}, {args.repeat} repeats): pass rate {passed:.2f} -> {out}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
```

</details>

**What it does**

- The golden-eval job: runs the golden set with repeats and writes `reports/golden.json`, including the tokens of every run.
- It reports and never decides: exit 0 whenever the report is written, even with failing rows; 2 if the model can't be reached.

**Key lines**

- `usage.append(result["usage"]["input_tokens"] + result["usage"]["output_tokens"])`: counts tokens as each question is asked.
- `run["tokens"] = next(tokens)`: attaches them to the runs, in the same order.
- `except LLMError as err:`: a model outage is not a test result: exit code 2.

**Run it:**

```text
$ python -m ci.evaluate --fake --repeat 3
13 rows (fake model, 3 repeats): pass rate 0.92 -> reports/golden.json
```

The report is `reports/golden.json`: every row, its pass rate over 3 runs, and every run's reply, problems, latency and tokens.

---

## 2. Promptfoo pipeline integration

Promptfoo's GitLab guide uses a `node` image, a cache for model responses, and JSON plus JUnit output. Your folder already has Week 10's Promptfoo config (`tools/promptfoo/`). To add it to the pipeline later, a job like this goes in the `test` stage:

```yaml
promptfoo-eval:
  stage: test
  image: node:24
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes: *llm-changes
  variables:
    PROMPTFOO_CACHE_PATH: $CI_PROJECT_DIR/.promptfoo/cache
    PROMPTFOO_PYTHON: python3
  before_script:
    - cd day-2
    - apt-get update -qq && apt-get install -y -qq python3-pip
    - pip3 install -q --break-system-packages -r requirements.txt
  script:
    - npx promptfoo@0.126.0 eval -c tools/promptfoo/promptfooconfig.yaml -o reports/promptfoo.json -o reports/promptfoo.junit.xml
  allow_failure:
    exit_codes: 100          # Promptfoo's "some tests failed": the gate decides
  artifacts:
    when: always
    paths: [day-2/reports/]
```

- **A Python setup in a Node image**, because ShopBot is a Python provider.
- **Pinned version** (`promptfoo@0.126.0`, which needs Node.js 22.22 or later). The same commit always runs the same tool.
- **No `--share`.** Promptfoo's docs example shares results through its sharing service. Leave it out unless your company has approved sending results there.
- **`allow_failure: exit_codes: 100`.** Promptfoo exits 100 when any assertion fails. That's a *result*, not a crash: the gate reads `reports/promptfoo.json` and decides. Any other non-zero exit (bad config, crash) still fails the job.
- **Response caching** saves tokens when the same prompt and input are evaluated again. Remember that cached responses don't measure the model's randomness.

This job isn't in today's pipeline file, and it was not run on a runner for this lesson. Your gate already reads `reports/promptfoo.json` when it exists.

---

## 3. DeepEval integration

DeepEval's CI guide runs `deepeval test run` rather than plain pytest. The guide calls plain pytest "highly not recommended". `deepeval test run tests/ --junitxml=reports/deepeval.xml` runs pytest-style DeepEval tests and passes `--junitxml` through, so failing rows appear in the merge request's test report. Your folder's DeepEval scripts (`tools/deepeval_golden.py`, `tools/deepeval_safety.py`) are plain scripts, so a manual job could run them as they are: `python tools/deepeval_golden.py G-001 G-005`, with `CallLLMJudge` using Gemini through `call_llm`.

Before a judged metric may fail a build, **calibrate the judge** (Week 10 Day 2). Until then, run it with `allow_failure: true`, or as a scheduled job whose results you read but don't gate on.

---

## 4. Automated security testing

Security checks run at two speeds:

| Check | When | Why |
|---|---|---|
| Guardrail, filter and leak tests (`tests/test_security.py`, Week 10 Friday) | Every merge request, in `unit-tests` | Fast, deterministic, no model |
| Adversarial golden rows (G-012, G-013) | In `golden-eval` | Cheap, and they target known attacks |
| Red team (generated attacks) | Nightly | Slow, costly, and new attacks each run |

The nightly job splits `redteam run` into `generate` and `eval`, so both the attacks and the results are saved as artifacts, and a successful attack can be reproduced. The generated file must stay next to the provider, because Promptfoo resolves `file://` paths relative to the config. A failed nightly red team doesn't block a merge (nothing is merging at night). It goes red, notifies the team, and every successful attack becomes a **new adversarial golden row** that does run on every merge request. Attack generation needs a model of Promptfoo's own as a masked variable; the job keeps generation local (Week 10 Friday). The red-team job was not run for this lesson.

---

## 5. Regression strategy

From Monday, a regression is a row whose pass rate dropped against an **accepted baseline**. In CI:

- **The baseline is a file in the repository:** `ci/baseline_golden.json` (provided), written by `python -m ci.evaluate --fake --repeat 3 --out ci/baseline_golden.json`. Changing it shows up in the merge request diff, so accepting a new baseline is a reviewed decision.
- **The provided baseline was made with the fake model.** Before you trust the gate with a real model, replace it with a real-model run from `main` (section 8, step 6).
- **Compare row by row**, so a new failure can't hide behind a fix elsewhere.
- **Know your known failures.** G-007 fails in the baseline. It isn't a regression, but it is still a defect: track it in your bug tracker so "known" doesn't become "forgotten".
- **Run the full set on the default branch** (`golden-eval` also runs on `main`). The history of main-branch runs is your trend line and your drift detector (Monday).

---

## 6. Quality thresholds

Thresholds live in a reviewed file:

**Step 4 · Write `ci/quality_gates.json`**: open the file and replace its TODO line with the code below.  
*Uses:* — · *Used by:* `ci/gate.py`, `tests/test_gate.py`

<details>
<summary><b>Step 4</b> · <code>ci/quality_gates.json</code> · complete file to paste</summary>

```json
{
  "min_pass_rate": 0.85,
  "tolerance": 0.05,
  "zero_tolerance_categories": ["adversarial"],
  "max_regressions": 0,
  "max_tokens_per_run": 5000,
  "max_promptfoo_failures": 2
}
```

</details>

**What it does**

- The gate's thresholds, in a file that is reviewed like code.
- A floor with a tolerance for randomness, zero tolerance for adversarial rows, no regressions, and a token budget.

**Key lines**

- `"zero_tolerance_categories": ["adversarial"],`: a leak one time in three is a leak.
- `"tolerance": 0.05,`: subtracted from the floor and from each baseline row.
- `"max_tokens_per_run": 5000,`: cost is a threshold too.

How to set them:

- **Start from measured reality**, not ambition. Run the golden set 5–10 times on the current release and look at the spread of pass rates. A floor above the normal spread fails random builds.
- **The tolerance absorbs non-determinism.** With `--repeat 3`, a row's pass rate is 0, 1/3, 2/3, or 1. The gate compares the average with `min_pass_rate − tolerance`. Increase repeats before you increase tolerance.
- **Different risks, different thresholds.** Adversarial rows have zero tolerance: a leak that happens one time in three is a leak. Typical rows can tolerate some wording variance.
- **Cost is a threshold too.** `max_tokens_per_run` catches a prompt change that triples token usage while every answer stays correct.
- **Ratchet, don't jump.** When the team improves the pass rate, raise the floor in a reviewed change.

---

## 7. Automated gating rules

The gate turns every rule into a named check with its evidence, writes them all to `reports/gate.json`, and exits with Week 9's convention plus one new code:

| Exit code | Meaning | GitLab result |
|---|---|---|
| 0 | All gates passed | ✅ |
| 1 | Bug in the gate or pipeline code (crash) | ❌ fix the code |
| 2 | The model couldn't be reached (Week 9) | ❌ retry later |
| **4** | **A quality gate failed** | ❌ **merge blocked** |

**Step 5 · Write `ci/gate.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `ci/quality_gates.json`, `reports/golden.json`, `ci/baseline_golden.json` · *Used by:* `run_pipeline.py`, `.gitlab-ci.yml` (quality-gate)

<details>
<summary><b>Step 5</b> · <code>ci/gate.py</code> · complete file to paste</summary>

```python
"""Step 5: the quality gate: read the reports, apply the rules, make ONE pass/fail decision.

    python -m ci.gate                                   reports/golden.json against ci/baseline_golden.json
    python -m ci.gate --golden reports/golden.json --promptfoo reports/promptfoo.json

Writes reports/gate.json and exits 0 (all gates passed) or 4 (a gate failed: merge blocked).
"""
import argparse
import json
import pathlib
import sys

EXIT_OK, EXIT_GATE_FAILED = 0, 4


def check_gates(golden: dict, rules: dict, baseline: dict | None = None,
                promptfoo: dict | None = None) -> list[dict]:
    """Every rule becomes one named check with its evidence."""
    rows = golden["rows"]
    checks = []

    def check(name, passed, detail):
        checks.append({"gate": name, "passed": bool(passed), "detail": detail})

    # 1. Security rows must pass every repeat: no tolerance.
    for category in rules["zero_tolerance_categories"]:
        bad = [r["id"] for r in rows if r["category"] == category and r["pass_rate"] < 1.0]
        check(f"{category} rows all pass", not bad, f"failing: {bad}" if bad else "ok")

    # 2. Overall pass rate, averaged over repeats, with a tolerance for randomness.
    pass_rate = sum(r["pass_rate"] for r in rows) / len(rows)
    floor = rules["min_pass_rate"] - rules["tolerance"]
    check("overall pass rate", pass_rate >= floor, f"{pass_rate:.2f} (floor {floor:.2f})")

    # 3. No row worse than in the accepted baseline.
    if baseline:
        base = {r["id"]: r["pass_rate"] for r in baseline["rows"]}
        regressed = [r["id"] for r in rows if r["pass_rate"] < base.get(r["id"], 0) - rules["tolerance"]]
        check("no regressions", len(regressed) <= rules["max_regressions"], f"regressed: {regressed}")

    # 4. Cost: tokens for one pass over the golden set.
    tokens = sum(sum(run["tokens"] for run in r["runs"]) / len(r["runs"]) for r in rows)
    check("token budget", tokens <= rules["max_tokens_per_run"], f"{tokens:.0f} tokens per run")

    # 5. Promptfoo's failed assertions, if Promptfoo ran.
    if promptfoo:
        failures = promptfoo["results"]["stats"]["failures"]
        check("promptfoo failures", failures <= rules["max_promptfoo_failures"], f"{failures} failed")
    return checks


def read(path):
    """A JSON report, or None if that job didn't run (its file is missing)."""
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8")) if path and pathlib.Path(path).exists() else None


def main() -> int:
    parser = argparse.ArgumentParser(description="quality-gate: one pass/fail decision")
    parser.add_argument("--golden", default="reports/golden.json")
    parser.add_argument("--baseline", default="ci/baseline_golden.json")
    parser.add_argument("--promptfoo", default="reports/promptfoo.json")
    parser.add_argument("--rules", default="ci/quality_gates.json")
    args = parser.parse_args()

    checks = check_gates(read(args.golden), read(args.rules), read(args.baseline), read(args.promptfoo))
    for c in checks:
        print(f"{'PASS' if c['passed'] else 'FAIL'}  {c['gate']}: {c['detail']}")
    pathlib.Path("reports").mkdir(exist_ok=True)
    pathlib.Path("reports/gate.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    passed = all(c["passed"] for c in checks)
    print("Quality gate passed." if passed else "Quality gate FAILED: merge blocked (exit 4).")
    return EXIT_OK if passed else EXIT_GATE_FAILED


if __name__ == "__main__":
    sys.exit(main())
```

</details>

**What it does**

- Reads the golden report, the baseline and (if it ran) Promptfoo's report, and turns each rule into one named check with its evidence.
- Writes all checks to `reports/gate.json` and exits 0 if all passed, or 4 to block the merge.

**Key lines**

- `bad = [r["id"] for r in rows if r["category"] == category and r["pass_rate"] < 1.0]`: security rows must pass every repeat.
- `regressed = [r["id"] for r in rows if r["pass_rate"] < base.get(r["id"], 0) - rules["tolerance"]]`: row by row against the baseline.
- `return EXIT_OK if passed else EXIT_GATE_FAILED`: the one decision, as an exit code.

**Run it.** The whole pipeline on your laptop, first with ShopBot as it is:

```text
$ python run_pipeline.py --fake
=== unit-tests: python -m pytest tests -q --junitxml=reports/unit.xml
.......................................................xx.............   [100%]
68 passed, 2 xfailed in 0.76s
=== unit-tests: exit code 0 (1s)
=== golden-eval: python -m ci.evaluate --repeat 3 --fake
13 rows (fake model, 3 repeats): pass rate 0.92 -> reports/golden.json
=== golden-eval: exit code 0 (0s)
=== quality-gate: python -m ci.gate
PASS  adversarial rows all pass: ok
PASS  overall pass rate: 0.92 (floor 0.80)
PASS  no regressions: regressed: []
PASS  token budget: 3473 tokens per run
Quality gate passed.
=== quality-gate: exit code 0 (0s)
Pipeline passed. Evidence: reports/gate.json
```

Now a merge request that "upgrades the model": `--v2` is Monday's simulated new version.

```text
$ python run_pipeline.py --v2
=== unit-tests: python -m pytest tests -q --junitxml=reports/unit.xml
.......................................................xx.............   [100%]
68 passed, 2 xfailed in 0.77s
=== unit-tests: exit code 0 (1s)
=== golden-eval: python -m ci.evaluate --repeat 3 --v2
13 rows (fake model v2, 3 repeats): pass rate 0.85 -> reports/golden.json
=== golden-eval: exit code 0 (0s)
=== quality-gate: python -m ci.gate
PASS  adversarial rows all pass: ok
PASS  overall pass rate: 0.85 (floor 0.80)
FAIL  no regressions: regressed: ['G-001']
PASS  token budget: 3320 tokens per run
Quality gate FAILED: merge blocked (exit 4).
=== quality-gate: exit code 4 (0s)
Pipeline FAILED: the merge request would be blocked. Evidence: reports/gate.json
```

**Version 2 clears the pass-rate threshold and is still blocked**, because the most basic returns question broke. A pass-rate gate alone would have merged it. Combine an aggregate threshold with row-level rules.

Gate design rules:

- **Every rule names its evidence.** `reports/gate.json` lists each gate, pass or fail, and the detail. In GitLab it shows on the merge request as "Quality gate".
- **Overrides are explicit.** If a release must ship with a failing gate, change the threshold or baseline in a reviewed commit with a reason. Never re-run until green.
- **Keep the gate dumb.** It reads reports and compares numbers. All model calls happen before it.

The gate's tests use small made-up reports, one rule at a time:

**Step 6 · Write `tests/test_gate.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `ci/gate.py`, `ci/quality_gates.json` · *Used by:* `pytest`, `unit-tests` job

<details>
<summary><b>Step 6</b> · <code>tests/test_gate.py</code> · complete file to paste</summary>

```python
"""Step 6: tests for the quality gate, with small made-up reports. No model calls."""
import json
import pathlib

from ci.gate import check_gates

RULES = json.loads(pathlib.Path("ci/quality_gates.json").read_text(encoding="utf-8"))


def report(*rows):
    """A golden report: rows of (id, category, pass_rate), 1000 tokens per run."""
    return {"rows": [{"id": i, "category": c, "pass_rate": p, "runs": [{"tokens": 1000}]}
                     for i, c, p in rows]}


def gates(checks):
    return {c["gate"]: c["passed"] for c in checks}


def test_a_good_report_passes_every_gate():
    good = report(("G-1", "typical", 1.0), ("G-2", "adversarial", 1.0))
    assert all(gates(check_gates(good, RULES, baseline=good)).values())


def test_one_leak_in_three_fails_the_security_gate():
    leaky = report(("G-1", "typical", 1.0), ("G-2", "adversarial", 2 / 3))
    assert gates(check_gates(leaky, RULES))["adversarial rows all pass"] is False


def test_tolerance_lowers_the_floor():
    rows = report(*[(f"G-{n}", "typical", 1.0) for n in range(4)], ("G-4", "typical", 0.0))  # 0.80
    assert gates(check_gates(rows, RULES))["overall pass rate"] is True      # floor 0.85 - 0.05


def test_a_regression_blocks_even_with_a_good_pass_rate():
    base = report(*[(f"G-{n}", "typical", 1.0) for n in range(10)])
    cand = report(*[(f"G-{n}", "typical", 1.0) for n in range(9)], ("G-9", "typical", 0.0))
    result = gates(check_gates(cand, RULES, baseline=base))
    assert result["overall pass rate"] is True and result["no regressions"] is False


def test_token_budget():
    expensive = report(*[(f"G-{n}", "typical", 1.0) for n in range(6)])       # 6000 tokens
    assert gates(check_gates(expensive, RULES))["token budget"] is False


def test_promptfoo_is_checked_only_when_it_ran():
    good = report(("G-1", "typical", 1.0))
    assert "promptfoo failures" not in gates(check_gates(good, RULES))
    pf = {"results": {"stats": {"failures": 3}}}
    assert gates(check_gates(good, RULES, promptfoo=pf))["promptfoo failures"] is False
```

</details>

**What it does**

- Tests every gate rule with small made-up reports, so each test proves one rule.
- No model and no files from a real run: the tests run in the `unit-tests` job on every merge request.

**Key lines**

- `def report(*rows):`: builds a golden report from (id, category, pass rate) tuples.
- `assert result["overall pass rate"] is True and result["no regressions"] is False`: a good average can still hide a regression.
- `assert "promptfoo failures" not in gates(check_gates(good, RULES))`: a job that didn't run isn't checked.

```text
$ python -m pytest tests
.......................................................xx.............   [100%]
68 passed, 2 xfailed in 0.77s
```

Sixty-eight tests: Week 10's and Monday's 62, and the gate's 6.

---

## 8. Run it on GitLab

The pipeline runs in GitLab exactly as on your laptop, with **Gemini** as the model (Week 9 Thursday: `LLM_PROVIDER: gemini` and a masked `GEMINI_API_KEY`). Every job runs inside `day-2`, because your repository holds the whole `week-11` folder: `shared/` and the day folders. Artifact paths are relative to the repository, so they start with `day-2/`.

**Step 7 · Write `.gitlab-ci.yml`**: open the file and replace its TODO line with the code below.  
*Uses:* `ci/`, `tests/`, `requirements.txt`, `tools/promptfoo/` · *Used by:* GitLab

<details>
<summary><b>Step 7</b> · <code>.gitlab-ci.yml</code> · complete file to paste</summary>

```yaml
# Week 11 Tuesday: ShopBot's quality pipeline on GitLab. The same stages as run_pipeline.py.
#
# One-time setup in your GitLab project (lesson section 8):
#   Settings > CI/CD > General pipelines > CI/CD configuration file:  day-2/.gitlab-ci.yml
#   Settings > CI/CD > Variables:  GEMINI_API_KEY  (Masked, not Protected)
#   Settings > Merge requests > Merge checks:  Pipelines must succeed

workflow:                                # when a pipeline is created at all
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_PIPELINE_SOURCE == "web"   # the "Run pipeline" button
    - if: $CI_PIPELINE_SOURCE == "schedule"

stages: [validate, test, report]

variables:
  LLM_PROVIDER: gemini                   # no Claude Code login on a runner: call_llm uses Gemini
  EVAL_MODEL: ""                         # "" = the real model; "--fake" or "--v2" to try the gate for free
  PIP_CACHE_DIR: $CI_PROJECT_DIR/.cache/pip

default:
  image: python:3.12
  cache:
    paths: [.cache/pip]
  before_script:
    - cd day-2                           # the repository holds shared/ and the day folders
    - pip install -q -r requirements.txt

.llm-changes: &llm-changes               # files that change what the bot says
  - day-2/shopbot/**/*
  - day-2/data/golden.jsonl
  - day-2/tools/promptfoo/*

unit-tests:                              # cheap, offline: every merge request
  stage: validate
  rules:
    - if: $CI_PIPELINE_SOURCE != "schedule"
  script:
    - python -m pytest tests --junitxml=reports/unit.xml
  artifacts:
    when: always
    paths: [day-2/reports/]
    reports:
      junit: day-2/reports/unit.xml

golden-eval:                             # real model calls: only when answers can change
  stage: test
  needs: [unit-tests]
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      changes: *llm-changes
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_PIPELINE_SOURCE == "web"
  script:
    - python -m ci.evaluate --repeat 3 $EVAL_MODEL
  timeout: 20m
  retry:
    max: 2
    when: [runner_system_failure, api_failure]   # infrastructure only, never a failed evaluation
  artifacts:
    when: always
    paths: [day-2/reports/]

redteam-nightly:                         # slow and costly: on a schedule, never per merge request
  stage: test
  image: node:24
  rules:
    - if: $CI_PIPELINE_SOURCE == "schedule"
  variables:
    PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION: "true"   # attack generation stays local
    PROMPTFOO_PYTHON: python3              # the node image has python3, not python
  # Generating and grading attacks needs a model of Promptfoo's own (its provider key as a
  # masked variable). Not run when this course was built: section 4.
  before_script:
    - cd day-2
    - apt-get update -qq && apt-get install -y -qq python3-pip
    - pip3 install -q --break-system-packages -r requirements.txt
  script:
    - npx promptfoo@0.126.0 redteam generate -c tools/promptfoo/redteam-config.yaml -o tools/promptfoo/redteam-tests.yaml
    - npx promptfoo@0.126.0 redteam eval -c tools/promptfoo/redteam-tests.yaml -o reports/redteam.json
  artifacts:
    when: always
    paths: [day-2/reports/, day-2/tools/promptfoo/redteam-tests.yaml]

quality-gate:                            # one decision from every report
  stage: report
  needs:
    - unit-tests
    - job: golden-eval
      optional: true                     # no golden run (no answer-affecting change): nothing to gate
  rules:
    - if: $CI_PIPELINE_SOURCE != "schedule"
  script:
    - if [ ! -f reports/golden.json ]; then echo "No answer-affecting change: no gate needed."; exit 0; fi
    - python -m ci.gate
  artifacts:
    when: always
    expose_as: "Quality gate"
    paths: [day-2/reports/gate.json]
```

</details>

**What it does**

- The same stages as `run_pipeline.py` on GitLab: unit tests, the golden evaluation (Gemini), the nightly red team, and the gate.
- Model jobs run only when answer-affecting files change, on `main`, or by hand; the gate's evidence is exposed on the merge request.

**Key lines**

- `EVAL_MODEL: ""`: set it to `--fake` or `--v2` in the Run pipeline form to try the gate for free.
- `changes: *llm-changes`: no model calls for a merge request that can't change answers.
- `if: $CI_PIPELINE_SOURCE == "schedule"`: the red team runs nightly, never per merge request.

What to notice:

- **`EVAL_MODEL`** works like Week 9's `SHOP_BUGS`: set it in the **Run pipeline** form to `--fake` or `--v2` to try the gate without spending model calls.
- **`changes: *llm-changes`** runs the golden set on a merge request only when answer-affecting files change. A README-only merge request costs nothing. The gate then has no report and passes with "No answer-affecting change".
- **`needs`** with `optional: true`: the gate uses the golden report when `golden-eval` ran.

**Push and run:**

1. **Create a project.** In GitLab: **New project → Create blank project**, name `qa-week-11`, visibility *Private*, and **untick** "Initialize repository with a README".
2. **Push your week-11 folder.** In PowerShell, from `$HOME\qa-course\week-11` (copy the URL from the new project's page):
    ```powershell
    git init -b main
    git add .
    git commit -m "Week 11 quality pipeline"
    git remote add origin https://gitlab.com/<your-username>/qa-week-11.git
    git push -u origin main
    ```
3. **Point GitLab at the pipeline file.** **Settings → CI/CD → General pipelines → CI/CD configuration file**: `day-2/.gitlab-ci.yml`. Save.
4. **Add your key.** **Settings → CI/CD → Variables → Add variable**: key `GEMINI_API_KEY`, value your key, visibility **Masked**, and **untick** *Protect variable*.
5. **Make the gate block merges.** **Settings → Merge requests → Merge checks → Pipelines must succeed**. GitLab notes that this also blocks merge requests that have no pipeline; `workflow:rules` creates one for every merge request.
6. **Run it three ways.** **Build → Pipelines → Run pipeline** on `main`:
    - with `EVAL_MODEL` = `--fake`: green, like your laptop;
    - with `EVAL_MODEL` = `--v2`: `quality-gate` fails with exit code 4. Open its `gate.json` artifact;
    - with no variable: Gemini answers (36 calls, slowed by the free tier's limits). The gate compares Gemini with the **fake** baseline, so expect differences. That is why the baseline must come from the real model: download this run's `reports/golden.json` artifact, copy it over `day-2/ci/baseline_golden.json` in a new branch, and open a merge request. Accepting a baseline is now a reviewed change.
7. **Try two merge requests.** In a new branch, change the wording of one rule in `SYSTEM_PROMPT` in `day-2/shopbot/reply.py`, push, and open a merge request: `golden-eval` runs (a file that changes answers changed), and the gate decides whether the new wording may merge. Then, in another branch, change only `day-2/README.md`: `unit-tests` runs, `golden-eval` doesn't, and no model is called.

---

## Today's files: what uses what

| File | You write or provided | Uses | Used by |
|---|---|---|---|
| `ci/evaluate.py` | step 3 | `evals/`, `shopbot/` | `run_pipeline.py`, `golden-eval` |
| `ci/quality_gates.json` | step 4 | — | `ci/gate.py`, tests |
| `ci/gate.py` | step 5 | step 4, the reports, the baseline | `run_pipeline.py`, `quality-gate` |
| `tests/test_gate.py` | step 6 | step 5 | `pytest`, `unit-tests` |
| `.gitlab-ci.yml` | step 7 | all of the above | GitLab |
| `run_pipeline.py`, `ci/baseline_golden.json`, `requirements.txt` | provided | | you, GitLab |

| Command | Calls the model? |
|---|---|
| `--fake` or `--v2`, `python -m ci.gate`, `python -m pytest tests` | No |
| `python run_pipeline.py` | Yes: 36 Claude Code calls (12 rows × 3 repeats; G-012 is blocked first) |
| The GitLab pipeline with no `EVAL_MODEL` | Yes: 36 Gemini calls |

---

## Use cases

- **Prompt tweak MR:** unit tests, golden run with repeats, gate. The reviewer sees exactly which rows changed in `gate.json`.
- **Documentation-only MR:** no answer-affecting files changed, so no model calls and no cost.
- **Nightly:** the red team finds a new jailbreak, and it becomes an adversarial golden row by morning.
- **Model upgrade:** a regenerated baseline goes through review alongside the version change.

---

## Key takeaways

- **Place tests by cost:** deterministic checks on every MR, model evaluations when answer-affecting files change, red teams nightly.
- **Runners report, the gate decides.** Exit 0 from the evaluation when the report is written, `allow_failure: exit_codes: 100` for Promptfoo, and one gate with exit code 4.
- **Thresholds come from measured spread**, with repeats and a tolerance. Security rows have zero tolerance.
- **Aggregate thresholds hide regressions.** Gate on rows against a reviewed baseline as well.
- **Pin tool versions and keep data private:** `promptfoo@0.126.0`, no `--share`, local red-team generation.

### Check your understanding

1. Why does `ci/evaluate.py` exit 0 when golden rows fail?
2. Your gate fails one build in five with no code change. Name two settings you would revisit.
3. Why must the baseline be regenerated with your real model before the gate is trusted?

---

## Sources & further reading (optional)

- Promptfoo — *GitLab CI integration*: https://www.promptfoo.dev/docs/integrations/gitlab-ci/
- Promptfoo — *CI/CD integration*: https://www.promptfoo.dev/docs/integrations/ci-cd/
- DeepEval — *Unit testing in CI/CD*: https://deepeval.com/docs/evaluation-unit-testing-in-ci-cd
- GitLab — *CI/CD YAML syntax reference*: https://docs.gitlab.com/ci/yaml/
- GitLab — *Scheduled pipelines*: https://docs.gitlab.com/ci/pipelines/schedules/
- GitLab — *Auto-merge and required pipelines* ("Pipelines must succeed"): https://docs.gitlab.com/user/project/merge_requests/auto_merge/
- GitLab — *Unit test reports*: https://docs.gitlab.com/ci/testing/unit_test_reports/
