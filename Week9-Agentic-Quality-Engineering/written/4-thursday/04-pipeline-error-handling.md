# Pipeline Error Handling

> **Goes with:** Lecture 08 (*Pipeline Resilience and Results*), Topic 1, handout `08-pipeline-resilience-and-results.md`. **Folder:** `week09/08-pipeline-resilience-and-results/`. **Files:** `ci/practice.yml`, `.gitlab-ci.yml` (changed in the lecture); `ci/flaky_download.py`, `ci/spell_check.py`, `ci_chain.py`, `ci_local.py` (starter); `hidden_failures_extra.py`, `pytest_exit_codes_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Match** each kind of pipeline problem to `retry`, `allow_failure`, `timeout` or `when: always`.
- **Explain** why retries belong on infrastructure, not on tests.
- **Explain** how the chain's own retries (Lecture 02) and the job's `retry` work together.
- **Recognise** the shortcuts that make a pipeline green by hiding failures.
- **Test** a pipeline's error paths on purpose.

## Why This Matters

Lecture 07's pipeline has one response to every problem: stop. A network hiccup during a download stops it. A spelling mistake in the README stops it. A browser test that hangs holds a runner for an hour and then stops it. After a week of this, the team starts clicking "retry" without reading, then adds `allow_failure: true` everywhere "for now". Six months later the pipeline is green every day and catches nothing.

Error handling is the middle path: respond to each **kind** of problem differently, on purpose, in the pipeline file, where reviewers can see it. Retry what's likely to go away by itself. Let checks that don't matter continue, visibly. Stop what hangs. And make sure the verdict and the report run whatever happened.

## The Concept

### 1. Four settings, four kinds of problem

| Problem | Setting | Example |
|---|---|---|
| A one-off infrastructure hiccup | `retry: 1` or `2` | A download or AI call fails once, then works |
| A check that shouldn't block a release | `allow_failure: true` | A spelling check on the README |
| A job that hangs | `timeout: 15m` | A browser test waiting forever |
| A job that must run even after a failure | `when: always` | The verdict and the report (lessons 05 and 06) |

Each setting answers a different question. `retry`: *should we try again?* `allow_failure`: *should this failure stop the pipeline?* `timeout`: *how long is too long?* `when: always`: *should this run after a failure?* Mixing them up (for example, retrying a job because it "isn't important") hides problems instead of handling them.

**Analogy: a hospital's triage.** Every patient is seen, but not in the same way. A minor bruise gets a plaster and goes home; a serious injury stops everything else. Triage isn't about treating less: it's about matching the response to the problem, and writing down why.

### 2. Retry the infrastructure, not the tests

The practice pipeline's `download-data` job pretends to download over an unreliable network:

```python
MARKER = "ci/.last_failure"
if os.path.exists(MARKER) and time.time() - os.path.getmtime(MARKER) < 60:
    os.remove(MARKER)
    print("  downloaded test data")
    sys.exit(0)
open(MARKER, "w").close()
print("  error: connection reset by peer")
sys.exit(1)
```

Its first attempt fails; an attempt within the next minute succeeds. That's a **transient** failure: it goes away if you wait and try again. `retry: 2` turns it into:

```text
build    download-data  passed on attempt 2
```

Now imagine `retry: 2` on `api-tests`. With `MOCK_BUG=no_discount`, TC-205-01 fails three times in a row, because the bug is still there. The retries add time and change nothing. Worse, a test that fails **sometimes** (a real race condition, say) gets three chances to pass, and the summary says "passed on attempt 3". That's not resilience; it's hiding a bug that will reach users.

So keep retries small (1–2) and only on jobs that talk to networks, browsers or AI services. And notice that the summary still says *on attempt 2*: a retry should always be visible, so someone can spot a job that needs one every time.

### 3. Two levels of retry

The agent chain already retries. Since Lecture 02, `ask` in `retry.py` tries a failing AI call up to three times, waiting a little longer each time. The job's `retry: 1` is a second level: it reruns the **whole job**.

Practice mode shows how they work together. With `AI_OFFLINE` set to `trouble`, US-312's designer call fails once and succeeds on its second attempt **inside** the job. US-313's designer reports a usage limit every time:

```text
  designer US-313: attempt 1 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  designer US-313: attempt 2 failed: ...
  designer US-313: attempt 3 failed: ...
