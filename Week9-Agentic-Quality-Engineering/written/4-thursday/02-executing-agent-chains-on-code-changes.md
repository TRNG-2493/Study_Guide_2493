# Executing Agent Chains on Code Changes

> **Goes with:** Lecture 07 (*Running Agents in the Pipeline*), Topic 2, handout `07-running-agents-in-the-pipeline.md`. **Folder:** `week09/07-running-agents-in-the-pipeline/`. **Files:** `ci_chain.py`, `.gitlab-ci.yml` (built in the lecture); `ci_local.py` (starter); `scope_table_extra.py` and the `scope_only_extra.yml` it writes (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** the two decisions a pipeline makes from a change: whether the chain runs, and for which stories.
- **Predict** what `rules: changes` and `stories_for` do for a given list of changed files.
- **Explain** why a change to an agent file re-checks every story.
- **Recognise** the two ways to get scope wrong, and why one is far worse.
- **Describe** the safety nets that catch what scoping misses.

## Why This Matters

Lecture 07's first pipeline runs the whole chain on every push. With five stories and saved replies, that takes seconds. Now picture the real backlog: two hundred stories, and Lecture 08's API key, so every story means real AI calls. Someone fixes a typo in the README and the pipeline spends twenty minutes and real money re-checking two hundred stories that the change couldn't possibly affect.

The opposite mistake is worse. A team narrows the pipeline to "only the changed story", someone edits `prioritiser.md`, and the pipeline checks no stories at all, because no story file changed. The new instructions reach every story untested. Running on changes is about getting this right: as little as possible, and never less than needed.

## The Concept

### 1. Two decisions

Every pipeline makes two separate decisions from the list of changed files:

| Changed file | Run the chain job? | Which stories? |
|---|---|---|
| `README.md` only | No (skipped) | — |
| `stories/US-312.json` | Yes | US-312 only |
| `prioritiser.md` or another agent file | Yes | **All** stories |

GitLab makes the first decision with **`rules: changes`** in `.gitlab-ci.yml`. Your code makes the second, in `stories_for` inside `ci_chain.py`. They're different tools for different questions: GitLab can skip a job, but it can't tell a script which stories to check.

**Analogy: a building inspector.** If you repaint a bedroom, nobody inspects the house. If you rewire one room, the inspector checks that room. If you replace the main fuse box, every room gets checked, because every room depends on it. Agent files are the fuse box.

### 2. The second decision, as code

```python
# Files that change how the agents behave: if one of these changes, check every story again
AGENT_FILES = ["instructions_v1.1.md", "examples.txt", "input_template.txt", "prioritiser.md",
               "agents.py", "chain.py", "check_reply.py"]


def stories_for(changed_files):
    """Which story files must the chain check, for this list of changed files?"""
    if any(f in AGENT_FILES for f in changed_files):
        return sorted(glob.glob("stories/*.json"))
    return sorted(f for f in changed_files if f.startswith("stories/") and f.endswith(".json"))
```

Read it as the table above. If **any** changed file is an agent file, every story is returned. Otherwise only the changed files that are stories. `sorted` makes the order the same on every run, so two reports are easy to compare.

### 3. Why an agent change re-checks every story

A story file belongs to one story. An agent file belongs to all of them. New designer instructions, a new few-shot example in `examples.txt`, a changed rule in `check_reply.py`: any of them can change the answer, or the verdict on the answer, for any story. There's no way to know which stories are affected without running them.

That's also why the list includes code (`agents.py`, `chain.py`, `check_reply.py`), not just prompts. A bug in a gate changes results as surely as a new instruction does.

### 4. Where the list of changed files comes from

In GitLab, the job asks Git:

```yaml
  script:
    - export CHANGED_FILES="$(git diff --name-only origin/main...HEAD 2>/dev/null)"
    - python ci_chain.py
```

`git diff --name-only origin/main...HEAD` lists every file this branch changed compared with where it left `main`. The three dots matter: they compare against the point where the branch started, so changes other people merged to `main` meanwhile don't count as yours. And it covers **all** the branch's commits, not just the last push. If your first push changed US-205 and your second changed US-312, both are checked every time, which is right, because both will be merged.

`2>/dev/null` hides Git's error message when it can't tell (for example on a project's first pipeline). Then `CHANGED_FILES` is empty, and `ci_chain.py` falls back to every story:

```python
changed = os.environ.get("CHANGED_FILES")
paths = stories_for(changed.split()) if changed else sorted(glob.glob("stories/*.json"))
```

### 5. When in doubt, check everything

Narrowing can go wrong in two ways, and they aren't equally bad:

- **Running too much.** A story is checked that the change couldn't affect. Cost: some time, maybe some money. Everyone can see it happening.
- **Running too little.** A story the change **did** affect is skipped. Cost: a broken change merged with a green pipeline. Nobody sees it happening.

So every unclear case widens: no list of changed files means every story; any agent file means every story. When you're unsure whether a new file belongs in `AGENT_FILES`, add it.

### 6. The map lives in two places

The dependency knowledge is written twice: in the job's `rules: changes` list and in `AGENT_FILES`. They must agree, and nothing checks that they do. A few cases from the course folder, tested with `ci_local.py`:

| Changed file | Result | Right? |
|---|---|---|
| `tests/test_api.py` | `agent-chain skipped` | Yes: the chain doesn't read it |
| `analyst.md` | `agent-chain skipped` | Open question: `chain.py` never uses the analyst, so skipping is safe for this job. But then no job checks the analyst at all |
| `retry.py` | `agent-chain skipped` | No: every AI call goes through it |
| `stories_v2/US-205.json` | `agent-chain skipped` | Yes: Lecture 03's `requirements.py` writes it; `chain.py` never reads it |

The handout's Your Turn asks you to fix the `retry.py` gap, and to decide about `analyst.md`. Adding it means more cover, but also more runs (and, in API mode, more cost), plus a job that actually uses it. The general lesson: **when you add a file the agents depend on, update both lists in the same change**, and say so in the review.

### 7. Practising scope locally

`ci_local.py` can't see a real Git push, and it skips the `export` line. You tell it what "changed" with the same variable:

```powershell
$env:CHANGED_FILES = "stories/US-312.json"
```

```text
US-312 | DONE | 2 test cases prioritised
The chain job passes (1 checked)
```

With `README.md`, the summary says `agent-chain skipped`. With `examples.txt`, all five stories are checked. Remember to `Remove-Item Env:CHANGED_FILES` afterwards, or every later run is scoped too.

### 8. Edge cases

Scope rules meet odd changes sooner or later:

- **A deleted story.** `git diff` lists deleted files too. `stories_for` returns the path, and opening it crashes `ci_chain.py` with `FileNotFoundError`. The job fails for the wrong reason. The handout's fix is `os.path.exists`.
- **Backslashes.** On Windows you might type `stories\US-312.json`. Locally the job still runs, but the path doesn't start with `stories/`, so it ends `The chain job passes (0 checked)`: a green job that checked nothing. Git always prints forward slashes; only hand-typed lists have this problem.
- **A job that checks nothing.** The backslash case shows a wider risk: `ci_chain.py` passes with `(0 checked)`. Whenever the job runs, ask whether zero stories can ever be the right answer.

### 9. The safety net: run everything regularly

Dependency lists go stale. Files are added, code moves, an agent starts reading a new file. The reliable defence is to **run everything regularly**, whatever changed:

- **On `main` after every merge**, with no scoping.
- **On a schedule**, for example nightly. GitLab can run scheduled pipelines.
- **Before a release.**

If a full run fails on something a scoped run passed, the scope rules missed a dependency. Treat that as a bug in the pipeline, and fix the lists.

### 10. A change Git can't see

Some changes touch no file at all. A model upgrade, for instance: in Lecture 08's API mode, if the provider's model changes, every story's answer can change, but `git diff` shows nothing and the chain job is skipped. Treat a model change like an agent-file change: plan a full run, and read the new replies. A change that Git can't see is still a change.

With live AI calls, scope also limits the **blast radius**. If new instructions produce bad replies, a scoped run produces bad replies for one story, not two hundred, and reviewers have less to read.

**An illustrative scenario** (invented for this course): a team added a helper file that formatted every story before it reached the designer. They didn't add it to their agent list. Three weeks later, a change to the helper broke the dates in every story, and every pipeline stayed green, because the helper wasn't on anyone's list. The nightly full run found it the same evening it was finally switched on.

### 11. Worked example: the scope table, end to end

The handout's Step 1 asked you to decide the scope of five changes by hand. This lesson-only script asks the **real** pipeline the same question for nine changes, then checks which Python files the job actually depends on:

```python
# scope_table_extra.py - for each pretend change: does the chain job run, and how many stories does it check?
import os
import re
import subprocess
import sys

import yaml

# A pipeline file with only the agent-chain job, so ci_local.py runs nothing else
with open(".gitlab-ci.yml", encoding="utf-8") as f:
    ci = yaml.safe_load(f)
only_agents = {"stages": ["agents"], "variables": ci["variables"], "agent-chain": ci["agent-chain"]}
with open("scope_only_extra.yml", "w", encoding="utf-8") as f:
    yaml.safe_dump(only_agents, f, sort_keys=False)

CHANGES = ["README.md", "stories/US-313.json", "examples.txt",
           "stories/US-205.json stories/US-312.json", "tests/test_api.py",
           "analyst.md", "retry.py", "stories\\US-312.json", "stories/US-399.json"]

print(f"{'pretend change':40} job        checked")
for change in CHANGES:
    env = dict(os.environ, CHANGED_FILES=change)
    env.pop("AI_OFFLINE", None)                     # ci_local.py sets it from the file's variables
    run = subprocess.run([sys.executable, "ci_local.py", "scope_only_extra.yml"],
                         env=env, capture_output=True, text=True)
    job = re.search(r"^agents\s+agent-chain\s+(.+)$", run.stdout, re.M).group(1)
    checked = re.search(r"\((\d+) checked\)", run.stdout)
    if checked:
        detail = checked.group(1)
    elif "FileNotFoundError" in run.stderr:
        detail = "crashed: FileNotFoundError"
    else:
        detail = "-"
    print(f"{change:40} {job:10} {detail}")

# Which of the project's own Python files does the chain job really import?
from modulefinder import ModuleFinder

finder = ModuleFinder()
finder.run_script("ci_chain.py")
local = sorted(os.path.basename(m.__file__) for m in finder.modules.values()
               if m.__file__ and os.path.dirname(os.path.abspath(m.__file__)) == os.path.abspath("."))
rules = ci["agent-chain"]["rules"][0]["changes"]      # the job's rules: changes list, read above
print(f"Python files ci_chain.py imports: {', '.join(local)}")
print(f"...of which not in the job's rules: {', '.join(f for f in local if f not in rules)}")
```

**What this code does:**

- It reads your `.gitlab-ci.yml` and writes `scope_only_extra.yml`: the same file with only the `agent-chain` job, so `ci_local.py` runs nothing else (the test jobs would just slow it down).
- For each pretend change, it runs `python ci_local.py scope_only_extra.yml` with `CHANGED_FILES` set, then reads the summary line (`passed`, `skipped` or `FAILED`) and the `(N checked)` count from the output.
- The last part uses Python's `modulefinder` to list every **project file** that `ci_chain.py` imports, directly or through other files, and compares the list with the job's `rules: changes`.

`python scope_table_extra.py` printed (on the course computer's Linux shell):

```text
pretend change                           job        checked
README.md                                skipped    -
stories/US-313.json                      passed     1
examples.txt                             passed     5
stories/US-205.json stories/US-312.json  passed     2
tests/test_api.py                        skipped    -
analyst.md                               skipped    -
retry.py                                 skipped    -
stories\US-312.json                      skipped    -
stories/US-399.json                      FAILED (exit 1) crashed: FileNotFoundError
Python files ci_chain.py imports: agents.py, ai.py, chain.py, check_reply.py, ci_chain.py, retry.py
...of which not in the job's rules: ai.py, ci_chain.py, retry.py
```

### 12. Reading the first five rows

The first five rows are the handout's Step 1, answered by the pipeline itself: README skipped; one story checks one; `examples.txt` checks all five; two stories check two; a test file is skipped. Your answers from Step 1 should match. If one didn't, this is the cheapest moment to find out why: before a real merge request depends on it.

Look at the `checked` column as well as the `job` column. "passed" alone hides the difference between checking five stories, checking one and checking none, and only the count shows which happened. When you review a merge request, the count is the quickest sanity check there is: a change to `examples.txt` should say 5, a change to one story should say 1, and a job that says 0 deserves a second look every time.

### 13. Reading the next two rows: files the map forgot

**`analyst.md` is skipped.** Is that a gap? Not for this job. `ci_chain.py` runs Monday's chain (designer and prioritiser); the analyst belongs to Lecture 03's `requirements.py`, which no job in this pipeline runs at all. So the real finding is different: **the requirements step isn't in CI**. A change to `analyst.md` is never checked by any pipeline. Whether it should be is a team decision, but now it's a visible one.

**`retry.py` is skipped**, and that one **is** a gap. The last two lines show why: `ci_chain.py` imports `chain.py`, which imports `retry.py` (Lecture 02's `ask_json`). Change `ATTEMPTS` or the re-ask in `retry.py`, and every story's result could change, yet the job wouldn't even run. That's the handout's Your Turn 2, found by code instead of by reading.

`modulefinder` also lists `ai.py` (where every answer comes from) and `ci_chain.py` itself. Both belong in the map for the same reason. What `modulefinder` **can't** see are the non-Python files that `agents.py` reads (`instructions_v1.1.md`, `examples.txt`, `prioritiser.md`, ...). Those are in the map already, added by hand. So the honest picture is: imports can be found by a tool, data files must be listed by a person, and both lists must be kept in step with the code.

### 14. Reading the last two rows: two edge cases from Section 8

**`stories\US-312.json` (a backslash) is skipped here.** `ci_local.py` compares paths with Python's `fnmatch`. On Linux and macOS, `\` is an ordinary character, so `stories\US-312.json` doesn't match `stories/**/*`, and the job doesn't run. On Windows, `fnmatch` treats `\` and `/` as the same and ignores upper and lower case, so the job **does** run, and `stories_for` then finds no path starting with `stories/`: `The chain job passes (0 checked)`, as Section 8 describes. (The Windows result isn't run in this session; it follows from how `fnmatch` works on Windows.)

Either way, a typo makes the job check nothing while looking fine. In real GitLab this can't happen, because `git diff` always prints paths with `/`. It's a hazard of the **practice** tool, and a reminder that a local stand-in can behave differently from the real thing (Section 7).

**`stories/US-399.json`** stands for a story that was deleted (or never existed): `git diff` lists deleted files too. The job runs, tries to open the file and crashes with `FileNotFoundError`, so it fails for a reason that has nothing to do with quality. The fix from the handout's Your Turn 3 is one condition in `stories_for`: keep only paths that still exist. Whether to also **report** deleted stories ("US-399 was removed in this change") is worth discussing: a removed story usually means removed tests, which a reviewer should notice.

### 15. Keeping the map honest

The scope logic is a small piece of code with a big effect: it decides what gets checked. Three habits keep it honest:

1. **Test it like code.** The table above is a test of the map. Keep it (or a pytest version of it) and run it whenever `.gitlab-ci.yml` or `AGENT_FILES` changes.
2. **Generate what you can.** The Python imports can be found by `modulefinder`, as above. Only the data files need a hand-written list.
3. **Fall back to everything.** When the list of changes is missing or strange (empty, a path that doesn't exist, a backslash), checking everything costs a few minutes; checking nothing can cost a release.
4. **Say what you decided.** Today `ci_chain.py` prints its scope only at the end, as `(N checked)`. A first line such as `Checking 5 stories, because examples.txt (an agent file) changed` or `Checking 1 story: stories/US-313.json` would let anyone reading the log see the decision **and** its reason before the results. When a scope is wrong, that one line is where a reviewer would notice it. It costs one `print`, and it turns a silent rule into a visible one.

### 16. Common mistakes and how to spot them

- **Only story files in scope.** Symptom: an agent change checks nothing. Fix: agent files mean every story.
- **The two lists disagree.** Symptom: the job runs but checks no story, or never runs. Fix: update `rules` and `AGENT_FILES` together.
- **Empty list read as "nothing changed".** Symptom: the first pipeline checks nothing. Fix: no list means every story.
- **No full runs.** Symptom: a missed dependency is never found. Fix: full runs on `main` and on a schedule.
- **`CHANGED_FILES` left set.** Symptom: local runs check only one story. Fix: remove it after practising.
- **A code dependency missing from the map.** Symptom: a change to `retry.py` merges without the chain running. Fix: list every imported project file, found with a tool such as `modulefinder`.
- **Trusting the practice tool on edge cases.** Symptom: a path behaves differently on Windows and Linux. Fix: remember GitLab's paths always use `/`; test the map the way the real pipeline will see it.

## Practice Exercises

All exercises use your `07-running-agents-in-the-pipeline` folder after Topic 2. Remove `CHANGED_FILES` afterwards. Back up any file you change and restore it afterwards.

**Exercise 1: Predict the scope (easy, ✍️).** For each change, write whether the chain job runs and which stories it checks: (a) `prioritiser.md`; (b) `stories/US-311.json stories/README.md`; (c) `api_planner.md`; (d) `check_reply.py tests/test_api.py`. Then check each with `ci_local.py`.

**Exercise 2: Find the gaps (easy, ✍️).** List every `.md` and `.py` file in the folder. For each, decide: should a change to it re-check every story, some stories, or none? Compare your list with `AGENT_FILES`. Which files did you add?

**Exercise 3: A deleted story (medium).** Set `CHANGED_FILES` to `stories/US-999.json` and run `python ci_chain.py` in offline mode. Read the error. Add an `os.path.exists` check so deleted stories are skipped, and run it again. Restore `ci_chain.py` (or keep your fix if your instructor agrees).

**Exercise 4: Keep the two lists in step (medium).** Add `retry.py` to both `AGENT_FILES` and the job's `rules: changes`. Run `ci_local.py` with `CHANGED_FILES` set to `retry.py`. How many stories are checked now? What would happen if you had updated only one of the two lists?

**Exercise 5: Ask for a scope rule (harder, 🤖 Claude).** Show Claude `ci_chain.py` and `.gitlab-ci.yml` and ask it to rewrite them so the agent file list is written only **once**. Review its answer: does it still skip the job for `README.md`? Does it still check every story for `examples.txt`? Test both before trusting it.

**Exercise 6: Close the gap (easy).** Add `retry.py` and `ai.py` to `AGENT_FILES` in `ci_chain.py` and to the job's `rules: changes` in `.gitlab-ci.yml`. Run `python scope_table_extra.py` again. Which rows change? Does the last line now list only `ci_chain.py`?

**Exercise 7: Handle a deleted story (medium).** Make `stories_for` skip paths that no longer exist (the handout's Your Turn 3), and print one line for each skipped path, such as `US-399: deleted in this change, not checked`. Run the scope table. What does the US-399 row show now?

**Exercise 8: A pytest version (medium).** Write `test_scope_extra.py`, with one parametrized test per row of the scope table: each case gives `CHANGED_FILES` and the expected job result and story count. Which cases would you mark as `xfail` until the gaps are fixed?

**Exercise 9: Should the requirements step be in CI? (✍️).** Write two sentences for and two against adding a job that runs `requirements.py` when `analyst.md`, `enhancer.md` or `po_answers.json` changes. What would it need from the PO before it could pass?

## Knowledge Check

1. What does `rules: changes` decide, and what does `stories_for` decide?
2. Why does a change to `examples.txt` re-check every story?
3. Why does `ci_chain.py` check every story when `CHANGED_FILES` is empty?
4. Which is worse, running too much or too little, and why?
5. What does the `analyst.md` row show about the two lists?
6. Name a change `git diff` can't see, and how a team should handle it.
7. Why is `analyst.md` being skipped not a gap in the chain job, and what is the real finding?
8. Why is `retry.py` being skipped a real gap?
9. What can `modulefinder` find, and what can't it?
10. Why does `stories\US-312.json` behave differently on Windows and Linux in `ci_local.py`, and why can't it happen in GitLab?
11. What happens when a change deletes a story, and how should `stories_for` handle it?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. `rules: changes` decides whether the chain job runs at all; `stories_for` decides which stories it checks.
2. It's an agent file: the examples shape the answer for any story, so any story could change.
3. Without a list, the pipeline can't know what changed; checking everything is the safe default.
4. Too little: a broken change can merge with a green pipeline, and nobody notices. Too much only costs time or money, and is visible.
5. It's an agent's instructions, but it's in neither list, so a change to it skips the chain job. That's safe for `chain.py`, which never uses the analyst, but no job checks the analyst at all. Whether to add one is a design choice: more cover against more runs and cost.
6. A model upgrade (or any change outside the repository). Treat it like an agent change: a full run, and someone reads the new replies.
7. The analyst belongs to Lecture 03's `requirements.py`, which the chain job doesn't run. The real finding is that no job in this pipeline checks the requirements step at all.
8. `chain.py` imports `retry.py`, so a change to it can change every story's result, but the job's rules don't list it, so the job wouldn't run.
9. The project's Python files a script imports, directly or indirectly. It can't see data files read at run time, such as the instruction files `agents.py` loads.
10. `ci_local.py` uses `fnmatch`, which treats `\` as a path separator only on Windows. GitLab gets the list from `git diff`, which always uses `/`.
11. The job tries to open it and crashes with `FileNotFoundError`. `stories_for` should skip paths that no longer exist, and ideally report them.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Scope** | Which jobs, and which stories, a pipeline checks for one change |
| **`rules: changes`** | GitLab runs a job only if the change touched certain files |
| **`CHANGED_FILES`** | Our variable listing the changed files |
| **`stories_for`** | Turns the changed files into the story files to check |
| **Agent file** | A file that changes how the agents behave, for every story |
| **Full run** | A pipeline with no scoping, on `main` or on a schedule |
| **`modulefinder`** | A Python module that lists every module a script imports, directly or indirectly |
| **Scope map** | The two lists (`rules: changes` and `AGENT_FILES`) that decide what a change re-checks |
| **Practice stand-in** | A local tool (`ci_local.py`) that imitates GitLab; useful, but not identical on every system |

## Summary

- A change leads to **two decisions**: whether the chain runs (`rules: changes`) and which stories it checks (`stories_for`).
- **Agent files re-check every story**; a story file re-checks only that story.
- **When in doubt, check everything**: running too little is the dangerous mistake.
- The file lists live in **two places**; keep them in step, and expect gaps.
- **Full runs** on `main` and on a schedule catch what scoping misses, including changes Git can't see.
- Ask the **real pipeline** for the scope of each change, and find code dependencies with a tool: `retry.py` and `ai.py` were missing from the map.
- Edge cases (a deleted story, a backslash) make a job crash or check nothing; **fall back to checking everything**.

## Additional Resources

- [GitLab: `rules:changes`](https://docs.gitlab.com/ci/yaml/#ruleschanges): when a job runs, based on changed files.
- [Git documentation: git diff](https://git-scm.com/docs/git-diff): `--name-only` and the `A...B` form.
- [Python documentation: modulefinder](https://docs.python.org/3/library/modulefinder.html): finding the modules a script uses.
- [Python documentation: fnmatch](https://docs.python.org/3/library/fnmatch.html): file-name patterns, and why they depend on the operating system.
