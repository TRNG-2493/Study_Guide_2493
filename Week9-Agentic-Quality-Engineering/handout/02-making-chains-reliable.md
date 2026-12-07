# Week 09 · Lecture 02: Making Chains Reliable

**Topics:**

1. [Error Handling](#topic-1)
2. [Retry Strategies](#topic-2)
3. [Agent Pipeline Validation](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/02-making-chains-reliable`** folder into your `week09` folder, **keeping its name**. It contains everything this lecture needs, including the finished Lecture 01 code as your starting point.
> 2. Open the folder in VS Code and open a terminal (*Terminal → New Terminal*).
> 3. Check Claude Code still works: `claude --version` (see `00-setup.md` if not).
> 4. Check pytest is installed (you used it in Week 4): `python -m pytest --version`. If it isn't, run `pip install pytest`.

---

## Today in One Picture

```text
 ★ L01–02            L03–04                    L05–06              L07–08
 ┌───────────┐      ┌─────────────────────┐   ┌──────────────┐   ┌──────────────────┐
 │ CHAIN     │ ───► │ requirements → test │──►│ API testing  │──►│ CI/CD pipeline   │
 │ agents +  │      │ cases → Playwright  │   │ agent        │   │ + report agent   │
 │ gates     │      │ tests               │   │              │   │                  │
 └───────────┘      └─────────────────────┘   └──────────────┘   └──────────────────┘
 ★ you are here: making the chain survive real-world problems
```

In Lecture 01 every answer arrived and could be read. Real AI calls aren't always like that. Today the chain learns to **survive** a failed call, **try again** when that can help, and you **prove** it all works with tests.

```text
            ┌──── retry.py: try again / re-ask ────┐
story ──► agent ──► gate ──► agent ──► gate ──► DONE / WAITING_FOR_PO / FAILED
            └── run_story(): anything expected goes wrong ──► ERROR (and carry on)

test_chain.py: run the whole chain on saved replies and check every story's state
```

**Files you change today: 3.** Each has small **YOUR PART** blocks:

| File | Your part | Topic |
|---|---|---|
| `chain.py` | Catch the two failures we expect (`run_story`); call the agents through `ask_json()` | Topics 1, 2 |
| `retry.py` | The note you send the agent when its reply couldn't be read | Topic 2 |
| `test_chain.py` | The expected states (the reviewed runs) and one rule that must always hold | Topic 3 |

Everything else is ready-made: read it, don't change it.

---

## How to Use This Handout

**Every step tells you where to do it:**

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Read or edit a file in your lecture folder |
| 💻 **Terminal** | Terminal, inside the `02-making-chains-reliable` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Every topic has the same shape:** 💡 **The idea** · 🧠 **What's AI about this?** · ✏️ **Your part** · ▶️ **Run it** · ✅ **Check it**.

### Practice Failures: a Fourth Mode Today

Real failures happen when they want to, not when the lesson needs them. So this lecture's `ai.py` can **pretend** to fail. Turn on **practice mode** with `$env:AI_OFFLINE = "trouble"` (Git Bash / macOS / Linux: `export AI_OFFLINE=trouble`). The chain then uses saved replies, except for three planned problems:

| Story | What goes wrong | Kind of failure |
|---|---|---|
| US-205 | The prioritiser's reply is cut off half-way, so it isn't valid JSON | **Unreadable reply** |
| US-312 | The designer's call times out, **once** | **Temporary** failure |
| US-313 | The designer's call hits the usage limit, **every time** | **Lasting** failure |

| Mode | PowerShell (Windows) | Git Bash / macOS / Linux |
|---|---|---|
| Practice **on** | `$env:AI_OFFLINE = "trouble"` | `export AI_OFFLINE=trouble` |
| Offline (normal saved replies) | `$env:AI_OFFLINE = "1"` | `export AI_OFFLINE=1` |
| Back to **Claude Code** | `Remove-Item Env:AI_OFFLINE` and `$env:AI_CLAUDE_CODE = "1"` | `unset AI_OFFLINE` and `export AI_CLAUDE_CODE=1` |

Each topic uses practice mode to **see** a problem, then Claude Code mode to show the chain still works with **real agents**.

### Your Lecture Folder

```text
02-making-chains-reliable/
├── chain.py            ✏️ YOUR PART ×2   your Lecture 01 chain + run_story() (Topics 1, 2)
├── retry.py            ✏️ YOUR PART ×1   try again / re-ask (Topic 2)
├── test_chain.py       ✏️ YOUR PART ×3   tests for the whole chain (Topic 3)
│
├── ai.py               (ready-made)  same as Lecture 01, plus practice failures
├── saved_replies_trouble/  (ready-made)  the three practice failures
├── ingest.py           (Lecture 01)  CSV export -> story files
├── agents.py, prioritiser.md, check_reply.py, instructions_v1.1.md, examples.txt,
│   input_template.txt  (Lecture 01 / Week 8)  the two agents and gate 1
├── stories/            US-205, 311, 312, 313, 315
├── inbox/, saved_replies/   as in Lecture 01
│
├── replies/, runs/, prompts/   (created)   as in Lecture 01
```

---

## Learning Objectives

By the end of this lecture you will be able to:

- Explain **why** calling an AI agent fails in ways a normal function call doesn't.
- Tell **FAILED** (a bad answer) from **ERROR** (no usable answer), and say who acts on each.
- Choose the right **retry strategy** for each kind of failure, and write the note that re-asks an agent.
- **Validate the whole pipeline** with offline tests: reviewed runs plus rules that must always hold.

---

<a id="topic-1"></a>

# Topic 1: Error Handling

## 💡 The Idea

**Error handling** decides what a program does when something goes wrong. In an agent chain, two kinds of problem look alike but are different:

| State | Meaning | Who acts next |
|---|---|---|
| **DONE** | Designed, checked, prioritised, checked | Nobody: ready for a tester |
| **WAITING_FOR_PO** | The designer needs answers | The product owner |
| **FAILED** | An agent answered, and the gate found the answer broke a rule | Whoever maintains that agent's instructions |
| **ERROR** *(new)* | Something went wrong **getting** an answer: the call failed, or the reply couldn't be read | Whoever runs the chain: try again later, or check the setup |

Two rules:

1. **One story's problem must not stop the others.** A timeout on US-312 says nothing about US-315. Record ERROR for US-312 and carry on. Every story ends with exactly **one** line.
2. **Catch only what you expect.** A typo in your own code is a **bug**: it breaks every story the same way, so it should crash loudly with a traceback, not hide as five ERROR lines.

As a tester you know this split: a **failed test** (the product is wrong) is not the same as a **broken test environment** (the test couldn't run). You report them differently, to different people.

## 🧠 What's AI About This?

Calling an AI agent isn't like calling a normal function in your code:

- **It's a call to a service far away, shared with many people.** It can be slow and time out, or be busy, or stop you at your **usage limit**.
- **The answer is generated text, not a value.** It can be **cut off half-way** (the reply hit a length limit), or the JSON can be wrapped in chatty text such as "Sure! Here are the priorities…".

So in an agent chain, "no usable answer" is an **everyday** event, not a rare one. It needs its own state, **ERROR**, separate from FAILED, which means the agent answered and the answer was wrong.

## Step 1 (✍️ Paper): Predict

Look at the practice failures table. Today's `chain.py` doesn't catch anything yet. In practice mode, the first story is US-205 (its reply is cut off). What happens to US-205, and to the four stories after it?

## Step 2 (💻 Terminal): See the Problem

```powershell
$env:AI_OFFLINE = "trouble"
```

```bash
python chain.py
```

## Step 3 (✏️ Your Part): Catch the Two Failures We Expect

Open `chain.py` and find `run_story()` near the bottom. The bottom block already calls it once per story. Right now it just calls `run_chain(story)`, so any problem crashes the whole run.

We expect exactly two things to go wrong:

| What went wrong | Python raises | Where it comes from |
|---|---|---|
| The AI call itself failed (timeout, usage limit, not signed in) | `RuntimeError` | `ai.py` |
| The reply couldn't be read as JSON | `ValueError` | `read_json()` |

Replace the line `return run_chain(story)` inside the YOUR PART block with a `try` / `except`. The first `except` is given:

```python
    try:
        return run_chain(story)
    except RuntimeError as err:          # the AI call itself failed
        return "ERROR", f"AI call: {err}"
```

✏️ **Add the second one yourself:** catch `ValueError`, and return ERROR with the details `unreadable reply: ...`.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
    try:
        return run_chain(story)
    except RuntimeError as err:          # the AI call itself failed
        return "ERROR", f"AI call: {err}"
    except ValueError as err:            # the reply couldn't be read as JSON
        return "ERROR", f"unreadable reply: {err}"
```

Any **other** exception (a `KeyError` from a typo, say) isn't caught, so a real bug still stops the run with a traceback.

</details>

## Step 4 (💻 Terminal): ▶️ Run It, Then with Real Agents

1. 💻 Run `python chain.py` again, still in **practice mode**.
2. 💻 Switch to **Claude Code mode** (`Remove-Item Env:AI_OFFLINE`, `$env:AI_CLAUDE_CODE = "1"`) and run it again. Your Lecture 01 replies are not in this folder, so the agents answer for real.

## ✅ Check It

**Step 1 answer:** US-205 crashes the program, so **no story** gets a line, not even US-311 and US-315, which had nothing wrong with them.

**Step 2:** a traceback ending in `json.decoder.JSONDecodeError: Expecting ',' delimiter: ...`, and no result lines at all.

**Step 4.1 (practice mode), exactly:**

```text
US-205 | ERROR | unreadable reply: Expecting ',' delimiter: line 3 column 85 (char 209)
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
US-312 | ERROR | AI call: Claude Code failed: the request timed out after 300 seconds
US-313 | ERROR | AI call: Claude Code failed: You've reached your usage limit. It resets at 4pm.
US-315 | DONE | 2 test cases prioritised
```

Every story has exactly one line, and the healthy stories finished.

**Step 4.2 (Claude Code):** five lines, usually DONE, WAITING_FOR_PO for US-311, DONE for the rest. With real agents, an ERROR line is rare, but if you hit your usage limit during class you'll now see one clear ERROR line instead of a crash.

But look at the practice run again: two of the three ERRORs could have been fixed just by **trying again**. That's Topic 2.

## Your Turn

1. **(In class)** For each ERROR line in Step 4.1, who should act, and what should they do?
2. **(After class)** In `input_template.txt`, change `$title` to `$name` and run `python chain.py` with `$env:AI_OFFLINE = "1"`. You get a `KeyError` traceback and no lines. Why is crashing the **right** behaviour here? Change it back.
3. **(After class)** In a copy of `chain.py`, replace both `except` blocks with `except Exception: return "ERROR", "something went wrong"`. Repeat exercise 2 with the copy. What do you see now, and why is it worse?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| Still a traceback in Step 4.1 | `run_story` still only has `return run_chain(story)` | Step 3: add the `try` / `except` |
| `IndentationError` | The `except` lines aren't lined up with `try` | `try:` and both `except` lines start at the same column, 4 spaces in |
| No ERROR lines, everything DONE | Practice mode isn't on in this terminal | `$env:AI_OFFLINE = "trouble"` |

---

<a id="topic-2"></a>

# Topic 2: Retry Strategies

## 💡 The Idea

A **retry strategy** decides when to try again, how many times, and how long to wait. Retrying only helps when the next attempt could give a different result:

| Failure | Example | Strategy |
|---|---|---|
| Temporary | Timeout, network drop, service busy | **Retry** the same call, waiting a bit longer each time |
| Unreadable reply | Cut off half-way, no JSON | **Re-ask once**, telling the agent what was wrong |
| Lasting | Usage limit, not signed in | Retrying won't help: record **ERROR** |
| Broke a rule (gate) | Invented AC, too many test cases | Don't retry: record **FAILED**, improve the instructions (Week 8, Lecture 10) |

And two limits: **cap the attempts** (we try at most 3 times), and **wait longer each time** (**backoff**: 1 second, then 2), so a busy service gets time to recover.

As a tester you know the danger: **re-running a flaky test until it goes green** hides the problem. Retries are for failures that really are temporary, never for wrong answers.

## 🧠 What's AI About This?

- **Asking an AI again really can give a different answer.** An LLM is non-deterministic (Lecture 01), so a second request can come back complete where the first was cut off. That's why re-asking works for agents, when calling a normal function again would return the same broken result.
- **The re-ask is a prompt.** When you ask again, you tell the agent what was wrong with its last reply, the same skill as writing its instructions in Week 8. A clear, specific note works better than just asking again.
- **Never retry until it passes a gate.** If you kept asking until an answer happened to pass, you'd be picking the lucky answer, not a correct one. A FAILED story needs better instructions.
- **Every retry spends usage.** Each attempt is another Claude call, so the cap protects your usage limit too.

## Step 1 (✍️ Paper): Choose a Strategy

Using the table, write the strategy for each practice failure: US-205 (cut-off reply), US-312 (timed out once), US-313 (usage limit every time).

## Step 2 (📝 Editor): Read `retry.py`

`retry.py` is ready-made, except one line. Read its two functions:

```python
def ask(agent, instructions, user_input, case_id):
    """Call the AI. If the call itself fails, wait and try again, up to ATTEMPTS times."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return call_ai(agent, instructions, user_input, case_id)
        except RuntimeError as err:
            print(f"  {agent} {case_id}: attempt {attempt} failed: {err}")
            if attempt == ATTEMPTS:
                raise                               # give up: the story becomes ERROR
            time.sleep(WAIT_SECONDS * attempt)


def ask_json(agent, instructions, user_input, case_id):
    """Like ask(), but if the reply has no readable JSON, ask once more and say why."""
    reply = ask(agent, instructions, user_input, case_id)
    if reply is None:
        return None
    try:
        read_json(reply)
        return reply
    except ValueError:
        print(f"  {agent} {case_id}: the reply was not valid JSON, asking again")
        again = user_input + "\n\n" + REASK_NOTE
        return ask(agent, instructions, again, case_id + "-retry")
```

**What to notice:**

- **`ask()` is the retry.** It tries the call up to `ATTEMPTS` (3) times. After a failure it prints a log line and waits 1 s, then 2 s. After the last attempt, `raise` passes the error on, and your `run_story` turns it into ERROR.
- **`ask_json()` is the re-ask.** If the reply can't be read, it asks **once** more, adding `REASK_NOTE` to the input.
- The re-ask uses a new case ID, `US-205-retry`, so its reply is kept separately in `replies/` (or comes from `saved_replies/prioritiser/US-205-retry.txt` offline).

## Step 3 (✏️ Your Part): Write the Re-Ask Note, Then Use `ask_json()`

**(a)** In `retry.py`, find **YOUR PART (Topic 2)**: `REASK_NOTE = ""`. Right now the re-ask tells the agent nothing. ✏️ Write the note: one or two sentences that say **what was wrong** and **exactly what you want instead**. Use what you learned writing instructions in Week 8.

<details>
<summary><strong>👉 Example answer</strong></summary>

```python
REASK_NOTE = "Your last reply was not valid JSON. Reply with ONE complete JSON object and nothing else."
```

It names the problem, says exactly what shape to send, and rules out extra text (like "Sure! Here are…") that caused the problem. Other wordings work too.

</details>

**(b)** In `chain.py`, find the two **YOUR PART (Topic 2)** lines. Change both `call_ai(` to **`ask_json(`**: once for the designer, once for the prioritiser. Nothing else on those lines changes. (`ask_json` is already imported.)

## Step 4 (💻 Terminal): ▶️ Run It, Then with Real Agents

1. 💻 In **practice mode**, run `python chain.py`. It takes a few seconds longer: that's the waiting between attempts.
2. 💻 In **Claude Code mode**, run it again.

## ✅ Check It

**Step 1 answer:** US-205 → re-ask once; US-312 → retry the same call; US-313 → retrying won't help (it fails 3 times, then ERROR).

**Step 4.1 (practice mode), exactly:**

```text
  prioritiser US-205: the reply was not valid JSON, asking again
US-205 | DONE | 4 test cases prioritised
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
  designer US-312: attempt 1 failed: Claude Code failed: the request timed out after 300 seconds
US-312 | DONE | 2 test cases prioritised
  designer US-313: attempt 1 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  designer US-313: attempt 2 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
  designer US-313: attempt 3 failed: Claude Code failed: You've reached your usage limit. It resets at 4pm.
US-313 | ERROR | AI call: Claude Code failed: You've reached your usage limit. It resets at 4pm.
US-315 | DONE | 2 test cases prioritised
```

Two of the three problems fixed themselves. The indented lines are the **log**: they show a person that US-312 needed a second try.

**Step 4.2 (Claude Code):** the same states as Topic 1, and usually **no** indented lines: retries only show up when something goes wrong. If you do see one, read it: a retry on **every** run is a symptom (a slow service, prompts that are too long), not luck.

## Your Turn

1. **(In class)** US-313 was tried 3 times and still failed. What did those retries cost, and what would have been better?
2. **(After class)** Make `ask()` stop straight away when the error message contains `usage limit`, instead of trying 3 times. (Hint: one `if` inside the `except` block, before the `print`.) Run practice mode again: how many US-313 attempts do you see now?
3. **(After class)** Set `ATTEMPTS = 1` and run practice mode. Which story changes state, and why? Set it back to 3.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| US-205 is ERROR, not DONE | The prioritiser is still called with `call_ai` | Step 3b: change **both** calls |
| US-312 is still ERROR | The designer is still called with `call_ai` | Step 3b: change **both** calls |
| `FileNotFoundError: saved_replies/prioritiser/US-205-retry.txt` | The starter folder wasn't fully copied | Copy it again |

---

<a id="topic-3"></a>

# Topic 3: Agent Pipeline Validation

## 💡 The Idea

**Pipeline validation** checks the **whole chain**, not one agent's answer. The gates already check each answer as it arrives. Pipeline tests check that the parts work **together**: every story ends in the right state, nothing is skipped or done twice, and failures are handled the way you designed. Two kinds of check:

1. **A reviewed run:** a person checked one run and wrote down the expected state of every story. A test compares every new run with it, the same as an **expected result** in a test case.
2. **Invariants:** rules that must **always** hold, whatever the stories say. For example: every DONE story has exactly one priority per test case; a WAITING_FOR_PO story never reaches the prioritiser.

Pipeline tests check the **plumbing**, not the quality: a run full of poor test cases can pass them all. Quality stays with the gates and, finally, people.

## 🧠 What's AI About This?

**You can't write an exact expected result for a live agent.** Its answers differ every run, so a test against live Claude would pass today and fail tomorrow with no change to your code: a **flaky test**.

So pipeline tests run on **saved replies**: frozen agent answers, like a mock of a third-party service. Then a failing test always means **your code** changed, not the AI's mood. And they're free and instant, so you can run them after every change.

That's the split for the whole week: **live agents are checked by gates, every run; your code is checked by tests, on saved replies.**

## Step 1 (✍️ Paper): Write the Expected Results

Before any code, write:

- (a) the expected state of each of the five stories in **normal offline mode**,
- (b) the expected state of each story in **practice mode** (use your Topic 2 results),
- (c) two rules that must be true for **every** DONE story.

## Step 2 (📝 Editor): Read `test_chain.py`

`test_chain.py` is ready-made except three YOUR PART blocks. Read the ready-made parts:

- **The fixture** `offline_and_clean` runs before every test. It switches on offline mode and removes the waiting **only for the test**, and deletes old `runs/` files so every test starts clean.
- **`run_all()`** runs every story through your `run_story` and returns `{story id: final state}`.
- **`test_states_match_the_reviewed_run`** compares a run with `REVIEWED_RUN`.
- **`test_trouble_never_stops_the_run`** switches to practice mode and compares with `REVIEWED_TROUBLE_RUN`: it checks Topics 1 and 2.
- **`test_every_done_story_has_one_priority_per_test_case`** is an invariant: it reads the trail in `runs/`.

## Step 3 (✏️ Your Part): Expected States and One Invariant

**(a) and (b)** Fill in `REVIEWED_RUN` and `REVIEWED_TROUBLE_RUN` from your paper answers, story ID to state. The first entry shows the shape:

```python
REVIEWED_RUN = {"US-205": "DONE", ...}
```

**(c)** At the bottom, write the invariant **"a WAITING_FOR_PO story never reaches the prioritiser"** as a test. Run all the stories, then check the trail in `runs/US-311/`. (Hint: `os.path.exists(path)` is `True` if a file exists. Which file does the prioritiser's step save?)

<details>
<summary><strong>👉 Answers</strong></summary>

```python
REVIEWED_RUN = {"US-205": "DONE", "US-311": "WAITING_FOR_PO", "US-312": "DONE",
                "US-313": "DONE", "US-315": "DONE"}
REVIEWED_TROUBLE_RUN = {"US-205": "DONE",            # unreadable reply: asked again
                        "US-311": "WAITING_FOR_PO",
                        "US-312": "DONE",            # timed out once: tried again
                        "US-313": "ERROR",           # usage limit: retries can't fix it
                        "US-315": "DONE"}            # the other stories still ran
```

```python
def test_a_waiting_story_never_reaches_the_prioritiser():
    run_all()
    assert os.path.exists("runs/US-311/1-design.json")
    assert not os.path.exists("runs/US-311/2-final.json")
```

The first `assert` checks the story really ran; the second checks it stopped before the prioritiser.

</details>

## Step 4 (💻 Terminal): ▶️ Run the Tests

Run the tests **before** you fill in your parts, then again after:

```bash
python -m pytest -q test_chain.py
```

## ✅ Check It

**Before your parts:** `2 failed, 1 passed`. The two reviewed-run tests fail: an empty expected result never matches. (Seeing a test fail first is how you know it can fail.)

**After your parts:**

```text
....                                                                     [100%]
4 passed in 0.03s
```

(Your time will differ.) The tests use saved replies, so this is the same for everyone, whatever Claude answered for you today.

**Step 1 answer:** (a) DONE, WAITING_FOR_PO, DONE, DONE, DONE for US-205, 311, 312, 313, 315. (b) The same, except US-313 is ERROR. (c) For example: every test case has exactly one priority; every priority is high, medium or low; the final test cases are the same ones the designer made.

## Step 5 (📝 Editor, then 💻 Terminal) (instructor demo): Test the Tests

In `chain.py`, delete the two route lines (`if design["status"] == "needs_clarification":` and its `return`). Back them up first. ✍️ Predict which tests fail, then run the tests. Put the lines back.

**Result:** `3 failed, 1 passed`. Both reviewed-run tests fail (US-311 now ends DONE) and so does your invariant (`runs/US-311/2-final.json` now exists). The tests caught the bug.

## Your Turn

1. **(In class)** Which of the four tests would still pass if the prioritiser gave **every** test case "low"? Is that a gap in the tests, or a quality question for a person?
2. **(After class)** In `chain.py`, change the join to match by **position**: `final = [dict(tc, priority=p["priority"]) for tc, p in zip(design["test_cases"], priorities)]`. Run the tests. Do any fail? Write a new test that would catch it. (Hint: compare each test case's priority with the one the prioritiser gave **for its ID**.) Change the join back.
3. **(After class)** Add a test that checks every story produces **exactly one** state, in practice mode too.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `No module named pytest` | pytest isn't installed | `pip install pytest` |
| `ImportError: cannot import name 'run_story'` | `run_story` was renamed or deleted | Compare with Topic 1, Step 3 |
| `test_trouble_never_stops_the_run` fails on US-205 or US-312 | Topic 2 isn't finished | Check both `ask_json(` calls in `chain.py` |
| Tests pass on their own but fail in the terminal's mode | You expect the terminal's `AI_OFFLINE` to matter | It doesn't: the fixture sets it for each test |

---

## Lecture Wrap-Up: Quick Check

1. Why does calling an AI agent fail in ways a normal function call doesn't?
2. What's the difference between FAILED and ERROR, and who acts on each?
3. Why does `run_story` catch only `RuntimeError` and `ValueError`, and not every exception?
4. Why can re-asking an agent fix an unreadable reply, when calling a normal function again wouldn't?
5. Why must you never retry until an answer passes a gate?
6. What is a pipeline invariant? Give one from `test_chain.py`.
7. Why do the pipeline tests run on saved replies and not on live Claude?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. It's a call to a remote, shared service (timeouts, usage limits), and its answer is generated text that can be cut off or wrapped in extra words.
2. FAILED: an agent answered, but the answer broke a rule; whoever maintains its instructions acts. ERROR: no usable answer arrived; whoever runs the chain acts.
3. Those are the two problems we expect. Anything else is a bug in our code: it should crash with a traceback so it's found and fixed, not hidden as ERROR lines.
4. An LLM is non-deterministic, so a second request can come back complete. A normal function would return the same result again.
5. You'd be picking a lucky answer, not a correct one: like re-running a flaky test until it's green. A FAILED story needs better instructions.
6. A rule that must always hold, e.g. "every DONE story has exactly one priority per test case" or "a WAITING_FOR_PO story never reaches the prioritiser".
7. Live answers differ every run, so the tests would be flaky. Saved replies are frozen, free and instant: a failing test always means the code changed.

</details>

**Finished files** for this lecture are in `solutions/02-making-chains-reliable/`. Compare them with yours after class.

---

## Glossary

| Term | Meaning |
|---|---|
| **ERROR** | A story where no usable answer arrived (failed call or unreadable reply) |
| **FAILED** | A story where an agent's answer broke a rule (found by a gate) |
| **Exception** | Python's way of signalling that something went wrong, e.g. `RuntimeError`, `ValueError` |
| **Practice mode** | Planned failures (`AI_OFFLINE=trouble`) used to test error handling on demand |
| **Retry** | Trying the same call again after it failed |
| **Re-ask** | Asking the agent again with a note saying what was wrong with its last reply |
| **Backoff** | Waiting a little longer before each new attempt |
| **Flaky test** | A test that passes or fails without any change to the code |
| **Pipeline validation** | Testing the whole chain, not just one agent's answer |
| **Reviewed run** | A run a person checked; its states are the expected result |
| **Invariant** | A rule that must be true for every run |

## Summary

- Calling an AI agent often gives **no usable answer** (timeouts, limits, cut-off text), so the chain has a fourth state, **ERROR**, and one story's problem never stops the others. Real bugs still crash.
- **Retry** temporary failures with a growing wait, **re-ask** once with a clear note for an unreadable reply, and stop at a cap. Never retry a wrong answer until it passes.
- **Live agents are checked by gates; your code is checked by tests on saved replies.** Pipeline tests compare runs with **reviewed runs** and check **invariants**, and breaking the code on purpose proves they work.
- Next lecture: new agents that analyse and improve the requirements before any test cases are designed.