The chain job fails. Stories that need attention: US-313
  attempt 1 failed (exit 1): retrying
```

The job's retry then runs the chain again, and US-313 fails the same way. That's correct: a usage limit that resets at 4 p.m. isn't a hiccup. Fast inner retries handle a call that fails once; the slower job retry handles a runner or network problem that took the whole job down. Neither can fix a problem that's still there.

### 4. `allow_failure`: a decision, not a mute button

```yaml
spell-check:
  stage: build
  allow_failure: true
  script:
    - python ci/spell_check.py
```

The spelling check still runs and still fails. The pipeline continues, and the summary says:

```text
build    spell-check    failed, allowed (exit 1)
```

In GitLab the job shows an orange warning. That's the point: the failure is **visible but not blocking**. It's a decision the team makes once, on purpose, in a reviewed file: "README typos don't stop a release". It must never be used on a gate. If the chain job or a test job were allowed to fail, a FAILED story or a broken discount would merge with a green pipeline.

### 5. Timeouts, in layers

A job that hangs is worse than one that fails: it holds a runner, delays everyone behind it, and reports nothing until someone notices. The course pipeline has timeouts at several levels:

| Level | Where | Value |
|---|---|---|
| One API request | `send_all` in `api_run.py` | `timeout=5` seconds |
| One Claude Code call | `call_claude_code` in `ai.py` | `timeout=300` seconds |
| One job | `timeout: 15m` on `agent-chain` and `ui-tests` | 15 minutes |
| Every job | the runner's own maximum | set by whoever runs GitLab |

Each layer should be shorter than the one above it. Then the most specific timeout fires first, and the message says "the designer call for US-312 timed out", not just "job timed out". A good job timeout is a few times the normal duration: long enough that a healthy run never reaches it, short enough that a stuck one is noticed.

### 6. `when: always`: jobs that must run after a failure

By default, a job runs only if every earlier stage passed. That's right for tests, and exactly wrong for the verdict and the report: they matter **most** when something failed. Lessons 05 and 06 add `quality-gate` and `team-report` with `when: always`.

Don't confuse it with `artifacts: when: always`. The first decides whether the **job runs**; the second decides whether its **files are kept**. This pipeline uses both.

### 7. How pipelines hide failures

Under deadline pressure, every team is tempted by the same shortcuts. Each one trades a visible problem for an invisible one:

- **`|| true` after a command.** "If it fails, succeed anyway." The gate still runs; its result is ignored.
- **`allow_failure: true` on a flaky gate.** The job never blocks anything again, including when it fails for a real reason.
- **`retry` on test jobs.** Real failures get extra chances to look like passes.
- **Raising every timeout.** A slow step stays slow, and hangs longer before anyone notices.
- **Deleting a failing test.** The pipeline goes green; the coverage is gone.

**An illustrative scenario** (invented for this course): a team's agent job failed now and then when the AI service was slow. Someone added `allow_failure: true` "for now". Months later, an instructions change made the agent produce invalid designs on every run. The job was orange on every pipeline for three weeks before anyone looked, because orange had come to mean "that job".

### 8. A job that tested nothing hasn't passed

pytest has its own exit codes. Two of them catch real pipeline mistakes:

- **Exit 4:** pytest was used wrongly, for example a test file that was renamed. `python -m pytest tests/test_missing.py` exits 4.
- **Exit 5:** no tests were collected, for example because a `-k` filter matches nothing. `python -m pytest tests/test_api.py -k nomatch` exits 5.

Both fail the job, which is right. Don't "fix" exit 5 by ignoring it: **a job that tested nothing has not passed.** Lesson 05's quality gate applies the same idea to the whole pipeline (QG2).

### 9. Failure messages someone can act on

An exit code says **that** something failed. The log says **what**. The person reading a failed pipeline in the morning needs, ideally in the last few lines:

1. **What failed**, by ID: `US-313`, `test_api[TC-205-01]`, not "a test".
2. **The rule or check:** `RS2`, `QG1`.
3. **Expected versus actual:** `total is '50.00', expected '45.00'`.
4. **What kind of failure:** a wrong answer (fix the code), an error (wait or retry), or a question (ask the PO).

The course's scripts follow this: `ci_chain.py` ends with the stories that need attention, and Lecture 07's test messages carry the RS rule and both values. Print the summary **last**, because readers jump to the end first.

### 10. Test the error paths

Error handling that's never exercised is error handling that doesn't work. This week's folder can trigger every path on purpose:

- **`ci/practice.yml`**: retry and allowed failure.
- **`AI_OFFLINE=trouble`**: AI calls that fail once, or every time.
- **`MOCK_BUG`**: test jobs that fail for a real reason.
- **Deleting `reports/ui.xml`**: a report that's missing (lesson 05).

A pipeline that has only ever been green has never shown you it can go red. Run these whenever the pipeline file changes.

### 11. Worked example: four ways to treat a failing check

Section 7 listed ways pipelines hide failures. This lesson-only script runs the practice pipeline four times, changing only how the `spell-check` job is treated, and reports what each version shows. Run it in your `08-pipeline-resilience-and-results` folder after Step 2, when `ci/practice.yml` has `retry: 2` and `allow_failure: true`:

```python
# hidden_failures_extra.py - the same practice pipeline, with four ways of treating a failing check
import os
import re
import subprocess
import sys

