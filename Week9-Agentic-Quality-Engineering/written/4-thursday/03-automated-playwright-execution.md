# Automated Playwright UI + API Execution

> **Goes with:** Lecture 07 (*Running Agents in the Pipeline*), Topic 3, handout `07-running-agents-in-the-pipeline.md`. **Folder:** `week09/07-running-agents-in-the-pipeline/`. **Files:** `tests/test_api.py`, `.gitlab-ci.yml` (built in the lecture); `tests/test_us_205.py`, `api_run.py` (from Lectures 04-06), `ci_local.py` (starter); `junit_peek_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why the test jobs run in a stage after the agents.
- **Read** `tests/test_api.py` and explain its fixture and `parametrize`.
- **Read** a JUnit report and find a failed test and its message.
- **Name** what's different about running Playwright in CI, and what evidence to keep.
- **Diagnose** a result where one test job fails and the other passes.

## Why This Matters

The agents' job was never the test cases themselves. It was the **tests**: Lecture 04's Playwright tests for the shop page, and Lectures 05–06's API plan for the Coupon API. If those only run when someone remembers, the pipeline checks the agents' work and then never uses it.

So the pipeline gets a second stage. After the agent chain passes, it runs the UI tests and the API tests and writes their results in a standard format that GitLab can show test by test. A bug in the discount now turns a merge request red within a minute, with the test case's ID in the report, before any person has opened a browser.

## The Concept

### 1. Stages run in order, and stop on failure

```yaml
stages:
  - agents
  - test
```

GitLab runs the `agents` stage first. Only if it passes (or its job was skipped by `rules: changes`) does `test` start. Inside a stage, jobs are independent, so `ui-tests` and `api-tests` can run side by side, and one failing doesn't hide the other's result.

Why not run everything at once? Because the tests depend on what the agents produced. If the chain job failed, its designs or plans may be the ones the gates rejected, and testing with them would produce results nobody can trust. Fix the first red job first: later stages never run after a failure.

**Analogy: a kitchen pass.** The head chef checks each plate before it goes out. If the sauce was rejected, nobody plates the dish with it "just to see". The next step waits for the first one to be right.

### 2. The API checks become pytest tests

On Wednesday `api_run.py` printed one line per test case. A pipeline needs more: a pass or fail per test that tools can read. `tests/test_api.py` reuses the same checks inside pytest:

```python
@pytest.fixture(scope="module")
def base_url():
    url, server = start_mock(os.environ.get("MOCK_BUG"))    # one mock for all the tests here
    yield url
    server.shutdown()


@pytest.mark.parametrize("plan", PLANS, ids=[plan["tc_id"] for plan in PLANS])
def test_api(plan, base_url):
    problems = check_response(plan["expect"], send_all(base_url, plan["requests"]))
    assert not problems, "; ".join(problems)
```

- **The fixture** starts one mock for the whole file (`scope="module"`). Everything before `yield` is setup; the line after it is cleanup, and pytest runs it even when a test fails.
- **`parametrize`** runs `test_api` once per plan in `designs/US-205-v2-api-plan.json`. `ids=` names each run after its test case, so a report says `test_api[TC-205-01]`, not `test_api[plan0]`.
- **`assert not problems, ...`** fails the test with the exact problems as its message: the same RS1–RS3 text you read on Wednesday.

Nothing about the checks changed. That's deliberate: the pipeline runs the code you already tested by hand.

### 3. JUnit reports

`--junitxml=reports/api.xml` writes a **JUnit report**, a standard XML file of test results. Here's part of one from a `no_discount` run (shortened):

```xml
<testsuite name="pytest" errors="0" failures="2" skipped="0" tests="5" ...>
  <testcase classname="tests.test_api" name="test_api[TC-205-01]" time="0.010">
    <failure message="AssertionError: RS2: total is '50.00', expected '45.00' ...">...</failure>
  </testcase>
  <testcase classname="tests.test_api" name="test_api[TC-205-02]" time="0.025" />
