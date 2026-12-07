# Integrating Agents into CI/CD

> **Goes with:** Lecture 07 (*Running Agents in the Pipeline*), Topic 1, handout `07-running-agents-in-the-pipeline.md`. **Folder:** `week09/07-running-agents-in-the-pipeline/`. **Files:** `ci_chain.py`, `.gitlab-ci.yml` (built in the lecture); `ci_local.py` (starter); `exit_codes_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what changes when the agent chain runs in a pipeline, where nobody is watching.
- **Decide** which story states should pass the chain job and which should fail it.
- **Read** `ci_chain.py` and `.gitlab-ci.yml` and say what each part does.
- **Explain** why the course pipeline uses offline mode, and what that run does and doesn't check.
- **Name** where people stay in the loop once the chain runs automatically.

## Why This Matters

All week you ran the chain yourself. You noticed when a reply looked odd, when a story stopped at WAITING, when a file was missing. Now imagine a teammate edits `prioritiser.md` on Friday evening and pushes. Nobody runs `chain.py`. On Monday, testers start work from test cases that broke two of the prioritiser's rules, and nobody knows when that started.

A **CI/CD pipeline** (Week 7) closes that gap: every change runs the same checks automatically. But a pipeline can't read output the way you do. It understands one signal per job, the **exit code**. This lesson is about turning everything you've been checking by eye into that one number, and keeping the evidence for the people who read it later.

## The Concept

### 1. What changes when nobody is watching

When you run `chain.py`, you're part of the system. In CI, that safety net is gone. A job does exactly what its script says and reports one thing: its **exit code**. Zero means passed; anything else means failed, and a failed job stops the pipeline.

So everything you did with your eyes has to be done by code:

- **Reading the states** becomes a rule that fails the job (Section 3).
- **Opening the output files** becomes a report saved as an **artifact** (Section 6).
- **Noticing a stuck step** becomes a timeout (Lecture 08).

**Analogy: a night shift.** During the day, a supervisor walks the factory floor and spots problems. At night, the line runs alone. It runs safely only because every machine has sensors and automatic stops, and because the morning shift reads a clear report of what happened. CI is the night shift: the exit code is the alarm, and the report is what the morning shift reads.

### 2. The exit code is the job's verdict

The end of `ci_chain.py` turns the stories' states into that one number:

```python
needs_fixing = [sid for sid, result in results.items() if result["state"] in ["FAILED", "ERROR", "WAITING"]]
if needs_fixing:
    print("The chain job fails. Stories that need attention: " + ", ".join(needs_fixing))
    sys.exit(1)
print(f"The chain job passes ({len(results)} checked)")
```

`sys.exit(1)` fails the job. Reaching the end of the script means exit code 0. Notice that the failure line names **which** stories need attention. An exit code says *that* something failed; the last line of the log should say *what*, because that's where people look first.

Each story goes through `run_story` from Lecture 02, so an expected problem (an AI call that keeps failing, a reply that breaks a rule) becomes an ERROR or FAILED state instead of a crash. An **unexpected** problem still crashes the script, and a Python traceback also exits with a non-zero code. The job fails either way, which is right: a crashed checker has checked nothing.

### 3. Which states fail the job?

| State | Job | Why |
|---|---|---|
| DONE | passes | Ready for testers |
| WAITING_FOR_PO | passes | The product owner must answer, not the code; the report lists the question |
| FAILED, ERROR | **fails** | An agent's answer broke a rule, or getting it went wrong |
| WAITING | **fails** | A story has no reply: in CI nobody can paste one |

The rule behind the table: **fail the job when someone must fix something before it can be trusted.** FAILED needs a fix to the agent or its instructions. ERROR needs someone to look at the AI call. WAITING is the interesting one: on your laptop it just meant "paste the prompt into Claude". In CI there's nobody to paste it, so the story will never finish. That's a failure.

WAITING_FOR_PO passes because nothing is broken. The designer found a real gap in the story (US-311's missing search time) and returned a question instead of test cases. Only the product owner can close that gap. Failing every pipeline until they answer would block unrelated changes and teach the team to ignore red. Instead, the question is in the report for the PO to read.

### 4. Why the pipeline uses saved replies

A pipeline runs on a server, not under your Claude login, so Claude Code mode isn't available there. The course pipeline sets offline mode for every job:

```yaml
variables:
  AI_OFFLINE: "1"        # in this course the pipeline uses the saved replies (Lecture 08: an API key)
