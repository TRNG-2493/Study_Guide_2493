# Agent Pipeline Validation

> **Goes with:** Lecture 02 (*Making Chains Reliable*), Topic 3, handout `02-making-chains-reliable.md`. **Folder:** `week09/02-making-chains-reliable/`. **Files:** `test_chain.py` (built in the lecture); `chain.py`, `retry.py`; `test_chain_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** the three levels of checking in an agent pipeline: gates, pipeline tests and people.
- **Write** run invariants: rules every run must obey, whatever the stories say.
- **Use** a reviewed run as the expected result for a whole pipeline.
- **Explain** why pipeline tests run offline on saved replies.
- **Prove** a test suite works by breaking the code on purpose.

## Why This Matters

By now your chain has gates, routes, error handling and retries. Each piece worked when you tried it in class. But you'll keep changing `chain.py` all week: new agents on Tuesday, CI on Thursday. Every change can quietly break something you finished on Monday: the route, the join, the retry.

You can't re-read five stories' outputs by hand after every change. **Pipeline validation** is a set of automated tests that check the whole chain still behaves as designed, in under a second, every time you change it. They guard the chain's code while you work. On Thursday, the pipeline runs the chain itself and the tests it generates.

## The Concept

### 1. Three levels of checking

| Level | Checks | Example | When |
|---|---|---|---|
| **Gates** | One agent's answer, as it arrives | `check_reply` (R1–R5), `check_priorities` (P2–P3) | Every run, every story |
| **Pipeline tests** | That the parts work **together** | Every story ends in the expected state | After every code change |
| **People** | Meaning and quality | Are these the right tests? Are the priorities sensible? | Before results are trusted |

Each level catches what the others can't. Gates can't see that the route was deleted. Pipeline tests can't see that a test case is pointless. People can't re-check 30 stories after every commit.

**Analogy: a car factory.** Each station checks its own part (gates). At the end of the line, the whole car is driven round a test track (pipeline tests). And an inspector still looks at the finish (people).

### 2. A reviewed run: known input, known output

A **reviewed run** is one run that a person checked carefully, writing down the expected final state of every story. In your `test_chain.py` it's one dictionary:

```python
REVIEWED_RUN = {"US-205": "DONE", "US-311": "WAITING_FOR_PO", "US-312": "DONE",
                "US-313": "DONE", "US-315": "DONE"}
```

The first test compares every new run with it. If a code change makes US-311 end DONE, the test fails at once. Sometimes this idea is called a **golden run** or **golden master**: a known input with a reviewed output.

### 3. Run invariants: rules every run must obey

A reviewed run checks **specific** stories. An **invariant** is a rule that must hold for **every** story, in **every** run, whatever the stories say:

- Every DONE story has exactly one priority per test case, and the final test cases are the same ones the designer made.
- A WAITING_FOR_PO story never reaches the prioritiser.
- One story's problem never stops the others.

Invariants matter because they keep working when you add stories next sprint. Your reviewed run only knows five stories; an invariant knows all of them.

Your tests check invariants by reading the **trail** from lesson 03:

```python
def test_a_waiting_story_never_reaches_the_prioritiser():
    run_all()
    assert not os.path.exists("runs/US-311/2-final.json")
```

The trail you saved for debugging turns out to be evidence for testing too.

### 4. Why the tests run offline

Pipeline tests use **offline mode**: the saved replies. That makes them:

- **Free:** no usage from your Claude plan.
- **Fast:** the four tests ran in well under a second.
- **Repeatable:** the same replies every time, so **a failing test always means the code changed**, never "the AI answered differently today".

A live answer varies; a test needs fixed inputs. That's why `ai.py` has offline mode at all. The fixture switches it on for every test, whatever your terminal is set to:

```python
@pytest.fixture(autouse=True)
def offline_and_clean(monkeypatch):
    monkeypatch.setenv("AI_OFFLINE", "1")           # saved replies: free and repeatable
    monkeypatch.setattr(retry, "WAIT_SECONDS", 0)   # no waiting during tests
    shutil.rmtree("runs", ignore_errors=True)       # every test starts with no trail
```

`monkeypatch` changes things **only for the test** and undoes them afterwards. Deleting `runs/` gives every test a clean start, so one test's files can't make another pass.

### 5. Testing the failure paths too

Lesson 05 said error paths are test cases. The fourth test switches to practice mode and checks every kind of trouble at once:

```python
def test_trouble_never_stops_the_run(monkeypatch):
    monkeypatch.setenv("AI_OFFLINE", "trouble")
    states = run_all()
    assert states["US-205"] == "DONE"     # unreadable reply: asked again
    assert states["US-312"] == "DONE"     # timed out once: tried again
    assert states["US-313"] == "ERROR"    # usage limit: retries can't fix it
    assert states["US-315"] == "DONE"     # the other stories still ran