```

Every `<testcase>` is one test. A `<failure>` inside it means the test failed. In GitLab, `artifacts: reports: junit:` points at this file, and the pipeline's *Tests* tab and the merge request show every test by name, with its message. Nobody has to scroll through a job log. Lecture 08's `consolidate.py` reads the same files to make its verdict.

### 4. Every job installs what it needs

```yaml
ui-tests:
  stage: test
  image: python:3.12
  script:
    - pip install pytest-playwright
    - playwright install --with-deps chromium
    - python -m pytest tests/test_us_205.py --junitxml=reports/ui.xml
```

A CI job starts from a clean container every time. Nothing is installed except what the image provides, so each job installs its own libraries. The UI job also downloads the Chromium browser, with the system libraries it needs (`--with-deps`).

Two habits follow from this:

- **Pin versions in real projects.** "Install the latest" means a library can change under you between Tuesday and Wednesday, with no change in your code. A requirements file with exact versions keeps runs repeatable.
- **Use `python -m pytest`.** It adds the lecture folder to Python's path, so `from api_run import ...` works. Plain `pytest` can fail with `ModuleNotFoundError`.

### 5. What's different for Playwright in CI

On your laptop, Playwright uses browsers you installed once. In a CI job:

- **There's no display.** Browsers run **headless** (without a window), which is pytest-playwright's default anyway, so the same tests work unchanged.
- **Machines are slower and shared.** Timing assumptions break first. Lecture 04's tests use auto-waiting `expect` assertions and no fixed sleeps, which is what makes them CI-ready.
- **No server is needed here.** `tests/conftest.py` gives the tests the shop page as a `file://` address, so the job doesn't have to start a web server first. A real project usually does.
- **Nobody watches the browser.** If a test fails, the only evidence is what the job saved.

### 6. Evidence beyond the report

A failure message says what was wrong. For UI failures, people often need to **see** the page. pytest-playwright has options for that:

- `--screenshot only-on-failure` saves a screenshot when a test fails.
- `--tracing retain-on-failure` keeps a Playwright trace (every action, page snapshot and network call) for failing tests, to open in Playwright's trace viewer.
- `--output` sets the folder for these files (`test-results` by default).

"Only on failure" is deliberate. Traces are large, and keeping them for every passing test buries the one that matters. If you add these, point `--output` inside `reports/` so the existing `artifacts` setting keeps them.

### 7. Reading a run where one job fails

With `MOCK_BUG=no_discount`, the pipeline ends:

```text
FAILED tests/test_api.py::test_api[TC-205-01] - AssertionError: RS2: total is '50.00', expected '45.00'
FAILED tests/test_api.py::test_api[TC-205-05] - AssertionError: RS2: total is '100.00', expected '90.00'
...
test     api-tests      FAILED (exit 1)
Pipeline FAILED
```

The UI tests still pass. That isn't a contradiction. The bug is in the mock **API**; the UI tests check the shop **page**, which has its own discount code. Two test jobs that test different things should disagree when only one thing is broken. If they always agreed, one of them would be redundant.

Reading it like a tester: **which job?** API. **Which tests?** TC-205-01 and TC-205-05, the two with a discount in their expected total. **Which rule?** RS2, a wrong value, not a wrong status or shape. That's enough to point a developer at the discount calculation.

### 8. When a test fails only in CI

Sooner or later a test passes on your machine and fails in the pipeline. A short checklist, in the order that usually finds the cause fastest:

1. **Read the message**, and the screenshot or trace if one was kept. A wrong value, or a timeout?
2. **Compare versions.** Which Playwright, browser and Python ran in CI, and which locally?
3. **Look for environment assumptions:** a local file, a time zone, a screen size, a locale.
4. **Look for order dependence.** Run the failing test alone. If it passes alone, another test left state behind.
5. **Check the timing.** A slow, busy machine is an argument for better waiting, never for longer fixed sleeps.

**An illustrative scenario** (invented for this course): a team's UI tests started failing in CI one morning with "browser executable not found". Nobody had changed a test. The job had installed a newer Playwright library than the browser it downloaded. Pinning the version fixed it in one line, and a comment beside the pin stopped the next person from "upgrading" one without the other.

### 9. Which tests run where

Not every UI test needs to run on every change. A common split:

