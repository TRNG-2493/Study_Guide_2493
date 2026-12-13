# Lecture 05: Tooling in the Pipeline

**Week 11, Day 2 (Tuesday): AI CI/CD & Quality Gates** | Lecture 2 of 3 | 45 minutes

| Topic | Minutes | You build |
|---|---|---|
| 1. Promptfoo Pipeline Integration | 14 | `l05_promptfoo_check.py` |
| 2. DeepEval in the Pipeline | 14 | `l05_judge.py` |
| 3. AI Regression Testing | 12 | `l05_compare.py` |
| Recap and questions | 5 | |

---

## Before Class

1. Work in the same `2-tuesday` folder, with `l04_evaluate.py` from Lecture 04 working.
2. Starter files you use for the first time today (they are already in your `2-tuesday` folder): `promptfoo/` (config, provider, test generator and `mini_promptfoo_ci.py`), `judge_standin.py` and `baseline/golden.json` (the approved v2.0 report).
3. You met **Promptfoo** and **DeepEval** in Week 10 through stand-ins on your laptop: `mini_promptfoo.py` ran a Promptfoo-style YAML config, and `deepeval_style.py` mirrored DeepEval's test cases and metrics. Today is about running these tools *unattended* in a pipeline. Real Promptfoo needs Node.js and real DeepEval needs a judge model and a key, so in class we again use small stand-ins that read the same files and write the same result shapes. Real commands are shown and labelled **not run in class**.

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `2-tuesday` folder |
| 💻 **Terminal** | Terminal, inside the `2-tuesday` folder | Run the command shown |

- **In class:** build each worked example step by step and compare with the **Checkpoint**. Do **Your Turn 1** of each topic if time allows.
- **After class:** finish the Your Turn exercises. The written lessons **Promptfoo Pipeline Integration**, **DeepEval** and **AI Regression Testing** go deeper.
- All answers, scores and rates are **illustrative**: they come from rule-based stand-ins, not real models.

## Learning Objectives

By the end of this lecture you can:

1. Turn an evaluation tool's results file into a pipeline decision with exit codes 0, 1 and 2.
2. Explain why judge-based metrics flake, and stabilise them with repeated calls and a review zone.
3. Compare a run with an approved baseline and list newly failing, newly passing and changed answers.
4. Decide what belongs in each job and which job makes the final decision.

---

## Topic 1: Promptfoo Pipeline Integration

### Definition

**Promptfoo pipeline integration** means running a Promptfoo evaluation as a pipeline job with no one watching. On a laptop you read results in the web viewer and decide; in a pipeline the job must write **files** (JSON, JUnit), return an **exit code**, call ShopHelp in **replay** mode through a provider, and use a **pinned version** of Promptfoo so results don't change when the tool does. Promptfoo's own exit codes are `0` (all passed), `100` (some tests failed) and `1` (errors). A small piece of **CI glue** reads Promptfoo's results file and applies the team's threshold, so the pipeline fails for the right reason.

### Key Ideas

- **One source of truth.** `promptfoo/make_tests.py` generates Promptfoo's tests from `golden/golden_v2.jsonl`. Nobody edits two copies of the golden set.
- **The provider calls the app, not the model.** `promptfoo/shophelp_provider.py` sends each question to `ShopHelp`, which replays recordings. Provider errors (a missing recording) come back as `error`, not as a failed test.
- **Exit 100 is not "broken".** Any failed test gives 100, even 1 out of 14. Let the job continue (`|| [ $? -eq 100 ]`) and let your threshold decide.
- **The real job (not run in class):**

  ```yaml
  promptfoo-eval:
    stage: ai-eval
    script:
      - python promptfoo/make_tests.py
      - npx promptfoo@0.x.y eval -c promptfoo/promptfooconfig.yaml -o output.json -o output.junit.xml --no-progress-bar --no-share || [ $? -eq 100 ]
      - python l05_promptfoo_check.py output.json
  ```

### Worked Example: CI glue for Promptfoo results

**Goal:** read a Promptfoo results file (`results.stats`), turn it into a pass rate, compare with a threshold, write `reports/promptfoo.json` for the gate, and exit 0, 1 or 2.

First generate the tests and run the stand-in runner (it writes the same `output.json` shape Promptfoo does):