```

One test now guards Topics 1 and 2: error handling and both kinds of retry.

### 6. Pipeline tests check plumbing, not quality

If the prioritiser gave **every** test case "low", all four tests would still pass. Every DONE story would still have one valid priority per test case. Is that a gap in the tests?

No: it's a **quality** question, and it belongs to people (level 3). Pipeline tests check that the parts are connected correctly. They can't tell you whether "low" is a sensible priority for a $50.00 boundary. **A green test suite means the plumbing works, not that the water is clean.**

### 7. Test the tests

A test that never fails proves nothing. **Break the code on purpose** and check that a test notices. In class, deleting the two `needs_clarification` route lines made three tests fail:

- `test_states_match_the_reviewed_run`: US-311 now ends DONE.
- `test_trouble_never_stops_the_run`: in practice mode too, US-311 now ends DONE instead of WAITING_FOR_PO.
- `test_a_waiting_story_never_reaches_the_prioritiser`: `runs/US-311/2-final.json` now exists.

If you break something and **no** test fails, you've found a gap. For example, switching the join to match by position (lesson 03) passes all four tests with the saved replies, because the prioritiser happens to answer in order. That's worth a new test.

### 8. What to test: a checklist

For any agent pipeline, ask whether a test covers:

1. **Every final state** at least once (DONE, WAITING_FOR_PO, FAILED, ERROR).
2. **Every route** and the order of its rules (the gate before `status`).
3. **Every handoff and join** (IDs kept, nothing lost or duplicated).
4. **Every expected failure** (unreadable, temporary, lasting).
5. **Isolation:** one story's problem never affects another.

### 9. When a test fails: triage

When a pipeline test goes red, read it like a tester: **what changed?** Because the tests run offline, the answer is in the code or the saved replies, not the AI. Check the last change to `chain.py` or `retry.py` first, then any edited file in `saved_replies/`. The assertion message and the `runs/` trail usually point at the first step that went wrong.

### 10. When to run validation

- **After every change** to the chain's code (`python -m pytest -q test_chain.py`).
- **In CI**, if you add them as a job. Thursday's pipeline runs `ci_chain.py` and the generated tests, not `test_chain.py`. You can add a job for it, the same way Lecture 07's Your Turn adds a `contract-tests` job.
- **Not** as a substitute for live runs: real answers can still surprise you. Run the chain live from time to time, and let people review a sample of real outputs.

### 11. Worked example: the tests `test_chain.py` doesn't have yet

Section 8's checklist asks for every final state, every route, every join and every expected failure. `test_chain.py` covers some of them. This lesson-only file adds the rest, in the same folder, with the same kind of fixture. (Practice Exercise 3 asks you to write the join test yourself: try it before reading this one.)

```python
# test_chain_extra.py - the pipeline tests test_chain.py doesn't have yet (offline)
import glob
import json
import os
import shutil
from string import Template

import pytest

import agents
import ai
import chain
import retry
from chain import run_story

STATES = {"DONE", "WAITING_FOR_PO", "FAILED", "ERROR"}


@pytest.fixture(autouse=True)
def offline_and_clean(monkeypatch):
    monkeypatch.setenv("AI_OFFLINE", "1")
    monkeypatch.setattr(retry, "WAIT_SECONDS", 0)
    shutil.rmtree("runs", ignore_errors=True)
    ai._failed_once.clear()              # practice "fail once" failures start fresh


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def stories():
    return [load(p) for p in sorted(glob.glob("stories/*.json"))]


def change_replies(monkeypatch, changes):
    """A stand-in for ask_json: the saved reply, with (agent, story) -> [(old, new)] applied."""
    real_ask_json = chain.ask_json

    def ask_json_with_changes(agent, instructions, user_input, case_id):
        reply = real_ask_json(agent, instructions, user_input, case_id)
        for old, new in changes.get((agent, case_id), []):
            assert old in reply, f"{old!r} is not in the saved reply"
            reply = reply.replace(old, new, 1)
        return reply

    monkeypatch.setattr(chain, "ask_json", ask_json_with_changes)