import yaml

with open("ci/practice.yml", encoding="utf-8") as f:
    base = yaml.safe_load(f)

VARIANTS = {
    "allow_failure (as in class)": {},
    "'|| exit 0' after the command": {"allow_failure": False,
                                      "script": ["python ci/spell_check.py || exit 0"]},
    "retry: 2 on a real failure": {"allow_failure": False, "retry": 2},
    "no special setting": {"allow_failure": False},
}

for name, change in VARIANTS.items():
    pipeline = yaml.safe_load(yaml.safe_dump(base))          # a fresh copy each time
    pipeline["spell-check"].update(change)
    with open("ci/variant_extra.yml", "w", encoding="utf-8") as f:
        yaml.safe_dump(pipeline, f, sort_keys=False)
    run = subprocess.run([sys.executable, "ci_local.py", "ci/variant_extra.yml"],
                         capture_output=True, text=True, env=dict(os.environ))
    summary = run.stdout.split("=== Pipeline summary")[1].strip().splitlines()
    spell = next(line for line in summary if "spell-check" in line)
    attempts = len(re.findall(r"\$ python ci/spell_check.py", run.stdout))
    print(f"{name}:")
    print(f"   {spell.split(None, 2)[2]} | spell-check ran {attempts} time(s) | {summary[-1]}")
os.remove("ci/variant_extra.yml")
```

**What this code does:**

- It loads `ci/practice.yml`, and for each variant makes a fresh copy (`yaml.safe_load(yaml.safe_dump(base))`), changes the `spell-check` job, and writes it to `ci/variant_extra.yml`. Your `ci/practice.yml` is never changed.
- It runs `python ci_local.py ci/variant_extra.yml` and reads the summary: the `spell-check` line, how many times its command ran (each run prints a `$ python ci/spell_check.py` line), and the pipeline's final line.
- The second variant uses `|| exit 0` rather than Section 7's `|| true`, because `ci_local.py` runs each line in your system's shell. `exit 0` works the same in Git Bash and in Windows' command prompt, while `true` isn't a command in the Windows prompt. (The Windows behaviour isn't run in this session; this run used a Linux shell.)

`python hidden_failures_extra.py` printed:

```text
allow_failure (as in class):
   failed, allowed (exit 1) | spell-check ran 1 time(s) | Pipeline passed
'|| exit 0' after the command:
   passed | spell-check ran 1 time(s) | Pipeline passed
retry: 2 on a real failure:
   FAILED (exit 1) | spell-check ran 3 time(s) | Pipeline FAILED
no special setting:
   FAILED (exit 1) | spell-check ran 1 time(s) | Pipeline FAILED