- **On every relevant change:** the tests for the stories in scope, and a few quick smoke tests.
- **On `main` and nightly:** the full suite, in every browser the product supports (pytest-playwright's `--browser` option chooses Chromium, Firefox or WebKit).
- **Before a release:** everything, plus planned exploratory testing.

It mirrors Topic 2: narrow on merge requests, wide on a schedule, and never let the narrow run be the only run.

### 10. Worked example: the whole pipeline, then inside the JUnit files

The handout's checkpoints show the end of each run. This worked example looks at what the test jobs leave behind. For this lesson, the full Lecture 07 pipeline was run in the cloud workspace, with Python 3.13, pytest 9.1.1 and Playwright 1.63. pytest-playwright wasn't installed there, so a small plugin provided the `page` fixture (it was passed to every pytest run with `PYTEST_ADDOPTS="-p page_plugin"`). In class, pytest-playwright does this.

`python ci_local.py`, with no bug, ended with:

```text
=== Pipeline summary
agents   agent-chain    passed
test     ui-tests       passed
test     api-tests      passed
Pipeline passed
```

and with `MOCK_BUG=no_discount`:

```text
=========================== short test summary info ============================
FAILED tests/test_api.py::test_api[TC-205-01] - AssertionError: RS2: total is...
FAILED tests/test_api.py::test_api[TC-205-05] - AssertionError: RS2: total is...
========================= 2 failed, 3 passed in 0.64s ==========================
...
=== Pipeline summary
agents   agent-chain    passed
test     ui-tests       passed
test     api-tests      FAILED (exit 1)
Pipeline FAILED
```

Both match the handout's checkpoints. Now look inside the reports. This lesson-only script reads every JUnit file in `reports/` and prints what GitLab's *Tests* tab would show:

```python
# junit_peek_extra.py - what the test jobs' JUnit reports actually contain
import glob
import xml.etree.ElementTree as ET

for path in sorted(glob.glob("reports/*.xml")):
    root = ET.parse(path).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    print(f"{path}: {suite.get('tests')} tests, {suite.get('failures')} failures, "
          f"{suite.get('errors')} errors, {suite.get('skipped')} skipped")
    for case in root.iter("testcase"):
        problem = case.find("failure") if case.find("failure") is not None else case.find("error")
        verdict = "passed" if problem is None else f"{problem.tag.upper()}: {problem.get('message').splitlines()[0]}"
        print(f"   {case.get('classname')}.{case.get('name')}: {verdict}")
```

**What this code does:**

- pytest's JUnit file has a `<testsuites>` root with one `<testsuite>` inside; `suite` finds it either way. Its attributes hold the counts: `tests`, `failures`, `errors`, `skipped`.
- Every `<testcase>` has a `classname` (the file, as a module path) and a `name` (the test). A `<failure>` or `<error>` element inside it means it didn't pass, and its `message` attribute holds the first line of the assertion.

After the normal run, `python junit_peek_extra.py` printed:

```text
reports/api.xml: 5 tests, 0 failures, 0 errors, 0 skipped
   tests.test_api.test_api[TC-205-01]: passed
   tests.test_api.test_api[TC-205-02]: passed
   tests.test_api.test_api[TC-205-03]: passed
   tests.test_api.test_api[TC-205-04]: passed
   tests.test_api.test_api[TC-205-05]: passed
reports/ui.xml: 5 tests, 0 failures, 5 errors, 0 skipped
   tests.test_us_205.test_tc_205_01: ERROR: failed on setup with "file /home/claude/w9/c07/tests/test_us_205.py, line 6
   tests.test_us_205.test_tc_205_02: ERROR: failed on setup with "file /home/claude/w9/c07/tests/test_us_205.py, line 14
   tests.test_us_205.test_tc_205_03: ERROR: failed on setup with "file /home/claude/w9/c07/tests/test_us_205.py, line 23
   tests.test_us_205.test_tc_205_04: ERROR: failed on setup with "file /home/claude/w9/c07/tests/test_us_205.py, line 32
   tests.test_us_205.test_tc_205_05: ERROR: failed on setup with "file /home/claude/w9/c07/tests/test_us_205.py, line 43
```

and after the `no_discount` run:

```text
reports/api.xml: 5 tests, 2 failures, 0 errors, 0 skipped
   tests.test_api.test_api[TC-205-01]: FAILURE: AssertionError: RS2: total is '50.00', expected '45.00'
   tests.test_api.test_api[TC-205-02]: passed
   tests.test_api.test_api[TC-205-03]: passed
   tests.test_api.test_api[TC-205-04]: passed
   tests.test_api.test_api[TC-205-05]: FAILURE: AssertionError: RS2: total is '100.00', expected '90.00'
reports/ui.xml: 5 tests, 0 failures, 0 errors, 0 skipped
   tests.test_us_205.test_tc_205_01: passed
   tests.test_us_205.test_tc_205_02: passed
   tests.test_us_205.test_tc_205_03: passed
   tests.test_us_205.test_tc_205_04: passed
   tests.test_us_205.test_tc_205_05: passed
```

### 11. Reading the JUnit files

Three details are worth noticing:

1. **Every failure message is the gate's own sentence.** `RS2: total is '50.00', expected '45.00'` came from `check_response`, through `assert not problems, "; ".join(problems)`, into the JUnit file, and from there into GitLab. Nobody retyped it. That's why Wednesday insisted on messages that name the rule and both values: they travel all the way to the merge request.
2. **The API test names carry the test case ID** (`test_api[TC-205-01]`), thanks to `ids=` in `parametrize`. The UI names carry it too (`test_tc_205_01`), from Tuesday's PW1. A failure in GitLab's *Tests* tab points straight back to a test case, then to AC1, then to US-205 v2: Tuesday's traceability, now in the pipeline.
3. **The UI names have no `[chromium]` here.** With pytest-playwright, as in class, each UI test runs once per browser and is named `test_tc_205_01[chromium]`. This run used a stand-in fixture with one browser, so the names are plain. That's a real difference to remember: anything that matches test names (Lecture 08's verdict, a report, a dashboard) should match on the test case ID, not on the full name.

