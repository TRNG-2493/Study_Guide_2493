# Playwright Script Generation Agent

> **Goes with:** Lecture 04 (*From Test Cases to Executable Tests*), Topic 2, handout `04-from-test-cases-to-executable-tests.md`. **Folder:** `week09/04-from-test-cases-to-executable-tests/`. **Files:** `make_tests.py` (built in the lecture); `script_writer.md`, `locators.json`, `agents.py` (starter); `script_review_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a script generation agent does, and what typically goes wrong with AI-written browser tests.
- **Explain** how a locator map stops an agent guessing selectors.
- **Review** a generated script by hand against rules PW1–PW6.
- **Name** what `check_script` checks, and what only a person can see.
- **Treat** generated code as untrusted code: check it before running it.

## Why This Matters

In Weeks 4 and 5 you learned to write Playwright tests that are stable: user-facing locators, no fixed waits, real assertions. An AI writes a browser test in seconds, but it hasn't learned **your** standards. Ask it without rules and you get tests that run today and break next week: a CSS id a developer renames, a `sleep(2)` that's too short on a slow day, an assertion that passes whatever the page says.

A team that generates 400 tests without checks gets 400 tests nobody has read. The script writer in this lesson is fast **and** held to the same standards as a person, because its instructions say exactly what's allowed, and a gate checks every script **before** it runs.

## The Concept

### 1. What a script generation agent is

A **Playwright script generation agent** turns **one test case and its data** into **one test function**. Your **script writer** gets three things for each test case, joined by ID:

```python
    request = {"test_case": tc, "data": data[tc["id"]], "locators": LOCATORS}
    reply = ask("script_writer", SCRIPT_WRITER, json.dumps(request, indent=2), tc["id"])
```

The test case says **what** to test, the data row says **with which values**, and the locator map says **how to find each part of the page**. It uses `ask`, not `ask_json`: the reply is **code**, not JSON. `python_code(reply)` (ready-made in `agents.py`) keeps only what's inside the ```` ```python ```` block.

### 2. What a good reply looks like

The saved reply for TC-205-04:

```python
def test_tc_205_04(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=60.00")
    page.get_by_label("Coupon code").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    page.get_by_label("Coupon code").fill("WELCOME5")
    page.get_by_role("button", name="Apply").click()
    expect(page.get_by_test_id("message")).to_have_text("Only one coupon per order")
    expect(page.get_by_test_id("total")).to_have_text("$54.00")
```

Read it against its sources: `60.00` and both codes come from the data row; every locator comes from `locators.json`; the two `expect` lines check **both** facts from the PO's answer: the message, and SAVE10 still applied ($54.00). The name `test_tc_205_04` traces back to TC-205-04.

### 3. What goes wrong without rules

Here is the practice-mode reply for TC-205-02 (`$env:AI_OFFLINE = "trouble"`):

```python
import time

def test_tc_205_02(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=49.99")
    page.locator("#coupon").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    time.sleep(1)
    expect(page.get_by_test_id("message")).to_have_text("Spend $50.00 to use SAVE10")
```

It would probably pass today. Its problems:

1. **A fragile locator.** `#coupon` depends on an HTML id a developer may rename. The page still works; the test breaks.
2. **A fixed wait.** `time.sleep(1)` is too long when the page is fast and too short when it's slow: the classic cause of **flaky** tests. Playwright already **auto-waits** for elements (Week 4).
3. **An extra import and extra text.** PW6 says the function only; the test file already has its imports.
4. **Half the expected result.** TC-205-02 expects the total to **stay $49.99** and a message. This checks only the message.

Everything on that list is something you learned to avoid in Weeks 4 and 5. The agent hasn't learned it, so the instructions must say it and a gate must check it.

### 4. The locator map: no guessing

`locators.json` lists the **agreed** way to find each element of the cart page:

```json
{
  "coupon_input": "page.get_by_label(\"Coupon code\")",
  "apply_button": "page.get_by_role(\"button\", name=\"Apply\")",
  "message": "page.get_by_test_id(\"message\")",
  "total": "page.get_by_test_id(\"total\")"
}
```

