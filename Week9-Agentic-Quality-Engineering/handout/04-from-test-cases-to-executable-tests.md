# Week 09 · Lecture 04: From Test Cases to Executable Tests

**Topics:**

1. [Test Data Generation Agent](#topic-1)
2. [Playwright Script Generation Agent](#topic-2)
3. [Mapping Agent Output to Executable Tests](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/04-from-test-cases-to-executable-tests`** folder into your `week09` folder, **keeping its name**. It contains everything this lecture needs, including the finished Lecture 03 code and US-205's version 2 design.
> 2. Open the folder in VS Code and open a terminal (*Terminal → New Terminal*).
> 3. Check Playwright for pytest is installed, as in Week 4: `python -m pytest --version` and `playwright --version`. If either is missing, run `pip install pytest-playwright`, then `playwright install chromium`.
> 4. Turn on Claude Code mode for this terminal: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`).

---

## Today in One Picture

```text
   L01–02            ★ L03–04                  L05–06              L07–08
 ┌───────────┐      ┌─────────────────────┐   ┌──────────────┐   ┌──────────────────┐
 │ CHAIN     │ ───► │ requirements → test │──►│ API testing  │──►│ CI/CD pipeline   │
 │ agents +  │      │ cases → Playwright  │   │ agent        │   │ + report agent   │
 │ gates     │      │ tests               │   │              │   │                  │
 └───────────┘      └─────────────────────┘   └──────────────┘   └──────────────────┘
                    ★ you are here: from test cases to tests that really run
```

Lecture 03 ended with five test cases for US-205 (`designs/US-205-v2.json`). Today two agents turn them into **Playwright tests** that run against the shop page:

```text
designs/US-205-v2.json ──► TestDataPlanner ──► gate: our own rule ──► ScriptWriter ──► gate: PW1–PW5 ──► tests/test_us_205.py ──► pytest
                            (exact data)        (the oracle)           (test code)      (checks the code)   (one generated file)
```

**Files you change today: 2.**

| File | Your part | Topic |
|---|---|---|
| `plan_data.py` | US-205's discount rule: the **oracle** that checks the AI's expected totals | Topic 1 |
| `make_tests.py` | Two rules of the code gate (PW3, PW5); the traceability comment above each test | Topics 2, 3 |

Everything else is ready-made: read it, don't change it.

---

## How to Use This Handout

**Every step tells you where to do it:**

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Read or edit a file in your lecture folder |
| 💻 **Terminal** | Terminal, inside the `04-from-test-cases-to-executable-tests` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Every topic has the same shape:** 💡 **The idea** · 🧠 **What's AI about this?** · ✏️ **Your part** · ▶️ **Run it** · ✅ **Check it**.

> **Real answers differ.** Claude's data rows and test code will look different from the saved replies, for example other variable names or another order of steps. That's fine, as long as they pass the gates **and** the tests. **✅ Check it** says what to look for. Offline mode (`$env:AI_OFFLINE = "1"`) gives exactly the handout's output; practice mode (`$env:AI_OFFLINE = "trouble"`) gives the planned bad answers.

### Your Lecture Folder

```text
04-from-test-cases-to-executable-tests/
├── plan_data.py        ✏️ YOUR PART ×1   test data + our own rule (Topic 1)
├── make_tests.py       ✏️ YOUR PART ×2   test code + its gate, into one test file (Topics 2, 3)
│
├── designs/US-205-v2.json   (ready-made)  the five test cases to automate (from Lecture 03)
├── data_planner.md     (ready-made)  TestDataPlanner's instructions (D1–D5): new today
├── script_writer.md    (ready-made)  ScriptWriter's instructions (PW1–PW6): new today
├── locators.json       (ready-made)  the locator map: how to find each element of the page
├── shop/cart.html      (ready-made)  the shop's cart page that the tests run against
├── tests/conftest.py   (ready-made)  gives each test the address of the shop page (shop_url)
├── agents.py           (ready-made)  now also loads DATA_PLANNER, SCRIPT_WRITER, LOCATORS, and python_code()
│
├── requirements.py, coverage.py, chain.py, retry.py, ...   (Lectures 01–03)
│
├── runs/US-205/2-data-v2.json   (created)  the checked test data
├── tests/test_us_205.py         (created)  the generated Playwright tests
```

---

## Learning Objectives

By the end of this lecture you will be able to:

- Explain why an AI's **expected results** must be checked by an **independent oracle**, and write one.
- Explain how an AI writing test code can produce **flaky** or **brittle** tests, and gate its code before it runs.
- Map agent output into one runnable test file with **traceability** back to the requirements.

---

<a id="topic-1"></a>

# Topic 1: Test Data Generation Agent

## 💡 The Idea

A **test data generation agent** gives each test case the **exact** values a script needs. A test case says "SAVE10 on exactly $50.00"; its data says:

```text
subtotal "50.00"   codes ["SAVE10"]   expected_total "45.00"
```

"About $50" can't be typed into a form, so data has fixed formats: `"50.00"`, not `"$50"` or `"50"`. And each data row belongs to one test case, **joined by ID** (rule D1), as in Lecture 01.

The **expected values** are the risky part. If they're wrong, every test built on them checks the wrong thing, and passes or fails for the wrong reason. As a tester you know what protects you from that: an **oracle**, the thing that tells you the right answer. Here, the oracle is a few lines of code that apply US-205's rule, written by us, from the story.

## 🧠 What's AI About This?

- **LLMs are weak at exact arithmetic.** A language model predicts likely text, and "$44.00" looks almost as likely as "$45.00". It doesn't calculate unless it's made to. So an AI's expected total is a **claim**, not a fact.
- **The AI can't be its own oracle.** Asking the same agent "are you sure?" checks nothing. The check must be **independent**: our code, applying the story's rule.
- **The oracle comes from the story, not the shop.** If you copied the shop's code into the oracle, a bug in the shop would be "expected" too.

## Step 1 (✍️ Paper): Work Out the Expected Totals

Open `designs/US-205-v2.json`. For each test case, write the subtotal, the codes typed, and the total the shop should show. (Rule: SAVE10 takes 10% off a subtotal of $50.00 or more; anything else leaves the total unchanged; a second coupon is rejected.)

## Step 2 (📝 Editor): Read `data_planner.md` and `plan_data.py`

Open `data_planner.md`: find rules D1–D5 and the output format.

Then read `plan_data.py`. The bottom part sends the five test cases to the data planner, checks the answer with `check_data`, and saves it as `runs/US-205/2-data-v2.json`. `check_data` is the gate:

- **D1**: one data row per test case (`count`, as in Lecture 01's gate 2).
- **D4**: every row's `expected_total` must equal what **`expected_total(subtotal, codes)`** gives: our oracle.

## Step 3 (✏️ Your Part): Write the Oracle

Find **YOUR PART (Topic 1)** in `expected_total()`. The function already turns the subtotal into **cents** (`"50.00"` → `5000`) and turns cents back into text with two decimals at the end. Money is done in whole cents so it's exact (try `0.1 + 0.2` in Python to see why).

✏️ Write the rule in between: if `codes` isn't empty, the **first** code is `"SAVE10"`, and `cents` is at least `5000`, take 10% off: `cents = round(cents * 0.9)`.

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: `codes[0]` is the first code typed. Three conditions joined with `and`.

```python
    if codes and codes[0] == "SAVE10" and cents >= 5000:
        cents = round(cents * 0.9)
```

Only the **first** code counts: a second coupon is rejected (AC4), so SAVE10 then WELCOME5 still gives 10% off.

</details>

## Step 4 (💻 Terminal): ▶️ Run It

Try it **before** you write the rule, then again after:

```bash
python plan_data.py
```

## ✅ Check It

**Before your rule:** `US-205 | FAILED | data: D4: TC-205-01 expects $45.00, the rule gives $50.00; ...`. The AI was right, and our empty oracle disagreed. The gate trusts **our rule**, never the AI.

**After your rule (Claude Code):** five lines, one per test case, each with a subtotal, the codes and an expected total. The totals must be $45.00, $49.99, $60.00, $54.00 and $90.00 (the gate makes sure of that); Claude's subtotals for some cases may differ, for example $75.00 instead of $60.00 for the unknown-code test.

**In offline mode, exactly:**

```text
TC-205-01 | $50.00 | SAVE10 | expects $45.00
TC-205-02 | $49.99 | SAVE10 | expects $49.99
TC-205-03 | $60.00 | BOGUS | expects $60.00
TC-205-04 | $60.00 | SAVE10 then WELCOME5 | expects $54.00
TC-205-05 | $100.00 | SAVE10 | expects $90.00
```

**Step 1 answer:** $45.00, $49.99, $60.00, $54.00 (the second coupon is rejected, so SAVE10 stays), $90.00.

## Step 5 (💻 Terminal) (instructor demo): A Wrong Total

In practice mode (`$env:AI_OFFLINE = "trouble"`), the data planner says TC-205-01 should total $44.00. ✍️ Predict the output, then run `python plan_data.py`:

```text
US-205 | FAILED | data: D4: TC-205-01 expects $44.00, the rule gives $45.00
```

Switch back (Claude Code or offline mode) and run `python plan_data.py` again before Topic 2: the next steps need `runs/US-205/2-data-v2.json`.

## Your Turn

1. **(In class)** Why does `expected_total` work in cents instead of dollars? (Hint: in Python, try `0.1 + 0.2`.)
2. **(After class)** Add a check for rule D5: when a test case's expected result contains a message in quotes, its data row's `expected_message` must be that exact text.
3. **(After class)** Why would it be wrong to write the oracle by copying the calculation from `shop/cart.html`?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| D4 for every discounted row | The rule is missing, or one condition is wrong | Check all three conditions (Step 3) |
| D4 for every row | `expected_total` returns `"45.0"` instead of `"45.00"` | Keep the `:.2f` in the `return` line |
| `KeyError: 'codes'` | Claude used a different key | A real agent mistake: delete its reply in `replies/data_planner/` and run again, or make `data_planner.md` stricter |

---

<a id="topic-2"></a>

# Topic 2: Playwright Script Generation Agent

## 💡 The Idea

A **Playwright script generation agent** turns one test case and its data into **one Playwright test**: Python code that opens the shop page, types the codes, clicks Apply and checks what appears. One test case → one test function, named after it: `TC-205-01` → `test_tc_205_01`.

As a tester you know two classic ways a UI test goes wrong:

- **Brittle locators**: `#coupon` breaks as soon as a developer renames an ID.
- **Fixed waits**: `time.sleep(1)` is too short on a slow day (**flaky**) and wastes time on a fast one. Playwright already **auto-waits** (Week 4).

So the agent gets a **locator map** (`locators.json`: exactly how to find each element, e.g. `page.get_by_label("Coupon code")`) and strict rules, and a gate checks the code **before** anything runs:

| Rule | The code must… |
|---|---|
| PW1 | Be named after the test case |
| PW2 | Open the shop page first |
| PW3 | Use **only** the locator map: no `page.locator(...)` with CSS or XPath |
| PW4 | Have at least one `expect(...)` |
| PW5 | Never wait for a fixed time: no `time.sleep`, no `wait_for_timeout` |

## 🧠 What's AI About This?

- **An LLM writes code that looks like the code it has seen most.** Plenty of test code on the internet uses `#id` selectors and `sleep`, so that's what an AI tends to write, unless it's told otherwise and checked.
- **An AI invents what it doesn't know.** Without the locator map, it would guess the page's IDs and buttons. The map gives it the facts, so it doesn't have to guess.
- **Generated code is checked before it runs.** Code is just text, so the gate checks it with simple text searches. But **a passing gate isn't a correct test**: a person still reads each generated test once, the way you'd review a teammate's code.

## Step 1 (📝 Editor): Read the Rules, the Map and the Page

Open `script_writer.md` and `locators.json`. Then open `shop/cart.html` in your browser (double-click it), add `?subtotal=50.00` to the address, and try SAVE10.

## Step 2 (✍️ Paper): Review a Bad Script by Hand

This is the practice-mode reply for TC-205-02. Which rules does it break?

```python
import time

def test_tc_205_02(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=49.99")
    page.locator("#coupon").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    time.sleep(1)
    expect(page.get_by_test_id("message")).to_have_text("Spend $50.00 to use SAVE10")
```

## Step 3 (📝 Editor): Read `make_tests.py`

For each test case, the script writer gets the test case, its data (joined on ID) and the locator map. It's called with `ask`, not `ask_json`, because its reply is **code**, not JSON; `python_code(reply)` keeps only the code inside the ```` ```python ```` block. Then `check_script` checks it, and every checked function is added to `tests/test_us_205.py`.

## Step 4 (✏️ Your Part): Write PW3 and PW5

Find **YOUR PART (Topic 2)** in `check_script()`. PW1, PW2 and PW4 are ready-made above it. Each is a text search in `code`, for example:

```python
    if "expect(" not in code:
        problems.append("PW4: it has no expect(...) assertion")
```

✏️ Write **PW3** (the code contains `page.locator(`) and **PW5** (the code contains `time.sleep` **or** `wait_for_timeout`), with the messages `PW3: it uses a CSS/XPath locator instead of the locator map` and `PW5: it waits for a fixed time`.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
    if "page.locator(" in code:
        problems.append("PW3: it uses a CSS/XPath locator instead of the locator map")
    if "time.sleep" in code or "wait_for_timeout" in code:
        problems.append("PW5: it waits for a fixed time")
```

</details>

## Step 5 (💻 Terminal): ▶️ Run It, Then Try Practice Mode

```bash
python make_tests.py
```

Then run it once in practice mode (`$env:AI_OFFLINE = "trouble"`) and compare with your Step 2 answer. Switch back afterwards, and run `python make_tests.py` again so the test file is complete.

## ✅ Check It

**What to look for (Claude Code):** five lines, each `OK`, with the acceptance criteria each test checks. Open `replies/script_writer/` and read one test: does it use only locators from the map? Your code will differ from the saved replies; what matters is that it passes the gate here, and the tests in Topic 3.

**In offline mode, exactly:**

```text
TC-205-01 | OK | checks AC1
TC-205-02 | OK | checks AC2
TC-205-03 | OK | checks AC3
TC-205-04 | OK | checks AC4
TC-205-05 | OK | checks AC1
Saved tests/test_us_205.py
```

**Practice mode:**

```text
TC-205-02 | FAILED | PW3: it uses a CSS/XPath locator instead of the locator map; PW5: it waits for a fixed time
```

(Before your part, practice mode says `TC-205-02 | OK`: the bad script would have slipped into the test file.)

**Step 2 answer:** PW3 (`page.locator("#coupon")`) and PW5 (`time.sleep(1)`). It also breaks PW6 (it imports `time`), and it never checks the **total**. The gate can't see that last one: a person has to.

## Your Turn

1. **(In class)** Open `replies/script_writer/TC-205-04.txt` (or the saved reply). Read the test line by line: does it really check what TC-205-04 says?
2. **(After class)** The practice-mode script doesn't check the **total**, only the message. Add a gate check that every script has an `expect` on `get_by_test_id("total")`. Give it a new ID (PW7) and add the rule to `script_writer.md`.
3. **(After class)** Why is `time.sleep(1)` a bad idea even when the test passes?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `FileNotFoundError: runs/US-205/2-data-v2.json` | Topic 1 didn't finish, or the data was deleted (e.g. by `test_chain.py`, which clears `runs/`) | Run `python plan_data.py` again |
| PW1 although the name looks right | Claude named it e.g. `test_TC_205_01` | The name must be lower case; delete the reply and run again, or make the rule clearer |
| Every test case shows `WAITING` | Claude Code mode is off in this terminal | `$env:AI_CLAUDE_CODE = "1"`, then run again |

---

<a id="topic-3"></a>

# Topic 3: Mapping Agent Output to Executable Tests

## 💡 The Idea

**Mapping** turns agent output into something the test runner understands, while keeping the link back to where it came from. Every checked script becomes a function in **one** test file, `tests/test_us_205.py`, and above each function a comment records its test case and the acceptance criteria it checks:

```text
test_tc_205_04  ←  TC-205-04  ←  AC4  ←  US-205 v2
```

That's **traceability**: when a test fails, you see at once which part of the requirement is broken.

Two rules for a generated file:

1. **Never edit it by hand.** The next run overwrites it. Fix the design, the data or the instructions, then generate it again.
2. **Only checked code goes in.** A script that failed its gate is left out and reported, never "fixed" quietly.

## 🧠 What's AI About This?

- **When an AI wrote the test, you need to know what it was meant to test.** A failing generated test could mean the shop is broken, or the AI wrote the wrong test. The traceability comment says what the test was **for**, so a person can tell which.
- **Agent output is regenerated, not patched.** Every live run can produce slightly different code. If you hand-patched the file, you'd lose the fix the next time an agent runs. Keeping the file generated keeps humans and agents from overwriting each other.

## Step 1 (📝 Editor): Read How the File Is Built

In `make_tests.py`, `parts` starts with the file's header: a "don't edit" note and the one import every test needs (that's why rule PW6 says the agent must not add imports). Each checked function is appended to `parts`, and at the end `"".join(parts)` is saved as `tests/test_us_205.py`.

## Step 2 (✏️ Your Part): Add the Traceability Comment

Find **YOUR PART (Topic 3)**. Right now each function is added on its own:

```python
    parts.append(f"\n\n{code}\n")
```

✏️ Change it so a comment line comes first, like `# TC-205-04 checks AC4: A second coupon is rejected`. You have `tc["id"]`, `tc["ac_ids"]` (a list, so join it with `", "`) and `tc["title"]`.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
    parts.append(f"\n\n# {tc['id']} checks {', '.join(tc['ac_ids'])}: {tc['title']}\n{code}\n")
```

Inside an f-string that uses double quotes, use single quotes for the keys: `tc['id']`.

</details>

## Step 3 (💻 Terminal): ▶️ Generate the File, Then Run the Tests

```bash
python make_tests.py
python -m pytest -v tests
```

Open `tests/test_us_205.py` and find the comment above `test_tc_205_04`.

## ✅ Check It

**What must match, whatever Claude wrote:** five tests, all **PASSED**:

```text
tests/test_us_205.py::test_tc_205_01[chromium] PASSED                    [ 20%]
tests/test_us_205.py::test_tc_205_02[chromium] PASSED                    [ 40%]
tests/test_us_205.py::test_tc_205_03[chromium] PASSED                    [ 60%]
tests/test_us_205.py::test_tc_205_04[chromium] PASSED                    [ 80%]
tests/test_us_205.py::test_tc_205_05[chromium] PASSED                    [100%]

5 passed
```

`[chromium]` is the browser pytest-playwright used. Every function in the file has a `# TC-... checks AC...` comment above it.

If a Claude-written test **fails** on the correct shop, read it: it's the AI's test that's wrong, not the shop. Delete its reply in `replies/script_writer/` and generate again, or tighten `script_writer.md`.

## Step 4 (📝 Editor, then 💻 Terminal) (instructor demo): Break the Shop

Back up `shop/cart.html`. In it, change `cents * 0.9` to `cents * 0.8` (a "20% off" bug). ✍️ Predict which tests fail and which acceptance criteria that points to. Run `python -m pytest -v tests`. Restore the backup.

**Result:** TC-205-01, TC-205-04 and TC-205-05 fail: the three tests that check a discounted total. Their comments say **AC1** and **AC4**, so the discount rule is the broken part of the story. TC-205-02 and TC-205-03 still pass: no discount is applied there.

## Your Turn

1. **(In class)** In Step 4, TC-205-04 is about AC4 (the second coupon), yet it failed because of the discount bug. Why? What does that tell you about tests that check more than one thing?
2. **(After class)** Edit `tests/test_us_205.py` by hand (change `$45.00` to `$46.00`), then run `python make_tests.py` again. What happened to your edit? Why is that the right behaviour?
3. **(After class)** Add a line at the end of `make_tests.py` that prints how many of the design's test cases made it into the file, e.g. `5 of 5 test cases automated`.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `fixture 'page' not found` | pytest-playwright isn't installed | `pip install pytest-playwright`, then `playwright install chromium` |
| `Executable doesn't exist` (browser) | The browser wasn't downloaded | `playwright install chromium` |
| `fixture 'shop_url' not found` | pytest was run from another folder | Run `python -m pytest -v tests` from the lecture folder, so `tests/conftest.py` is used |
| `SyntaxError` in `make_tests.py` | Quotes inside the f-string clash | Use single quotes inside: `tc['id']` |
| The file has fewer tests than the design | A script failed its gate (see its FAILED line), or you last ran practice mode | Fix the cause, switch modes back, and generate again |

---

## Lecture Wrap-Up: Quick Check

1. What is an oracle, and why is ours written in code rather than trusted from the AI?
2. Why can't the AI be its own oracle?
3. Why does the script writer get a locator map?
4. Name three things the code gate checks, and one thing it can't.
5. What does traceability mean for `test_tc_205_04`, and why does it matter more when an AI wrote the test?
6. Why must `tests/test_us_205.py` never be edited by hand?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Whatever tells you the right answer. An LLM predicts likely text and is weak at exact arithmetic, so its expected totals are claims; our code works out the total from the story's rule.
2. Asking the same agent again checks nothing independent: it can repeat the same mistake, sounding just as sure.
3. So it uses stable, agreed locators instead of guessing CSS selectors (from the code it has seen most) that break when the page changes.
4. Any three of: the function name (PW1), opening the page first (PW2), no CSS/XPath locators (PW3), at least one `expect` (PW4), no fixed waits (PW5). It can't tell whether the test checks the **right** thing: a person reads it.
5. It can be followed back: test function → TC-205-04 → AC4 → US-205 v2. When a generated test fails, you need to know what it was **for** to tell a shop bug from a wrong test.
6. It's generated: the next run of `make_tests.py` overwrites it. Fix the inputs instead and generate it again.

</details>

**Finished files** for this lecture are in `solutions/04-from-test-cases-to-executable-tests/`. Compare them with yours after class.

---

## Glossary

| Term | Meaning |
|---|---|
| **Test data** | The exact values a test uses: inputs and expected results |
| **Oracle** | Whatever tells you the right expected result; here, our own code for US-205's rule |
| **Independent check** | A check that doesn't rely on the thing being checked, e.g. our rule, not the AI's arithmetic |
| **Locator map** | A list of agreed ways to find each element of a page |
| **Brittle locator** | A locator that breaks when the page changes a little, e.g. `#coupon` |
| **Auto-waiting** | Playwright waits for elements by itself, so fixed waits aren't needed |
| **Mapping** | Turning agent output into a file the test runner can run |
| **Traceability** | Being able to follow a test back to its test case and acceptance criteria |
| **Generated file** | A file made by code; you change its inputs, never the file itself |

## Summary

- The **data planner** gives each test case exact data; **our own oracle**, written from the story, checks every expected total, because an LLM's arithmetic is a claim, not a fact.
- The **script writer** turns each test case into a Playwright test using the **locator map**; a **gate** checks the code for brittle locators and fixed waits before it runs, and a person still reads it.
- **Mapping** collects the checked tests into one generated file with **traceability** comments, and pytest runs them against the shop.
- Next lecture: the same idea for an **API**: an agent plans requests, and code sends them and checks the responses.