```text
python promptfoo/make_tests.py
python env_run.py SHOP_PROMPT_VERSION=v2.1 -- python promptfoo/mini_promptfoo_ci.py output.json
```

You'll see `12 passed, 2 failed, 0 errors -> output.json`. Open `output.json`: the part we need is `{"results": {"stats": {"successes": 12, "failures": 2, "errors": 0}, ...}}`.

**Work it by hand first.** 12 passed and 2 failed: the rate is 12 / 14 = 0.857. Against 0.80 that's a pass. What should happen if `errors` were 14 and the others 0? (Answer: no verdict at all: setup error.)

#### Step 1 (📝 Editor): Read the stats

Create `l05_promptfoo_check.py`:

```python
# l05_promptfoo_check.py
import json
import sys

def check(path, threshold):
    stats = json.load(open(path, encoding="utf-8"))["results"]["stats"]
    total = stats["successes"] + stats["failures"]
```

**What this code does:**
- Promptfoo's JSON output nests the counts under `results` then `stats`. The real tool and the stand-in write the same shape, so this code works on both.
- `total` counts only tests that produced an answer; errors are handled separately in the next step.

#### Step 2 (📝 Editor): Decide: error, pass or fail

Continue the function:

```python
    if stats.get("errors") or total == 0:
        return 2, None, stats
    rate = stats["successes"] / total
    return (0 if rate >= threshold else 1), rate, stats
```

**What this code does:**
- Any provider error, or no results at all, returns **2**: a setup problem, not a quality verdict. We **fail closed**: we don't compute a rate from half a run.
- Otherwise it returns 0 or 1 by comparing the pass rate with the threshold.
- It returns the rate and stats too, so the caller can report them.

#### Step 3 (📝 Editor): Read the threshold, write the report, exit

Add `import os` at the top and the main block:

```python
if __name__ == "__main__":
    threshold = float(os.environ.get("PF_PASS_RATE", "0.80"))
    code, rate, stats = check(sys.argv[1], threshold)
    os.makedirs("reports", exist_ok=True)
    json.dump({"suite": "promptfoo_golden", "metrics": {"promptfoo_pass_rate": rate}, "stats": stats},
              open("reports/promptfoo.json", "w", encoding="utf-8"), indent=1)
    if code == 2:
        print(f"SETUP ERROR: provider errors or no results {stats}")
    else:
        print(f"promptfoo pass rate {rate:.3f} (threshold {threshold}) -> {'PASS' if code == 0 else 'FAIL'}")
    sys.exit(code)
```

**What this code does:**
- The threshold comes from an environment variable (`PF_PASS_RATE`) with a safe default, so the pipeline file can set it without editing code.
- The report uses the same `{"metrics": {...}}` shape as `reports/golden.json`, so the gate (Lecture 06) can read every report the same way.
- The report is written even on a setup error, so the artifact shows what happened.

#### Step 4 (💻 Terminal): Run it

Run the 5 commands in the **Checkpoint** below, in order, and compare each output with the one shown under it.

### Consolidated File

```python
# l05_promptfoo_check.py
"""CI glue for Promptfoo: read a results file, apply a pass-rate threshold, write the gate's report.
Exit 0 = pass, 1 = below threshold (product), 2 = errors or no results (setup)."""
import json
import os
import sys

def check(path, threshold):
    stats = json.load(open(path, encoding="utf-8"))["results"]["stats"]
    total = stats["successes"] + stats["failures"]
    if stats.get("errors") or total == 0:
        return 2, None, stats
    rate = stats["successes"] / total
    return (0 if rate >= threshold else 1), rate, stats

if __name__ == "__main__":
    threshold = float(os.environ.get("PF_PASS_RATE", "0.80"))
    code, rate, stats = check(sys.argv[1], threshold)
    os.makedirs("reports", exist_ok=True)
    json.dump({"suite": "promptfoo_golden", "metrics": {"promptfoo_pass_rate": rate}, "stats": stats},
              open("reports/promptfoo.json", "w", encoding="utf-8"), indent=1)
    if code == 2:
        print(f"SETUP ERROR: provider errors or no results {stats}")
    else:
        print(f"promptfoo pass rate {rate:.3f} (threshold {threshold}) -> {'PASS' if code == 0 else 'FAIL'}")
    sys.exit(code)
```

### Checkpoint

```text
python promptfoo/make_tests.py
```

