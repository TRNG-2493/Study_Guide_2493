# Building Validation Scripts

> **Goes with:** Lecture 10, *Run and Improve the Agent*, Topic 2 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Read** `run_agent.py` and find its five numbered parts.
- **Explain** how it reuses `build_prompts` and `check_reply` instead of repeating them.
- **Interpret** the results table: WAITING, PASS and FAIL.
- **Run** the agent for one version or compare several in one command.
- **Predict** what the runner shows when files are missing, misnamed or in the wrong folder.

## Why This Matters

In Topic 1 you checked three replies by editing two file names in `check_reply.py` and running it three times. With thirty stories that's thirty edits, and thirty chances to check the wrong reply against the wrong story. Worse, the results live only in your terminal.

A **validation script** runs **every** check for **every** story in one command, and **saves** the results. You don't write this one: `run_agent.py` is provided. Your job is to read it, run it, and understand it well enough to trust it, which is what testers do with most of the tools they use.

## The Concept

### 1. The five parts

| # | Who | What |
|---|---|---|
| 1 | 🐍 Code | Build a prompt for every story (`build_prompts`) |
| 2 | 🤖 **You** | Paste each prompt into your AI tool and save the reply |
| 3 | 🐍 Code | Check every saved reply (`check_reply`) |
| 4 | 🐍 Code | Write the results table to `results_v1.md` |
| 5 | 🐍 Code | Compare versions, if you give more than one |

Each number appears as a comment in the code. Part 2 is the only one done by a person; Section 4 shows how the code handles that.

**Analogy: a test-run sheet in a lab.** Every sample gets a row. Samples not yet received are marked "awaiting", the ones tested get a result, and the whole sheet is filed, so next month's results can be compared with this month's.

### 2. Reuse, don't repeat

```python
from build_prompts import build_prompts
from check_reply import check_reply
```

The runner has **no** checking rules of its own. It calls your two Lecture 09 functions. Add `"seamlessly"` to `VAGUE_WORDS` in `check_reply.py` and the next `python run_agent.py v1` uses it; `run_agent.py` doesn't change.

This is why both files end with `if __name__ == "__main__":`. When the runner imports them, their bottom blocks **don't** run. Remove that line from `check_reply.py` and every run of the runner prints a stray `FAIL` and US-205's problems before anything else.

### 3. The main loop

```python
def run(version):
    build_prompts(version)                                   # 1. code builds every prompt
    os.makedirs(f"replies/{version}", exist_ok=True)
    rows = []
    for path in sorted(glob.glob("stories/*.json")):
        with open(path, encoding="utf-8") as f:
            story = json.load(f)
        sid = story["story_id"]
        reply_path = f"replies/{version}/{sid}.txt"
        if not os.path.exists(reply_path):                   # 2. YOU run the prompt in your AI tool
            rows.append((sid, "WAITING", f"paste prompts/{version}/{sid}.txt into your AI tool, "
                                         f"save the reply as {reply_path}"))
            continue
        with open(reply_path, encoding="utf-8") as f:
            problems = check_reply(story, f.read())          # 3. code checks the reply
        rows.append((sid, "FAIL" if problems else "PASS", "; ".join(problems) or "-"))
```

For each story, one of three things happens:

| State | When | Details column |
|---|---|---|
| **WAITING** | No file at `replies/<version>/<story>.txt` | Exactly what to paste and where to save it |
| **PASS** | `check_reply` returned an empty list | `-` |
| **FAIL** | `check_reply` returned problems | The problems, joined with `; ` |

Every story is in exactly one state, so the table is also a to-do list.

### 4. How the manual step fits in

The runner can't talk to your AI tool, so it does the next best thing: it notices which replies are missing and tells you what to do. `if not os.path.exists(reply_path):` is that check. Rename `replies/v1/US-312.txt` to `US-312.bak` and the row becomes:

```text
| US-312 | WAITING | paste prompts/v1/US-312.txt into your AI tool, save the reply as replies/v1/US-312.txt |
```

Rename it back and run again: it's FAIL with R5, as before. The runner never guesses; no reply means no result.

### 5. Saving the results

```python
    lines = [f"# Results {version}", "", "| Story | Result | Details |", "|---|---|---|"]
    lines += [f"| {sid} | {result} | {details} |" for sid, result, details in rows]
    with open(f"results_{version}.md", "w", encoding="utf-8") as f:   # 4. code records the results
        f.write("\n".join(lines) + "\n")
```

The table is printed **and** saved as `results_v1.md`, a Markdown file you can preview, share or compare later. With the sample replies:

```text
# Results v1

| Story | Result | Details |
|---|---|---|
| US-205 | FAIL | R3: 6 test cases, maximum is 5; R4: AC4 has no test case and no open question |
| US-311 | PASS | - |
| US-312 | FAIL | R5: TC-312-02 has a vague expected result |
```