```

### 12. Reading the four variants

| Variant | Spell-check shows | Pipeline | Who knows the README has typos? |
|---|---|---|---|
| `allow_failure: true` | `failed, allowed` | passed | Everyone who reads the summary |
| `\|\| exit 0` | `passed` | passed | Only someone reading the job's log line by line |
| `retry: 2` | `FAILED`, after **3** runs | FAILED | Everyone, three times slower |
| No special setting | `FAILED` | FAILED | Everyone, and the release waits for a README fix |

Two rows pass and two fail, but the useful difference is in the middle column. **`allow_failure` and `|| exit 0` give the same pipeline result** and completely different information. One says "this check failed and we decided that's fine"; the other says "this check passed", which is false. That's why Section 7 calls `|| true` (and `|| exit 0`) a way of hiding a failure: the decision is made inside a command, where no summary and no reviewer of the pipeline's results will see it.

The `retry: 2` row is the other lesson. The spelling mistakes are real, so every attempt fails the same way. Three runs instead of one, and the same answer. Retries are for failures that **might not happen again** (the download in the same pipeline passes on its second attempt in every variant); they're useless, and slower, for failures that will.

### 13. Worked example: what a test job's exit code says

The test jobs' exit codes come from pytest, and pytest has more than "passed" and "failed". This lesson-only script runs pytest in five situations and prints each exit code:

```python
# pytest_exit_codes_extra.py - the exit code a test job gives the pipeline, in five situations
import os
import subprocess
import sys

RUNS = [
    ("all tests pass", ["tests/test_api.py"], {}),
    ("a real bug", ["tests/test_api.py"], {"MOCK_BUG": "no_discount"}),
    ("a test file that doesn't exist", ["tests/test_missing.py"], {}),
    ("a filter that matches nothing", ["tests/test_api.py", "-k", "nomatch"], {}),
    ("an empty test folder", ["tests/empty_extra"], {}),
]
MEANING = {0: "passed", 1: "tests failed", 2: "interrupted", 3: "internal error",
           4: "usage error", 5: "no tests collected"}

os.makedirs("tests/empty_extra", exist_ok=True)
for name, args, env in RUNS:
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", *args],
                         capture_output=True, text=True, env=dict(os.environ, **env))
    last = (run.stdout.strip().splitlines() or run.stderr.strip().splitlines() or ["(no output)"])[-1]
    print(f"{name}: exit {run.returncode} ({MEANING.get(run.returncode, '?')})")
    print(f"   {last}")
os.rmdir("tests/empty_extra")
```

Run in the cloud workspace for this lesson (pytest 9.1.1), `python pytest_exit_codes_extra.py` printed:

```text
all tests pass: exit 0 (passed)
   5 passed in 0.64s
a real bug: exit 1 (tests failed)
   2 failed, 3 passed in 0.65s
a test file that doesn't exist: exit 4 (usage error)
   no tests ran in 0.00s
a filter that matches nothing: exit 5 (no tests collected)
   5 deselected in 0.10s
an empty test folder: exit 5 (no tests collected)
   no tests ran in 0.01s