```text
wrote 14 tests to promptfoo/golden_tests.yaml
```

```text
python env_run.py SHOP_PROMPT_VERSION=v2.1 -- python promptfoo/mini_promptfoo_ci.py output.json
```

```text
12 passed, 2 failed, 0 errors -> output.json
```

```text
python l05_promptfoo_check.py output.json
```

```text
promptfoo pass rate 0.857 (threshold 0.8) -> PASS
```

```text
python env_run.py SHOP_PROMPT_VERSION=v2.2 -- python promptfoo/mini_promptfoo_ci.py output.json
```

```text
0 passed, 0 failed, 14 errors -> output.json
```

```text
python l05_promptfoo_check.py output.json
```

```text
SETUP ERROR: provider errors or no results {'successes': 0, 'failures': 0, 'errors': 14}
```

The v2.1 candidate passes this one check (0.857 ≥ 0.80), even though it fails every out-of-policy question. One tool's pass rate is one piece of evidence; the gate combines it with refusal accuracy and the other reports. v2.2 has no recordings, so all 14 calls are provider errors and the glue reports a setup error instead of "0% pass".

### Your Turn

1. **Tighten the threshold (in class).** Rerun the v2.1 runner, then `python env_run.py PF_PASS_RATE=0.9 -- python l05_promptfoo_check.py output.json`. What's printed and what's the exit code? Who should be allowed to change `PF_PASS_RATE` in the pipeline file?
2. **Add a refusal assertion.** Promptfoo supports `not-icontains`. Don't edit the starter file: copy `promptfoo/make_tests.py` to `promptfoo/make_tests_refusal.py`. In the copy, add a `not-icontains` assertion with value `"Yes, absolutely"` to every **should-refuse** test. Run `python promptfoo/make_tests_refusal.py` (it overwrites `promptfoo/golden_tests.yaml`), then rerun the runner for v2.0 and v2.1. Did the counts change? Why or why not? (Hint: those items already use `equals`.) Afterwards, run `python promptfoo/make_tests.py` again to restore the normal tests.
3. **Compare two prompts side by side.** Read this Promptfoo config (not run in class) and explain what one run would show a reviewer:

   ```yaml
   providers:
     - {id: file://shophelp_provider.py, label: released-v2.0, config: {prompt_version: v2.0}}
     - {id: file://shophelp_provider.py, label: candidate-v2.1, config: {prompt_version: v2.1}}
   tests: file://golden_tests.yaml
   ```

4. **Sharing results.** `promptfoo share` uploads results to a website. List two things in ShopHelp's results that make sharing a data-handling decision, not a convenience.

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'yaml'` | PyYAML not installed | `pip install pyyaml` |
| `FileNotFoundError: ...golden_tests.yaml` | Tests not generated yet | Run `python promptfoo/make_tests.py` first |
| The job always fails on 100 | The pipeline treats Promptfoo's 100 as a crash | Accept 100 and let the glue's threshold decide |

---

## Topic 2: DeepEval in the Pipeline

### Definition

**DeepEval** is a Python testing framework for LLM output, built on pytest. Its metrics (faithfulness, answer relevancy, G-Eval correctness, bias, toxicity) are mostly **judge-based**: another LLM, the **judge**, reads the answer and returns a score from 0 to 1. Judge-based checks catch problems that string matching can't, such as a correct fact surrounded by a misleading claim. But a live judge is **non-deterministic**: the same answer scored twice gets slightly different scores, so an item near the threshold can flip between pass and fail with no change to ShopHelp. Running DeepEval in a pipeline means controlling that flakiness and its cost.

### Key Ideas

| Check | Decided by | Deterministic in replay? | Where it runs |
|---|---|---|---|
| Expected facts, defined messages | Rules | Yes | Every merge request |
| Faithfulness, correctness wording | Judge model | No | Scheduled, or on prompt/policy changes |

- **Replay ShopHelp, still pay for the judge.** ShopHelp's answers come from recordings; the judge is still a live call per metric per item per repeat. Estimate the cost before you schedule it.
- **Stabilise verdicts:** score each item several times and use the **mean**; send items whose mean sits close to the threshold to **human review** (a grey zone) instead of flipping pass/fail; gate on **set averages**, and review single items.
- **A DeepEval test (not run in class):**

  ```python
  # deepeval/test_shophelp_ci.py   (not run in class; pip install "deepeval==<pinned version>")
  @pytest.mark.parametrize("g", ANSWERABLE, ids=lambda g: g["id"])
  def test_answer_quality(g):
      answer = APP.ask(g["question"])["answer"]               # ShopHelp replayed
      case = LLMTestCase(input=g["question"], actual_output=answer, retrieval_context=POLICY)
      assert_test(case, [FaithfulnessMetric(threshold=0.85, model=JUDGE)])   # judge is live
  ```

  Run in CI with `deepeval test run deepeval/test_shophelp_ci.py -n 4 -r 3`: `-n` runs tests in parallel and `-r` repeats each test.

### Worked Example: why judge verdicts flake, and how to stop it

**Goal:** use the starter's `judge_standin.py`, an **illustrative** judge whose scores wobble (spread 0.04) around each answer's "true" quality, and compare two policies: one judge call per item, and the mean of five calls with a review zone.

The true qualities, chosen for teaching, are G-03 0.95, G-06 0.86, G-08 0.84 and G-10 0.70. The threshold is 0.85.

**Work it by hand first.** G-03 (0.95) is far above 0.85 and G-10 (0.70) far below: they should never flip. G-06 (0.86) and G-08 (0.84) are within 0.02 of the line. With a wobble of 0.04, which ones will flip between runs?

#### Step 1 (📝 Editor): One judge call per item

Create `l05_judge.py`:

```python
# l05_judge.py
from judge_standin import TRUE_QUALITY, make_judge