The same results you got story by story in Topic 1, in one command.

### 6. Comparing versions

```python
if __name__ == "__main__":
    versions = sys.argv[1:] or ["v1"]
    summary = {}
    for version in versions:
        rows = run(version)
        summary[version] = sum(1 for row in rows if row[1] == "PASS")
        print()
    if len(versions) > 1:                                    # 5. code compares versions
        for version, passed in summary.items():
            print(f"{version}: {passed} PASS")
```

`sys.argv[1:]` is the list of words you type after the file name. `python run_agent.py` alone means `["v1"]`; `python run_agent.py v1 v1.1` runs both and ends with a count of PASS rows for each. WAITING doesn't count as PASS, so an unfinished version can never look better than it is.

The count is the **script's** view only. In Topic 4 you'll see v1 score "2 PASS" when only one of those replies was really acceptable.

### 7. Running it every time rebuilds the prompts

Part 1 runs on every call, so `prompts/v1/` is rebuilt from `instructions_v1.md` each time. That's harmless while v1 is frozen. It's one more reason never to edit a version you've run: the prompts would quietly change under replies that were made from the old ones.

**An illustrative scenario** (invented for this course): a team's runner had its own copy of the vague-word list, separate from the checker. Someone added a word to the checker; the runner never saw it. For a month the two tools disagreed about the same replies, and every disagreement had to be investigated by hand. One function, imported everywhere, would have kept them identical.

### 8. Common mistakes and how to spot them

- **`ModuleNotFoundError: No module named 'build_prompts'`.** The terminal isn't in `agent`, or a file name is wrong.
- **Every story WAITING.** Replies saved in `replies/` instead of `replies/v1/`. Move them.
- **A stray PASS/FAIL before the table.** `if __name__ == "__main__":` missing in `check_reply.py`.
- **`FileNotFoundError: instructions_v1b.md`.** A version on the command line with no instructions file. Create the file first.
- **Reading the PASS count as quality.** It's the script's layer only; add the human review.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 2. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat. Back up any file you change and restore it afterwards.

**Exercise 1: Find the five parts (easy, ✍️).** Match each `# 1.` to `# 5.` comment in `run_agent.py` to the table in Section 1. Which line decides WAITING?

**Exercise 2: Make it wait (easy, ✍️).** Rename `replies/v1/US-312.txt` to `.bak`, run `python run_agent.py v1`, then rename it back. Write down the row. Before running again, open `results_v1.md`: which run does it show, and why?

**Exercise 3: One fix, everywhere (medium, ✍️).** Add `"seamlessly"` to `VAGUE_WORDS` and rerun. Did you change `run_agent.py`? Explain why not, using Section 2.

**Exercise 4: Break the import (medium, ✍️).** In a copy of `check_reply.py`, replace `if __name__ == "__main__":` with `if True:`. Run the runner and describe what changes. Restore the file.

**Exercise 5: Explain the runner (medium, 🤖).** Paste `run_agent.py` and ask: *"Explain what this script does, step by step, for a beginner. Which line would change if the script sent prompts to an AI service automatically?"* Does it point at part 2?

## Knowledge Check

1. What are the five parts of `run_agent.py`, and which one is done by a person?
2. Why does the runner have no checking rules of its own?
3. What do WAITING, PASS and FAIL mean?
4. Where are the results saved, and why save them?
5. What does `python run_agent.py v1 v1.1` print at the end?
6. Why does `if __name__ == "__main__":` matter for the runner?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Build prompts, run them in the AI tool (you), check replies, write the results table, compare versions.
2. It calls `check_reply`, so a rule fixed once is used by every run.
3. No reply saved yet / passed the checker / broke at least one rule.
4. In `results_<version>.md`, so they can be compared later and shared.
5. Both results tables, then one line per version with its number of PASS rows.
6. Without it, importing `build_prompts` or `check_reply` would run their bottom blocks too.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Validation script / runner** | Code that runs all checks for all stories and records the results |
| **WAITING / PASS / FAIL** | No reply yet / passed the checker / broke at least one rule |
| **`results_v1.md`** | The saved results table for v1 |
| **`import`** | Using a function from another Python file |
| **`sys.argv`** | The words typed after the script name on the command line |

## Summary

- `run_agent.py` runs the **whole backlog** with one command and saves the results.
- It **reuses** `build_prompts` and `check_reply`; rules live in one place.
- **WAITING** says exactly what to do in the AI tool; PASS and FAIL come from the checker.
- `python run_agent.py v1 v1.1` **compares** versions by PASS count.
- The count is the **script's** layer only; the human review still decides.

## Additional Resources

- [Python tutorial: Modules](https://docs.python.org/3/tutorial/modules.html): `import` and `if __name__ == "__main__":`.
- [Python documentation: sys.argv](https://docs.python.org/3/library/sys.html#sys.argv): reading command-line arguments.
