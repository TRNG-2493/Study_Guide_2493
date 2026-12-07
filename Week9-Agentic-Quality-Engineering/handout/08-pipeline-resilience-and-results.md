# Week 09 · Lecture 08: Pipeline Resilience and Results

**Topics:**

1. [Pipeline Error Handling](#topic-1)
2. [Consolidated Validation Results](#topic-2)
3. [Agent-Generated Reporting](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/08-pipeline-resilience-and-results`** folder into your `week09` folder, **keeping its name**. It contains everything this lecture needs, including the finished Lecture 07 pipeline.
> 2. Open the folder in VS Code and open a terminal (*Terminal → New Terminal*).
> 3. Turn offline mode **off** and Claude Code mode **on** for this terminal: `Remove-Item Env:AI_OFFLINE` and `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `unset AI_OFFLINE` and `export AI_CLAUDE_CODE=1`). The pipeline sets offline mode for its own jobs.

---

## Today in One Picture

```text
   L01–02              L03–04                  L05–06            ★ L07–08
 ┌───────────┐      ┌─────────────────────┐   ┌──────────────┐   ┌──────────────────┐
 │ CHAIN     │ ───► │ requirements → test │──►│ API testing  │──►│ CI/CD pipeline   │
 │ agents +  │      │ cases → Playwright  │   │ agent        │   │ + report agent   │
 │ gates     │      │ tests               │   │              │   │                  │
 └───────────┘      └─────────────────────┘   └──────────────┘   └──────────────────┘
                                                                 ★ you are here: one verdict, one report
```

Lecture 07's pipeline runs the agents and the tests. Today you make it ready for a real team:

1. It shouldn't fail because of a one-off hiccup, or stop for a check that doesn't matter.
2. It should end with **one clear verdict**, GO or NO-GO, instead of three job logs.
3. A **ReportWriter** agent turns that verdict into a few plain sentences for the product team, and code checks every fact in them.

```text
agents ──► test ──► verdict: quality-gate ──► report: team-report
                    (consolidate.py: GO/NO-GO)   (ReportWriter agent, checked; plain report if not)
```

To finish the week, you'll see how an **API key** lets the pipeline call Claude itself.

**Files you change today: 3,** each with a small **YOUR PART** block. The full pipeline file, `.gitlab-ci.yml`, is ready-made: you read it in each topic.

| File | Your part | Topic |
|---|---|---|
| `ci/practice.yml` | A retry and an allowed failure, in a small practice pipeline | Topic 1 |
| `consolidate.py` | Two rules of the quality gate: QG2 (no results) and QG3 (failed tests) | Topic 2 |
| `report_agent.py` | One rule of the report gate: RP3 (nothing left out) | Topic 3 |

---

## How to Use This Handout

**Every step tells you where to do it:**

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Read or edit a file in your lecture folder |
| 💻 **Terminal** | Terminal, inside the `08-pipeline-resilience-and-results` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Every topic has the same shape:** 💡 **The idea** · 🧠 **What's AI about this?** · ✏️ **Your part** · ▶️ **Run it** · ✅ **Check it**.

### Your Lecture Folder

```text
08-pipeline-resilience-and-results/
├── ci/practice.yml     ✏️ YOUR PART ×1   the practice pipeline (Topic 1)
├── consolidate.py      ✏️ YOUR PART ×1   every job's results, one verdict (Topic 2)
├── report_agent.py     ✏️ YOUR PART ×1   the agent's summary, every fact checked (Topic 3)
│
├── .gitlab-ci.yml      (ready-made)  Lecture 07's pipeline + timeouts, retries, the verdict and report stages
├── ci/flaky_download.py, ci/spell_check.py   (ready-made)  the two practice jobs
├── reporter.md         (ready-made)  ReportWriter's instructions (REP1–REP4): new today
├── ci_local.py, ci_chain.py, tests/, api_run.py, ...   (Lectures 01–07)
│
└── reports/            (created)     chain.json, ui.xml, api.xml, summary.json, summary.txt
```

---

## Learning Objectives

By the end of this lecture you will be able to:

- Choose the right pipeline setting for each kind of problem: `retry`, `allow_failure`, `timeout`, `when: always`.
- Combine every job's results into **one verdict** with written rules, where "no results" is never a pass.
- Let an agent write the team's report while **code checks every fact**, with a plain fallback when it can't be trusted.
- Explain how an **API key** lets a pipeline call Claude without anyone's login.

---

<a id="topic-1"></a>

# Topic 1: Pipeline Error Handling

## 💡 The Idea

**Pipeline error handling** decides what the pipeline does when a job fails, so it neither stops for nothing nor lets a real problem through. Lecture 02 did this inside the chain (ERROR states, retries). Today you do it one level up, in the pipeline file, with four settings:

| Problem | Setting | Example |
|---|---|---|
| A one-off infrastructure hiccup | `retry: 1` or `2` | A download or AI call fails once, then works |
| A check that shouldn't block a release | `allow_failure: true` | A spelling check on the README |
| A job that hangs | `timeout: 15m` | A browser test waiting forever |
| A job that must run even after a failure | `when: always` | The verdict and the report (Topics 2 and 3) |

**Retry the infrastructure, not the tests.** Retrying a test that fails because of a **real bug** just hides it for a while. And "allowed to fail" is still visible: the summary says `failed, allowed`. It's a decision made once, on purpose, in a file the team reviews.

## 🧠 What's AI About This?

- **AI calls are infrastructure.** With an API key (Step 5 of Topic 3), the agent job calls a service over the network on every pipeline: it can hit a busy moment or a slow reply. That's why the real pipeline gives `agent-chain` a `retry: 1` and a `timeout`. Lecture 02 retried inside the chain; this retries the whole job.
- **But a gate failure isn't a hiccup.** If an agent's answer broke a rule, retrying the job might get a different answer that happens to pass: Lecture 02's "never retry until it passes a gate", one level up. Keep job retries small, and read the log when a job needed one.

## Step 1 (💻 Terminal): Run the Practice Pipeline

`ci/practice.yml` has a flaky download (fails once, then works) and a spelling check that always finds two typos.

```bash
python ci_local.py ci/practice.yml
```

## Step 2 (✏️ Your Part): Make It Resilient

In `ci/practice.yml`, add **one line** to each of the two `build` jobs, lined up with `stage:` (two spaces in):

- `download-data` failed because of a passing hiccup: give it `retry: 2`.
- `spell-check` matters less than a release: give it `allow_failure: true`.

<details>
<summary><strong>👉 Answer</strong></summary>

```yaml
download-data:
  stage: build
  retry: 2
  script:
    - python ci/flaky_download.py

spell-check:
  stage: build
  allow_failure: true
  script:
    - python ci/spell_check.py
```

</details>

Then open `.gitlab-ci.yml` and find the same settings in the real pipeline: `timeout: 15m` and `retry: 1` on `agent-chain` (AI calls) and `ui-tests` (a browser), and `when: always` on the two new jobs at the end.

## Step 3 (💻 Terminal): ▶️ Run It Again

```bash
python ci_local.py ci/practice.yml
```

## ✅ Check It

**Step 1 (before your part):**

```text
=== Pipeline summary
build    download-data  FAILED (exit 1)
build    spell-check    FAILED (exit 1)
test     unit-tests     skipped
Pipeline FAILED
```

**Step 3:**

```text
=== Pipeline summary
build    download-data  passed on attempt 2
build    spell-check    failed, allowed (exit 1)
test     unit-tests     passed
Pipeline passed
```

The hiccup was retried, and the spelling check no longer blocks the pipeline, but it's still listed.

## Your Turn

1. **(In class)** Why not add `retry: 2` to `api-tests` too?
2. **(After class)** Set `retry: 0` on `download-data` and run the practice pipeline twice, quickly. Why does the second run pass? Why is that "it works on the second try" exactly the kind of flakiness that `retry` hides?
3. **(After class)** Which of today's jobs would you never mark `allow_failure: true`? Why?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `download-data` passes on attempt 1 | You ran the practice pipeline again within a minute | That's the flaky job "recovering"; wait a minute, or delete `ci/.last_failure` |
| `yaml.scanner.ScannerError` | The new line has a tab or the wrong indent | Two spaces, lined up with `stage:` |
| `retry` didn't help a failing test | The test fails every time: a real bug | That's correct: retries don't fix bugs |

---

<a id="topic-2"></a>

# Topic 2: Consolidated Validation Results

## 💡 The Idea

**Consolidating results** means collecting every job's output into **one** place and turning it into **one** decision. The pipeline leaves three reports: `chain.json` from the agents, and `ui.xml` and `api.xml` from the tests. A **quality gate** reads them all, applies written rules, and gives a verdict: **GO** (ready to release) or **NO-GO**, with the reasons.

| Rule | NO-GO when |
|---|---|
| **QG1** | A story is FAILED, ERROR or WAITING |
| **QG2** | A test job left **no results** (it didn't run, or crashed) |
| **QG3** | A UI or API test failed |

**"No results" is not "no failures".** If the UI job crashed before writing `ui.xml`, there are zero failed tests and zero tests. That can't count as a pass. As a tester you know this as the "green because nothing ran" trap.

The quality gate runs in its own stage with `when: always`, so there's a verdict even when a test job failed. That's exactly when people need one.

## 🧠 What's AI About This?

- **The verdict is made by code, never by an agent.** You could ask an AI "is this release ready?". It would give a confident, plausible answer, maybe a different one each time. A release decision must follow written rules, give the same answer for the same results, and be easy to check. That's code.
- **Agents feed the verdict; they don't make it.** QG1 counts the stories the agent chain left in a failing state, and QG3 counts failures in the tests the agents produced. The agents' work is judged by the same rules as everything else.

## Step 1 (✍️ Paper): Verdicts by Hand

Give the verdict and reason for each run: (a) everything passed, US-311 WAITING_FOR_PO; (b) TC-205-01's API test failed; (c) the UI job crashed and wrote no report; (d) only `README.md` changed, so the agent job was skipped and checked no stories.

## Step 2 (📝 Editor): Read `consolidate.py`

- **`junit_facts(path)`** reads one JUnit report: every `<testcase>` is one test, and a test **failed** if it contains a `<failure>` or `<error>`. A missing file gives `{"tests": 0, "failed": 0, "failed_tests": []}`.
- **`quality_gate(results)`** returns the reasons for NO-GO; no reasons means GO. QG1 is ready-made.
- The bottom part reads `chain.json` (if the agent job ran), builds `results` with the story states and the UI and API facts, adds the verdict, saves everything as `reports/summary.json`, and exits 1 on NO-GO.

In `.gitlab-ci.yml`, the `quality-gate` job (stage `verdict`, `when: always`) runs it. In GitLab, a job automatically receives the `reports/` files saved by earlier jobs.

## Step 3 (✏️ Your Part): Write QG2 and QG3

Find **YOUR PART (Topic 2)** in `quality_gate`. For each kind of test, `results[kind]` is like `{"tests": 5, "failed": 2, "failed_tests": ["test_api[TC-205-01]", ...]}`.

✏️ Write a loop over `["ui", "api"]`: if `tests` is 0, add `QG2: no api test results`; otherwise, if `failed` is more than 0, add `QG3: api tests failed: ` followed by the failed tests joined with `", "`.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
    for kind in ["ui", "api"]:
        if results[kind]["tests"] == 0:
            reasons.append(f"QG2: no {kind} test results")
        elif results[kind]["failed"] > 0:
            reasons.append(f"QG3: {kind} tests failed: " + ", ".join(results[kind]["failed_tests"]))
```

`elif`: a job with no results can't also have failures, so one reason per kind is enough.

</details>

## Step 4 (💻 Terminal): ▶️ Run the Pipeline, Then Break It

```bash
python ci_local.py
```

Then run it with `$env:MOCK_BUG = "no_discount"` and compare with your Step 1 answer (b). Turn the bug off afterwards.

## ✅ Check It

The pipeline uses saved replies and the mock, so everyone sees exactly this.

**Normal run** (`quality-gate` job):

```text
Verdict: GO
Stories: 5 checked, 4 DONE
UI tests: 5 run, 0 failed
API tests: 5 run, 0 failed
```

**With `MOCK_BUG=no_discount`:**

```text
Verdict: NO-GO
Stories: 5 checked, 4 DONE
UI tests: 5 run, 0 failed
API tests: 5 run, 2 failed
 - QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]
...
test     api-tests      FAILED (exit 1)
verdict  quality-gate   FAILED (exit 1)
Pipeline FAILED
```

The verdict job **ran** although the test stage failed (`when: always`), and says exactly why it's NO-GO. (Before your part, this run said **GO**, with 2 API tests failed.)

**Step 1 answer:** (a) GO; (b) NO-GO, QG3; (c) NO-GO, QG2; (d) GO, as long as both test jobs passed. No story was checked, so none needs attention.

## Your Turn

1. **(In class)** Open `reports/summary.json` from the bug run. If you had only this file, could you tell a developer what to fix?
2. **(After class)** Add QG4: NO-GO if more than one story is WAITING_FOR_PO. Is that a good rule for your team? Argue both ways.
3. **(After class)** Delete `reports/ui.xml` and run `python consolidate.py` alone. Which rule fires, and why is that the right result?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `xml.etree.ElementTree.ParseError` | A report file is empty or half-written | Run the test job again; a crashed job can leave a broken file |
| Verdict GO although a test failed | QG3 is missing, or `failed` is compared wrongly | Step 3 |
| `NameError: name 'kind' is not defined` | The `if` lines aren't inside the `for` loop | Indent them under `for kind in ...:` |

---

<a id="topic-3"></a>

# Topic 3: Agent-Generated Reporting

## 💡 The Idea

**Agent-generated reporting** means an agent turns the pipeline's results into a short summary that people actually read: "GO: all tests passed; US-311 is waiting for the product owner." The facts come from code (`summary.json`); the **wording** comes from the agent. Code checks every fact before anyone sees it:

| Rule | Check |
|---|---|
| **RP1** | It starts with the verdict, exactly: `GO:` or `NO-GO:` |
| **RP2** | Every number in it appears in the results: no invented percentages or totals |
| **RP3** | It names every story that isn't DONE and every failed test: nothing left out |

**Always have a fallback.** If the agent's report fails the gate, or no AI is available, `plain_report` writes a dull but correct one built by code. The job is `allow_failure: true` and `when: always`: a report problem must never block a release, or hide one.

## 🧠 What's AI About This?

This topic brings together every AI failure you met this week, in one short paragraph of text:

- **Invention** (Lectures 01, 03): "98% of the tests passed", a number nobody measured. RP2 catches it, just like E2 caught "10,000 products".
- **Omission**: an upbeat summary that forgets to mention US-311, or a failed test. LLMs tend to write **positive, smooth** text; bad news is what they drop. RP3 catches it.
- **Stale or mismatched answers** (Lecture 03's versions): a saved "GO" report reused after a NO-GO run. RP1 catches it.
- **What code can't check**: "ready to ship" is a claim, not a number. A person still reads the report.

## Step 1 (✍️ Paper): Check a Report by Hand

After a normal run (GO, US-311 WAITING_FOR_PO, 5 UI and 5 API tests passed), practice mode's ReportWriter wrote:

> GO: excellent run! The agents checked every story and 98% of the tests passed, so the coupon feature is ready to ship.

Which rules does it break?

## Step 2 (📝 Editor): Read `reporter.md` and `report_agent.py`

Open `reporter.md`: rules REP1–REP4 tell the agent what the gate will check.

In `report_agent.py`:

- **`check_summary(results, text)`** is the gate. RP1 and RP2 are ready-made. RP2 reuses `numbers_in` (Lecture 03): every number in the report, minus the numbers in the results, is invented.
- **`plain_report(results)`** builds a correct report from the results with code only.
- The bottom part asks ReportWriter once (`ask`, because the reply is text, not JSON), checks the answer, and uses the plain report if there's no reply or it fails the gate. `reports/summary.txt` always says **who** wrote it.

## Step 3 (✏️ Your Part): Write RP3

Find **YOUR PART (Topic 3)** in `check_summary`. `attention` is already the list of stories that aren't DONE.

✏️ For every name in `attention`, `results["ui"]["failed_tests"]` and `results["api"]["failed_tests"]`: if the name isn't in `text`, add `RP3: it doesn't mention US-311`.

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: lists can be joined with `+`, and `name not in text` checks whether some text appears.

```python
    for name in attention + results["ui"]["failed_tests"] + results["api"]["failed_tests"]:
        if name not in text:
            problems.append(f"RP3: it doesn't mention {name}")
```

</details>

## Step 4 (💻 Terminal): ▶️ Run It with Real Agents

`report_agent.py` needs `reports/summary.json`, so run `python ci_local.py` (or `python consolidate.py`) first. Then, with Claude Code mode on:

```bash
python report_agent.py
```

Then try practice mode (`$env:AI_OFFLINE = "trouble"`) and compare with your Step 1 answer. Switch back with `Remove-Item Env:AI_OFFLINE`.

Finally, run the whole pipeline once more: `python ci_local.py`. Locally, the `team-report` job uses Claude Code mode if it's on in your terminal (the job sets `AI_OFFLINE: ""` for itself).

## ✅ Check It

**With Claude:** a few sentences starting `GO:` that mention US-311, for example:

```text
GO: All 5 UI tests and all 5 API tests ran with 0 failed. Of the 5 stories checked, 4 are done. US-311 is still WAITING_FOR_PO and needs attention from the product owner.
(written by: ReportWriter agent, checked)
```

Your wording will differ. If Claude added up a total (say "10 tests passed"), the gate rejects it (RP2) and you'll see the plain report instead, with the reason. That's the gate working on a real answer.

**Practice mode, exactly:**

```text
GO: the pipeline results. US-311 is WAITING_FOR_PO. UI tests: 5 run, 0 failed. API tests: 5 run, 0 failed.
(written by: plain report, because the agent's report failed: RP2: the number 98 isn't in the results; RP3: it doesn't mention US-311)
```

(Before your part, only RP2 is reported: a report that left out US-311 would have counted as fine.)

**Full pipeline** (`python ci_local.py`):

```text
=== Pipeline summary
agents   agent-chain    passed
test     ui-tests       passed
test     api-tests      passed
verdict  quality-gate   passed
report   team-report    passed
Pipeline passed
```

**Step 1 answer:** RP2 (98 isn't in the results; "every story" and "ready to ship" aren't facts either, but only the number can be checked by code) and RP3 (it doesn't mention US-311).

## Step 5 (instructor demo, optional): From Copy-Paste to an API Key

All week, Claude's answers came from **you**: pasted, or through Claude Code with your own login. A pipeline on a server has neither. The third way is the one `ai.py` has had since Lecture 01, **API mode**:

```python
    elif os.environ.get("ANTHROPIC_API_KEY"):             # 4. API mode
        reply = call_claude_api(instructions, user_input)
```

`call_claude_api` sends the same two things you've sent all week: the agent's **instructions** as the system prompt, and **this run's data** as the message.

**On a computer** (instructor; the key and its usage are billed separately from Claude Pro):

1. `pip install anthropic`
2. Create a key in the **Claude Console** (platform.claude.com, *Settings → API keys*), with a spending limit.
3. In the terminal: `$env:ANTHROPIC_API_KEY = "<the key>"`, and turn off both other modes: `Remove-Item Env:AI_OFFLINE`, `Remove-Item Env:AI_CLAUDE_CODE`.
4. Delete `replies/reporter/pipeline.txt` (so the saved reply isn't reused), then run `python report_agent.py`. The reply is written by Claude through the API, saved in `replies/`, and checked by the same gate.

**In GitLab:** go to *Settings → CI/CD → Variables*, add `ANTHROPIC_API_KEY` as **Masked** and **Protected**. The `team-report` job then writes its report with Claude on every pipeline. The key never appears in the repository or in a job log. To let the **agent chain** use the key as well, remove `AI_OFFLINE: "1"` from the file's `variables`. Every pipeline then calls Claude for every changed story, which is when Lecture 02's retries and Topic 1's `retry` and `timeout` earn their place.

## Your Turn

1. **(In class)** Run the pipeline with `$env:MOCK_BUG = "no_discount"` and read `reports/summary.txt`. Who wrote it, and does it name both failed tests?
2. **(After class)** The practice report says "ready to ship". No rule catches that. Write an RP4 that would, and say what it might wrongly block.
3. **(After class)** Why is it safer for `team-report` to be `allow_failure: true` than for the agent's report to replace the verdict?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `FileNotFoundError: reports/summary.json` | `consolidate.py` hasn't run yet | Run `python consolidate.py` (or the whole pipeline) first |
| Always the plain report, even with Claude Code | Offline mode is on in this terminal | `Remove-Item Env:AI_OFFLINE` |
| A good-looking report fails RP2 | It contains a number that isn't in the results, e.g. a total the agent added up (5 UI + 5 API) | That's the gate working: only numbers from the results are allowed |
| An old report is reused | `replies/reporter/pipeline.txt` is reused | Delete it to ask again |

<summary><strong>👉 Click to show the whole <code>.gitlab-ci.yml</code> after this lecture</strong></summary>

```yaml
# .gitlab-ci.yml - Week 9, Lectures 07 and 08: agents, tests, one verdict and a report
stages:
  - agents
  - test
  - verdict
  - report

variables:
  AI_OFFLINE: "1"        # in this course the pipeline uses the saved replies (Lecture 08: an API key)

agent-chain:
  stage: agents
  image: python:3.12
  timeout: 15m
  retry: 1
  rules:
    - changes:
        - stories/**/*
        - instructions_v1.1.md
        - examples.txt
        - input_template.txt
        - prioritiser.md
        - agents.py
        - chain.py
        - check_reply.py
  script:
    - export CHANGED_FILES="$(git diff --name-only origin/main...HEAD 2>/dev/null)"
    - python ci_chain.py
  artifacts:
    when: always
    paths:
      - reports/

ui-tests:
  stage: test
  image: python:3.12
  timeout: 15m
  retry: 1
  script:
    - pip install pytest-playwright
    - playwright install --with-deps chromium
    - python -m pytest tests/test_us_205.py --junitxml=reports/ui.xml
  artifacts:
    when: always
    paths:
      - reports/
    reports:
      junit: reports/ui.xml

api-tests:
  stage: test
  image: python:3.12
  script:
    - pip install pytest requests jsonschema
    - python -m pytest tests/test_api.py --junitxml=reports/api.xml
  artifacts:
    when: always
    paths:
      - reports/
    reports:
      junit: reports/api.xml

quality-gate:
  stage: verdict
  image: python:3.12
  when: always
  script:
    - python consolidate.py
  artifacts:
    when: always
    paths:
      - reports/

team-report:
  stage: report
  image: python:3.12
  when: always
  allow_failure: true
  variables:
    AI_OFFLINE: ""       # with an ANTHROPIC_API_KEY variable, this job asks Claude to write the report
  script:
    - pip install anthropic
    - python report_agent.py
  artifacts:
    when: always
    paths:
      - reports/
```

</details>

---

## Lecture Wrap-Up: Quick Check

1. Which setting would you use for a flaky download, a spelling check, a hung browser test, and the final report?
2. Why retry infrastructure jobs but not test failures, or rule-breaking agent answers?
3. What are QG1–QG3, and why is "no test results" a NO-GO?
4. Why is the release verdict made by code, not by an agent?
5. Which parts of the report come from code, and which from the agent?
6. Which AI failures does the report gate catch, and which one can't it?
7. How does the pipeline call Claude without anyone's Claude login?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. `retry`; `allow_failure: true`; `timeout`; `when: always`.
2. An infrastructure hiccup goes away on a retry; a real bug doesn't, and a retry would only hide it. A rule-breaking answer retried until it passes is a lucky answer, not a correct one.
3. QG1: no story is FAILED, ERROR or WAITING. QG2: every test job left results. QG3: no test failed. "No results" might mean the job crashed, so it can't count as a pass.
4. A release decision must follow written rules, give the same answer for the same results, and be easy to check. An agent's answer is plausible, not guaranteed, and can differ each time.
5. Every fact (verdict, counts, failed tests) comes from `summary.json`, made by code. The agent only chooses the wording.
6. Invention (RP2), omission (RP3) and a stale or wrong verdict (RP1). It can't check claims without numbers, such as "ready to ship": a person reads for those.
7. With an API key stored as a masked, protected CI/CD variable: `ai.py`'s API mode sends the prompt to Claude.

</details>

**Finished files** for this lecture are in `solutions/08-pipeline-resilience-and-results/`. Compare them with yours after class.

---

## Glossary

| Term | Meaning |
|---|---|
| **retry** | Run a failed job again, up to a number of times |
| **allow_failure** | A failed job doesn't fail the pipeline; it's still shown |
| **timeout** | The longest a job may run before it's stopped |
| **when: always** | Run the job even after an earlier stage failed |
| **Consolidated results** | Every job's results in one file (`reports/summary.json`) |
| **Quality gate** | Written rules that turn the results into GO or NO-GO |
| **Omission** | An AI answer that leaves out something it should have said, often the bad news |
| **Fallback** | The plain report used when the agent's report can't be trusted |
| **API mode** | `ai.py` calls Claude with an API key, the way a pipeline on a server does |
| **Masked / protected variable** | A GitLab CI/CD variable hidden in logs, and only given to protected branches |

## Summary

- **Pipeline error handling:** `retry` for hiccups (AI calls are infrastructure too), `allow_failure` for checks that mustn't block, `timeout` for hangs, `when: always` for the verdict and the report.
- **Consolidated results:** `consolidate.py` reads every job's report and gives one verdict, GO or NO-GO, with reasons (QG1–QG3). The verdict is made by code, never by an agent.
- **Agent-generated reporting:** ReportWriter explains the verdict; code checks every fact for invention, omission and the right verdict (RP1–RP3), and falls back to a plain report.
- **API mode:** with an API key in a masked CI/CD variable, the pipeline calls Claude itself, using the same agents, the same gates and the same tests you built all week.

**The week in one line:** agents plan, write and explain; **code checks every answer**; and people decide.