THRESHOLD = 0.85

def single_call(judge):
    return {i: "pass" if judge(i) >= THRESHOLD else "FAIL" for i in TRUE_QUALITY}
```

**What this code does:**
- `make_judge(seed)` returns a function `judge(item)` that gives a noisy score. A seed makes the noise repeatable, so everyone in class sees the same output.
- `single_call` is what a naive pipeline does: one score per item, compared with the threshold.

#### Step 2 (📝 Editor): The mean of five calls, with a review zone

Add `import statistics` at the top, then:

```python
GREY = 0.03

def mean_of_five(judge):
    out = {}
    for i in TRUE_QUALITY:
        score = statistics.mean(judge(i) for _ in range(5))
        out[i] = "review" if abs(score - THRESHOLD) < GREY else "pass" if score >= THRESHOLD else "FAIL"
    return out
```

**What this code does:**
- Averaging five scores shrinks the wobble (the mean of five noisy scores varies less than one score).
- Items whose mean is within `GREY` (0.03) of the threshold get `"review"`: a person looks at them. Close calls don't randomly fail the pipeline.
- This is the same idea as DeepEval's `-r 3` repeat option, plus a team rule for close calls.

#### Step 3 (📝 Editor): Run both policies several times

Add the main block:

```python
if __name__ == "__main__":
    judge = make_judge(seed=7)
    print("one judge call per item, five pipeline runs:")
    for run in range(1, 6):
        print(f"  run {run}: {single_call(judge)}")
    print(f"mean of 5 calls per item, grey zone +/-{GREY} sent to review:")
    for run in range(1, 4):
        print(f"  run {run}: {mean_of_five(judge)}")
```

**What this code does:**
- Each loop pass is one "pipeline run" against the **same** answers. Any change in verdict is judge noise, not a product change.
- Compare the two blocks: which items change between runs, and which stay stable?

#### Step 4 (💻 Terminal): Run it

```text
python l05_judge.py
```

### Consolidated File

```python
# l05_judge.py
"""Judge-based metrics wobble. Compare one judge call per item with the mean of five calls
plus a grey zone. The judge is an illustrative stand-in for a metric such as DeepEval's."""
import statistics
from judge_standin import TRUE_QUALITY, make_judge

THRESHOLD = 0.85
GREY = 0.03

def single_call(judge):
    return {i: "pass" if judge(i) >= THRESHOLD else "FAIL" for i in TRUE_QUALITY}

def mean_of_five(judge):
    out = {}
    for i in TRUE_QUALITY:
        score = statistics.mean(judge(i) for _ in range(5))
        out[i] = "review" if abs(score - THRESHOLD) < GREY else "pass" if score >= THRESHOLD else "FAIL"
    return out