The counts on the first line of each file (`5 tests, 2 failures, 0 errors, 0 skipped`) are what Lecture 08's quality gate reads. The difference between **failures** and **errors** matters there: a failure is an assertion that didn't hold (the API answered wrongly); an error is a test that couldn't run properly (a fixture crashed, the browser didn't start). Both mean "not passed", and Lecture 08 counts both.

### 12. Why the UI tests passed while the API was broken

In the `no_discount` run, every UI test passed. That isn't a gap in the UI tests: `shop/cart.html` works out the discount itself, in its own JavaScript, and never calls the mock API. The bug was switched on in the **API**, so only the API tests could see it.

In a real shop the page usually **does** call the API, and then the two kinds of test overlap. Wednesday's lesson 01 had a table for reading them together:

| API | UI | What it usually means |
|---|---|---|
| FAIL | PASS | The page doesn't use the API for this rule (as here), or the page has its own copy of the rule |
| FAIL | FAIL | The rule is broken in the service |
| PASS | FAIL | The service is right; the page shows it wrongly |

Knowing **which** row your system is in is part of reading a pipeline. In this course's demo, the page and the API are deliberately separate, so the "FAIL / PASS" row is the expected one. In a project where they're connected, the same result would be a warning sign: the page might be calculating prices on its own.

### 13. A run you can reproduce

The two pipeline runs above can be repeated on any machine because everything they depend on is pinned down:

| Dependency | How it's fixed |
|---|---|
| The agents' answers | Saved replies (`AI_OFFLINE` in the pipeline file) |
| The API | The mock, started fresh by the test fixture, with a known bug mode |
| The page | A local `file://` page, no server |
| Test order and names | One test per plan or test case, named by `ids=` and PW1 |
| Libraries | Installed by each job (pin versions in real projects) |

Remove any row, and two runs could differ for reasons that have nothing to do with the change being tested. That's what makes a pipeline **trustworthy**: when it changes colour, the change you made is the only thing that changed. The table is also a checklist for the next project: before trusting a red or green result, ask whether every dependency in it is fixed.

### 14. What the local run can't show