These are the locators Playwright's documentation recommends: by **label**, by **role**, or by a **test id** that developers agree not to change. The agent copies them instead of inventing selectors. A second benefit: if the page changes (say the label becomes "Promo code"), you change the map **once** and regenerate, instead of hunting through every test.

### 5. The rules: PW1–PW6

`script_writer.md` turns your Week 4 habits into rules:

```text
- [PW1] Name the function test_ plus the test case id in lower case with underscores,
  e.g. TC-205-01 -> test_tc_205_01. Its parameters are (page: Page, shop_url).
- [PW2] Start with page.goto(shop_url + "?subtotal=<subtotal>").
- [PW3] Use only the locators you are given in "locators", written exactly as given.
  Never use page.locator() with CSS or XPath.
- [PW4] End with at least one expect(...) assertion: the expected total (as "$45.00")
  and, if there is one, the expected message.
- [PW5] Never wait with time.sleep() or page.wait_for_timeout(): Playwright waits by itself.
- [PW6] Reply with the function only, inside ONE ```python block. No imports, no explanation.
```

PW2 uses `shop_url`, a fixture in `tests/conftest.py`, never a hard-coded address: a test with `http://localhost:8000` in it works on one laptop only.

### 6. The gate: check code before running it

```python
def check_script(tc_id, code):
    """Gate for the script writer: rules PW1, PW2, PW3, PW4 and PW5 from script_writer.md."""
    problems = []
    if "def test_" + tc_id.lower().replace("-", "_") not in code:
        problems.append("PW1: the function name doesn't match the test case id")
    if "page.goto(shop_url" not in code:
        problems.append("PW2: it doesn't open the shop page first")
    if "page.locator(" in code:
        problems.append("PW3: it uses a CSS/XPath locator instead of the locator map")
    if "expect(" not in code:
        problems.append("PW4: it has no expect(...) assertion")
    if "time.sleep" in code or "wait_for_timeout" in code:
        problems.append("PW5: it waits for a fixed time")
    return problems
```

Code is just text, so each rule is an `in` check on that text. The gate runs **before** the code does: a script that breaks a rule never reaches the test file. In practice mode:

```text
TC-205-02 | FAILED | PW3: it uses a CSS/XPath locator instead of the locator map; PW5: it waits for a fixed time
```

### 7. What the gate can't see

Text checks are simple and fast, but they only see what they look for:

- **Other improvised locators.** PW3 looks for `page.locator(`. In a test, `page.get_by_text("Apply").click()` (not in the map) passed the gate **and** the tests.
- **Half an expected result.** "It has an `expect`" isn't "it checks the total". The practice-mode script above has one `expect` and misses the total.
- **The wrong element.** `expect(page.get_by_test_id("subtotal")).to_have_text(...)` passes PW4 but checks the wrong thing.
- **PW6.** `python_code` drops a sentence written before the code block, but `import time` is **inside** the block, and no check looks for imports. The practice script is caught only because of its `sleep` (PW5).

**A passing gate means the script has the right shape, not that it tests the right thing.** A person reads each **new kind** of generated test once, the way you'd review a teammate's code.

### 8. Generated code is untrusted code

A generated script is code you didn't write and haven't read. Running it lets it do whatever it contains: by mistake, or because of something odd in its input, it could delete files, call a real website or print a secret. Treat it like code from an unknown contributor:

- **Check before you run.** That's what `check_script` does. It could grow safety rules too: no `import os`, `subprocess` or `requests` in a UI test, because a UI test never needs them.
- **Run somewhere safe.** Against the demo page or a test environment, never production, and with no real passwords available.
- **Review the first of each kind.** Later scripts of the same kind can lean more on the gate.

### 9. When to use a script agent