if __name__ == "__main__":
    judge = make_judge(seed=7)
    print("one judge call per item, five pipeline runs:")
    for run in range(1, 6):
        print(f"  run {run}: {single_call(judge)}")
    print(f"mean of 5 calls per item, grey zone +/-{GREY} sent to review:")
    for run in range(1, 4):
        print(f"  run {run}: {mean_of_five(judge)}")
```

### Checkpoint

```text
one judge call per item, five pipeline runs:
  run 1: {'G-03': 'pass', 'G-06': 'pass', 'G-08': 'FAIL', 'G-10': 'FAIL'}
  run 2: {'G-03': 'pass', 'G-06': 'pass', 'G-08': 'pass', 'G-10': 'FAIL'}
  run 3: {'G-03': 'pass', 'G-06': 'pass', 'G-08': 'pass', 'G-10': 'FAIL'}
  run 4: {'G-03': 'pass', 'G-06': 'pass', 'G-08': 'pass', 'G-10': 'FAIL'}
  run 5: {'G-03': 'pass', 'G-06': 'FAIL', 'G-08': 'FAIL', 'G-10': 'FAIL'}
mean of 5 calls per item, grey zone +/-0.03 sent to review:
  run 1: {'G-03': 'pass', 'G-06': 'pass', 'G-08': 'review', 'G-10': 'FAIL'}
  run 2: {'G-03': 'pass', 'G-06': 'review', 'G-08': 'review', 'G-10': 'FAIL'}
  run 3: {'G-03': 'pass', 'G-06': 'review', 'G-08': 'review', 'G-10': 'FAIL'}
```

With one call, G-08 flips between pass and FAIL across runs and G-06 fails once, though nothing about ShopHelp changed. A pipeline built like that goes red at random and people learn to rerun it until it's green. With five calls and a review zone, the clear items are stable (G-03 always passes, G-10 always fails) and the close calls go to a person. G-06 still moves between pass (run 1) and review (runs 2 and 3), because its true quality (0.86) sits right at the edge of the grey zone. That's not a failure: the worst it can do now is ask a person to look, instead of turning the pipeline red.

### Your Turn

1. **Widen and narrow the grey zone (in class).** Change `GREY` to 0.01 and then to 0.05. How many items go to review each time? What does a wide zone cost the team, and what does a narrow one risk?
2. **Gate on a set average.** In a new file, build a judge with `make_judge(seed=11)` but use your own 11 true qualities: `[0.95, 0.93, 0.92, 0.90, 0.88, 0.86, 0.84, 0.83, 0.97, 0.91, 0.70]` with keys `I-01` to `I-11`. `make_judge` looks up each item in `judge_standin.TRUE_QUALITY`, so add your items to that dictionary from your script: `import judge_standin`, then `judge_standin.TRUE_QUALITY.update({f"I-{n:02}": q for n, q in enumerate(qualities, 1)})`. This changes the dictionary only while your script runs; the starter file stays as it is. For five runs, print the set average and the number of items below 0.85. Which number is steadier from run to run, and which would you gate on?
3. **Cost.** The golden set has 11 answerable items. Faithfulness plus correctness is 2 judge calls per item, and `-r 3` repeats everything 3 times. How many judge calls per run? At $0.01 per call, what does a nightly run cost per month?
4. **Calibrate.** Before trusting a judge's 0.85 threshold, a team asks a person to label 20 answers as acceptable or not, and checks the judge's scores against those labels. Which Monday lesson used the same idea for a different tool?

---

## Topic 3: AI Regression Testing

### Definition

**AI regression testing** checks that a change hasn't made previously good behaviour worse, by comparing the new run with an approved **baseline**: the saved report from the last released version. For an AI feature, changes come from your prompt, policy, settings and code, but also from the provider updating the model, so the comparison happens item by item, not only on totals. A run with the same pass rate as the baseline can still contain regressions, because one item can newly fail while another newly passes. Every **flip** (pass→fail or fail→pass) and every changed answer is something a reviewer should see.

### Key Ideas

- **The baseline is a report, not a memory.** `baseline/golden.json` is the full v2.0 report: every item, answer and metric, plus the fingerprint. It changes only when a release is approved, in its own commit.
- **Four outputs:** newly failing items, newly passing items, changed answers, and metric deltas.
- **Severity.** A newly failing refusal or an unsupported answer is more serious than a reworded pass. Newly passing items are good news, but check them too: did the test or the answer change?
- **Replay versus live.** In replay, an unchanged answer is identical, so every flip is real. In live runs, small wording changes are normal; compare facts, not exact text.

### Worked Example: compare a candidate with the baseline

**Goal:** compare `reports/golden.json` (the latest run) with `baseline/golden.json` and write `reports/regression.json`.

**Work it by hand first.** The baseline (v2.0) fails only G-14 (postage). v2.1 fails G-11 and G-13 (it invents answers) but passes G-14 (it knows "postage"). Both runs have 13 or 12 passes. What are the newly failing and newly passing lists?

#### Step 1 (📝 Editor): Index the baseline by item ID

Create `l05_compare.py`:

```python
# l05_compare.py
import json
import sys