@pytest.mark.parametrize("mode", ["1", "trouble"])
def test_every_story_gets_exactly_one_known_state(monkeypatch, mode):
    monkeypatch.setenv("AI_OFFLINE", mode)
    results = [run_story(story) for story in stories()]
    assert len(results) == len(stories())
    for state, details in results:
        assert state in STATES
        assert details                       # every state explains itself


def test_priorities_are_joined_on_ids(monkeypatch):
    saved = ai.read_json(ai.read_file("saved_replies/prioritiser/US-205.txt"))["priorities"]
    reversed_text = json.dumps({"priorities": list(reversed(saved))})
    original_text = ai.read_file("saved_replies/prioritiser/US-205.txt")
    change_replies(monkeypatch, {("prioritiser", "US-205"): [(original_text, reversed_text)]})
    assert run_story(load("stories/US-205.json"))[0] == "DONE"
    final = load("runs/US-205/2-final.json")
    given = {p["tc_id"]: p["priority"] for p in saved}
    assert {tc["id"]: tc["priority"] for tc in final} == given


def test_the_gate_runs_before_the_route(monkeypatch):
    change_replies(monkeypatch, {("designer", "US-205"): [
        ('"ac_ids": ["AC3"]', '"ac_ids": ["AC9"]'),
        ('"status": "ok"', '"status": "needs_clarification"')]})
    state, details = run_story(load("stories/US-205.json"))
    assert state == "FAILED" and "R2: AC9" in details
    assert not os.path.exists("runs/US-205/1-design.json")   # nothing unchecked is saved


@pytest.mark.parametrize("sid, changes, expected", [
    ("US-205", {}, "DONE"),
    ("US-311", {}, "WAITING_FOR_PO"),
    ("US-312", {("designer", "US-312"): [('"ac_ids": ["AC2"]', '"ac_ids": ["AC3"]')]}, "FAILED"),
    ("US-313", {("prioritiser", "US-313"): [('"medium"', '"urgent"')]}, "FAILED"),
])
def test_every_route_is_reachable(monkeypatch, sid, changes, expected):
    change_replies(monkeypatch, changes)
    assert run_story(load(f"stories/{sid}.json"))[0] == expected


def test_error_is_reachable(monkeypatch):
    monkeypatch.setenv("AI_OFFLINE", "trouble")
    state, details = run_story(load("stories/US-313.json"))
    assert state == "ERROR" and "usage limit" in details


def test_a_bug_still_stops_the_run(monkeypatch):
    bad = Template(agents.TEMPLATE.template.replace("$title", "$name"))
    monkeypatch.setattr(agents, "TEMPLATE", bad)          # a typo in the template
    with pytest.raises(KeyError):
        run_story(load("stories/US-205.json"))
