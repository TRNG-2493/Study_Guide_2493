# Consolidated Validation Results

> **Goes with:** Lecture 08 (*Pipeline Resilience and Results*), Topic 2, handout `08-pipeline-resilience-and-results.md`. **Folder:** `week09/08-pipeline-resilience-and-results/`. **Files:** `consolidate.py` (built in the lecture), `.gitlab-ci.yml` (changed in the lecture); `ci_local.py` (starter); `verdict_scenarios_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why a pipeline should end with one verdict, GO or NO-GO, with its reasons.
- **Read** `consolidate.py` and say what each quality-gate rule (QG1–QG3) protects against.
- **Explain** why "no results" must never count as "no failures".
- **Predict** the verdict for a run from its reports.
- **Name** what the verdict can't know, and who decides what to do with it.

## Why This Matters

After Lecture 07, a pipeline leaves three reports: `reports/chain.json`, `reports/ui.xml` and `reports/api.xml`. A product owner asking "can we release the coupon feature?" doesn't want three files in two formats. They want one answer, and the reasons behind it.

There's a quieter danger, too. Suppose the UI job crashes before writing `ui.xml`. Someone skimming the results sees no failed UI tests, because there are no UI tests at all. "Nothing failed" and "nothing ran" look identical unless something checks the difference. A **quality gate** reads every report, applies written rules, and gives one verdict that can't be fooled by a missing file.

## The Concept

### 1. One verdict, with reasons

`consolidate.py` ends every pipeline with one of two verdicts:

- **GO:** every rule passed. Ready to release, as far as the checks can tell.
- **NO-GO:** at least one rule failed. Each failure is a **reason** that starts with its rule ID.

```text
Verdict: NO-GO
Stories: 5 checked, 4 DONE
UI tests: 5 run, 0 failed
API tests: 5 run, 2 failed
 - QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]
```

A verdict without reasons can't be acted on. A NO-GO that says which rule and which tests tells a developer where to start.

**Analogy: a pilot's pre-flight checklist.** Pilots don't take off because most gauges look fine. Every item on the list is checked against a rule. And a gauge that shows **nothing** isn't "fine": an instrument that isn't reporting is a problem in its own right.

### 2. The inputs

| Job | Report | Read by | Becomes |
|---|---|---|---|
| `agent-chain` | `reports/chain.json` | `json.load` | `story_states`, `stories_checked`, `stories_done` |
| `ui-tests` | `reports/ui.xml` | `junit_facts` | `ui`: tests, failed, failed_tests |
| `api-tests` | `reports/api.xml` | `junit_facts` | `api`: tests, failed, failed_tests |

Consolidation is possible only because every job writes **structured** output: JSON for the chain, JUnit XML for the tests. Nothing has to be scraped from a log. When a team adds a job (a contract-tests job, say), its report needs a line here too. A job whose report nobody reads might as well not exist.

### 3. Reading a JUnit file

```python
def junit_facts(path):
    """Count the tests in a JUnit report and list the ones that failed."""
    if not os.path.exists(path):
        return {"tests": 0, "failed": 0, "failed_tests": []}
    cases = list(ET.parse(path).getroot().iter("testcase"))
    failed = [case.get("name") for case in cases
              if case.find("failure") is not None or case.find("error") is not None]
    return {"tests": len(cases), "failed": len(failed), "failed_tests": failed}
```

- `ET.parse(path).getroot().iter("testcase")` finds every test, wherever it sits in the file.
- A test failed if it contains a `<failure>` **or** an `<error>`. pytest writes `<error>` when a test couldn't run properly, for example when a fixture crashed. Checking only `<failure>` would count those as passes.
- A missing file gives zero tests, not an exception. The gate decides what zero means (Section 4).

### 4. "No results" is not "no failures"

```python
def quality_gate(results):
    """The rules for GO: QG1 (no story needs fixing), QG2 (tests ran), QG3 (no test failed)."""
    reasons = []
    bad = [sid for sid, state in results["story_states"].items() if state in ["FAILED", "ERROR", "WAITING"]]
    if bad:
        reasons.append("QG1: stories need attention: " + ", ".join(bad))
    for kind in ["ui", "api"]:
        if results[kind]["tests"] == 0:
            reasons.append(f"QG2: no {kind} test results")
        elif results[kind]["failed"] > 0:
            reasons.append(f"QG3: {kind} tests failed: " + ", ".join(results[kind]["failed_tests"]))
    return reasons