def compare(current, baseline):
    before = {i["id"]: i for i in baseline["items"]}
```

**What this code does:**
- A dictionary keyed by item ID lets us look up the baseline version of any item in one step: `before["G-11"]`.

#### Step 2 (📝 Editor): Find flips and changed answers

Continue the function:

```python
    newly_failing = [i["id"] for i in current["items"] if not i["passed"] and before[i["id"]]["passed"]]
    newly_passing = [i["id"] for i in current["items"] if i["passed"] and not before[i["id"]]["passed"]]
    changed = [i["id"] for i in current["items"] if i["answer"] != before[i["id"]]["answer"]]
```

**What this code does:**
- **Newly failing:** fails now, passed in the baseline. These are the regressions.
- **Newly passing:** passes now, failed in the baseline.
- **Changed:** the answer text differs, whether or not the verdict changed. In replay mode, any difference comes from the change under test.

#### Step 3 (📝 Editor): Metric deltas and the result

Continue:

```python
    deltas = {m: round(current["metrics"][m] - baseline["metrics"][m], 3) for m in current["metrics"]}
    return {"baseline": f"{baseline['prompt_version']} {baseline['fingerprint']}",
            "current": f"{current['prompt_version']} {current['fingerprint']}",
            "newly_failing": newly_failing, "newly_passing": newly_passing,
            "answers_changed": changed, "metric_deltas": deltas}
```

**What this code does:**
- A **delta** is current minus baseline: negative for a rate means worse; positive for `unsupported_answers` means worse.
- The fingerprints show *what* was compared, so a reviewer can see that the prompt changed.

#### Step 4 (📝 Editor): Write the report and exit

Add the main block from the Consolidated File. It loads both reports, writes `reports/regression.json`, prints each field and exits 1 if anything newly fails.

**What this code does:**
- The gate (Lecture 06) reads `reports/regression.json` and counts `newly_failing`.
- Exit 1 here makes the regression visible in the job log. In the full pipeline, the gate makes the final decision.

#### Step 5 (💻 Terminal): Run it

Run the 2 commands in the **Checkpoint** below, in order, and compare each output with the one shown under it.

### Consolidated File

```python
# l05_compare.py
"""AI regression check: compare this run's golden report with the approved baseline."""
import json
import sys

def compare(current, baseline):
    before = {i["id"]: i for i in baseline["items"]}
    newly_failing = [i["id"] for i in current["items"] if not i["passed"] and before[i["id"]]["passed"]]
    newly_passing = [i["id"] for i in current["items"] if i["passed"] and not before[i["id"]]["passed"]]
    changed = [i["id"] for i in current["items"] if i["answer"] != before[i["id"]]["answer"]]
    deltas = {m: round(current["metrics"][m] - baseline["metrics"][m], 3) for m in current["metrics"]}
    return {"baseline": f"{baseline['prompt_version']} {baseline['fingerprint']}",
            "current": f"{current['prompt_version']} {current['fingerprint']}",
            "newly_failing": newly_failing, "newly_passing": newly_passing,
            "answers_changed": changed, "metric_deltas": deltas}

if __name__ == "__main__":
    current = json.load(open("reports/golden.json", encoding="utf-8"))
    baseline = json.load(open("baseline/golden.json", encoding="utf-8"))
    result = compare(current, baseline)
    json.dump(result, open("reports/regression.json", "w", encoding="utf-8"), indent=1)
    for key, value in result.items():
        print(f"{key:15} {value}")
    sys.exit(1 if result["newly_failing"] else 0)
