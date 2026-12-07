# Error Handling

> **Goes with:** Lecture 02 (*Making Chains Reliable*), Topic 1, handout `02-making-chains-reliable.md`. **Folder:** `week09/02-making-chains-reliable/`. **Files:** `chain.py` (changed in the lecture); `ai.py`, `saved_replies_trouble/` (starter); `error_paths_extra.py`, `saved_replies_mine/` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Tell** a FAILED story (a bad answer) apart from an ERROR story (getting the answer went wrong).
- **Explain** what an exception is, and which ones an agent chain should expect.
- **Explain** why one story's problem must never stop the others.
- **Argue** why real bugs should still crash, and why catching every exception is an anti-pattern.
- **Describe** what a useful error record contains.

## Why This Matters

In Lecture 01 every answer arrived and could be read. Real AI calls aren't like that. A call times out. You hit your Claude plan's usage limit half-way through a sprint export. A reply is cut off in the middle of the JSON. In class, one cut-off reply for US-205 crashed the whole run, and **no story got a result line**, not even the healthy ones.

Imagine that on Thursday, inside a CI pipeline, at 2 a.m. One bad reply, no results, and a red build that tells nobody what went wrong. Error handling is what turns "it crashed" into "four stories are DONE, one is ERROR, and here's why".

## The Concept

### 1. What error handling is

**Error handling** decides what a program does when something goes wrong. Good error handling in a chain has three goals:

1. **Every story ends with exactly one line** saying what happened.
2. **One story's problem never stops the others.**
3. **Real bugs still stop the run, loudly.**

**Analogy: a restaurant kitchen.** If one dish is burnt, the chef remakes or cancels **that** order and tells the waiter; the kitchen doesn't close. But if the gas supply fails, every dish will fail the same way: you stop cooking and fix the gas.

### 2. A bad answer is not an error

Two kinds of problem look alike but aren't:

| | FAILED | ERROR |
|---|---|---|
| What happened | An agent answered, and a gate found the answer broke a rule | Something went wrong **getting** an answer |
| Example | The designer invented AC3 | The call timed out; the reply was cut off |
| Who acts | Whoever maintains that agent's instructions | Whoever runs the chain: try later, check the setup |
| Does retrying help? | No: the instructions need fixing | Often yes (lesson 06) |

So the chain now has **four** final states: DONE, WAITING_FOR_PO, FAILED and ERROR. Each sends a different person to work.

### 3. A quick reminder: exceptions

When Python hits a problem it can't handle, it **raises an exception**: an object that says what went wrong. If nothing catches it, the program stops with a **traceback**. A `try` / `except` block catches the ones you expect:

```python
try:
    risky_thing()
except ValueError as err:
    print("couldn't read it:", err)
```

Exceptions have types, and the type tells you what kind of problem it is. Your chain expects exactly two:

| Exception | Raised by | Meaning |
|---|---|---|
| `RuntimeError` | `call_ai()` in `ai.py` | The AI call failed: timeout, usage limit, not signed in, Claude Code not found |
| `ValueError` | `read_json()` in `ai.py` | The reply had no readable JSON (`json.JSONDecodeError` is a kind of `ValueError`) |

### 4. Practice failures

Real failures happen when they want to, not when a lesson needs them. So the `02-making-chains-reliable` folder's `ai.py` can **pretend** to fail. With `$env:AI_OFFLINE = "trouble"`, it uses `saved_replies_trouble/` where it has a file:

| Story | Practice failure | Kind |
|---|---|---|
| US-205 | The prioritiser's reply is cut off half-way | Unreadable reply |
| US-312 | The designer's call times out, once | Temporary |
| US-313 | The designer's call hits the usage limit, every time | Lasting |

Planned failures turn error handling into something you can **test on demand**, with a known expected result. That's the same idea as a test double in Week 7: control the world around the code so you can check the code.

### 5. Catch at the right level: `run_story()`

