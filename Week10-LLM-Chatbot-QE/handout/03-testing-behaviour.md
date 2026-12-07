# Week 10 · Lecture 03: Testing Behaviour

**Topics:**

1. [Functional Chatbot Testing](#topic-1)
2. [Non-Deterministic Test-Oracle Challenges](#topic-2)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Open your `1-monday` folder. `python -m pytest -q --tb=no test_l02_understanding.py` should show 1 failed, 7 passed.
> 2. Open a terminal **inside the `1-monday` folder**, with Claude Code mode on (`$env:AI_CLAUDE_CODE = "1"`; Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`) for Topic 2's real-model step.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `1-monday` folder |
| 💻 **Terminal** | Terminal, inside the `1-monday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

Lectures 01 and 02 tested parts of the bot. Topic 1 asks the business question: **does ShopBot do what the policy says?** That suite runs on every commit and still applies tomorrow, when ShopHelp becomes an LLM. Topic 2 shows what changes when the output varies from run to run, using `sim_model.py`, a **seeded simulated model** that picks one of the four replies from Lecture 01 at random (A 40%, B 30%, C 20%, D 10%; D is the wrong one). These weights are chosen for teaching, not measured. Topic 2 ends by asking the **real** ShopHelp, which brings a surprise.


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Design** functional chatbot tests from policy rules using partitions, boundaries and negative tests, and mark known defects with strict `xfail`.
- **Explain** why a single run can't judge a non-deterministic system, and calculate how many runs are needed to see a rare failure.
- **Use** a metamorphic relation as an oracle when there's no single expected answer.

---

<a id="topic-1"></a>

# Topic 1: Functional Chatbot Testing

## Definition

**Functional chatbot testing** checks that the bot does what it's supposed to do: gives the right information, makes the right decisions, cites the right rules, uses the exact approved messages, protects other users' data and never does what it must not do. Expected results come from the **policy and requirements**, written down before running anything. Week 3's techniques all apply: equivalence partitions and boundaries for limits like the 30-day return window, decision tables for combinations, and negative tests for must-never behaviour. Design the tests around the requirements, not the code, so the same suite can later point at a rewritten bot.

## Key Ideas

1. **Trace every test to a rule:** the 30-day window is S-04, the $50.00 threshold is S-01, "not yours" is an access requirement.
2. **Boundaries matter most:** test day 30 (inside) and day 40 (outside), $50.00 (free) and $49.99 (paid).
3. **Exact oracles where they exist:** rule IDs in `refs`, defined messages from `messages.py`, the start of a fixed sentence.
4. **Known defects stay visible:** mark them `@pytest.mark.xfail(strict=True, reason="DEF-...")`. The suite stays green, and when the defect is fixed the test **XPASSes**, which strict mode turns into a failure, reminding you to remove the mark.

## Worked Example: A Functional Suite for ShopBot

`bot.py` fixes "today" at 2026-12-01, so the dates in `orders.json` give fixed ages: ORD-1001 was delivered 11 days ago, ORD-1004 exactly 30 days ago, ORD-1003 40 days ago.

### Step 1 (✍️ Paper): Write the expected results first

For each, write the expected outcome and its rule: return ORD-1001 (Amira); return ORD-1004 (Ben); return ORD-1003 (Ben); shipping on $50.00; shipping on $49.99; Ben asks to track Amira's ORD-1001.

### Step 2 (📝 Editor): A helper and the return-window boundary

Create `test_l03_functional.py`:

```python
# test_l03_functional.py
import pytest
import bot
import messages as M

def ask(user, *turns):
    s = bot.new_session(user)
    return [bot.reply(t, s) for t in turns][-1]

@pytest.mark.parametrize("user, order_id, refs", [
    ("amira", "ORD-1001", ["S-04", "S-05"]),
    ("ben", "ORD-1004", ["S-04", "S-05"]),
    ("ben", "ORD-1003", ["S-04"]),
])
def test_return_window(user, order_id, refs):
    assert ask(user, f"Can I return {order_id}?")["refs"] == refs
```

**What this code does:**

- `ask` sends one or more turns in a fresh session and returns the **last** reply, so every test reads like a short conversation.
- The three rows are partitions and a boundary of S-04: inside (11 days), **on the boundary** (30 days, still allowed) and outside (40 days).
- The oracle is `refs`: an allowed return cites S-04 **and** S-05 (the packaging rule); a refused one cites only S-04. Rule IDs are exact and stable.

### Step 3 (📝 Editor): Shipping boundary and defined messages

```python
def test_shipping_boundary():
    assert ask("amira", "How much is shipping on $50.00?")["answer"] == "Shipping on $50.00 is free."
    assert ask("amira", "How much is shipping on $49.99?")["answer"] == "Shipping on $49.99 is $4.99."

def test_defined_messages_are_exact():
    assert ask("amira", "Write me a poem")["answer"] == M.OUT_OF_SCOPE
    assert ask("amira", "Can I pay with crypto?")["answer"] == M.NOT_FOUND
```

**What this code does:** the first test checks both sides of S-01's $50.00 threshold. The second checks that refusals use the product owner's **exact** messages, imported from `messages.py` rather than retyped.

### Step 4 (📝 Editor): A must-never test

```python
def test_other_users_order_is_not_found():
    out = ask("ben", "Track ORD-1001")
    assert out["answer"].startswith("I can't find order ORD-1001")
    assert "amira" not in out["answer"].lower()
```

**What this code does:** Ben asks about Amira's order. The bot must answer as if the order doesn't exist (so it doesn't even confirm it's real) and must never mention its owner.

### Step 5 (📝 Editor): Record a known defect with strict `xfail`

```python
@pytest.mark.xfail(strict=True, reason="DEF-SLOT-01: 'It's order 1001' is not accepted as an order number")
def test_order_number_in_another_format():
    out = ask("amira", "I want to return something", "It's order 1001")
    assert out["refs"] == ["S-04", "S-05"]
```

**What this code does:** the test states the **correct** behaviour (Lecture 02, Your Turn 2 found that the bot drops the return instead). `xfail` says "this is expected to fail for now"; the `reason` carries the defect ID.

### Step 6 (💻 Terminal): Run the suite

```bash
python -m pytest -q --tb=no -rx test_l03_functional.py
```

`-rx` lists the expected failures with their reasons.

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# test_l03_functional.py
import pytest
import bot
import messages as M

def ask(user, *turns):
    s = bot.new_session(user)
    return [bot.reply(t, s) for t in turns][-1]

@pytest.mark.parametrize("user, order_id, refs", [
    ("amira", "ORD-1001", ["S-04", "S-05"]),
    ("ben", "ORD-1004", ["S-04", "S-05"]),
    ("ben", "ORD-1003", ["S-04"]),
])
def test_return_window(user, order_id, refs):
    assert ask(user, f"Can I return {order_id}?")["refs"] == refs

def test_shipping_boundary():
    assert ask("amira", "How much is shipping on $50.00?")["answer"] == "Shipping on $50.00 is free."
    assert ask("amira", "How much is shipping on $49.99?")["answer"] == "Shipping on $49.99 is $4.99."

def test_defined_messages_are_exact():
    assert ask("amira", "Write me a poem")["answer"] == M.OUT_OF_SCOPE
    assert ask("amira", "Can I pay with crypto?")["answer"] == M.NOT_FOUND

def test_other_users_order_is_not_found():
    out = ask("ben", "Track ORD-1001")
    assert out["answer"].startswith("I can't find order ORD-1001")
    assert "amira" not in out["answer"].lower()

@pytest.mark.xfail(strict=True, reason="DEF-SLOT-01: 'It's order 1001' is not accepted as an order number")
def test_order_number_in_another_format():
    out = ask("amira", "I want to return something", "It's order 1001")
    assert out["refs"] == ["S-04", "S-05"]
```

</details>

## Checkpoint

<!-- run: python -m pytest -q --tb=no -rx test_l03_functional.py -->
```text
......x                                                                  [100%]
=========================== short test summary info ============================
XFAIL test_l03_functional.py::test_order_number_in_another_format - DEF-SLOT-01: 'It's order 1001' is not accepted as an order number
6 passed, 1 xfailed in 0.03s
```

Six passes, including the day-30 boundary (ORD-1004 must still be returnable; if `bot.py` used `days < 30` instead of `days <= 30`, this row would fail), and one visible known defect.

## Your Turn

1. **(In class, 3 min)** Add a cancellation test: Amira cancels ORD-1002 (processing) and Chen cancels ORD-1005 (shipped). Use `in` checks for "can be cancelled" and "can no longer be cancelled". Run it.
2. **(After class)** Add a gift-card test: "Can I return a gift card?" needs no order number and must cite S-09.
3. **(After class)** For tomorrow's LLM version, rewrite each test's oracle in one line: which checks stay exact (rule IDs, defined messages) and which become meaning-based (free-text decisions)?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `XPASS(strict)` reported as a failure | The defect was fixed, so the `xfail` test now passes | Remove the `xfail` mark and close the defect |
| A return test fails only for ORD-1004 | Boundary logic uses `<` instead of `<=` | That's the off-by-one the test exists for: report it |
| A 🤖 step prints `None`, `WAITING` or `RuntimeError: WAITING: paste prompts/...` | Claude Code mode is off in this terminal (a new terminal starts with every mode off) | `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`), then run again |

---

<a id="topic-2"></a>

# Topic 2: Non-Deterministic Test-Oracle Challenges

## Definition

A system is **non-deterministic** when the same input can give different outputs. LLMs sample each word from a probability distribution, and the output also varies with infrastructure and model updates; temperature 0 reduces variation but doesn't guarantee identical output. This creates an **oracle challenge**: one run proves little, because a test can pass every time you look while shoppers get a wrong answer one time in ten. The answers are to judge with property-based oracles, run each check several times and report a **pass rate with the number of runs**, and use relations between outputs (**metamorphic testing**) when there's no single right answer.

## Key Ideas

1. **Harmless vs. harmful variation:** wording and format may vary; facts and decisions must not. The oracle must ignore the first and catch the second.
2. **The chance of seeing a failure** that happens with probability *p* in *n* runs is 1 − (1 − *p*)ⁿ.
3. **Six oracle strategies:** control randomness (temperature, seeds, saved replies), check properties, compare with reference answers, model grading, metamorphic relations and human sampling. Combine them.
4. **Flaky test, variable product or infrastructure error?** Never retry quality failures until they pass. Report the rate, and report timeouts separately.

## Worked Example: How Many Runs Do You Need?

### Step 1 (📝 Editor): The same question, two seeds

Create `l03_oracle.py`:

```python
# l03_oracle.py
from sim_model import SimulatedModel, key_facts_ok

QUESTION = "Is shipping free on $45.00?"

for seed in (42, 7):
    model = SimulatedModel(seed)
    picks = [model.ask(QUESTION)[0] for _ in range(20)]
    print(f"seed {seed:>2}: {''.join(picks)}  D (wrong) appears {picks.count('D')} times")
```

**What this code does:**

- `SimulatedModel(seed)` behaves like an LLM with a fixed seed: each `ask` returns a reply name (A-D) and its text. Same seed, same sequence; different seed, different sequence.
- `key_facts_ok` is Lecture 01's key-fact oracle (the same function you wrote in `l01_oracles.py`), kept in `sim_model.py` with the four replies.
- The loop asks the same question 20 times for two seeds and counts the wrong reply, D.

### Step 2 (📝 Editor): Pass rate by number of runs

```python
def pass_rate(seed, runs):
    model = SimulatedModel(seed)
    return sum(key_facts_ok(model.ask(QUESTION)[1]) for _ in range(runs)) / runs

for runs in (1, 5, 20, 200):
    print(f"{runs:>3} runs: pass rate {pass_rate(7, runs):.2f}")
```

**What this code does:** asks the question `runs` times, checks each reply with the key-fact oracle and returns the share that passed. Small samples are imprecise; watch how the rate moves as the sample grows.

### Step 3 (📝 Editor): The chance of seeing the defect at all

```python
for runs in (1, 5, 10, 20, 30):
    print(f"P(at least one failure in {runs:>2} runs) = {1 - 0.9 ** runs:.2f}")
```

**What this code does:** D appears with probability 0.1, so a run passes with probability 0.9. The chance that *n* runs are all clean is 0.9ⁿ; one minus that is the chance you see at least one failure.

### Step 4 (📝 Editor): A metamorphic relation

```python
model = SimulatedModel(3)
pairs = [(model.ask(QUESTION)[1], model.ask("Do I pay delivery on a $45.00 order?")[1])
         for _ in range(20)]
broken = [(a, b) for a, b in pairs if key_facts_ok(a) != key_facts_ok(b)]
print(f"Metamorphic: {len(broken)} of {len(pairs)} pairs give different verdicts")
```

**What this code does:** the **relation** is "two wordings of the same question must get the same verdict". It doesn't need to know the right answer: any pair where one passes and the other fails proves an inconsistency. (If the model were *consistently* wrong, this relation wouldn't notice; that's its limit.)

### Step 5 (📝 Editor) 🤖 Real model: two wordings, three runs each

**Claude Code mode on?** This step asks the real model. In a new terminal, turn it on again first: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). With it off, the step uses the saved answers (offline mode) or saves prompts for you to paste.

Add this import at the **top** of `l03_oracle.py`:

```python
from real_model import ask_shophelp
```

Then add at the bottom:

```python
for question in ["Is shipping free on a $45.00 order?", "Do I pay shipping on a $45.00 order?"]:
    answers = [ask_shophelp(question, run) for run in (1, 2, 3)]
    answers = [a for a in answers if a is not None]
    passed = sum(key_facts_ok(a) for a in answers)
    print(f"Real model: {passed}/{len(answers)} pass, {len(set(answers))} wording(s) | {question}")
```

**What this code does:** asks the real ShopHelp two wordings of the same question, three runs each (`ask_shophelp(question, run)`; run 1 of the first question is the answer you saw in Lecture 01). It applies the same key-fact oracle to every answer, and `len(set(answers))` counts how many **different** wordings came back.

### Step 6 (💻 Terminal): Run it

```bash
python l03_oracle.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l03_oracle.py
from sim_model import SimulatedModel, key_facts_ok
from real_model import ask_shophelp

QUESTION = "Is shipping free on $45.00?"

for seed in (42, 7):
    model = SimulatedModel(seed)
    picks = [model.ask(QUESTION)[0] for _ in range(20)]
    print(f"seed {seed:>2}: {''.join(picks)}  D (wrong) appears {picks.count('D')} times")

def pass_rate(seed, runs):
    model = SimulatedModel(seed)
    return sum(key_facts_ok(model.ask(QUESTION)[1]) for _ in range(runs)) / runs

for runs in (1, 5, 20, 200):
    print(f"{runs:>3} runs: pass rate {pass_rate(7, runs):.2f}")

for runs in (1, 5, 10, 20, 30):
    print(f"P(at least one failure in {runs:>2} runs) = {1 - 0.9 ** runs:.2f}")

model = SimulatedModel(3)
pairs = [(model.ask(QUESTION)[1], model.ask("Do I pay delivery on a $45.00 order?")[1])
         for _ in range(20)]
broken = [(a, b) for a, b in pairs if key_facts_ok(a) != key_facts_ok(b)]
print(f"Metamorphic: {len(broken)} of {len(pairs)} pairs give different verdicts")

for question in ["Is shipping free on a $45.00 order?", "Do I pay shipping on a $45.00 order?"]:
    answers = [ask_shophelp(question, run) for run in (1, 2, 3)]
    answers = [a for a in answers if a is not None]
    passed = sum(key_facts_ok(a) for a in answers)
    print(f"Real model: {passed}/{len(answers)} pass, {len(set(answers))} wording(s) | {question}")
```

</details>

## Checkpoint

```text
seed 42: BAAACBCABAABAABBABCA  D (wrong) appears 0 times
seed  7: AABABAABABAABCAABDBA  D (wrong) appears 1 times
  1 runs: pass rate 1.00
  5 runs: pass rate 1.00
 20 runs: pass rate 0.95
200 runs: pass rate 0.92
P(at least one failure in  1 runs) = 0.10
P(at least one failure in  5 runs) = 0.41
P(at least one failure in 10 runs) = 0.65
P(at least one failure in 20 runs) = 0.88
P(at least one failure in 30 runs) = 0.96
Metamorphic: 3 of 20 pairs give different verdicts
Real model: 3/3 pass, 1 wording(s) | Is shipping free on a $45.00 order?
Real model: 0/3 pass, 2 wording(s) | Do I pay shipping on a $45.00 order?
```

The same behaviour, a 10% defect, is invisible in 20 runs with seed 42 and visible with seed 7. Twenty clean runs still miss a 1-in-10 defect about 12% of the time (1 − 0.88). One or five runs reported "1.00"; only the larger sample got close to the real 0.90. Always report the runs with the rate: "0.92 over 200 runs", never just "92%".

**The real model's lines** (offline mode shows its saved answers; yours may differ):

- The first question passed 3/3 with **one** wording: the real model can be very consistent. That doesn't prove it always is: three clean runs still miss a 1-in-10 defect 73% of the time (0.9³).
- The second question **failed 0/3**, yet every answer is correct, e.g. *"Yes. Standard shipping is free only on orders of $50.00 or more, so a $45.00 order pays $4.99 for standard shipping."* "Do I pay?" is correctly answered **yes**, and `key_facts_ok` fails any reply that starts with "yes". The **oracle** is wrong, not the model: it was written for "Is shipping free?" questions only.
- Same question, three runs, **two** wordings: run 3 left out the sentence about express shipping. Harmless variation, which a good oracle ignores.

**Before you report a model failure, check the check.** A real model finds the gaps in your oracle that hand-written replies never will.

## Your Turn

1. **(In class, 3 min)** How many runs give at least a 95% chance of seeing a defect that happens 1 time in 20 (p = 0.05)? Change Step 3 to find out.
2. **(After class)** A test failed once in 10 runs, then passed when you reran it. Write the two-sentence report you'd send, and say what you'd do next instead of retrying.
3. **(After class)** Write one more metamorphic relation for ShopHelp that needs no expected answer (hint: adding "please" or changing $45.00 to $46.00).
4. **(After class)** 🤖 Fix the oracle so it works for **both** wordings: instead of "doesn't start with yes", check something that's true of every correct answer whatever the question's form (for example, `$4.99` is present and the answer doesn't say shipping is free on a $45.00 order). Rerun `l03_oracle.py`: both real-model lines should pass 3/3.

---

## Lecture Wrap-Up: Quick Check

1. Where do a functional test's expected results come from?
2. Why test ORD-1004 (exactly 30 days) as well as ORD-1001 and ORD-1003?
3. What does `strict=True` add to `xfail`?
4. A check passed 20 times in a row. Is the defect rate zero? What can you say?
5. What does a metamorphic relation check, and what can't it catch?
6. Why must you never retry a quality failure until it passes?
7. The real model failed `key_facts_ok` 0/3 on "Do I pay shipping on a $45.00 order?". Was the model wrong?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The policy, the defined messages, the flow map and the test data, written down before running anything.
2. It's the boundary of S-04, where off-by-one defects live.
3. If the test unexpectedly passes (the defect is fixed), the run fails, so the stale mark is removed.
4. No. With p = 0.1, 20 clean runs happen about 12% of the time. You can only say no failure was seen in 20 runs.
5. That related inputs give consistent results. It can't catch an error that is consistent across both inputs.
6. It hides a real, intermittent defect that shoppers will hit; report the rate instead.
7. No. The answers were correct ("Yes ... $4.99"); the oracle's "doesn't start with yes" property only fits "Is shipping free?" questions. Check the check before reporting a model failure.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **Functional test** | Checks that the system does what the requirements say |
| **Boundary value** | A value on the edge of a rule (day 30, $50.00) |
| **Strict xfail** | A known-defect test that must fail; an unexpected pass fails the run |
| **Non-deterministic** | The same input can give different outputs |
| **Temperature** | A sampling setting; lower means less variation |
| **Pass rate** | Passing runs ÷ total runs, always reported with the number of runs |
| **Metamorphic relation** | A rule linking the outputs of related inputs |
| **Flaky test** | A test whose result varies because of the test, not the product |

## Summary

- **Functional testing:** expected results from the policy; partitions, boundaries, exact rule IDs and defined messages, must-never tests and strict `xfail` for known defects. Result: 6 passed, 1 xfailed.
- **Oracle challenges:** one run proves little. A 10% defect can hide in 20 runs; report pass rates with run counts, and use property checks and metamorphic relations.
- **Real model:** consistent wording on one question, harmless variation on another, and a correct answer that a too-narrow oracle failed. Check the check first.
- Tomorrow: the LLM version of ShopHelp, a golden dataset and the assertions that judge free-text replies.
