# Week 09 · Lecture 07: Running Agents in the Pipeline

**Topics:**

1. [Integrating Agents into CI/CD](#topic-1)
2. [Executing Agent Chains on Code Changes](#topic-2)
3. [Automated Playwright UI + API Execution](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/07-running-agents-in-the-pipeline`** folder into your `week09` folder, **keeping its name**. It contains everything this lecture needs, including the finished Lecture 06 code.
> 2. Open the folder in VS Code and open a terminal (*Terminal → New Terminal*).
> 3. Install the library the local pipeline runner uses: `pip install pyyaml`. (You already have pytest, pytest-playwright, requests and jsonschema from earlier lectures.)
> 4. Turn on Claude Code mode for this terminal: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). You'll use it to run the chain job with real agents; the **pipeline** itself uses saved replies (see below).

---

## Today in One Picture

```text
   L01–02              L03–04                  L05–06            ★ L07–08
 ┌───────────┐      ┌─────────────────────┐   ┌──────────────┐   ┌──────────────────┐
 │ CHAIN     │ ───► │ requirements → test │──►│ API testing  │──►│ CI/CD pipeline   │
 │ agents +  │      │ cases → Playwright  │   │ agent        │   │ + report agent   │
 │ gates     │      │ tests               │   │              │   │                  │
 └───────────┘      └─────────────────────┘   └──────────────┘   └──────────────────┘
                                                                 ★ you are here: everything, on every change
```

So far you ran every script by hand. In a real team nobody remembers to: a **CI/CD pipeline** (Week 7) runs everything automatically on every change. Today this week's work goes into a GitLab pipeline:

```text
push a change ──► stage "agents": agent-chain ──► stage "test": ui-tests + api-tests ──► reports
                  (checks the stories)              (Playwright)   (mock API)
```

**Files you change today: 2,** with small **YOUR PART** blocks. The pipeline file itself is ready-made: you read it in each topic.

| File | Your part | Topic |
|---|---|---|
| `ci_chain.py` | Which story states fail the job; which files change how the agents behave | Topics 1, 2 |
| `tests/test_api.py` | The body of the API test: send, check, fail on any problem | Topic 3 |

---

## How to Use This Handout

**Every step tells you where to do it:**

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Read or edit a file in your lecture folder |
| 💻 **Terminal** | Terminal, inside the `07-running-agents-in-the-pipeline` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Every topic has the same shape:** 💡 **The idea** · 🧠 **What's AI about this?** · ✏️ **Your part** · ▶️ **Run it** · ✅ **Check it**.

**Which AI answers does the pipeline use?** A pipeline runs on a server, not under your Claude login, so it can't use Claude Code mode. In this course the pipeline file sets **offline mode** (`AI_OFFLINE: "1"`): every run is the same, and the pipeline checks the chain's **plumbing**: the gates, the routes and the tests. On your own computer you can still run the chain **job** with real agents, in Claude Code mode. Lecture 08 shows how an **API key**, stored safely in GitLab, lets the pipeline itself call Claude.

**Running the pipeline.** `.gitlab-ci.yml` is a real GitLab pipeline file. If your class has a GitLab project (Week 7), you can push the folder and watch it run under *Build → Pipelines*. To practise on your own computer, the ready-made **`ci_local.py`** reads the same file and runs its jobs stage by stage. It's a **practice stand-in**, not GitLab: a pipeline that passes locally must still pass a real GitLab run.

### Your Lecture Folder

```text
07-running-agents-in-the-pipeline/
├── ci_chain.py         ✏️ YOUR PART ×2   the agent chain as a CI job (Topics 1, 2)
├── tests/test_api.py   ✏️ YOUR PART ×1   the API plan as pytest tests (Topic 3)
│
├── .gitlab-ci.yml      (ready-made)  the pipeline: agents stage, then test stage (the name starts with a dot)
├── ci_local.py         (ready-made)  runs .gitlab-ci.yml on your computer: a practice stand-in
├── tests/test_us_205.py, api_run.py, chain.py, ...   (Lectures 01–06)  everything the pipeline runs
│
└── reports/            (created)     chain.json, ui.xml, api.xml
```

---

## Learning Objectives

By the end of this lecture you will be able to:

- Turn an agent chain into a CI **job** whose **exit code** says pass or fail, and decide which story states fail it.
- Run the chain only when, and only for the stories, a change affects, and explain why an **agent change** re-checks everything.
- Run the tests the agents produced in a later **stage**, with JUnit reports.
- Explain why a pipeline uses **saved replies** (or an API key), never your own login.

---

<a id="topic-1"></a>

# Topic 1: Integrating Agents into CI/CD

## 💡 The Idea

**Integrating agents into CI/CD** means the agent chain runs as a **job** in the pipeline, like any test job. A pipeline understands only one signal from a job: its **exit code**. **0** means success, anything else means failure, and a failed job stops the pipeline. So the job must turn the stories' states into an exit code:

| State | Job | Why |
|---|---|---|
| DONE | passes | Ready for testers |
| WAITING_FOR_PO | passes | The product owner must answer, not the code; the report lists the question |
| FAILED, ERROR | **fails** | An agent's answer broke a rule, or getting it went wrong |
| WAITING | **fails** | A story has no reply: in CI nobody can paste one |

The job also saves its results as a **report** (an **artifact**) that people can download, **always**, even when the job fails, because that's exactly when people need to read it.

## 🧠 What's AI About This?

- **A pipeline is unattended, so the gates are the only reviewers.** When you run the chain by hand, you read the output. In a pipeline nobody watches. Every gate you've written this week is what stands between an agent's wrong answer and the next stage.
- **Your login stays on your computer.** Claude Code mode uses **your** Claude subscription. A pipeline must never run under a person's login: it uses saved replies (as here), or an **API key** that belongs to the project (Lecture 08).
- **The same job runs with real agents on your machine.** `ci_chain.py` just calls `run_story`, so in Claude Code mode it checks the stories with live answers, and its exit code tells you whether a real run would pass.

## Step 1 (✍️ Paper): Pass or Fail?

Decide whether the chain job passes or fails for each run: (a) all five stories DONE; (b) four DONE and US-311 WAITING_FOR_PO; (c) four DONE and US-313 ERROR; (d) a new story with no saved reply.

## Step 2 (📝 Editor): Read `ci_chain.py` and the Pipeline's First Job

`ci_chain.py` runs every story through `run_story` (Lecture 02), so an expected failure becomes ERROR instead of crashing the job. It saves every story's state as `reports/chain.json`, then lists the stories whose state is in `FAILING_STATES`. If there are any, `sys.exit(1)` fails the job.

Then open `.gitlab-ci.yml` and find the `agent-chain` job:

```yaml
variables:
  AI_OFFLINE: "1"        # in this course the pipeline uses the saved replies (Lecture 08: an API key)

agent-chain:
  stage: agents
  image: python:3.12
  script:
    - python ci_chain.py
  artifacts:
    when: always
    paths:
      - reports/
```

As in Week 7: `variables` sets `AI_OFFLINE` for every job; the job runs in the `agents` stage, inside a Python 3.12 container (`image`); its `script` runs `ci_chain.py`; and `artifacts: when: always` keeps `reports/` even when it fails. (Ignore its `rules:` for now: that's Topic 2.)

## Step 3 (✏️ Your Part): Which States Fail the Job?

Find **YOUR PART (Topic 1)** at the top of `ci_chain.py`. Right now `FAILING_STATES = []`: the job passes whatever happens.

✏️ Fill in the list from the table in **The Idea**.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
FAILING_STATES = ["FAILED", "ERROR", "WAITING"]
```

</details>

## Step 4 (💻 Terminal): ▶️ Run the Job with Real Agents, Then the Pipeline

1. 💻 In **Claude Code mode**, run the job's script by itself:

   ```bash
   python ci_chain.py
   ```

2. 💻 Turn Claude Code mode **off** (`Remove-Item Env:AI_CLAUDE_CODE`) and run the whole pipeline with the local runner. It sets `AI_OFFLINE` from the file's `variables`, as GitLab would:

   ```bash
   python ci_local.py
   ```

   (Its `ui-tests` and `api-tests` jobs come in Topic 3; for now, look at `agent-chain`.)

## ✅ Check It

**Step 4.1 (Claude Code):** one line per story, then `The chain job passes (5 checked)` if no story is FAILED, ERROR or WAITING. If a live answer broke a rule, the job fails and names the story: exactly what would stop a real pipeline.

**Step 4.2 (`ci_local.py`, saved replies):** the agent-chain job prints exactly:

```text
US-205 | DONE | 4 test cases prioritised
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
US-312 | DONE | 2 test cases prioritised
US-313 | DONE | 2 test cases prioritised
US-315 | DONE | 2 test cases prioritised
The chain job passes (5 checked)
```

and the summary says `agents   agent-chain    passed`.

**Step 1 answer:** (a) passes; (b) passes (the report lists US-311's question); (c) fails; (d) fails (WAITING).

## Step 5 (💻 Terminal) (instructor demo): A Failing Job

Copy `.gitlab-ci.yml` to `no_offline.yml`. In the copy, delete the `AI_OFFLINE` line, so the job has no replies at all (as on a server with no saved replies and no key). ✍️ Predict the result, then run `python ci_local.py no_offline.yml`. Delete the copy afterwards.

**Result:** every story is WAITING, the job ends with `The chain job fails. Stories that need attention: US-205, US-311, US-312, US-313, US-315`, and the summary says `agent-chain FAILED (exit 1)` and `Pipeline FAILED`. (Before your part, the job would have **passed** with no answers at all.)

## Your Turn

1. **(In class)** Open `reports/chain.json`. If you were the product owner, what would you look for in it?
2. **(After class)** Should WAITING_FOR_PO fail the job? Argue for and against in two sentences each.
3. **(After class)** In PowerShell, run `python ci_chain.py` with every mode off, then `echo $LASTEXITCODE`. What number do you see, and why?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `FileNotFoundError: .gitlab-ci.yml` | The terminal isn't in the lecture folder, or the starter folder wasn't fully copied (some file browsers hide names that start with a dot) | `cd` into the folder; copy it again |
| `ModuleNotFoundError: No module named 'yaml'` | PyYAML isn't installed | `pip install pyyaml` |
| The job passes with every story WAITING | `FAILING_STATES` is still empty | Step 3 |

---

<a id="topic-2"></a>

# Topic 2: Executing Agent Chains on Code Changes

## 💡 The Idea

The pipeline decides **whether** to run the chain, and **for which stories**, from what the change touched:

| Changed file | Run the chain job? | Which stories? |
|---|---|---|
| `README.md` only | No (skipped) | — |
| `stories/US-312.json` | Yes | US-312 only |
| `prioritiser.md` or another **agent file** | Yes | **All** stories |

GitLab's **`rules: changes`** makes the first decision (run the job or skip it). Your code, `stories_for()`, makes the second (which stories). And when in doubt, check everything: if the list of changed files isn't available, every story is checked. Running too much is slow; running too little can let a broken change through.

As a tester you know this as **regression scope**: what must be re-tested after a change?

## 🧠 What's AI About This?

- **For an agent, its instructions are its code.** A one-word change to `prioritiser.md` can change the answer for **any** story, just as a change to a shared function can break any feature. So an agent file change re-checks every story through the gates. Prompts, examples and templates deserve the same review and testing as code.
- **Fewer stories, fewer AI calls.** With real AI calls (Lecture 08), checking 1 story instead of 50 saves time and usage. Choosing the scope well is how a team keeps agent pipelines affordable.

## Step 1 (✍️ Paper): Scope by Hand

For each change, decide whether the chain job runs, and for which stories: (a) `README.md`; (b) `stories/US-313.json`; (c) `examples.txt`; (d) `stories/US-205.json` and `stories/US-312.json`; (e) `tests/test_api.py`.

## Step 2 (📝 Editor): Read How the Scope Is Chosen

In `ci_chain.py`:

```python
def stories_for(changed_files):
    """Which story files must the chain check, for this list of changed files?"""
    if any(f in AGENT_FILES for f in changed_files):
        return sorted(glob.glob("stories/*.json"))
    return sorted(f for f in changed_files if f.startswith("stories/") and f.endswith(".json"))
```

If **any** changed file is in `AGENT_FILES`, every story; otherwise only the changed files that are stories. The pipeline passes the changed files in the `CHANGED_FILES` variable; with no `CHANGED_FILES`, every story is checked.

In `.gitlab-ci.yml`, the `agent-chain` job's **`rules: changes`** lists the files that make the job run at all (`stories/**/*` means any file under `stories/`), and its first `script` line asks Git which files differ from `main`:

```yaml
    - export CHANGED_FILES="$(git diff --name-only origin/main...HEAD 2>/dev/null)"
```

## Step 3 (✏️ Your Part): Which Files Change How the Agents Behave?

Find **YOUR PART (Topic 2)**: `AGENT_FILES = []`. Right now, a change to `prioritiser.md` checks **no** stories.

✏️ List every file that changes how the chain's agents behave: their instructions, examples and template, and the code that builds their input or checks their output. (Hint: compare with the job's `rules: changes` list in `.gitlab-ci.yml`, apart from `stories/**/*`.)

<details>
<summary><strong>👉 Answer</strong></summary>

```python
AGENT_FILES = ["instructions_v1.1.md", "examples.txt", "input_template.txt", "prioritiser.md",
               "agents.py", "chain.py", "check_reply.py"]
```

</details>

## Step 4 (💻 Terminal): ▶️ Try Different Changes

`ci_local.py` can't see a real Git push, so you tell it what "changed" with `CHANGED_FILES`:

| Terminal | Pretend these files changed | Back to "check everything" |
|---|---|---|
| PowerShell | `$env:CHANGED_FILES = "stories/US-312.json"` | `Remove-Item Env:CHANGED_FILES` |
| Git Bash / macOS / Linux | `export CHANGED_FILES="stories/US-312.json"` | `unset CHANGED_FILES` |

Run `python ci_local.py` for each change in your Step 1 table and compare. Separate several files with a space, e.g. `"stories/US-205.json stories/US-312.json"`. Remove `CHANGED_FILES` at the end.

## ✅ Check It

These runs use saved replies, so everyone sees exactly this.

**`CHANGED_FILES = "stories/US-312.json"`:**

```text
US-312 | DONE | 2 test cases prioritised
The chain job passes (1 checked)
```

**`CHANGED_FILES = "prioritiser.md"`:** `The chain job passes (5 checked)`. (Before your part: `0 checked`. A change to an agent would have checked nothing.)

**`CHANGED_FILES = "README.md"`:** the summary shows `agent-chain skipped`.

**Step 1 answer:** (a) skipped; (b) US-313 only; (c) all five (an agent file); (d) US-205 and US-312; (e) skipped (a test file isn't in the job's `rules`, and isn't an agent file).

## Your Turn

1. **(In class)** A teammate changes `analyst.md` (the Lecture 03 agent). Does the chain job run? Should it? What would you change?
2. **(After class)** Add `retry.py` to `AGENT_FILES` and to the job's `rules`. Why does it belong there?
3. **(After class)** A change deletes `stories/US-315.json`. What does `stories_for` return, and what happens when `ci_chain.py` tries to open it? Fix it with `os.path.exists`.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| Every story is checked although you set `CHANGED_FILES` | The variable was set in a different terminal | Set it in the terminal where you run `ci_local.py` |
| No story is checked | The path in `CHANGED_FILES` doesn't start with `stories/`, or `AGENT_FILES` is still empty | Use forward slashes: `stories/US-312.json`; Step 3 |
| The job is skipped when you expected it to run | The changed file isn't in `rules: changes` | Compare the file name with the list in the YAML |

---

<a id="topic-3"></a>

# Topic 3: Automated Playwright UI + API Execution

## 💡 The Idea

After the agents, the pipeline runs the **tests they produced**: the Playwright UI tests from Lecture 04 and the API tests from Lectures 05–06. They're in a second stage, `test`, which runs only if the `agents` stage passed: there's no point testing with plans or scripts the gates rejected.

Each test job writes a **JUnit report**, a standard XML file that GitLab reads to show every test's result, so nobody has to read the job log. For that, the API checks become **pytest tests**, one per test case: `@pytest.mark.parametrize` turns the five plans into five tests named `test_api[TC-205-01]` and so on.

## 🧠 What's AI About This?

- **The tests are the agents' output, run for real.** The agent stage produced test cases, data, scripts and plans; the test stage is where they meet the shop and the API. A stage order of "agents, then tests" means AI-made tests only run after their gates passed.
- **No assertion, no test.** A test written to call the API but check nothing always passes, against a correct API and a broken one alike. That's as true for tests an AI writes as for tests a person writes, and it's the first thing to look for when you review generated tests.

## Step 1 (📝 Editor): Read the Test Stage

In `.gitlab-ci.yml`, `stages` lists `agents` then `test`. Find the two test jobs:

- **`ui-tests`** installs pytest-playwright and the Chromium browser (`--with-deps` adds the system libraries it needs), then runs `tests/test_us_205.py` with `--junitxml=reports/ui.xml`.
- **`api-tests`** installs pytest, requests and jsonschema, then runs `tests/test_api.py` with `--junitxml=reports/api.xml`.

Each job installs what it needs because the pipeline starts from a clean container every time. `artifacts: reports: junit:` tells GitLab where the report is. (Locally, `ci_local.py` skips the `pip install` and `playwright install` lines: you installed those already.)

Then open `tests/test_api.py`. It reuses `send_all` and `check_response` from `api_run.py` (Lectures 05–06, including the schema check). The **fixture** `base_url` starts one mock for the whole file (`scope="module"`) and stops it after the tests. `parametrize` runs `test_api` once per plan.

## Step 2 (✏️ Your Part): Write the Test

Find **YOUR PART (Topic 3)** in `test_api(plan, base_url)`. Right now its body is `pass`: it checks nothing.

✏️ Replace `pass` with two lines: send the plan's requests with `send_all(base_url, plan["requests"])`, check the response with `check_response(plan["expect"], ...)`, and `assert` that there are no problems, with the problems as the failure message.

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: `assert condition, message` fails the test with `message` when `condition` is false.

```python
    problems = check_response(plan["expect"], send_all(base_url, plan["requests"]))
    assert not problems, "; ".join(problems)
```

</details>

## Step 3 (💻 Terminal): ▶️ Run the API Tests, Then the Whole Pipeline

Run the tests with a bug **before** you write your part, then again after:

```bash
$env:MOCK_BUG = "no_discount"
python -m pytest -v tests/test_api.py
Remove-Item Env:MOCK_BUG
```

(Git Bash / macOS / Linux: `MOCK_BUG=no_discount python -m pytest -v tests/test_api.py`.) Then run the whole pipeline with no bug:

```bash
python ci_local.py
```

## ✅ Check It

These tests use the saved plan and the mock, so everyone sees exactly this.

**With `no_discount`, before your part:** `5 passed`. A test with no assertion passed against a broken API.

**With `no_discount`, after your part:**

```text
FAILED tests/test_api.py::test_api[TC-205-01] - AssertionError: RS2: total is '50.00', expected '45.00'
FAILED tests/test_api.py::test_api[TC-205-05] - AssertionError: RS2: total is '100.00', expected '90.00'
```

(pytest may cut these lines short to fit your terminal.)

**`python ci_local.py`, no bug,** ends with:

```text
=== Pipeline summary
agents   agent-chain    passed
test     ui-tests       passed
test     api-tests      passed
Pipeline passed
```

## Step 4 (💻 Terminal) (instructor demo): A Bug Reaches the Pipeline

Set `$env:MOCK_BUG = "no_discount"` and run `python ci_local.py`. ✍️ Predict which job fails and which tests. Then open `reports/api.xml` in the editor and find the failed tests. Turn the bug off.

**Result:** `test     api-tests      FAILED (exit 1)` and `Pipeline FAILED`. The UI tests still pass: the bug is in the mock **API**, not in the shop **page**. In `reports/api.xml`, the two failed tests have a `<failure>` element with the same message.

## Your Turn

1. **(In class)** Why is `api-tests` in the `test` stage and not the `agents` stage?
2. **(After class)** Add a third job, `contract-tests`, that runs `python verify_contracts.py`. It always exits 0, even when a contract is BROKEN. Add one line at its end so it exits 1 then, and check with `$env:MOCK_BUG = "missing_coupon"`.
3. **(After class)** If your class has a GitLab project, push the folder and open *Build → Pipelines*. Find the *Tests* tab. What does it show that the job log doesn't?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `ModuleNotFoundError: No module named 'api_run'` | pytest was run as `pytest`, not `python -m pytest` | Use `python -m pytest`: it adds the lecture folder to Python's path |
| `ui-tests` fails locally with a browser error | Chromium isn't installed on your computer | `playwright install chromium` |
| The test stage is skipped | `agent-chain` failed | Fix the first failed job first: later stages never run after a failure |

---

## Lecture Wrap-Up: Quick Check

1. How does a CI job tell the pipeline whether it passed?
2. Which story states fail the chain job, and why does WAITING_FOR_PO not?
3. Why must a pipeline never use your own Claude login, and what does it use instead?
4. What do `rules: changes` and `stories_for` each decide?
5. Why does a change to an agent's instructions re-check every story?
6. Why are the UI and API tests in a later stage than the agents?
7. What did the test with no assertion show you?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. With its exit code: 0 for success, anything else for failure.
2. FAILED, ERROR and WAITING. WAITING_FOR_PO needs the product owner, not a code fix; the report shows the question.
3. A pipeline runs on a server, unattended, for the whole team; a login belongs to one person. It uses saved replies (this course) or a project API key (Lecture 08).
4. `rules: changes` decides whether the job runs at all; `stories_for` decides which stories it checks.
5. For an agent, its instructions are its code: new instructions can change the answer for any story, so every story must pass the gates again.
6. They test what the agents produced. If the agent stage failed, there's nothing trustworthy to test.
7. That it passes against a broken API: a test is only as good as its checks, whoever, or whatever, wrote it.

</details>

**Finished files** for this lecture are in `solutions/07-running-agents-in-the-pipeline/`. Compare them with yours after class.

---

## Glossary

| Term | Meaning |
|---|---|
| **Job** | One task in a pipeline, with its own script and container |
| **Stage** | A group of jobs; stages run in order, and a failure stops the later ones |
| **Exit code** | A job's verdict: 0 = success, anything else = failure |
| **Artifact** | A file a job keeps after it finishes, such as a report |
| **`rules: changes`** | GitLab runs a job only if the change touched certain files |
| **`CHANGED_FILES`** | Our variable listing the changed files, so the chain checks only affected stories |
| **Agent file** | A file that changes how an agent behaves: instructions, examples, template, or the code around it |
| **JUnit report** | A standard XML file of test results that GitLab can display |
| **`ci_local.py`** | A practice stand-in that runs `.gitlab-ci.yml` on your computer; not GitLab |

## Summary

- The **agent chain** is a CI **job**: its exit code fails the pipeline when a story is FAILED, ERROR or WAITING, and its report is always kept. In a pipeline nobody watches, so the gates are the reviewers.
- The pipeline runs the chain only on **relevant changes**, and only for the **affected stories**; a change to an **agent file** re-checks every story, because an agent's instructions are its code.
- A later **test** stage runs the **Playwright UI** and **API** tests the agents produced, with JUnit reports. A test with no assertion proves nothing.
- The pipeline uses **saved replies** here, never a personal login. Next lecture: making the pipeline **resilient**, combining every result into **one verdict**, an **agent-written report**, and an **API key** for real AI calls.