```

(Times will differ on your computer; the exit codes won't.)

Three of the five runs **tested nothing**, and pytest says so with its own exit codes:

- **4 (usage error)** for a test file that doesn't exist, the "renamed file" case from Section 8.
- **5 (no tests collected)** for a filter that matches nothing, and for an empty test folder.

Every non-zero code fails a job, so `ci_local.py` and GitLab would both show these as FAILED. That's pytest protecting you: a job that ran no tests isn't allowed to look like a pass.

The danger is in what people add to make a red job green. A command like `python -m pytest tests/ || [ $? -eq 5 ]` ("treat no tests as success") is sometimes suggested for projects that don't have tests yet. In a project that **does**, it turns a deleted test folder into a green job. If a job is ever allowed to run zero tests, the quality gate must still notice: Lecture 08's QG2 does exactly that, by counting tests in the JUnit file rather than trusting the exit code.

### 14. Timeouts in layers, with the real numbers

Section 5 described timeouts in layers. Here are the actual numbers from this week's code, for the `agent-chain` job when every AI call hangs:

| Layer | Setting | Where |
|---|---|---|
| One AI call | 300 seconds | `ai.py`: `subprocess.run(..., timeout=300)` |
| Attempts per call | 3 | `retry.py`: `ATTEMPTS = 3` |
| Calls per run | up to 10 (5 stories × 2 agents) | `chain.py` |
| The whole job | 15 minutes | `.gitlab-ci.yml`: `timeout: 15m` |
| Job attempts | 2 | `.gitlab-ci.yml`: `retry: 1` |

Without the job timeout, the worst case is 10 calls × 3 attempts × 300 seconds = 9,000 seconds, two and a half hours, before the chain gives up by itself. The job timeout ends it after 15 minutes. With `retry: 1`, the job then runs once more: up to 30 minutes in total.

Read the table from the bottom up and the design is clear. **The outer timeout is the safety net; the inner ones decide how fast a single problem is noticed.** If calls usually take 20 seconds, a 300-second limit per call is generous; a shorter one (say 60 seconds) would let the chain's own retries work inside the 15-minute budget, so a single slow call becomes a retried call instead of a killed job. That's the kind of change worth making when a pipeline starts "passed on attempt 2"-ing on the agent job: look at the inner numbers before raising the outer one.

### 15. Common mistakes and how to spot them

- **Retrying test jobs.** Symptom: "passed on attempt 2" on tests. Fix: retry infrastructure only; fix flaky tests.
- **`allow_failure` on a gate.** Symptom: orange jobs nobody reads. Fix: only on checks that truly mustn't block.
- **No timeout.** Symptom: a job running for an hour. Fix: a job timeout, plus shorter inner timeouts.
- **Report jobs without `when: always`.** Symptom: no verdict when it's needed most. Fix: `when: always`.
- **Silent retries.** Symptom: a job that always needs one. Fix: keep the attempt visible and watch for patterns.
- **Hiding a failure inside a command.** Symptom: a check that "passed" while its log shows problems. Fix: use `allow_failure`, which stays visible, never `|| true` or `|| exit 0`.
- **Treating "no tests" as success.** Symptom: a green test job after a test folder was renamed. Fix: let pytest's exit codes 4 and 5 fail the job, and count tests in the gate.

## Practice Exercises

All exercises use your `08-pipeline-resilience-and-results` folder after Topic 1. Back up any file you change and restore it afterwards.

**Exercise 1: Choose the setting (easy, ✍️).** For each problem, choose `retry`, `allow_failure`, `timeout`, `when: always`, or none, and say why: (a) a link checker on the README; (b) a job that uploads results to a slow server; (c) `api-tests` failing on TC-205-04; (d) a job that emails the summary to the team; (e) a Playwright test that sometimes waits forever for a page.

**Exercise 2: Watch the retry (easy).** Delete `ci/.last_failure` if it exists. Run `python ci_local.py ci/practice.yml` twice within a minute, **before** adding `retry`. Why does the second run's `download-data` pass? What does that tell you about "it works if I run it again"?

**Exercise 3: Two levels of retry (medium).** Back up `.gitlab-ci.yml`. Make a copy called `ci/trouble.yml` with `AI_OFFLINE: "trouble"` in its `variables`, and run `python ci_local.py ci/trouble.yml`. Count the designer attempts for US-313. Which come from `ask`, and which from the job's `retry: 1`? Delete the copy.

**Exercise 4: A hidden failure (medium).** In `ci/practice.yml`, change the spell-check job's script line to `python ci/spell_check.py || exit 0` (the same trick as `|| true`, written so it also works on Windows) and remove `allow_failure`. Run the practice pipeline. How does the summary line differ from `failed, allowed`? Which is better for the team, and why? Restore the file.

**Exercise 5: Review the settings (medium, 🤖 Claude).** Give Claude your `.gitlab-ci.yml` and ask: *"Which jobs should have retry, allow_failure or timeout, and why?"* Compare its answer with Sections 2–5. Did it suggest retrying a test job, or allowing a gate to fail? Explain to it why not.

**Exercise 6: A fifth variant (easy).** Add a variant to `VARIANTS` that gives `spell-check` both `retry: 2` and `allow_failure: true`. Predict the summary line and the number of runs before you run it. Is there any situation where that combination makes sense?

**Exercise 7: A test job that tests nothing (medium).** Copy `ci/practice.yml` to `ci/no_tests_extra.yml` and change `unit-tests` to run `python -m pytest tests/test_api.py -k nomatch`. Run it with `ci_local.py`. What does the summary show? Now add `allow_failure: true` to that job. What has the team just accepted without noticing?

**Exercise 8: Choose the inner timeout (✍️).** Using Section 14's table, choose a per-call timeout that lets the chain retry every call three times and still finish 10 calls inside 15 minutes when calls are slow. Show your arithmetic. What would you tell the team about calls that genuinely take longer?

## Knowledge Check

1. Which setting handles a flaky download, a spelling check, a hung browser test, and the final report?
2. Why does retrying a test job hide bugs?
3. What does `ask` retry, and what does the job's `retry: 1` retry?
4. How is `allow_failure: true` different from `|| true`?
5. Why should a request's timeout be shorter than its job's timeout?
6. Why must pytest's exit 5 fail the job?
7. `allow_failure: true` and `|| exit 0` both leave the pipeline green. What's the difference?
8. Why did `retry: 2` make the spelling check run three times and still fail?
9. What do pytest's exit codes 4 and 5 mean, and why is it good that they fail a job?
10. Why is `|| [ $? -eq 5 ]` dangerous in a project that has tests?
11. Without the job timeout, how long could the agent job take if every AI call hung, and what stops it?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. `retry`; `allow_failure: true`; `timeout`; `when: always`.
2. A real bug fails every time, so retries only waste time; a bug that fails sometimes gets extra chances to look like a pass.
3. `ask` retries one AI call, up to three times, inside the job. `retry: 1` reruns the whole job once.
4. `allow_failure` keeps the failure visible (an orange warning, "failed, allowed"); `|| true` makes the job report success, so nobody sees the failure.
5. So the most specific timeout fires first and the message names the slow request, not just the job.
6. Exit 5 means no tests ran; a job that tested nothing hasn't passed.
7. `allow_failure` shows the job as "failed, allowed", so the failure stays visible; `|| exit 0` makes the job report "passed", hiding the failure inside the command.
8. `retry: 2` allows two extra attempts, and the spelling mistakes are real, so every attempt fails the same way.
9. 4: pytest was used wrongly (for example a test file that doesn't exist); 5: no tests were collected. A job that tested nothing must not look like a pass.
10. It turns "no tests were collected" into success, so a deleted or renamed test folder gives a green job.
11. 10 calls × 3 attempts × 300 seconds = 9,000 seconds (two and a half hours). The job's `timeout: 15m` stops it, and `retry: 1` allows one more 15-minute attempt.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Transient failure** | A failure that goes away on its own, such as a network hiccup |
| **`retry`** | Run a failed job again, up to a number of times |
| **`allow_failure`** | A failed job doesn't fail the pipeline; it's still shown |
| **`timeout`** | The longest a job may run before it's stopped |
| **`when: always`** | Run the job even after an earlier stage failed |
| **Flaky** | Passing and failing on the same code |
| **Hidden failure** | A failure turned into success inside a command (`\|\| true`, `\|\| exit 0`), invisible in the summary |
| **pytest exit codes 4 and 5** | Usage error and no tests collected: both mean nothing was tested |
| **Timeout budget** | The inner timeouts and retries, multiplied out, compared with the job's timeout |

## Summary

- Match the response to the problem: **`retry`** for hiccups, **`allow_failure`** for checks that mustn't block, **`timeout`** for hangs, **`when: always`** for the verdict and the report.
- **Retry infrastructure, not tests**, keep retries small, and keep every attempt visible.
- The chain's **inner retries** and the job's **`retry`** handle different failures; neither fixes a lasting one.
- **Don't hide failures**: no `|| true`, no `allow_failure` on gates, no green from zero tests.
- **Test the error paths** on purpose, with practice pipelines, trouble mode and bug modes.
- `allow_failure` keeps a failure **visible**; `|| exit 0` hides it. Retries don't fix real failures, they only repeat them.
- pytest's exit codes 4 and 5 mean **nothing was tested**; multiply out the **timeout budget** before raising a job's timeout.

## Additional Resources

- [GitLab: `retry`](https://docs.gitlab.com/ci/yaml/#retry): retrying jobs, and which failures to retry.
- [pytest documentation: Exit codes](https://docs.pytest.org/en/stable/reference/exit-codes.html): what 0 to 5 mean.