```

**What this code does:**

- **The fixture** is `test_chain.py`'s, plus one line: `ai._failed_once.clear()`. `ai.py` remembers which `!FAIL_ONCE` practice failures have already happened, for as long as Python runs. Without the reset, US-312's "timed out once" would happen in the **first** test that uses practice mode and never again, so a second practice-mode test would quietly test something different. That's shared state between tests, the same problem as an old `runs/` folder, hiding inside a module.
- **`change_replies`** is lesson 04's stand-in idea, for the Lecture 02 chain: it replaces `chain.ask_json` (which `run_chain` now calls) with a function that applies text changes to the saved reply. `monkeypatch.setattr` undoes the swap after each test.
- **`test_every_story_gets_exactly_one_known_state`** runs twice, once per mode (`@pytest.mark.parametrize`): every story gives one of the four states, with details.
- **`test_priorities_are_joined_on_ids`** reverses US-205's priorities and checks each test case still gets the priority given **for its ID**. That's lesson 03's experiment as a test.
- **`test_the_gate_runs_before_the_route`**: a reply that invents AC9 **and** says `needs_clarification` must be FAILED, and nothing may be saved for it.
- **`test_every_route_is_reachable`** and **`test_error_is_reachable`**: all four final states, each with the smallest change that reaches it.
- **`test_a_bug_still_stops_the_run`**: lesson 05's template typo must still raise `KeyError`. Section 13 explains why this one was added last.

Run in the cloud workspace for this lesson (pytest 9.1.1, `COLUMNS=80`), `python -m pytest -q test_chain_extra.py` printed:

```text
..........                                                               [100%]
10 passed in 0.02s
```

Ten tests from seven functions: the parametrized ones count once per case. `-v` (verbose) lists each case by name. `python -m pytest -v test_chain_extra.py` printed these lines (the header lines are left out):

```text
test_chain_extra.py::test_every_story_gets_exactly_one_known_state[1] PASSED [ 10%]
test_chain_extra.py::test_every_story_gets_exactly_one_known_state[trouble] PASSED [ 20%]
test_chain_extra.py::test_priorities_are_joined_on_ids PASSED            [ 30%]
test_chain_extra.py::test_the_gate_runs_before_the_route PASSED          [ 40%]
test_chain_extra.py::test_every_route_is_reachable[US-205-changes0-DONE] PASSED [ 50%]
test_chain_extra.py::test_every_route_is_reachable[US-311-changes1-WAITING_FOR_PO] PASSED [ 60%]
test_chain_extra.py::test_every_route_is_reachable[US-312-changes2-FAILED] PASSED [ 70%]
test_chain_extra.py::test_every_route_is_reachable[US-313-changes3-FAILED] PASSED [ 80%]
test_chain_extra.py::test_error_is_reachable PASSED                      [ 90%]
test_chain_extra.py::test_a_bug_still_stops_the_run PASSED               [100%]
============================== 10 passed in 0.04s ==============================
```

Look at the names in square brackets. Pytest builds them from the parameters: `1` and `trouble` are the two modes, and `US-312-changes2-FAILED` is the story, an automatic name for the dictionary of changes (`changes2`, because pytest can't turn a dictionary into a short name), and the expected state. When a parametrized test fails, that bracket is the first clue to **which case** broke. If the automatic names aren't clear enough, `@pytest.mark.parametrize(..., ids=[...])` lets you name each case yourself, for example `"US-312-invented-AC"`.

Together with the lecture's tests, `python -m pytest -q test_chain.py test_chain_extra.py` printed:

```text
..............                                                           [100%]
14 passed in 0.04s
```

### 12. The checklist, test by test

| Checklist item (Section 8) | `test_chain.py` | `test_chain_extra.py` |
|---|---|---|
| 1. Every final state | DONE, WAITING_FOR_PO, ERROR | + FAILED (design and prioritise) |
| 2. Every route, in order | WAITING_FOR_PO route | Gate before route |
| 3. Every handoff and join | One priority per test case, same IDs | Priorities follow their IDs, in any order |
| 4. Every expected failure | All three practice failures | ERROR details name the usage limit |
| 5. Isolation | US-315 finishes in practice mode | One known state per story, both modes |
| (extra) Bugs still crash | none | Template typo raises `KeyError` |

The two files work as a pair. The lecture's tests are a **reviewed run** plus invariants; the extra tests are **targeted**: each makes one small change and checks one consequence. Targeted tests are easier to read when they fail, because the name says what broke.

### 13. Worked example: testing the tests, four ways

Section 7 said: break the code on purpose and see whether a test notices. Here it is done properly. Four copies of the finished folder were made in the cloud workspace for this lesson, each with **one** change to `chain.py`, and both test files were run on each:

| Break in `chain.py` | `test_chain.py` | `test_chain_extra.py` |
|---|---|---|
| **Join by position**: `final = [dict(tc, priority=p["priority"]) for tc, p in zip(...)]` | 4 passed | `test_priorities_are_joined_on_ids` fails |
| **Route before gate**: the `needs_clarification` check moved above `check_reply` | 4 passed | `test_the_gate_runs_before_the_route` fails |
| **Route deleted**: the two `needs_clarification` lines removed | `test_states_match_the_reviewed_run` and `test_a_waiting_story_never_reaches_the_prioritiser` fail | `test_every_route_is_reachable[US-311-...]` fails |
| **Catch everything**: both `except` blocks replaced by `except Exception` | 4 passed | `test_a_bug_still_stops_the_run` fails |

Three of the four breaks pass the lecture's tests completely. Each is a mistake this week's lessons warned about, and each would ship unnoticed without a targeted test.

The last row has a story. On the first run of this experiment, `test_chain_extra.py` didn't have `test_a_bug_still_stops_the_run`, and the "catch everything" break passed **both** files: `test_chain.py` 4 passed, `test_chain_extra.py` 9 passed. Nothing in either suite checked that a bug still crashes. That gap is why the tenth test exists. **Testing the tests found a missing test**, which is the whole point of doing it.

How to do this yourself, safely:

1. Copy the whole folder (never break the only copy).
2. Make **one** change, and write down which test you expect to fail.
3. Run both test files. Compare with your prediction.
4. If nothing fails, you've found a gap: write the test, check it fails on the broken copy, and check it passes on the real one.

### 14. Reading a red test

Here's what the "join by position" copy printed for its failing test (the `E` lines of `python -m pytest -q test_chain_extra.py`, from the same run):

```text
E       AssertionError: assert {'TC-205-01':...5-04': 'high'} == {'TC-205-01':...04': 'medium'}
E         
E         Differing items:
E         {'TC-205-02': 'high'} != {'TC-205-02': 'medium'}
E         {'TC-205-03': 'medium'} != {'TC-205-03': 'high'}
E         {'TC-205-01': 'medium'} != {'TC-205-01': 'high'}
E         {'TC-205-04': 'high'} != {'TC-205-04': 'medium'}
E         Use -v to get more diff
=========================== short test summary info ============================
FAILED test_chain_extra.py::test_priorities_are_joined_on_ids - AssertionErro...
1 failed, 9 passed in 0.05s
```

Triage it with Section 9's question, *what changed?*:

1. **The test name** says the join is wrong, so look at the three join lines in `run_chain` first.
2. **The differing items** show every test case with the wrong priority, and the two boundaries (`TC-205-01`, `TC-205-03`) dropped to `medium`. That's the reversed answer joined by position: lesson 03's table, again.
3. **The tests ran offline**, so the AI can't be the cause. The last change to `chain.py` is.

A well-named, targeted test turns "something's red" into "the join is matching by position" in under a minute. Compare a reviewed-run failure, which only says a story's final state changed and leaves you to find out why.

### 15. What the tests still can't see

Even with 14 green tests, some problems are invisible to pipeline tests:

- **Quality.** A priority of `low` for a money boundary passes every test (Section 6).
- **Live behaviour.** The saved replies never time out for real, never answer in French, never change wording. Run the chain live now and then.
- **Gaps in the gates.** Lesson 03 found that gate 1 accepts `"status": "maybe"`; lesson 05 found that an answer with no `priorities` field crashes the run. No test here covers either, because the code doesn't handle them yet. A test for a known gap is still worth writing: mark it `@pytest.mark.xfail(reason="...")` so it reminds everyone, and passes noisily (XPASS) the day someone fixes the gap.

Pipeline tests are the middle level of three (Section 1). They make the plumbing trustworthy so that people can spend their review time on the water.

### 16. Common mistakes and how to spot them

- **Tests that call the live AI.** Symptom: tests pass one day and fail the next. Fix: offline mode in a fixture.
- **Shared leftovers between tests.** Symptom: a test passes alone but fails in the suite (or the reverse). Fix: delete `runs/` in the fixture.
- **Only checking DONE.** Symptom: a broken route goes unnoticed. Fix: the checklist in Section 8.
- **Never breaking the code.** Symptom: a suite nobody has seen fail. Fix: test the tests.
- **Treating green as "good test cases".** Fix: people still review quality.
- **Hidden state between tests.** Symptom: a practice-mode test behaves differently depending on which test ran first. Fix: reset module-level memory, like `ai._failed_once`, in the fixture.
- **Breaking the only copy.** Symptom: a "test the tests" edit left in `chain.py`. Fix: break a copy of the folder, never the original.
- **Only reviewed-run tests.** Symptom: a red test that doesn't say what broke. Fix: add targeted tests, one change and one consequence each.

## Practice Exercises

All exercises use your `02-making-chains-reliable` folder. Run the tests with `python -m pytest -q test_chain.py`. Restore any file you change.

**Exercise 1: Write the rules (easy, ✍️).** Without looking at `test_chain.py`, write three invariants for this chain in one sentence each. Which of yours aren't tested yet?

**Exercise 2: Plumbing or quality? (easy, ✍️).** For each, say whether a pipeline test could catch it: (a) a test case with no priority; (b) a priority of "low" for a money boundary; (c) US-311 sent to the prioritiser; (d) a test case whose steps don't match its title.

**Exercise 3: Find the gap (medium).** Change the join in `chain.py` to match by **position**: `final = [dict(tc, priority=p["priority"]) for tc, p in zip(design["test_cases"], priorities)]`. Run the tests. Do any fail? Write a test that would: for each DONE story, compare each test case's priority with the one the prioritiser gave **for its ID** (read `saved_replies/prioritiser/`). Put the join back.

**Exercise 4: One line per story (medium).** Write a test that checks every story produces **exactly one** state, in practice mode too.

**Exercise 5: Your own break (harder).** Choose one line in `chain.py` or `retry.py` to break. Predict which tests fail before running them. Were you right? If none failed, write the missing test.

**Exercise 6: Predict, then break (medium).** In a copy of your folder, change `check_priorities` so P2 allows `"urgent"`. Predict which tests in both files fail, then run them. Were you right? If no test fails, write one that does.

**Exercise 7: A known gap as xfail (medium).** Add a test to a copy of `test_chain_extra.py` that expects a designer reply with `"status": "maybe"` to end FAILED. Mark it `@pytest.mark.xfail(reason="gate 1 doesn't check status values yet")`. What does pytest print for it? What would it print after you fixed the gate?

**Exercise 8: Hidden state (harder).** In a copy of `test_chain_extra.py`, remove `ai._failed_once.clear()` from the fixture and add a second practice-mode test that asserts US-312's designer **times out** on the first attempt (hint: count calls with a stand-in, as in `retry_count_extra.py`). Run the file. Does the result depend on the order of the tests? Put the line back and run again.

## Knowledge Check

1. Name the three levels of checking and what each one catches.
2. What's the difference between a reviewed run and an invariant?
3. Why do the pipeline tests run offline?
4. What does the fixture do before every test, and why?
5. All four tests pass, but every priority is "low". Is that a test gap?
6. How do you know your tests can fail?
7. Why does `test_chain_extra.py`'s fixture call `ai._failed_once.clear()`?
8. Which three of the four deliberate breaks passed all of `test_chain.py`'s tests?
9. What did the "catch everything" break reveal the first time the experiment ran?
10. What's the difference between a reviewed-run test and a targeted test, and why have both?
11. How should you record a test for a gap you know about but haven't fixed yet?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Gates (one answer as it arrives), pipeline tests (the parts working together), people (meaning and quality).
2. A reviewed run fixes the expected state of specific stories; an invariant is a rule that must hold for every story in every run.
3. Saved replies are free, fast and the same every time, so a failure always means the code changed, not the AI's answer.
4. It turns on offline mode, removes retry waiting, and deletes `runs/`, so every test is free, fast and starts clean.
5. No: it's a quality question for people. Pipeline tests check plumbing, not whether priorities are sensible.
6. Break the code on purpose and check that a test fails; if none does, you've found a gap.
7. `ai.py` remembers which "fail once" practice failures have happened for as long as Python runs. Without the reset, the first practice-mode test would use up US-312's timeout and later tests would test something else.
8. Join by position, route before gate, and catch everything.
9. That neither test file checked that a real bug still crashes the run: both passed. A new test, `test_a_bug_still_stops_the_run`, was written to close the gap.
10. A reviewed-run test compares a whole run with expected states; a targeted test makes one change and checks one consequence. The reviewed run catches broad changes; targeted tests say exactly what broke and cover cases the saved replies never reach.
11. Write it and mark it `@pytest.mark.xfail(reason=...)`: it reminds everyone of the gap, and reports XPASS once the gap is fixed.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Pipeline validation** | Testing the whole chain, not just one agent's answer |
| **Reviewed run** | A run a person checked; its states are the expected result (also called a golden run) |
| **Invariant** | A rule that must be true for every story in every run |
| **Fixture** | A pytest function that prepares each test (`offline_and_clean`) |
| **`monkeypatch`** | A pytest tool that changes a setting for one test only |
| **Test the tests** | Break the code on purpose to prove a test notices |
| **Triage** | Working out what a failure means and where to look first |
| **Targeted test** | A test that makes one small change and checks one consequence |
| **Deliberate break** | A change made on purpose, in a copy, to check that a test notices (also called mutation testing) |
| **Hidden state** | Memory kept between tests (a file, a module variable) that makes results depend on order |
| **xfail** | A pytest mark for a test that is expected to fail until a known gap is fixed |

## Summary

- Three levels: **gates** check each answer, **pipeline tests** check the parts work together, **people** check quality.
- A **reviewed run** fixes expected states; **invariants** must hold for every story, and use the `runs/` trail as evidence.
- Tests run **offline**, so a red test always means the code changed.
- One test in **practice mode** guards error handling and retries.
- Green means **the plumbing works**. Break the code on purpose to prove the tests can fail.
- **Targeted tests** cover what the reviewed run can't reach: the join, the gate's order, every route and that bugs still crash.
- **Test the tests** on a copy: three of four deliberate breaks passed the lecture's tests, and one found a missing test.

## Additional Resources

- [pytest: How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html): `autouse` fixtures like `offline_and_clean`.
- [pytest: How to monkeypatch](https://docs.pytest.org/en/stable/how-to/monkeypatch.html): changing environment variables and settings for one test.