`ci_local.py` ran every job's tests, but it skipped three kinds of line, as its header comment says: `pip install`, `playwright install` and `export`. In GitLab those lines run, in a fresh container, every time. So some failures can only happen there:

- **An install fails.** A library version disappears, or the browser download times out. The job fails before a single test runs, and its JUnit file is never written. Lecture 08's quality gate turns exactly this into a NO-GO (QG2), and lesson 05 shows it happening.
- **A version changes.** "Install the latest" can give GitLab a newer pytest or Playwright than your laptop has. A test that passes locally and fails in CI with a version you didn't choose is the reason to pin versions (Section 4).
- **The changed-files list is real.** Locally you set `CHANGED_FILES` by hand. In GitLab, the `export` line asks `git diff`, which can give an empty list on the first pipeline of a branch, and then every story is checked (lesson 02).

None of this makes the local run less useful: it's how you see your jobs work before anyone else does. It just means a green local run is a good sign, not the final word. The real pipeline decides.

### 15. Common mistakes and how to spot them

- **Tests in the same stage as the agents.** Symptom: tests run against designs the gates rejected. Fix: a later stage.
- **No JUnit report.** Symptom: results only in the log. Fix: `--junitxml` and `artifacts: reports: junit:`.
- **Unnamed parameters.** Symptom: `test_api[plan3]` in the report. Fix: `ids=` from the test case IDs.
- **Fixed sleeps in UI tests.** Symptom: flaky failures on busy CI machines. Fix: auto-waiting `expect`.
- **Fixing the wrong job first.** Symptom: chasing a skipped test stage. Fix: fix the first red job.
- **Matching test names exactly.** Symptom: a report that finds no UI tests once `[chromium]` is added. Fix: match on the test case ID.
- **Reading a green UI job as "the feature works".** Symptom: a broken API with every UI test passing. Fix: know which tests can see which bugs.

## Practice Exercises

All exercises use your `07-running-agents-in-the-pipeline` folder after Topic 3. Turn bug modes off afterwards (`Remove-Item Env:MOCK_BUG`). Back up any file you change and restore it afterwards.