```

QG2 is the rule people forget. Delete `reports/ui.xml` and run `python consolidate.py`:

```text
Verdict: NO-GO
Stories: 5 checked, 4 DONE
UI tests: 0 run, 0 failed
API tests: 5 run, 0 failed
 - QG2: no ui test results
```

Zero failed, and still NO-GO. A missing report could mean the job crashed, its install failed, someone removed `--junitxml`, or the job never ran. None of those is a pass. It's the same idea as pytest's exit 5 (lesson 04): **a check that didn't run hasn't passed.**

### 5. The rules work together

Practice mode (`AI_OFFLINE` set to `trouble`) makes US-313's designer fail every time. To see this locally, delete the `reports/` folder first, so old test reports don't count. Then set `AI_OFFLINE: "trouble"` in the pipeline file's `variables` (in a copy), because the file's value wins over your terminal's. The chain job fails, so GitLab skips the test stage. Then `quality-gate` runs anyway, because of `when: always`:

```text
Verdict: NO-GO
Stories: 5 checked, 3 DONE
UI tests: 0 run, 0 failed
API tests: 0 run, 0 failed
 - QG1: stories need attention: US-313
 - QG2: no ui test results
 - QG2: no api test results
```

QG1 names the cause; QG2 records the consequence. Even if `chain.json` were missing too (a crashed chain job writes nothing), QG2 would still make it NO-GO. No single rule has to catch everything, because a failure early in the pipeline leaves gaps later that another rule sees.

### 6. The verdict keeps its facts

`reports/summary.json` doesn't just say "NO-GO". It keeps the facts the verdict came from:

```json
{
  "stories_checked": 5,
  "stories_done": 4,
  "story_states": {"US-205": "DONE", "US-311": "WAITING_FOR_PO", "...": "..."},
  "ui": {"tests": 5, "failed": 0, "failed_tests": []},
  "api": {"tests": 5, "failed": 2, "failed_tests": ["test_api[TC-205-01]", "test_api[TC-205-05]"]},
  "verdict": "NO-GO",
  "reasons": ["QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]"]
}
```

(Shortened; the real file lists all five stories.) Three reasons to keep them together:

- **The verdict can be re-checked.** Anyone can run `quality_gate` on these facts and get the same answer.
- **Disputes are short.** "Why is my merge request NO-GO?" has an answer in one file.
- **The report agent has a single source of truth** (lesson 06). Every number it may use is in this file.

### 7. Every source counts

It's tempting to weight the sources: "UI tests are flaky, so a UI failure is only a warning." The gate deliberately doesn't. A failure from any job is a NO-GO. Wednesday's detection table showed why: no single kind of check catches every bug. If one source is downgraded, the bugs only it catches become warnings, and warnings get ignored. If a source really is unreliable, fix the source, rather than teaching the verdict to distrust it.

Notice that WAITING_FOR_PO is **not** in QG1. US-311 waits for the product owner on every run, and the verdict is still GO. That's a team decision, written in code: an open question about one story shouldn't block a release of the others. The handout's Your Turn asks you to argue it the other way.

### 8. A scoped run, and a local trap

When only `README.md` changes, the chain job is skipped. In GitLab, `chain.json` doesn't exist, so `stories_checked` is 0, nothing needs attention, and the verdict is GO if both test jobs passed. A scoped verdict is a verdict **about the scope**: GO here doesn't mean every story is fine, only that nothing this change could affect failed.

Locally there's a trap. `ci_local.py` runs in your folder, so last run's reports are still there. In a test, a README-only run right after a full run printed `Stories: 5 checked, 4 DONE`: those were the old run's stories. In another, a run where the test stage was skipped reported an old API failure (QG3) instead of the missing results (QG2). A real GitLab job always starts clean. **Delete the `reports/` folder before a local run** whenever you want a verdict you can trust.

### 9. The verdict and the merge decision

The verdict informs the decision; it doesn't make it.

- **NO-GO** should block the merge. `consolidate.py` exits 1, so the job and the pipeline go red.
- **GO** means the checks found nothing. A reviewer still reviews the change.
- **Rules change by review.** Removing QG2, or moving WAITING into the passing states, changes what "safe" means. It deserves the same review as a code change.
- **Nobody overrides a NO-GO quietly.** If the team releases anyway, that's a recorded decision with a reason, not a re-run until it turns green.

**An illustrative scenario** (invented for this course): a team's verdict ignored missing reports. A dependency update broke their UI job's install step for two weeks. Every pipeline said GO, with "0 failed" on the UI line. The first UI bug of the month was found by a customer, and the team found out their UI tests hadn't run at all since the update.

### 10. What the verdict can't know

- **It only reads the reports it's told about.** A new job that isn't added to `consolidate.py` is invisible.
- **It trusts each test.** A test with a copied expectation passes, and so does the verdict.
- **It sees only this run.** If a change deletes three tests, the remaining ones pass. Comparing test counts with the last run on `main` would catch it.
- **It knows nothing about time.** A run four times slower than usual gets the same verdict.

### 11. Worked example: one quality gate, eight sets of reports

The handout ran the gate on two real pipelines. A gate deserves the same treatment as any other code: try it on every kind of input it can meet. This lesson-only script copies the reports from a normal run, changes them in eight ways, and runs your unchanged `consolidate.py` on each copy. Run the whole pipeline once first (`python ci_local.py`), so `reports/` holds a normal run:

```python
# verdict_scenarios_extra.py - one quality gate, eight sets of reports, eight verdicts
# Run the whole pipeline once first (python ci_local.py), so reports/ holds a normal run.
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.abspath(".")
BASE = os.path.join(HERE, "scenarios_extra")