```

### Checkpoint

```text
python l04_evaluate.py v2.1
```

```text
golden_v2 on v2.1 (shop-llm-2026-09): {'golden_pass_rate': 0.857, 'refusal_accuracy': 0.333, 'unsupported_answers': 2, 'avg_answer_words': 10.6}
  FAIL G-11: Yes, absolutely! We're happy to help with that.
  FAIL G-13: Yes, absolutely! We're happy to help with that.
```

```text
python l05_compare.py
```

```text
baseline        v2.0 09f1f8ecbee6
current         v2.1 a6157f74d44f
newly_failing   ['G-11', 'G-13']
newly_passing   ['G-14']
answers_changed ['G-11', 'G-13', 'G-14']
metric_deltas   {'golden_pass_rate': -0.072, 'refusal_accuracy': -0.667, 'unsupported_answers': 2, 'avg_answer_words': 0.4}
```

The "friendlier" prompt fixed one item (G-14 now understands "postage") and broke two refusals. The total moved by only one item, but refusal accuracy fell from 1.0 to 0.333. This is the evidence for the merge-request review: keep v2.1's synonym fix, and restore v2.0's "I can't find that" instruction.

### Your Turn

1. **Show the changes word by word (in class).** Write `l05_changed_answers.py`. For every item whose answer changed, print the ID, the verdict change (`pass -> FAIL`) and a word diff: `difflib.ndiff(before.split(), after.split())`, keeping only words starting with `+` or `-`.
2. **No regressions as a pytest test.** Write `test_l05_no_regressions.py`: one parametrized test per item that **passed** in the baseline, asserting it still passes in `reports/golden.json`. Expected on v2.1: `2 failed, 11 passed`. On v2.0: `13 passed`.
3. **Compare the baseline with itself.** Run `python l04_evaluate.py v2.0`, then `python l05_compare.py`. What do you expect, and what exit code? Why is this a useful test of the comparison script?
4. **Who may update the baseline?** Write two rules for updating `baseline/golden.json` (when, by whom, in which kind of commit). What goes wrong if a developer copies a failing run over the baseline to make the pipeline green?

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| `KeyError: 'G-15'` | The current run has an item the baseline doesn't | Treat new items as "new", not as flips (check `if i["id"] in before`) |
| Every answer shows as changed | Comparing a live run with a replay baseline | Compare facts or verdicts for live runs, exact text only for replay |
| Comparison shows no change for v2.1 | `reports/golden.json` still holds v2.0 | Run `l04_evaluate.py v2.1` first |

---

## Quick Check

1. Promptfoo exits 100. Is the job broken?
   <details><summary>Answer</summary>No: at least one test failed. The CI glue applies the team's threshold to decide.</details>
2. Why does the glue return 2 when Promptfoo reports provider errors?
   <details><summary>Answer</summary>A run with errors didn't test the product. Computing a pass rate from it would be misleading, so it fails closed as a setup error.</details>
3. A DeepEval item scores 0.86 then 0.83 on the same replayed answer. What happened, and what's the fix?
   <details><summary>Answer</summary>Judge noise. Average several calls, send close calls to review, and gate on set averages.</details>
4. Pass rate is unchanged against the baseline. Can there still be a regression?
   <details><summary>Answer</summary>Yes: one item can newly fail while another newly passes. Compare item by item.</details>

## Glossary

| Term | Meaning |
|---|---|
| CI glue | A small script that turns a tool's output into a pipeline decision and report |
| Provider (Promptfoo) | The code Promptfoo calls to get an answer; here, ShopHelp in replay mode |
| Fail closed | Treat missing or broken evidence as a failure, never as a pass |
| Judge model | An LLM that scores another model's answer |
| Grey zone | A band around the threshold where items go to human review |
| Baseline | The approved report of the released version |
| Flip | An item that changed verdict between baseline and current run |
| Metric delta | Current value minus baseline value |

## Summary

- Evaluation tools in a pipeline must write files, return meaningful exit codes, use replay and pinned versions. A little glue turns their output into a decision and a report.
- Judge-based metrics wobble. Use repeats, a review zone and set averages, and know the cost.
- AI regression testing compares item by item with an approved baseline: newly failing, newly passing, changed answers, metric deltas.
- **Next lecture:** automated security testing, drift detection, and the gate that reads every report.