```

With the saved replies, every run gets the same answers, for free. So what is the run checking? Not whether Claude gives good answers today: those replies were checked when they were saved. It checks the **plumbing**: the gates, the routes, the handoffs, and the code you change. If someone breaks `check_reply.py` or edits a prioritiser rule so a saved reply now fails it, the job goes red.

The handout's instructor demo shows the opposite case. Without the variable, `call_ai` has no replies and nobody to paste prompts, so every story is WAITING:

```text
The chain job fails. Stories that need attention: US-205, US-311, US-312, US-313, US-315
```

That's the job doing its work: a pipeline that can't get answers must not pass. Lecture 08 shows how an **API key** lets a pipeline call Claude itself.

### 5. The pipeline file is code

```yaml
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

`.gitlab-ci.yml` lives in the repository, next to the code it checks. That has three consequences:

- **It's reviewed like code.** Someone who deletes `AI_OFFLINE` or adds `|| true` after a command is changing what "passed" means. That deserves a reviewer.
- **It changes with the code.** When Topic 3 adds a test stage, the pipeline file and the tests arrive in the same change.
- **Its history explains old results.** "Why did this pass in March?" can be answered by reading the file as it was in March.

A small detail with big effects: the file must be called exactly `.gitlab-ci.yml`, with the dot. `gitlab-ci.yml` is just a file GitLab ignores.

### 6. Keep the evidence: artifacts

A CI job runs in a fresh container that's thrown away when the job ends. Anything it doesn't save is gone. `ci_chain.py` writes every story's state and details to `reports/chain.json`, and `artifacts: paths: - reports/` keeps that folder.

`when: always` matters most. Without it, GitLab keeps artifacts only when the job succeeds, which is exactly backwards: when the job **fails**, people need the report most. Someone opening a failed pipeline can download `chain.json` and see which story failed and why, without re-running anything.

### 7. `ci_local.py` is a practice stand-in

`ci_local.py` reads your `.gitlab-ci.yml` and runs its jobs stage by stage on your computer. It's useful, and it's not GitLab:

- It **ignores** `image`: your jobs run with your own Python, not in a `python:3.12` container.
- It **skips** `pip install`, `playwright install` and `export` lines: you installed those already.
- It runs in your folder, so files from an earlier run are still there. A real GitLab job always starts clean.

So a pipeline that passes locally must still pass a real GitLab run. The local runner is for learning how the file behaves and for catching mistakes early, not for deciding a release.

### 8. Order checks by cost

Stage order is also about time. A developer waits for the pipeline after every push, so cheap checks that catch common mistakes should run first. In this course the agent stage takes seconds with saved replies, so it runs first; the browser tests take longer, so they come after (Topic 3). The same habit applies in real projects: a broken gate found in two seconds beats one found after ten minutes of browser tests.

### 9. Secrets, cost and data

Pipelines see more than any single laptop, so Week 8's responsible-use rules matter even more here:

- **Secrets in CI/CD variables, never in files.** The API key in Lecture 08 is a *masked* (hidden in logs) and *protected* (only on protected branches) GitLab variable.
- **No real customer data in prompts.** The pipeline uses only the course's stories.
- **Logs are visible to many people.** Don't print whole prompts or keys to "help debugging".
- **Cost is a test property.** A pipeline that calls a model for every story on every push gets expensive. Offline mode keeps the everyday cost at zero; Topic 2's scoping keeps live runs small.

### 10. Where people stay in the loop

Automating the chain doesn't remove people. It moves them to the decisions only they can make:

- **Reviewers** read the change. A green pipeline is necessary, not sufficient.
- **The product owner** answers WAITING_FOR_PO questions from the report.
- **Someone reads new saved replies** before they become part of offline mode. The pipeline then replays them on every change.

A useful test for any automated step: *if this is wrong, who finds out, and when?* If the answer is "nobody, until production", the step needs a gate or a person.

**An illustrative scenario** (invented for this course): a team ran their agent chain in CI but forgot `when: always` on the artifacts. A story failed one night. The job was red, the report was gone, and the only clue was a log line cut off at the screen edge. Someone spent an hour re-running the chain locally to see a message the job had already written once.

### 11. Worked example: the chain job, three ways

A pipeline sees only two things from the chain job: its exit code and the files it leaves behind. This lesson-only script runs `ci_chain.py` the way a pipeline would, three times, and prints exactly those two things. Run it in your `07-running-agents-in-the-pipeline` folder after Topic 1 (or Topic 2: with `CHANGED_FILES` unset, every story is checked):