Where should the `try` go? Not around one call deep inside `run_chain`, and not around the whole loop (then one story's error ends the loop). It goes around **one story**:

```python
def run_story(story):
    """Run the chain for one story. An expected failure becomes an ERROR state."""
    try:
        return run_chain(story)
    except RuntimeError as err:          # the AI call itself failed
        return "ERROR", f"AI call: {err}"
    except ValueError as err:            # the reply couldn't be read as JSON
        return "ERROR", f"unreadable reply: {err}"
```

The bottom of `chain.py` now calls `run_story(story)` for each file. Whatever happens inside one story, the loop gets back exactly one `(state, details)` pair and moves on. In practice mode, the run went from a traceback and **zero** lines to five lines: three ERROR (US-205, US-312, US-313), one WAITING_FOR_PO and one DONE. The two healthy stories finished, whatever happened to the others.

### 6. Let bugs crash

`run_story` catches **only** `RuntimeError` and `ValueError`. Why not everything?

Suppose someone renames `$title` to `$name` in `input_template.txt`. Now `designer_input()` raises a `KeyError` for **every** story. That's a **bug**: it isn't about one story's answer, and it won't go away by itself. You want it to stop the run with a traceback that points straight at the cause.

### 7. The anti-pattern: swallowing exceptions

The tempting shortcut is:

```python
    except Exception:
        return "ERROR", "something went wrong"
```

Now the template bug becomes five tidy ERROR lines that say nothing. Someone retries the run later ("probably a timeout"), gets five ERRORs again, and loses an afternoon. **Catching an exception you didn't expect doesn't handle it; it hides it.** Catch what you expect, by type, and let the rest crash.

### 8. Run-level problems

Some problems mean **no** story can succeed: you're not signed in to Claude Code, or a file every prompt needs (`instructions_v1.1.md`) is missing. Recording the same ERROR five times wastes time and usage. Two habits help:

- **Fail fast.** A quick check before the loop (is Claude Code installed? do the instruction files exist?) stops the run once, with one clear message.
- **Read the pattern.** If every story is ERROR with the same message, it's a run-level problem, not five story problems.

### 9. What a good error record contains

An ERROR line should answer the same three questions as any result (lesson 04): where, why, who acts next.

```text
US-313 | ERROR | AI call: Claude Code failed: You've reached your usage limit. It resets at 4pm.
```

- **Which story** (US-313), **which step** (`AI call`), and the **original message**, unchanged.
- **Never** in an error record: the full prompt (long, and may contain data you don't want in logs), API keys or personal data. Week 8's *Responsible Use* rules apply to logs too.

### 10. Error paths are test cases

Every `except` branch is a path through your code, and like lesson 04's routes, a path you've never seen run is untested. The practice failures exist so you can see each ERROR path work. Lesson 07 turns that into an automated test: *practice mode never stops the run.*

### 11. Worked example: every error path in one run

Sections 5 to 8 described four situations: expected failures, a bug, the catch-all anti-pattern and run-level problems. This lesson-only script shows each one, in practice mode, without editing a file. Run it in your `02-making-chains-reliable` folder after the lecture:

```python
# error_paths_extra.py - every error path of run_story, in practice mode, without editing a file
import glob
import json
import os
import shutil
from string import Template

import agents
import chain
from ai import call_ai

os.environ["AI_OFFLINE"] = "trouble"    # practice failures from saved_replies_trouble/


def stories():
    for path in sorted(glob.glob("stories/*.json")):
        with open(path, encoding="utf-8") as f:
            yield json.load(f)


# 1. The chain as it was after Topic 1: run_story, but no retries yet.
#    ask_json() takes the same inputs as call_ai(), so calling call_ai() directly removes retry.
print("1. run_story with no retries (Topic 1)")
chain.ask_json = call_ai
for story in stories():
    state, details = chain.run_story(story)
    print(f"   {story['story_id']} | {state} | {details}")

# 2. A bug: the template asks for $name, which designer_input() doesn't fill
os.environ["AI_OFFLINE"] = "1"
good_template = agents.TEMPLATE
agents.TEMPLATE = Template(good_template.template.replace("$title", "$name"))
print("2. A template bug, with run_story")
try:
    for story in stories():
        state, details = chain.run_story(story)
        print(f"   {story['story_id']} | {state} | {details}")
except KeyError as err:
    print(f"   the run stops: KeyError: {err}")


# 3. The same bug, with the anti-pattern that catches everything
def run_story_catch_all(story):
    try:
        return chain.run_chain(story)
    except Exception:
        return "ERROR", "something went wrong"


print("3. The same bug, with except Exception")
for story in stories():
    state, details = run_story_catch_all(story)
    print(f"   {story['story_id']} | {state} | {details}")
agents.TEMPLATE = good_template


# 4. An answer that is valid JSON but has no "priorities": an agent problem, or a bug?
def no_priorities(agent, instructions, user_input, case_id):
    if agent == "prioritiser":
        return '{"answer": "all high"}'
    return call_ai(agent, instructions, user_input, case_id)


print("4. The prioritiser answers valid JSON without a priorities field")
chain.ask_json = no_priorities
try:
    print("   ", chain.run_story(next(stories())))
except KeyError as err:
    print(f"   the run stops: KeyError: {err}")
chain.ask_json = call_ai


# 5. Fail fast: check what every story needs, once, before the loop
def preflight():
    problems = []
    for name in ["instructions_v1.1.md", "examples.txt", "input_template.txt", "prioritiser.md"]:
        if not os.path.exists(name):
            problems.append(f"{name} is missing")
    if not glob.glob("stories/*.json"):
        problems.append("stories/ has no story files: run ingest.py first")
    if not os.environ.get("AI_OFFLINE") and shutil.which("claude") is None:
        problems.append("Claude Code not found: install it, or turn on offline mode")
    return problems


print("5. Pre-flight check")
print(f"   offline mode:  {preflight() or 'ready'}")
del os.environ["AI_OFFLINE"]
os.environ["AI_CLAUDE_CODE"] = "1"
print(f"   Claude Code mode: {preflight() or 'ready'}")
os.environ["PATH"] = ""                 # pretend Claude Code isn't installed
print(f"   Claude Code mode, no claude on PATH: {preflight() or 'ready'}")
```

**What this code does:**

- **Part 1** puts the chain back to how it was after Topic 1. Your finished `chain.py` calls `ask_json` (Topic 2's retries); `ask_json` and `call_ai` take the same four inputs, so `chain.ask_json = call_ai` removes the retries for this script only.
- **Part 2** puts a typo into the template, in memory: `$title` becomes `$name`, which `designer_input()` doesn't fill. That's the handout's Your Turn 2 without editing `input_template.txt`.
- **Part 3** runs the same bug through `run_story_catch_all`, a copy of `run_story` with the anti-pattern from Section 7.
- **Part 4** makes the prioritiser answer valid JSON that has no `priorities` field (Section 14).
- **Part 5** is a pre-flight check (Section 13).

`python error_paths_extra.py` prints:

```text
1. run_story with no retries (Topic 1)
   US-205 | ERROR | unreadable reply: Expecting ',' delimiter: line 3 column 85 (char 209)
   US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
   US-312 | ERROR | AI call: Claude Code failed: the request timed out after 300 seconds
   US-313 | ERROR | AI call: Claude Code failed: You've reached your usage limit. It resets at 4pm.
   US-315 | DONE | 2 test cases prioritised
2. A template bug, with run_story
   the run stops: KeyError: 'name'
3. The same bug, with except Exception
   US-205 | ERROR | something went wrong
   US-311 | ERROR | something went wrong
   US-312 | ERROR | something went wrong
   US-313 | ERROR | something went wrong
   US-315 | ERROR | something went wrong
4. The prioritiser answers valid JSON without a priorities field
   the run stops: KeyError: 'priorities'
5. Pre-flight check
   offline mode:  ready
   Claude Code mode: ready
   Claude Code mode, no claude on PATH: ['Claude Code not found: install it, or turn on offline mode']
```

### 12. Reading parts 1 to 3: handled, crashed, hidden

**Part 1** is exactly the handout's Topic 1 checkpoint: five stories, five lines. Look at each detail:

- `unreadable reply: Expecting ',' delimiter: line 3 column 85 (char 209)` is `json.loads`' own message. The practice reply for US-205's prioritiser is cut off in the middle of a sentence, so the JSON never closes. Line 3, column 85 is where the parser gave up. Keeping the original message means someone can open `saved_replies_trouble/prioritiser/US-205.txt` and find the exact spot.
- Why is that a `ValueError` and not a `RuntimeError`? The **call** worked: an answer came back. The answer just couldn't be **read**. Different problem, different exception, different fix (lesson 06 re-asks).
- US-312 and US-313 are both `AI call:` errors, but one is temporary and one is lasting. Error handling alone can't tell them apart, which is why lesson 06 exists.

**Parts 2 and 3** are the same bug, handled two ways:

| | `run_story` (catches two types) | `run_story_catch_all` |
|---|---|---|
| What you see | `KeyError: 'name'` and the run stops (with a full traceback in a normal run) | Five lines of `ERROR | something went wrong` |
| What it points at | The missing template field, by name | Nothing |
| What a person does next | Opens `input_template.txt`, finds `$name` | Assumes a timeout, retries later, gets the same five lines |

Even US-311, which never reaches the prioritiser, becomes ERROR: every story starts with the designer, and the designer's input needs the template. Every story fails in the same place, which is the signature of a bug: **the same error for every story means the cause is shared, not per-story.** The catch-all hides the one clue (`'name'`) that would have solved it in a minute.

### 13. Reading part 5: fail fast, once

The pre-flight check looks at what **every** story needs, once, before the loop: the four instruction and template files, at least one story file, and, unless offline mode is on, the `claude` command.

On the machine used for this lesson, Claude Code was installed, so both offline and Claude Code mode were `ready`. With `PATH` emptied in memory (as on a laptop without Claude Code) the check gives **one** clear message instead of five identical ERROR lines. Your result for the middle line depends on your own computer: run it and see.

Where would it go? In the bottom block of `chain.py`, before the loop:

```python
if __name__ == "__main__":
    problems = preflight()
    if problems:
        raise SystemExit("Can't start: " + "; ".join(problems))
    ...
```

(Not run in this session: this is a sketch of where the call would go. `preflight()` lives in `error_paths_extra.py`, not in your `chain.py`.)

`SystemExit` with a message stops the program and prints the message without a traceback, because this isn't a bug: it's a setup problem with a known fix.

### 14. Reading part 4: when a valid answer has the wrong shape

The prioritiser's stand-in answered `{"answer": "all high"}`: perfectly valid JSON, so `read_json` is happy. Then `run_chain` reads `read_json(reply)["priorities"]`, and Python raises `KeyError: 'priorities'`. `run_story` doesn't catch `KeyError`, so **the whole run stops**, and the other stories never get a line.

Is that right? Apply the lesson's own test:

- **Is it the same for every story?** No. It's one answer from one agent. A real model could do it once and never again.
- **Whose problem is it?** The agent's: it broke its output contract. That's **FAILED** territory, the same as an invented AC.

So this is a gap in the gate, not a bug to crash on. Gate 2 checks the priorities **inside** the list but assumes the list exists. The clean fix is to check the shape first and return a problem, for example `"P0: the answer has no priorities list"`, so the story becomes FAILED and the run carries on. Lesson 03, Section 13 showed the tool for it: a schema check before the rules.

The general lesson: **"let bugs crash" applies to bugs in your code, not to bad answers from an agent.** A bad answer, however strange, should end as FAILED for that story. If a strange answer can crash the run, a gate is missing a check.

### 15. How practice failures work, and how to make your own

`ai.py` reads practice failures in `read_saved_reply()`. With `AI_OFFLINE` set to anything other than `1`, it looks in `saved_replies_<value>/` first, and falls back to `saved_replies/`. A practice file whose first line starts with:

- `!FAIL <message>` raises `RuntimeError(<message>)` **every** time (a lasting failure);
- `!FAIL_ONCE <message>` raises it the **first** time, then returns the rest of the file (a temporary failure).

So `AI_OFFLINE=trouble` uses `saved_replies_trouble/`, and you can make your **own** practice set without touching the starter's. Create `saved_replies_mine/designer/US-315.txt` containing one line:

```text
!FAIL Claude Code failed: not signed in (practice message)
```

Then set `$env:AI_OFFLINE = "mine"` and run `python chain.py`. With the finished Lecture 02 chain (retries included), it printed:

```text
US-205 | DONE | 4 test cases prioritised
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
US-312 | DONE | 2 test cases prioritised
US-313 | DONE | 2 test cases prioritised
  designer US-315: attempt 1 failed: Claude Code failed: not signed in (practice message)
  designer US-315: attempt 2 failed: Claude Code failed: not signed in (practice message)
  designer US-315: attempt 3 failed: Claude Code failed: not signed in (practice message)
US-315 | ERROR | AI call: Claude Code failed: not signed in (practice message)
```

Every other story fell back to `saved_replies/` and finished normally; US-315 failed three times (`!FAIL` is lasting) and became ERROR with your message. This is how you test an error path that the class set doesn't cover, and it's exactly how lesson 07's practice-mode test works.

### 16. Exceptions, states and owners in one table

| What went wrong | Raised as | Final state | Who acts |
|---|---|---|---|
| The call failed (timeout, usage limit, not signed in) | `RuntimeError` from `call_ai` | ERROR | Whoever runs the chain |
| The answer had no readable JSON | `ValueError` from `read_json` | ERROR (lesson 06 re-asks first) | Whoever runs the chain |
| The answer broke a rule | nothing: a gate returns problems | FAILED | The agent's maintainer |
| The answer is JSON with the wrong shape | `KeyError` today (Section 14) | Should be FAILED | The agent's maintainer |
| A typo in your code or template | `KeyError`, `NameError`, ... | None: the run stops | Whoever changed the code |
| Setup missing (no Claude Code, missing file) | Pre-flight problem | None: the run doesn't start | Whoever runs the chain |

Read the table by column: every row has exactly one owner, and only the first three rows are per-story states.

### 17. Common mistakes and how to spot them

- **`try` around the whole loop.** Symptom: the first error ends the run. Fix: one `try` per story (`run_story`).
- **`except Exception`.** Symptom: real bugs appear as vague ERROR lines. Fix: catch expected types only.
- **Hiding the message.** Symptom: "ERROR: failed" with no reason. Fix: include the original error text.
- **Treating FAILED as ERROR.** Symptom: rule-breaking answers retried endlessly. Fix: FAILED goes to the instructions' owner.
- **Logging secrets.** Symptom: prompts or keys in error records. Fix: record story, step and message only.
- **Letting a bad answer crash the run.** Symptom: a `KeyError` from a field the agent left out. Fix: the gate checks the answer's shape and returns a problem (Section 14).
- **Editing the starter's practice files.** Symptom: checkpoints stop matching. Fix: make your own `saved_replies_<name>/` folder (Section 15).

## Practice Exercises

All exercises use your `02-making-chains-reliable` folder. Restore any file you change.

**Exercise 1: Classify by hand (easy, ✍️).** For each problem, write FAILED or ERROR, and who acts next: (a) the designer's reply has 6 test cases for `max_cases` 3; (b) Claude Code isn't installed; (c) the prioritiser's reply ends half-way through the JSON; (d) the prioritiser gives a priority of `"urgent"`.

**Exercise 2: See the crash (easy).** In a **copy** of `chain.py`, change the bottom block back to `run_chain(story)`. With `$env:AI_OFFLINE = "trouble"`, run the copy. How many result lines do you get, and why? Which story caused it?

**Exercise 3: A bug should crash (medium).** In `input_template.txt`, change `$title` to `$name` and run `python chain.py` with `$env:AI_OFFLINE = "1"`. Read the traceback: which line points at the cause? Change it back.

**Exercise 4: Swallow it (medium).** In a **copy** of `chain.py`, replace both `except` blocks with `except Exception: return "ERROR", "something went wrong"`. Repeat Exercise 3 with the copy. What do you see, and how long would it take a teammate to find the cause?

**Exercise 5: Fail fast (harder, ✍️).** Write, in plain English, three checks you'd run **before** the story loop starts, and the one-line message each would print. Which practice failure would one of them catch earlier?

**Exercise 6: Your own temporary failure (easy).** Add `saved_replies_mine/prioritiser/US-312.txt` whose first line is `!FAIL_ONCE Claude Code failed: network dropped (practice message)`, followed by the whole of `saved_replies/prioritiser/US-312.txt`. Predict US-312's lines with the finished chain, then run with `$env:AI_OFFLINE = "mine"`. What would the line have been after Topic 1, before retries?

**Exercise 7: Close the shape gap (medium).** In a lesson-only copy of `chain.py` (`chain_shape_extra.py`), make gate 2 return the problem `P0: the answer has no priorities list` when the field is missing or isn't a list, before any other rule. Use part 4's stand-in to show US-205 now ends FAILED and the run carries on.

**Exercise 8: Pre-flight for real (medium).** Copy the `preflight()` function into a lesson-only `run_extra.py` that runs it, then the normal loop with `run_story`. Rename `prioritiser.md` to `prioritiser.bak` in a **copy** of your folder and run it there. Compare the message with what the unchanged `chain.py` prints in that copy.

**Exercise 9: Classify the failure (✍️).** Use Section 16's table to give the state and owner for: (a) the designer answers in French with no JSON; (b) `ai.py` is missing from the folder; (c) the prioritiser gives `"priority": "critical"`; (d) Claude Code times out once; (e) someone changed `run_chain` to read `design["status_code"]`.

## Knowledge Check

1. What's the difference between FAILED and ERROR, and who acts on each?
2. Which two exceptions does `run_story` catch, and what raises each?
3. Why does the `try` go around one story and not around the whole loop?
4. Why should a `KeyError` from a template typo crash the run?
5. What's wrong with `except Exception: return "ERROR", "something went wrong"`?
6. Name two things that should never appear in an error record.
7. In part 1, why is US-205's problem a `ValueError` while US-312's is a `RuntimeError`?
8. In parts 2 and 3, what clue does the catch-all version hide, and what pattern tells you it's a bug?
9. The prioritiser answers valid JSON without `priorities`. What happens today, and what should happen?
10. How do you make your own practice failure without changing the starter files?
11. What does a pre-flight check do, and why does it stop with one message?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. FAILED: an agent answered, but the answer broke a rule; the instructions' owner acts. ERROR: getting the answer went wrong; whoever runs the chain acts.
2. `RuntimeError` (raised by `call_ai()` when the call fails) and `ValueError` (raised by `read_json()` when there's no readable JSON).
3. So one story's problem becomes that story's ERROR line, and the loop carries on with the others.
4. It's a bug that breaks every story the same way; a traceback points straight at the cause so it gets fixed.
5. It hides real bugs as vague ERROR lines with no cause, so people retry instead of fixing.
6. Any two of: the full prompt, API keys or other secrets, personal data.
7. US-205's call worked, but its reply couldn't be read as JSON (`ValueError` from `read_json`). US-312's call itself failed (`RuntimeError` from `call_ai`).
8. `KeyError: 'name'`, the exact template field that's wrong. Every story failing with the same error is the sign of a shared cause, a bug, not five story problems.
9. Today `KeyError: 'priorities'` stops the whole run. It's a bad answer from one agent, so it should be FAILED for that story: the gate should check the answer's shape first.
10. Put a file in `saved_replies_<name>/<agent>/<story>.txt` starting with `!FAIL` (every time) or `!FAIL_ONCE` (once), and set `AI_OFFLINE` to `<name>`.
11. It checks what every story needs (files, stories, Claude Code) once, before the loop. A run-level problem has one cause, so it deserves one clear message, not one ERROR per story.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Error handling** | Deciding what a program does when something goes wrong |
| **ERROR** | A story where getting an answer went wrong (failed call or unreadable reply) |
| **FAILED** | A story where an agent's answer broke a rule (found by a gate) |
| **Exception** | Python's way of signalling a problem, e.g. `RuntimeError`, `ValueError` |
| **Traceback** | The report Python prints when an exception isn't caught |
| **Practice failures** | Planned failures (`AI_OFFLINE=trouble`) used to test error handling on demand |
| **Swallowing an exception** | Catching it and hiding its cause |
| **Fail fast** | Check run-level needs before starting, and stop once with a clear message |
| **Pre-flight check** | A check of run-level needs before the first story starts |
| **`!FAIL` / `!FAIL_ONCE`** | The first line of a practice reply that makes `call_ai` fail every time / once |
| **Wrong-shape answer** | Valid JSON that lacks a field the next step reads; should be FAILED, not a crash |

## Summary

- **FAILED** is a bad answer; **ERROR** is a failure to get one. They send different people to work.
- `run_story()` catches the two **expected** exceptions per story, so every story ends with **one line** and the run carries on.
- **Let bugs crash.** Catching every exception hides them.
- Run-level problems deserve one clear message, not five identical ERRORs.
- Error records name the story, step and message, and never contain prompts, keys or personal data.
- A **bad answer must never crash the run**: if one can, a gate is missing a shape check.
- Make your own practice failures in `saved_replies_<name>/` to test error paths the class set doesn't cover.

## Additional Resources

- [Python tutorial: Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html): `try`, `except`, `raise` and exception types.
- [Python built-in exceptions](https://docs.python.org/3/library/exceptions.html): `RuntimeError`, `ValueError`, `KeyError` and how they relate.