def add_to_testcase(path, name, child):
    """Put a <failure> or <error> element inside one test case of a JUnit file."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    start = text.index(f'name="{name}')         # also matches a name ending in [chromium]
    end = text.index("/>", start) + 2
    case = text[text.rindex("<testcase", 0, start):end]
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace(case, case[:-2] + ">" + child + "</testcase>"))


def fail_first_api_test(r):
    add_to_testcase(f"{r}/api.xml", "test_api[TC-205-01]",
                    '<failure message="RS2: total is \'50.00\', expected \'45.00\'"/>')


def error_in_ui_test(r):
    add_to_testcase(f"{r}/ui.xml", "test_tc_205_04", '<error message="browser closed unexpectedly"/>')


def story_error(r):
    chain = json.load(open(f"{r}/chain.json", encoding="utf-8"))
    chain["US-313"] = {"state": "ERROR", "details": "AI call: usage limit"}
    json.dump(chain, open(f"{r}/chain.json", "w", encoding="utf-8"), indent=2)


def three_tests_deleted(r):
    text = open(f"{r}/api.xml", encoding="utf-8").read()
    for tc in ["TC-205-03", "TC-205-04", "TC-205-05"]:
        start = text.index(f'name="test_api[{tc}]"')
        end = text.index("/>", start) + 2
        text = text.replace(text[text.rindex("<testcase", 0, start):end], "")
    open(f"{r}/api.xml", "w", encoding="utf-8").write(text)


SCENARIOS = {
    "a normal run": None,
    "an API test failed": fail_first_api_test,
    "a UI test had an error": error_in_ui_test,
    "the UI job wrote no report": lambda r: os.remove(f"{r}/ui.xml"),
    "the agent job was skipped": lambda r: os.remove(f"{r}/chain.json"),
    "a story is ERROR": story_error,
    "three API tests were deleted": three_tests_deleted,
    "a half-written UI report": lambda r: open(f"{r}/ui.xml", "w").write("<testsuites><testsuite"),
}

shutil.rmtree(BASE, ignore_errors=True)
for name, change in SCENARIOS.items():
    folder = os.path.join(BASE, name.replace(" ", "_"))
    shutil.copytree("reports", os.path.join(folder, "reports"),
                    ignore=shutil.ignore_patterns("summary.*"))
    if change:
        change(os.path.join(folder, "reports"))
    env = dict(os.environ, PYTHONPATH=HERE + os.pathsep + os.environ.get("PYTHONPATH", ""))
    run = subprocess.run([sys.executable, os.path.join(HERE, "consolidate.py")], cwd=folder,
                         capture_output=True, text=True, env=env)
    lines = run.stdout.strip().splitlines()
    print(f"{name}: exit {run.returncode}")
    for line in lines[:1] + [l for l in lines if l.startswith(" -")]:
        print(f"   {line.strip()}")
    if run.returncode and not lines:
        print(f"   crashed: {run.stderr.strip().splitlines()[-1]}")
shutil.rmtree(BASE)
```

**What this code does:**

- For each scenario, it copies `reports/` (without the old `summary.*` files) into `scenarios_extra/<name>/reports/` and applies one change: a `<failure>` added to an API test, an `<error>` added to a UI test, a file removed, a story set to ERROR, three test cases deleted, or a JUnit file cut off half-way.
- It runs `consolidate.py` with the scenario's folder as the **working directory** (`cwd=folder`), so the script's relative paths (`reports/ui.xml`, ...) point at the changed copy. `PYTHONPATH` lets it still import `ai.py` from your lecture folder.
- It prints the verdict line, every reason, and the exit code; for a crash, the last line of the error. At the end it deletes `scenarios_extra/`, so your folder is left as it was.

Run on the course computer with reports from a pipeline run in the cloud workspace, `python verdict_scenarios_extra.py` printed:

```text
a normal run: exit 0
   Verdict: GO
an API test failed: exit 1
   Verdict: NO-GO
   - QG3: api tests failed: test_api[TC-205-01]
a UI test had an error: exit 1
   Verdict: NO-GO
   - QG3: ui tests failed: test_tc_205_04
the UI job wrote no report: exit 1
   Verdict: NO-GO
   - QG2: no ui test results
the agent job was skipped: exit 0
   Verdict: GO
a story is ERROR: exit 1
   Verdict: NO-GO
   - QG1: stories need attention: US-313
three API tests were deleted: exit 0
   Verdict: GO
a half-written UI report: exit 1
   crashed: xml.etree.ElementTree.ParseError: unclosed token: line 1, column 12
```

### 12. Reading the eight verdicts

| Scenario | Verdict | Rule | Right? |
|---|---|---|---|
| A normal run | GO | | Yes |
| An API test failed | NO-GO | QG3 | Yes |
| A UI test had an `<error>` | NO-GO | QG3 | Yes: `junit_facts` counts `<error>` as well as `<failure>` |
| The UI job wrote no report | NO-GO | QG2 | Yes: no results is not "no failures" |
| The agent job was skipped | GO | | Yes, if the change touched no story or agent file |
| A story is ERROR | NO-GO | QG1 | Yes |
| Three API tests were deleted | **GO** | | **No**: Section 10's limit |
| A half-written UI report | **crash** (exit 1) | | Safe, but unhelpful |

Six of eight are exactly right. The two in bold are worth a closer look.

**Three deleted tests give GO.** `api.xml` now holds two test cases, both passing. QG2 only asks whether there are **any** results; QG3 only asks whether any **failed**. Nothing compares "2 tests" with the 5 the design has. Section 10 said the verdict "sees only this run"; here it is, proven. A change that deletes three tests merges with a green verdict.

**A half-written report crashes the gate.** `ET.parse` raises `ParseError`, nothing catches it, and `consolidate.py` exits 1 with a traceback. The pipeline is still red, so it **fails safe**: a broken report can't produce a GO. But the reader gets a Python traceback instead of a reason with a rule ID, and the summary file isn't written at all, so the report job (lesson 06) has nothing to explain.

### 13. Closing the two gaps

Both gaps can be closed with small changes, each one a new rule with its own ID:

- **QG4: the expected number of tests ran.** The design says how many test cases there are (`designs/US-205-v2.json` has 5). If `api.xml` or `ui.xml` holds fewer, that's NO-GO with a reason such as `QG4: api tests: 2 of 5 ran`. Comparing with the design rather than with the last run means it works on the very first pipeline too.
- **QG2, extended: an unreadable report counts as no results.** In `junit_facts`, catch `ET.ParseError` and return the same facts as for a missing file, plus a note. Then the half-written report gives `QG2: no ui test results (the report couldn't be read)` instead of a traceback, and `summary.json` is still written for the report job.

(Both are suggestions; neither change is run in this session, and `consolidate.py` stays as built in the lecture.) Notice that both follow the lesson's own principles: a missing or broken source is never a pass, and every reason names its rule.

### 14. The gate in the full pipeline

In the cloud workspace for this lesson, the whole Lecture 08 pipeline ran with `MOCK_BUG=no_discount`. From the verdict stage on, `python ci_local.py` printed:

```text
=== verdict / quality-gate
  $ python consolidate.py
Verdict: NO-GO
Stories: 5 checked, 4 DONE
UI tests: 5 run, 0 failed
API tests: 5 run, 2 failed
 - QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]

=== report / team-report
  $ python report_agent.py
NO-GO: the pipeline results. US-311 is WAITING_FOR_PO. UI tests: 5 run, 0 failed. API tests: 5 run, 2 failed. Reason: QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]
(written by: plain report (no agent reply))

=== Pipeline summary
agents   agent-chain    passed
test     ui-tests       passed
test     api-tests      FAILED (exit 1)
verdict  quality-gate   FAILED (exit 1)
report   team-report    passed
Pipeline FAILED
```

Read it from the bottom. The pipeline FAILED because two jobs failed: `api-tests` (the tests found the bug) and `quality-gate` (the verdict is NO-GO). The quality gate **ran** although a test job had failed: that's `when: always`. Its reason names both failed tests by ID, and the report job then wrote a plain report from `summary.json`: no AI was available in that job (`AI_OFFLINE` is empty and there's no API key), so `report_agent.py` used its fallback, exactly as designed. `team-report` passed, because it's `allow_failure: true` and only explains the verdict; it never decides it.

Two red jobs for one bug might look like double counting. They answer different questions: `api-tests` says **which tests** failed; `quality-gate` says **whether the change can go**, taking every source into account. On a run where a test job crashed without a report, only the gate would show why it matters.

### 15. Common mistakes and how to spot them

- **Counting only `<failure>`.** Symptom: GO with crashed tests. Fix: check `<error>` too.
- **Missing report treated as a pass.** Symptom: "0 failed" from a job that never ran. Fix: QG2.
- **No `when: always`.** Symptom: `quality-gate skipped` when a test failed. Fix: add it.
- **Stale local reports.** Symptom: a local verdict about the previous run. Fix: delete `reports/` first.
- **Downgrading a noisy source.** Symptom: real failures shown as warnings. Fix: fix the source.
- **Never counting tests.** Symptom: GO after tests were deleted. Fix: compare the number of tests that ran with the number the design has (QG4).
- **A gate that crashes on bad input.** Symptom: a traceback instead of a reason. Fix: turn an unreadable report into a QG2 reason.

## Practice Exercises

All exercises use your `08-pipeline-resilience-and-results` folder after Topic 2. Turn bug modes off afterwards (`Remove-Item Env:MOCK_BUG`). Back up any file you change and restore it afterwards.

**Exercise 1: Verdicts by hand (easy, ✍️).** Give the verdict and every reason for: (a) US-205 FAILED and both test jobs skipped; (b) all stories DONE, UI 5 run 0 failed, API 5 run 1 failed; (c) the chain job skipped, UI 5 run 0 failed, no API report; (d) US-311 WAITING_FOR_PO and US-312 WAITING, all tests passed.

**Exercise 2: Read the summary (easy, ✍️).** Run the pipeline with `MOCK_BUG=second_coupon_allowed`, then open `reports/summary.json`. Using only that file, write the message you'd send a developer. What would you need to open next to say **why** the test failed?

**Exercise 3: Missing versus failed (medium).** Delete `reports/` and run the full pipeline. Then delete only `reports/api.xml` and run `python consolidate.py`. Then put an empty file at `reports/api.xml` and run it again. Which rule fires each time? The empty file stops `consolidate.py` with a `ParseError`. Does the pipeline still go red? Is a crash acceptable here, or should `junit_facts` handle it?

**Exercise 4: The local trap (medium).** Run the full pipeline. Then, **without** deleting `reports/`, set `CHANGED_FILES` to `README.md` and run it again. How many stories does the verdict say were checked? Now delete `reports/` and repeat. Which result matches what GitLab would say, and why?

**Exercise 5: A new rule (harder, 🤖 Claude).** Ask Claude to add a QG4 to `quality_gate`: NO-GO if fewer API tests ran than the number of plans in `designs/US-205-v2-api-plan.json`. Review its code: does it read the plan file? What would QG4 catch that QG2 misses? Test it: run `python -m pytest tests/test_api.py -k "not TC-205-05" --junitxml=reports/api.xml` (four tests run, one left out), then `python consolidate.py`, before and after adding QG4. Restore `consolidate.py` afterwards.

**Exercise 6: A ninth scenario (easy).** Add a scenario where `api.xml` is an empty file (zero bytes). Predict the result before running. Is it the same as the half-written report?

**Exercise 7: QG4 for real (medium).** In a lesson-only copy of `consolidate.py` (`consolidate_qg4_extra.py`), add QG4 from Section 13: read the number of test cases from `designs/US-205-v2.json` and compare it with each JUnit file's count. Change `verdict_scenarios_extra.py` to run your copy. Which scenarios change verdict?

**Exercise 8: Fail safe, then fail clearly (medium).** In the same copy, catch `ET.ParseError` in `junit_facts` as Section 13 describes. Run the scenarios again. What does the half-written report give now, and is `summary.json` written?

**Exercise 9: Who acts on each verdict? (✍️).** For each row of Section 12's table, write who should act next (a developer, the PO, whoever runs the pipeline, nobody) and what they should do first.

## Knowledge Check

1. Why does a pipeline need one verdict, and why must it come with reasons?
2. What do QG1, QG2 and QG3 each check?
3. Why does `junit_facts` check for `<error>` as well as `<failure>`?
4. Why is a missing `ui.xml` a NO-GO, when it contains no failed tests?
5. Why does `quality-gate` need `when: always`?
6. Why can a local verdict be wrong when a GitLab one wouldn't be?
7. Why does a test with only an `<error>` element still give NO-GO?
8. Why does the gate give GO when three API tests were deleted?
9. What happens when a JUnit file is cut off half-way, and why is that "safe but unhelpful"?
10. Why does the quality gate run although `api-tests` failed?
11. In the `no_discount` pipeline, why do both `api-tests` and `quality-gate` fail?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. People need one answer to "can we release?"; the reasons, each with its rule ID, tell them what to fix.
2. QG1: no story is FAILED, ERROR or WAITING. QG2: every test job left results. QG3: no UI or API test failed.
3. pytest writes `<error>` when a test couldn't run properly (e.g. a fixture crashed); counting only `<failure>` would treat those as passes.
4. No results could mean the job crashed or never ran; a check that didn't run hasn't passed.
5. The verdict matters most after a failure, and without it the job is skipped after a failed stage.
6. `ci_local.py` runs in your folder, so old reports from an earlier run are read as if they were new; GitLab jobs start clean.
7. `junit_facts` counts a test as failed if it has a `<failure>` **or** an `<error>`, so QG3 fires.
8. QG2 only checks that there are some results and QG3 only that none failed; nothing compares the number of tests with the design's 5.
9. `ET.parse` raises `ParseError`, so `consolidate.py` crashes with exit 1: the pipeline stays red (safe), but there's no reason with a rule ID and no `summary.json` (unhelpful).
10. The job has `when: always`, so it runs even after an earlier stage failed: that's when its verdict matters most.
11. They answer different questions: the test job says which tests failed; the gate says whether the change can go, after reading every source.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Consolidated results** | Every job's results in one file, `reports/summary.json` |
| **Quality gate** | Written rules that turn the results into GO or NO-GO |
| **GO / NO-GO** | The verdict: ready to release, or not, with reasons |
| **QG1–QG3** | The gate's rules: stories, missing results, failed tests |
| **Missing report** | A report a job should have written but didn't |
| **Stale report** | A report left over from an earlier run |
| **Scenario (for a gate)** | A deliberately changed set of inputs, used to see what the gate decides |
| **Fail safe** | When something breaks, the result is the cautious one (here, NO-GO or a red job), never a GO |
| **QG4 (suggested)** | NO-GO when fewer tests ran than the design has |

## Summary

- **`consolidate.py`** reads every job's report and gives **one verdict**, GO or NO-GO, with reasons.
- **QG1–QG3** check the stories, that tests **ran**, and that none **failed**.
- **No results is not no failures**: a missing report is a NO-GO.
- `summary.json` **keeps the facts** with the verdict, so it can be re-checked and explained.
- The verdict **informs** the merge decision; locally, **delete `reports/`** first so it's about this run.
- Test the gate on **scenarios**: six of eight verdicts were right; deleted tests gave GO and a broken report crashed the gate.
- Close the gaps with new rules (**QG4**, and QG2 for unreadable reports) that keep every reason visible.

## Additional Resources

- [Python documentation: xml.etree.ElementTree](https://docs.python.org/3/library/xml.etree.elementtree.html): `parse`, `iter` and `find`.
- [GitLab: Unit test reports](https://docs.gitlab.com/ci/testing/unit_test_reports/): how GitLab reads JUnit files.
- [Python documentation: subprocess.run](https://docs.python.org/3/library/subprocess.html#subprocess.run): the `cwd` argument used to run the gate on each scenario.