**Use one when** steps are varied ("drag the item to the wishlist"), or you want a first draft for a new page. **Prefer plain code when** steps follow a small, fixed vocabulary (US-205's do: `Enter CODE`, `Click Apply`) and you need the same output every run. Many teams use both: code for the regular steps, an agent for the rest, and a person reviewing what the agent wrote. Lesson 06 returns to this choice.

**An illustrative scenario** (invented for this course): a team generated 400 Playwright tests in a week without a gate. Their CI went from 5% to 30% flaky runs. A search found 212 fixed waits and 90 CSS selectors on generated class names. A gate like `check_script`, plus regenerating the failing scripts, fixed it within two sprints.

### 10. Worked example: the gate, and four stricter checks

Section 7 listed what `check_script` can't see. This lesson-only script runs the gate on the five saved scripts, the practice-mode script and four broken versions of TC-205-02, next to four stricter checks written in the same file:

```python
# script_review_extra.py - the script gate on real and hand-made scripts, plus four stricter checks
import contextlib
import io
import os
import re

os.environ["AI_OFFLINE"] = "1"
with contextlib.redirect_stdout(io.StringIO()):    # make_tests.py runs when imported: hide its lines
    from make_tests import check_script
from agents import LOCATORS, python_code
from ai import read_file

MAP = set(LOCATORS.values())
UNSAFE = ["import os", "import subprocess", "import requests", "open(", "eval("]


def check_script_more(code):
    """Stricter checks, from this lesson: PW6, PW7, map-only locators, no unsafe code."""
    problems = []
    if re.search(r"^\s*(import|from)\s", code, re.M):
        problems.append("PW6: it has an import")
    if 'expect(page.get_by_test_id("total"))' not in code:
        problems.append("PW7: it doesn't check the total")
    for locator in re.findall(r'page\.get_by_\w+\([^)]*\)', code):
        if locator not in MAP:
            problems.append(f"MAP: {locator} isn't in locators.json")
    for word in UNSAFE:
        if word in code:
            problems.append(f"SAFE: it contains {word!r}")
    return problems


GOOD = python_code(read_file("saved_replies/script_writer/TC-205-02.txt"))
VARIANTS = {
    "saved TC-205-02": GOOD,
    "practice-mode TC-205-02": python_code(read_file("saved_replies_trouble/script_writer/TC-205-02.txt")),
    "button found by its text": GOOD.replace('page.get_by_role("button", name="Apply")',
                                             'page.get_by_text("Apply")'),
    "checks the subtotal, not the total": GOOD.replace('get_by_test_id("total")', 'get_by_test_id("subtotal")'),
    "imports os": "import os\n" + GOOD.replace("    page.goto", "    os.listdir('.')\n    page.goto", 1),
    "only the message": "\n".join(line for line in GOOD.splitlines() if 'get_by_test_id("total")' not in line),
}

print("The five saved scripts:")
for n in range(1, 6):
    tc_id = f"TC-205-0{n}"
    code = python_code(read_file(f"saved_replies/script_writer/{tc_id}.txt"))
    print(f"   {tc_id}: gate {check_script(tc_id, code) or 'ok'} | stricter {check_script_more(code) or 'ok'}")
print("TC-205-02, six versions:")
for name, code in VARIANTS.items():
    print(f"   {name}:")
    print(f"     gate:     {check_script('TC-205-02', code) or 'ok'}")
    print(f"     stricter: {check_script_more(code) or 'ok'}")
```

**What this code does:**

- It imports `check_script` from your `make_tests.py`. Like `plan_data.py`, that file runs when imported: offline, it asks the script writer for every test case and writes `tests/test_us_205.py` again, the same file as `python make_tests.py`. `redirect_stdout` hides its lines.
- **`check_script_more`** adds four checks:
  - **PW6:** no line starting with `import` or `from` (a regular expression with `re.M`, so `^` matches at the start of every line).
  - **PW7:** an `expect` on `get_by_test_id("total")`, the rule the handout's Your Turn 2 asks for.
  - **MAP:** every `page.get_by_...(...)` call must be one of the four strings in `locators.json`, exactly as written.
  - **SAFE:** none of a few words that a UI test never needs (`import os`, `subprocess`, `requests`, `open(`, `eval(`).
- `VARIANTS` holds TC-205-02 six ways: the saved script, the practice-mode script and four versions made by changing one thing in the saved one.

`python script_review_extra.py` prints:

```text
The five saved scripts:
   TC-205-01: gate ok | stricter ok
   TC-205-02: gate ok | stricter ok
   TC-205-03: gate ok | stricter ok
   TC-205-04: gate ok | stricter ok
   TC-205-05: gate ok | stricter ok
TC-205-02, six versions:
   saved TC-205-02:
     gate:     ok
     stricter: ok
   practice-mode TC-205-02:
     gate:     ['PW3: it uses a CSS/XPath locator instead of the locator map', 'PW5: it waits for a fixed time']
     stricter: ['PW6: it has an import', "PW7: it doesn't check the total"]
   button found by its text:
     gate:     ok
     stricter: ['MAP: page.get_by_text("Apply") isn\'t in locators.json']
   checks the subtotal, not the total:
     gate:     ok
     stricter: ["PW7: it doesn't check the total", 'MAP: page.get_by_test_id("subtotal") isn\'t in locators.json']
   imports os:
     gate:     ok
     stricter: ['PW6: it has an import', "SAFE: it contains 'import os'"]
   only the message:
     gate:     ok
     stricter: ["PW7: it doesn't check the total"]
```

### 11. Reading the results

All five saved scripts pass both the gate and the stricter checks, so the new checks don't reject good work. For the TC-205-02 versions:

| Version | Gate | Stricter checks | What's really wrong |
|---|---|---|---|
| Saved | ok | ok | Nothing |
| Practice mode | PW3, PW5 | PW6, PW7 | A CSS locator, a fixed wait, an import, no check of the total |
| Button found by its text | ok | MAP | A locator that's not in the map breaks if the button's text changes |
| Checks the subtotal, not the total | ok | PW7, MAP | It asserts on the wrong element, so a wrong total would pass |
| Imports `os` | ok | PW6, SAFE | Code a UI test never needs |
| Only the message | ok | PW7 | Half of the expected result |

The gate catches one version in five; the stricter checks catch all five, and between them the two sets of checks find **every** problem in the practice-mode script. The "checks the subtotal" version is the one to remember. It still checks the message, but no longer the total: the subtotal it checks never changes, whatever the coupon does. So a shop that showed the right message and still took 10% off $49.99 would pass it. (In a scratch run for this lesson, a shop changed to discount from $49.99 failed this version too, but only because that bug also changed the message.) A test that can't fail for the bug it was written for is worse than no test, because it looks like coverage.

### 12. What each stricter check costs

Every check has a blind spot or a false alarm. Knowing them decides whether a check belongs in the gate:

- **PW6 (imports):** precise and cheap. Generated tests never need their own imports, because the file header has them. Safe for the gate.
- **PW7 (the total):** right for US-205, where every test case has an expected total. On a page with no total (US-315's address book) it would be wrong. A rule like this belongs to one kind of test, so name it for that kind.
- **MAP (exact locators):** strict in a useful way, but it compares **text**. `page.get_by_label('Coupon code')` (single quotes) means exactly the same as the map's `page.get_by_label("Coupon code")` and would still be rejected. That's a false alarm you can live with, because PW3 already says *"written exactly as given"*, and a rejected script just goes back to the agent.
- **SAFE (a list of forbidden words):** the weakest of the four. A list of what's **forbidden** is never complete: `__import__("os")` contains none of the words. A stronger design lists what's **allowed** instead: a generated UI test may use only `page`, `expect`, `shop_url` and string values. Checking that properly means reading the code's structure with Python's `ast` module rather than searching its text. (That design isn't run in this session.) For untrusted code, Section 8's other habits matter more than any word list: run it only against the demo shop, never with real credentials.

The general rule: **a check that's precise and cheap goes in the gate; a check that's useful but noisy goes in the review as a hint; and safety never depends on one text check.**

### 13. Keeping instructions and gate in step

A rule only works if the agent is told it **and** code checks it. When you add PW7 to the gate, add it to `script_writer.md` too (the handout's Your Turn 2 does both). Otherwise the agent breaks a rule it was never given, and every failure is your instructions' fault, not the agent's.

Here is where each script-writer rule lives today, and where the lesson suggests it should:

| Rule | In `script_writer.md` | In `check_script` | Checked by a person |
|---|---|---|---|
| PW1 name | yes | yes | |
| PW2 open the page first | yes | yes | |
| PW3 only map locators | yes | partly (`page.locator(` only) | MAP check closes the gap |
| PW4 at least one `expect` | yes | yes | Whether it checks the **right** thing |
| PW5 no fixed waits | yes | yes | |
| PW6 function only | yes | no | PW6 check (or `python_code` plus an import check) |
| PW7 check the total | not yet | not yet | Add to both together |
| Tests the test case's meaning | | | Always a person |

Two habits follow. **Keep rule IDs identical** in the instructions and the gate, so a gate message (`PW3: ...`) points straight at the sentence the agent broke. And when a real reply breaks a rule the gate doesn't check, decide on purpose: add the check, or record that a person reviews it.

### 14. Common mistakes and how to spot them

- **Running scripts without a gate.** Symptom: flaky tests full of sleeps. Fix: `check_script` first.
- **No locator map.** Symptom: CSS ids and text selectors scattered across tests. Fix: one map, and PW3.
- **Hard-coded addresses.** Symptom: tests pass on one laptop only. Fix: the `shop_url` fixture (PW2).
- **Trusting "it has an expect".** Symptom: tests that check half the expected result. Fix: a person reads each new kind of test.
- **Names without IDs.** Symptom: "test_save10 failed", and nobody knows which test case. Fix: PW1.
- **A gate rule the agent was never told.** Symptom: every reply fails a check with no matching sentence in `script_writer.md`. Fix: add each rule to both, with the same ID.
- **Safety by forbidden words.** Symptom: a word list that `__import__` walks straight past. Fix: allow only what a UI test needs, and run generated code somewhere safe.

## Practice Exercises

All exercises use your `04-from-test-cases-to-executable-tests` folder after Topic 2, in offline mode (`$env:AI_OFFLINE = "1"`) unless stated. Back up any file you change and restore it afterwards.

**Exercise 1: Review by hand (easy, ✍️).** Which PW rules does this break, and which would `check_script` catch?

```python
def test_save10(page):
    page.goto("http://localhost:8000/cart.html?subtotal=50.00")
    page.get_by_text("Coupon code").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    page.wait_for_timeout(500)
    assert "45" in page.content()
```

**Exercise 2: Trace each line (easy).** Open `saved_replies/script_writer/TC-205-02.txt`. For each line, write where it came from: the test case's steps, the data row in `runs/US-205/2-data-v2.json`, or a key in `locators.json`.

**Exercise 3: Slip past PW3 (medium).** In `saved_replies/script_writer/TC-205-03.txt`, replace `page.get_by_role("button", name="Apply")` with `page.get_by_text("Apply")`. Run `python make_tests.py`. Does the gate notice? Write, in plain English or Python, a stricter PW3 check that would: every `page.get_by_...(...)` in the code must be one of the values in `LOCATORS`. Restore the file.

**Exercise 4: Real scripts (medium, 🤖 Claude).** Delete the `replies/script_writer/` folder if it exists, then run `python make_tests.py` in Claude Code mode. Compare Claude's TC-205-04 with the saved reply in Section 2. Is it the same code? Does it check both facts from the PO's answer?

**Exercise 5: A safety gate (harder, ✍️).** Write three extra checks for `check_script` that make running a generated UI test safer (for example, no `import`, no `http`). For each, say what it protects against, and give a harmless script it would wrongly reject.

**Exercise 6: Two more versions (easy).** Add two versions to `VARIANTS`: one with `page.wait_for_timeout(500)` before the last `expect`, and one where the locator is written with single quotes. Predict the gate's and the stricter checks' results, then run it. Which result is a false alarm?

**Exercise 7: PW7 for real (medium).** Add PW7 to the gate in a lesson-only copy of `make_tests.py` (`make_tests_pw7_extra.py`) and the matching rule to a copy of `script_writer.md` (`script_writer_pw7.md`, loaded by your copy). Run your copy offline and in practice mode. How many test cases reach the file in each mode?

**Exercise 8: An allowlist idea (harder).** Use Python's `ast` module to list every name a script uses (`ast.walk` and `ast.Name`). Run it on the saved TC-205-04 and on the "imports os" version. Which names would you allow in a generated UI test?

**Exercise 9: Review one real script (🤖).** In Claude Code mode, delete `replies/script_writer/TC-205-04.txt` and run `python make_tests.py`. Run `script_review_extra.py`'s checks on the new reply (paste it into `VARIANTS`). Then read it line by line against TC-205-04: does it check both facts from the PO's answer?

## Knowledge Check

1. What three things does the script writer get for each test case?
2. Why does it use `ask` and not `ask_json`?
3. Why does the agent get a locator map?
4. Name three things `check_script` checks, and one it can't.
5. Why is `time.sleep(1)` a bad idea even when the test passes?
6. Why treat a generated script as untrusted code?
7. Which TC-205-02 version passes the gate but couldn't catch a wrong total shown with the right message, and why?
8. Why is the MAP check's rejection of single-quoted locators a false alarm you can live with?
9. Why is a list of forbidden words a weak safety check, and what's stronger?
10. Why must a new gate rule also go into `script_writer.md`?
11. Which script-writer rule can only ever be checked by a person?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The test case, its data row, and the locator map.
2. Its reply is Python code in a ```` ```python ```` block, not JSON; `python_code` extracts it.
3. So it uses stable, agreed locators (label, role, test id) instead of guessing selectors that break when the page changes.
4. Any three of: the name (PW1), opening the page first (PW2), no `page.locator(` (PW3), an `expect` (PW4), no fixed waits (PW5). It can't tell whether the test checks the **right** thing.
5. It's too long when the page is fast and too short when it's slow, so tests are slow and flaky; Playwright auto-waits anyway.
6. Nobody has read it, and running it lets it do anything it contains; check it first and run it somewhere safe.
7. "Checks the subtotal, not the total": it asserts on `subtotal`, which never changes, so a wrong total with the right message passes. PW4 only checks that some `expect` exists.
8. The two forms mean the same thing, but PW3 already says "written exactly as given", and a rejected script just goes back to the agent, so the cost is small.
9. It can never list everything (`__import__("os")` contains none of the words). An allowlist of what a UI test may use, checked on the code's structure (`ast`), is stronger, along with running generated code only somewhere safe.
10. Otherwise the agent breaks a rule it was never told, and every failure is the instructions' fault. Keeping the same ID in both also makes each gate message point at the right sentence.
11. Whether the test checks what its test case means: the right elements and both expected facts.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Script generation agent** | An agent that turns a test case and its data into a test function |
| **Locator map** | The agreed way to find each element of a page (`locators.json`) |
| **Auto-waiting** | Playwright waits for elements by itself, so fixed waits aren't needed |
| **Flaky test** | A test that passes or fails without the code changing |
| **Untrusted code** | Code nobody has reviewed yet: check it before running it |
| **Stricter check** | A check beyond the gate (PW6, PW7, MAP, SAFE in this lesson), tried before deciding whether it joins the gate |
| **Allowlist / denylist** | A list of what's allowed / what's forbidden; allowlists are stronger for safety |
| **`ast`** | Python's module for reading code as a structure instead of as text |

## Summary

- The **script writer** turns one test case, its data and the **locator map** into one Playwright test.
- Without rules, AI-written tests use **fragile locators**, **fixed waits** and **weak assertions**.
- `check_script` checks **PW1–PW5** as text, **before** the code runs; a failed script never reaches the test file.
- A passing gate means the **right shape**, not the right test: a person reads each new kind once.
- Generated code is **untrusted**: check it, and run it somewhere safe.
- The gate caught one broken version of TC-205-02 in five; **stricter checks** caught all five. A test on the wrong element can't fail for the bug it was written for.
- Put precise, cheap checks in the gate, noisy ones in the review, and keep every rule in **both** the instructions and the gate.

## Additional Resources

- [Playwright Python: Locators](https://playwright.dev/python/docs/locators): why role, label and test id locators are preferred.
- [Playwright Python: Auto-waiting](https://playwright.dev/python/docs/actionability): what Playwright waits for before each action.