**Exercise 1: Predict the pipeline (easy, ✍️).** For `MOCK_BUG=second_coupon_allowed`, predict which job fails, which tests fail, and the rule in each message (use Wednesday's lesson 04 table). Then run `python ci_local.py` and compare.

**Exercise 2: Read a JUnit file (easy, ✍️).** After a `no_discount` run, open `reports/api.xml`. Find the `failures` count on `<testsuite>`, the two failed `<testcase>` elements and their messages. What does the file tell you that the pipeline summary doesn't?

**Exercise 3: Names matter (medium).** Back up `tests/test_api.py` and remove `ids=[...]` from `parametrize`. Run `python -m pytest -v tests/test_api.py`. What are the tests called now? Why would that slow down someone reading a failed pipeline? Restore the file.

**Exercise 4: A test that tests nothing (medium).** Run `python -m pytest tests/test_api.py -k nomatch`, then `echo $LASTEXITCODE`. pytest exits 5 when it collected no tests. Should a pipeline treat that as a pass? What mistake in a job's command could cause it?

**Exercise 5: Evidence on failure (medium, 🤖 Claude).** Back up `shop/cart.html` and change `if (cents >= 5000)` to `if (cents > 5000)`. Run `python -m pytest tests/test_us_205.py --screenshot only-on-failure --output reports/ui-results`. One test fails; open its screenshot (a `.png` in a folder under `reports/ui-results`). Then ask Claude to explain the failure from the message alone, and compare its explanation with what the screenshot shows. Restore the file.

**Exercise 6: Peek at a bug run (easy).** Run the pipeline with `$env:MOCK_BUG = "missing_coupon"`, then `python junit_peek_extra.py`. Which tests fail, with which message? Which of Wednesday's checks (RS1–RS3) produced it?

**Exercise 7: Count errors too (medium).** In a copy of `reports/api.xml`, change one `<failure ...>` element to `<error ...>`. Run `junit_peek_extra.py` on the copy (change its glob). Does it still report the test as not passed? What would a check that counted only `<failure>` say?

**Exercise 8: A connected page (✍️).** Imagine `cart.html` called `POST /carts/{cart_id}/coupon` instead of calculating the discount itself. Predict the UI and API results for `no_discount` and for `second_coupon_allowed`. Which row of Section 12's table would each be?

## Knowledge Check

1. Why does the `test` stage run after the `agents` stage?
2. What do the fixture's `scope="module"` and `yield` do in `tests/test_api.py`?
3. Why does `parametrize` use `ids=`?
4. What is a JUnit report, and how does a failed test appear in it?
5. Why did the UI tests pass when `MOCK_BUG=no_discount` failed the API tests?
6. Name two things that make Playwright tests CI-ready.
7. Where does the message `RS2: total is '50.00', expected '45.00'` in `reports/api.xml` come from?
8. What's the difference between a failure and an error in a JUnit file?
9. Why did every UI test pass with `MOCK_BUG=no_discount`?
10. Why should a report match UI tests by test case ID rather than by full name?
11. Name three dependencies the pipeline pins down so that two runs give the same result.

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The tests use what the agents produced; if the agent stage failed, there's nothing trustworthy to test.
2. One mock serves every test in the file; `yield` hands its address to the tests, and the line after it stops the mock when they're done.
3. So each test is named after its test case, e.g. `test_api[TC-205-01]`, and a report line points straight at it.
4. A standard XML file of test results; each `<testcase>` is a test, and a `<failure>` (or `<error>`) inside it means it failed.
5. The bug was in the mock API; the UI tests check the shop page, which has its own discount code.
6. Any two: headless browsers; auto-waiting assertions with no fixed sleeps; each test on a fresh page; pinned versions; installing the browser in the job.
7. From `check_response` (Wednesday's RS2), through the test's `assert ... , "; ".join(problems)`, which pytest writes into the JUnit file.
8. A failure is an assertion that didn't hold (a wrong answer); an error is a test that couldn't run properly (for example a fixture or browser that crashed). Both mean "not passed".
9. The demo page calculates the discount in its own JavaScript and never calls the mock API, so a bug in the API can't affect it.
10. With pytest-playwright, each name gets a browser suffix such as `[chromium]`; the test case ID (`tc_205_01`, `TC-205-01`) stays the same.
11. Any three of: saved replies for the agents, the mock API with a known bug mode, a local `file://` page, fixed test names, installed libraries.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Stage** | A group of jobs; stages run in order, and a failure stops the later ones |
| **Fixture** | pytest setup (and cleanup) that tests ask for by name, like `base_url` |
| **`parametrize`** | Runs one test function once per input, with a name for each run |
| **JUnit report** | A standard XML file of test results that GitLab can display |
| **Headless** | A browser running without a window |
| **Trace** | Playwright's recording of a test's actions, pages and network calls |
| **`<testsuite>` counts** | The `tests`, `failures`, `errors` and `skipped` attributes of a JUnit file |
| **Failure vs error** | A wrong answer vs a test that couldn't run; both mean "not passed" |
| **Reproducible run** | A run whose every dependency is pinned, so only the change being tested can change the result |

## Summary

- The **test stage** runs the agents' outputs after the agent stage passes: UI tests and API tests, side by side.
- **`tests/test_api.py`** reuses Wednesday's checks as **one pytest test per test case**, named by `ids=`.
- **JUnit reports** let GitLab, and Lecture 08's verdict, read results test by test.
- Each job **installs its own tools**; Playwright runs **headless**, and evidence is kept **on failure**.
- Two test jobs that check different things **should** disagree when only one thing is broken.
- The JUnit files carry the gates' own messages and the test case IDs all the way to GitLab; count **failures and errors**.
- Know which tests can see which bugs: here the page doesn't call the API, so only the API tests saw `no_discount`.

## Additional Resources

- [pytest documentation: How to parametrize](https://docs.pytest.org/en/stable/how-to/parametrize.html): `parametrize` and `ids`.
- [Playwright for Python: Continuous Integration](https://playwright.dev/python/docs/ci): running Playwright tests in CI.
- [Python documentation: xml.etree.ElementTree](https://docs.python.org/3/library/xml.etree.elementtree.html): reading JUnit files as in `junit_peek_extra.py`.