```python
# exit_codes_extra.py - run the chain job three ways and see what the pipeline would see
import json
import os
import shutil
import subprocess
import sys

RUNS = [("saved replies", {"AI_OFFLINE": "1"}),
        ("practice failures", {"AI_OFFLINE": "trouble"}),
        ("no replies at all", {})]

for name, mode in RUNS:
    shutil.rmtree("reports", ignore_errors=True)               # start each run with no report
    env = {k: v for k, v in os.environ.items() if k not in ("AI_OFFLINE", "AI_CLAUDE_CODE", "CHANGED_FILES")}
    env.update(mode)
    run = subprocess.run([sys.executable, "ci_chain.py"], env=env, capture_output=True, text=True)
    last_line = run.stdout.strip().splitlines()[-1]
    print(f"{name}: exit code {run.returncode}")
    print(f"   last line: {last_line}")
    with open("reports/chain.json", encoding="utf-8") as f:
        states = {sid: r["state"] for sid, r in json.load(f).items()}
    print(f"   reports/chain.json: {states}")
```

**What this code does:**

- `subprocess.run([sys.executable, "ci_chain.py"], ...)` starts the job as a **separate program**, exactly as `ci_local.py` and GitLab do, and `run.returncode` is its exit code.
- Each run gets a clean environment: the three mode variables and `CHANGED_FILES` are removed, then only this run's mode is set. A mode left over from your terminal can't change the result.
- `reports/` is deleted before each run, so the report printed afterwards was written by **this** run.
- The three modes are the saved replies, the practice failures from Lecture 02, and no replies at all (the CI situation before Lecture 08's API key).

`python exit_codes_extra.py` printed:

```text
saved replies: exit code 0
   last line: The chain job passes (5 checked)
   reports/chain.json: {'US-205': 'DONE', 'US-311': 'WAITING_FOR_PO', 'US-312': 'DONE', 'US-313': 'DONE', 'US-315': 'DONE'}
practice failures: exit code 1
   last line: The chain job fails. Stories that need attention: US-313
   reports/chain.json: {'US-205': 'DONE', 'US-311': 'WAITING_FOR_PO', 'US-312': 'DONE', 'US-313': 'ERROR', 'US-315': 'DONE'}
no replies at all: exit code 1
   last line: The chain job fails. Stories that need attention: US-205, US-311, US-312, US-313, US-315
   reports/chain.json: {'US-205': 'WAITING', 'US-311': 'WAITING', 'US-312': 'WAITING', 'US-313': 'WAITING', 'US-315': 'WAITING'}
```

(The run with no replies leaves its prompts in `prompts/`, exactly as `ci_chain.py` does in copy-paste mode.)

You can see the same exit codes without the script. After `python ci_chain.py`, ask the shell: `echo $LASTEXITCODE` in PowerShell, or `echo $?` in Git Bash, macOS or Linux. It prints the number the pipeline would see, which is the handout's Your Turn 3. The script does the same thing three times in a row, with a clean environment each time, so the comparison is fair. That's also how to test any job before it reaches a real pipeline: run it as a separate program, read the exit code, and check the files it left behind.

### 12. Reading the three runs

| Run | Exit code | Last line | `reports/chain.json` |
|---|---|---|---|
| Saved replies | **0** | passes (5 checked) | 4 DONE, US-311 WAITING_FOR_PO |
| Practice failures | **1** | fails: US-313 | US-313 ERROR, the rest as normal |
| No replies | **1** | fails: all five | every story WAITING |

Three things to notice:

1. **The report exists after every run, including the failing ones.** `ci_chain.py` writes `reports/chain.json` **before** it decides the exit code. That order matters: if it exited first, a failing job would leave no evidence. In GitLab the second half of that guarantee is `artifacts: when: always`, which keeps the file even though the job failed. You need both: the script must write the report, and the pipeline must keep it.
2. **Practice mode fails on one story only.** US-205's cut-off reply and US-312's timeout were handled by Lecture 02's retries, so they're DONE. Only US-313's usage limit, which retries can't fix, reaches the job's verdict. The job fails for the right reason and names the one story to look at.
3. **"No replies" is the honest result in CI.** With nobody to paste a prompt and no API key, every story is WAITING, and the job fails. That's correct: a pipeline that passed here would be claiming the stories were checked when nothing was.

The exit code alone would tell you "something is wrong" for two of the three runs. The **last line** tells you which stories, and the **report** tells you why. A job is easy to act on only when all three agree.

### 13. Should WAITING_FOR_PO fail the job?

`ci_chain.py` lets WAITING_FOR_PO pass. The handout's Your Turn 2 asks whether it should. Here are the two policies side by side, using the saved-replies run:

| | WAITING_FOR_PO passes (as built) | WAITING_FOR_PO fails |
|---|---|---|
| This run | Exit 0: the pipeline continues to the tests | Exit 1: the pipeline stops, because of US-311 |
| Who can turn it green | Nobody needs to: US-311's question is in the report | Only the product owner, by answering |
| Risk | The question sits in a report nobody reads | Developers are blocked by something they can't fix |
| Good for | Everyday changes | A release candidate, where every story must be testable |

Neither is wrong. What matters is that the policy is **written down in code** (the list `["FAILED", "ERROR", "WAITING"]`), so everyone can see it, and changed by review. A middle way many teams use: pass on WAITING_FOR_PO, but put the open questions at the top of the report and send them to the product owner automatically. Lecture 08's verdict and report do the first half of that.

### 14. The job's contract with the pipeline

Lesson 03 of Monday asked you to write handoff contracts between agents. The chain job has one with the pipeline too:

| | What | Where |
|---|---|---|
| **Inputs** | `AI_OFFLINE` (where answers come from), `CHANGED_FILES` (Topic 2: which stories) | Pipeline variables |
| **Output: verdict** | Exit code 0 or 1 | `sys.exit(1)` when a story needs fixing |
| **Output: evidence** | `reports/chain.json`, one entry per checked story | Written before the exit |
| **Output: summary** | The last line, naming the stories that need attention | The job log |

Writing it down makes later changes safer. When Lecture 08's quality gate reads `reports/chain.json`, it depends on this contract: one entry per story, each with a `state`. Rename `state` to `status` in `ci_chain.py`, and the gate would see no states at all. A contract table is the place where that dependency is visible before anyone breaks it.

### 15. Common mistakes and how to spot them

- **A job that always exits 0.** Symptom: green pipelines with FAILED stories in the log. Fix: `sys.exit(1)` on the states that need fixing.
- **Failing on WAITING_FOR_PO.** Symptom: red pipelines nobody can fix but the PO. Fix: pass, and list the question in the report.
- **Artifacts only on success.** Symptom: no report when a job fails. Fix: `artifacts: when: always`.
- **Trusting the local run.** Symptom: "it passed on my machine". Fix: a real GitLab run decides.
- **A vague failure line.** Symptom: "chain failed" and nothing else. Fix: name the stories in the last line.
- **Exiting before the report is written.** Symptom: a red job with no `chain.json`. Fix: write the report first, then decide the exit code.
- **Testing a job inside your own terminal's state.** Symptom: a job that passes for you and fails in CI. Fix: run it as a separate process with only the variables the pipeline sets.

## Practice Exercises

All exercises use your `07-running-agents-in-the-pipeline` folder after Topic 2 (Exercise 1(c) needs `CHANGED_FILES` from Topic 2). Back up any file you change and restore it afterwards.

**Exercise 1: Pass or fail? (easy, ✍️).** Decide whether the chain job passes or fails, and what its last line says: (a) US-205 FAILED, everything else DONE; (b) all five stories WAITING_FOR_PO; (c) a run where `CHANGED_FILES` matched no story at all, so zero stories were checked. For (c), read `ci_chain.py`: is passing the right answer?

**Exercise 2: Read the report (easy, ✍️).** Run `python ci_chain.py` in offline mode and open `reports/chain.json`. Write down what a product owner needs from it, and what a developer needs. Is anything missing for either of them?

**Exercise 3: The exit code (medium).** In PowerShell, run `python ci_chain.py` once with offline mode on and once with it off. After each, run `echo $LASTEXITCODE`. Explain both numbers using Section 2. Delete the `prompts/` folder the second run created.

**Exercise 4: A missing saved reply (medium).** Back up `saved_replies/prioritiser/US-313.txt`, then move it out of the folder. Predict the result, then run `python ci_chain.py` in offline mode. Did US-313 become ERROR, or did the script crash? Did the job still fail? Was `reports/chain.json` written? Put the file back.

**Exercise 5: A review of the pipeline file (medium, 🤖 Claude).** Give Claude your `.gitlab-ci.yml` and `ci_chain.py` and ask: *"What could make this pipeline pass when a story is broken?"* Check each answer against Sections 2–6. Which are real risks, and which does the code already handle?

**Exercise 6: A fourth run (easy).** Add a run to `RUNS` with `AI_OFFLINE` set to `"1"` and `CHANGED_FILES` set to `"README.md"`. Predict the exit code, the last line and the report, then run it. Is a job that checked nothing a pass?

**Exercise 7: The other policy (medium).** In a lesson-only copy of `ci_chain.py` (`ci_chain_strict_extra.py`), make WAITING_FOR_PO fail the job too. Change `exit_codes_extra.py` to run your copy. Which runs change their exit code? Write one sentence for the team on when the strict version should be used.

**Exercise 8: Break the contract (medium).** In a copy of your folder, change `ci_chain.py` to save `"status"` instead of `"state"` in `reports/chain.json`. Which part of `exit_codes_extra.py` breaks, and with what error? What does that tell you about anyone else who reads the report?

**Exercise 9: Read a job like a pipeline (✍️).** For each run in Section 12, write what GitLab would show: the job's colour, whether the `test` stage runs, and which file a developer should open first.

## Knowledge Check

1. What is the only signal a pipeline gets from a job?
2. Which story states fail the chain job, and why does WAITING_FOR_PO pass?
3. Why is WAITING a failure in CI, when it wasn't on your laptop?
4. What does the offline pipeline check, and what doesn't it check?
5. Why do the artifacts use `when: always`?
6. Name two ways `ci_local.py` differs from a real GitLab run.
7. In the practice-failures run, why does only US-313 make the job fail?
8. Why must `ci_chain.py` write `reports/chain.json` before it calls `sys.exit(1)`?
9. Why is a failing job the honest result when there are no replies at all?
10. Give one argument for and one against letting WAITING_FOR_PO pass.
11. What are the chain job's outputs, and who depends on each?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Its exit code: 0 means success, anything else means failure.
2. FAILED, ERROR and WAITING. WAITING_FOR_PO needs the product owner's answer, not a code fix; the report lists the question.
3. In CI nobody can paste the prompt into Claude, so the story can never finish.
4. It checks the plumbing (gates, routes, handoffs, changed code) with the same answers every run. It doesn't check whether a live model gives good answers today.
5. A failed job is when people need the report most; without it, artifacts are kept only on success.
6. Any two: it ignores `image`; it skips install and `export` lines; it runs in your folder, so earlier files are still there.
7. US-205's cut-off reply and US-312's timeout were fixed by Lecture 02's re-ask and retry, so they end DONE. US-313's usage limit can't be fixed by retrying, so it ends ERROR, which fails the job.
8. A program stops at `sys.exit`, so anything after it never happens. Writing first means even a failing job leaves its evidence (and `artifacts: when: always` keeps it).
9. Nothing was checked: every story is WAITING. A pass would claim the stories had been checked.
10. For: developers aren't blocked by a question only the PO can answer. Against: the question can sit unread in a report, while a failing job forces someone to answer it.
11. The exit code (the pipeline decides whether to continue), `reports/chain.json` (people and Lecture 08's quality gate) and the last line (anyone reading the job log).

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Job** | One task in a pipeline, with its own script and container |
| **Exit code** | A job's verdict: 0 = success, anything else = failure |
| **Artifact** | A file a job keeps after it finishes, such as `reports/chain.json` |
| **Offline mode** | `AI_OFFLINE` set: every agent uses its saved reply |
| **Plumbing** | The gates, routes and handoffs that move replies through the chain |
| **`ci_local.py`** | A practice stand-in that runs `.gitlab-ci.yml` on your computer; not GitLab |
| **Subprocess** | A program started by another program; its exit code comes back as `returncode` |
| **Job contract** | A job's inputs (variables) and outputs (exit code, reports, last line), written down |
| **Policy (for states)** | The written list of states that fail a job |

## Summary

- In CI, nobody watches: the **exit code** is the job's verdict, and the **report** is the evidence.
- The chain job **fails on FAILED, ERROR and WAITING**, and **passes on DONE and WAITING_FOR_PO**.
- With **saved replies**, the pipeline checks the plumbing the same way every time, for free.
- **`.gitlab-ci.yml` is code**: reviewed, versioned, changed with what it checks.
- **`artifacts: when: always`** keeps the report when it matters most; people still review and decide.
- Run the job **as the pipeline does** and read all three outputs: exit code, last line and report; the report must exist even when the job fails.
- Write down the job's **contract** and its **state policy**; both are decisions the team reviews.

## Additional Resources

- [GitLab: CI/CD YAML syntax reference](https://docs.gitlab.com/ci/yaml/): `stages`, `variables`, `script` and `artifacts`.
- [Python documentation: sys.exit](https://docs.python.org/3/library/sys.html#sys.exit): how a script sets its exit code.
- [Python documentation: subprocess.run](https://docs.python.org/3/library/subprocess.html#subprocess.run): running another program and reading its exit code.
