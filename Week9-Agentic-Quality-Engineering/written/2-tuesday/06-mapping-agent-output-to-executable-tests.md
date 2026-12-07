# Mapping Agent Output to Executable Tests

> **Goes with:** Lecture 04 (*From Test Cases to Executable Tests*), Topic 3, handout `04-from-test-cases-to-executable-tests.md`. **Folder:** `week09/04-from-test-cases-to-executable-tests/`. **Files:** `make_tests.py` and the `tests/test_us_205.py` it writes (built in the lecture); `shop/cart.html`, `tests/conftest.py` (starter); `traceability_extra.py`, `keyword_map_extra.py` and the `tests/test_us_205_mapped_extra.py` it writes (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what mapping is: turning agent output into a file the test runner can run, without losing where it came from.
- **Trace** a generated test back to its test case, acceptance criterion and story version.
- **Read** a test failure as a pointer to a requirement.
- **Explain** why generated files are never edited by hand.
- **Decide** when to generate code with an agent and when to map it with plain code.

## Why This Matters

After lesson 05 you have five checked test functions, but they're just strings in memory. pytest can't run a string. And if a test fails next month, "test_tc_205_04 failed" is only useful if someone can quickly see **what** it was testing and **which rule of the story** is now broken.

Mapping is the last link in Tuesday's chain. It turns checked agent output into one test file that pytest runs, and keeps a visible thread from every test back to the requirement. Without that thread, an AI pipeline produces tests nobody can explain. With it, a red test tells a developer exactly which promise to the customer the code no longer keeps.

## The Concept

### 1. What mapping is

**Mapping** turns agent output into something the test runner understands, while keeping the link to where it came from. In `make_tests.py`, each checked script becomes a function in **one** file, `tests/test_us_205.py`, with a comment above it saying which test case it is and which criteria it checks.

**Analogy: a library catalogue.** Books arrive from many publishers in different shapes. The librarian gives each one a label and a shelf mark, and records where it came from. Anyone can find a book, and from any book find its record. The mapping step is the librarian: it doesn't write the books, it files them so they can be found and traced.

### 2. Building the file

Three short pieces in `make_tests.py` do the mapping. Before the loop, the file's header:

```python
parts = ["# tests/test_us_205.py - made by make_tests.py from the US-205 v2 design. Don't edit by hand.\n"
         "from playwright.sync_api import Page, expect\n"]
```

Inside the loop, **after** the gate has passed, each function with its traceability comment:

```python
    parts.append(f"\n\n# {tc['id']} checks {', '.join(tc['ac_ids'])}: {tc['title']}\n{code}\n")
```

After the loop, the file itself:

```python
write_file("tests/test_us_205.py", "".join(parts))
print("Saved tests/test_us_205.py")
```

- The header holds the **one** import every test needs. That's why PW6 tells the agent not to add imports: the mapping step owns them.
- `"".join(parts)` glues the pieces into one text, in design order.
- A function that failed its gate hits `continue` before the `append`, so it **never** reaches the file.

### 3. Traceability: follow the thread

The generated file starts like this:

```python
# TC-205-01 checks AC1: SAVE10 on exactly $50.00
def test_tc_205_01(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=50.00")
    page.get_by_label("Coupon code").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    expect(page.get_by_test_id("total")).to_have_text("$45.00")
```

**Traceability** means you can follow any test back to its requirement. Follow US-205's AC4 through the whole of Tuesday:

| Step | Where | What it holds |
|---|---|---|
| Question | `runs/US-205/0-findings.json` (Lecture 03) | "When a shopper enters a second coupon, what happens...?" |
| Decision | `po_answers.json` | The PO: message shown, first coupon stays applied |
| Requirement | `stories_v2/US-205.json` | AC4, rewritten and checked (E1–E3) |
| Test case | `designs/US-205-v2.json` | TC-205-04, with `"story_version": "v2"` |
| Data | `runs/US-205/2-data-v2.json` | $60.00, SAVE10 then WELCOME5, expects $54.00 |
| Test | `tests/test_us_205.py` | `test_tc_205_04`, under `# TC-205-04 checks AC4` |

Every step kept the IDs stable (AC4, TC-205-04) and saved its checked output. That's why the thread never breaks. Thursday's reports turn this thread into something people read without opening files.

### 4. A failing test points at a requirement

In class, the shop got a "20% off" bug (`cents * 0.8` instead of `cents * 0.9` in `shop/cart.html`). Three tests failed: TC-205-01, TC-205-04 and TC-205-05. Their comments say **AC1** and **AC4**, the criteria that involve a discount. TC-205-02 and TC-205-03 passed: no discount applies to them.

A different bug tells a different story. In a test, changing the shop's `cents >= 5000` to `cents > 5000` failed **only** TC-205-01, the $50.00 boundary. One failing test, one comment, one exact rule: "$50.00 **or more**". That's the boundary test from lesson 03 earning its place.

### 5. Tests that check more than one thing

TC-205-04 is about AC4 (the second coupon), yet the discount bug failed it. Why? Its last line checks the total, $54.00, which depends on the discount from AC1. A failure in TC-205-04 alone doesn't prove AC4 is broken; you read **all** the failures together. This is a normal trade-off: one test that checks a realistic flow touches several rules. The traceability comment names the test's **main** criterion; the pattern of failures tells you which one actually broke.

### 6. Generated files are never edited by hand

The file's first line says *Don't edit by hand*, and it means it. The next run of `make_tests.py` writes the whole file again, so any hand edit disappears. Worse, if some generated files are edited and some aren't, nobody knows which tests are reviewed code and which are regenerated.

**Change the inputs, then regenerate.** A wrong expected total: fix the data (or the oracle). A changed page label: fix `locators.json`. A missing test: fix the design. If a test truly needs special handling, **move it out**: copy it to its own file, mark it as maintained by people, and stop generating it. You met the same line in Week 5: recorded or generated code is a starting point, and the team decides which code people own.

### 7. Only checked code reaches the file

In practice mode, TC-205-02 fails its gate. The file then has **four** tests, and pytest says `4 passed`. That green result is honest about the four tests, and silent about the fifth. Two habits stop a missing test going unnoticed:

- **Report every left-out test**, as `make_tests.py` does with its FAILED line, never "fix" a script quietly.
- **Count what made it**: a final line such as `4 of 5 test cases automated` makes a gap visible in one glance, the same idea as lesson 03's coverage table.

### 8. Generate or map? Two ways to get code

Today, an **agent** writes each function (the script writer), and code collects them. There's another way: **map** each step with plain code. A small table says "`Enter CODE` → `page.get_by_label("Coupon code").fill(CODE)`", "`Click Apply` → `...click()`", and code builds the test from the design's steps without any AI call. This is **keyword-driven testing**; you met the same idea in Week 6, where Cucumber step definitions turned Gherkin steps into code.

| | Generated by an agent | Mapped by code |
|---|---|---|
| Handles | Any wording | Only steps in the table |
| Same output every run? | No: replies vary | Yes |
| What a person reviews | Every new kind of script | The table, once |
| Cost per run | One call per test case | None |

The rule of thumb: **map what's regular; generate (and review) what isn't.** US-205's steps use a small vocabulary (lesson 03, Section 9), so they could be mapped. A new page with varied steps is where an agent earns its cost.

### 9. Repeatable output and reviews

In offline mode, `make_tests.py` writes the same file every time, because the saved replies don't change. With Claude, two runs (with fresh replies) usually give slightly different code for the same test case. Both may pass every gate and every test, but a teammate reviewing the change in Git sees noise: lines that changed for no reason. That's one more reason the pipeline reuses replies from `replies/`: a test changes only when someone asks the agent again **on purpose**, so every diff in a review means something. (The flip side, from lesson 03: when an input changes, you must ask again yourself.)

### 10. Prove the tests can fail

Five green tests prove nothing until you've seen them go red. The class demo broke the shop on purpose; that's Monday's "test the tests" idea applied to generated tests. Do it once for every new **kind** of generated test: break the thing it checks, and watch the right test fail for the right reason.

### 11. Worked example: the trace, built from the files

Section 3 followed AC4 through Tuesday by hand. This lesson-only script builds the same thread for **every** test, from the files the pipeline saved: the generated test file, the design, the data and the v2 story. Run it after `python plan_data.py` and `python make_tests.py`:

```python
# traceability_extra.py - follow every generated test back to its test case, criterion and data
import json
import re


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


story = load("stories_v2/US-205.json")
design = load("designs/US-205-v2.json")
data = {row["tc_id"]: row for row in load("runs/US-205/2-data-v2.json")}
with open("tests/test_us_205.py", encoding="utf-8") as f:
    generated = f.read()

# Each traceability comment is followed by the function it describes
pairs = re.findall(r"^# (TC-\d+-\d+) checks ([^:]+): .*\ndef (test_\w+)\(", generated, re.M)
in_file = {tc_id: (acs, function) for tc_id, acs, function in pairs}
ac_text = {ac["id"]: ac["text"] for ac in story["acceptance_criteria"]}

print(f"{story['story_id']} {story['version']} ({design.get('story_version', 'no version recorded')} design)")
for tc in design["test_cases"]:
    row = data[tc["id"]]
    if tc["id"] not in in_file:
        print(f"  {tc['id']}: NOT IN THE TEST FILE")
        continue
    acs, function = in_file[tc["id"]]
    print(f"  {function} <- {tc['id']} <- {acs} | ${row['subtotal']}, {' then '.join(row['codes'])} "
          f"-> ${row['expected_total']}")
    for ac_id in acs.split(", "):
        print(f"      {ac_id}: {ac_text[ac_id]}")
print(f"{len(in_file)} of {len(design['test_cases'])} test cases automated")
```

**What this code does:**

- The regular expression finds each traceability comment and the `def` line right after it, so it reads the test file the same way a person does: comment, then function.
- For each test case in the **design** (not in the file), it prints the function, the test case, the criteria, the data row and the criterion's text. A test case that isn't in the file is reported as missing.
- The last line counts automated test cases, the line the handout's Your Turn 3 asks for.

`python traceability_extra.py` printed:

```text
US-205 v2 (v2 design)
  test_tc_205_01 <- TC-205-01 <- AC1 | $50.00, SAVE10 -> $45.00
      AC1: SAVE10 gives 10% off a subtotal of $50.00 or more.
  test_tc_205_02 <- TC-205-02 <- AC2 | $49.99, SAVE10 -> $49.99
      AC2: Subtotals under $50.00 are unchanged and show "Spend $50.00 to use SAVE10".
  test_tc_205_03 <- TC-205-03 <- AC3 | $60.00, BOGUS -> $60.00
      AC3: Unknown codes show "Coupon code not recognised".
  test_tc_205_04 <- TC-205-04 <- AC4 | $60.00, SAVE10 then WELCOME5 -> $54.00
      AC4: Only one coupon per order: entering a second coupon shows "Only one coupon per order" and the first coupon stays applied.
  test_tc_205_05 <- TC-205-05 <- AC1 | $100.00, SAVE10 -> $90.00
      AC1: SAVE10 gives 10% off a subtotal of $50.00 or more.
5 of 5 test cases automated
```

Every row is a complete thread: function, test case, criterion, the values used, and the requirement's own words. A developer who sees `test_tc_205_04` fail can read, in one place, the rule it checks.

Now run `make_tests.py` in practice mode (`$env:AI_OFFLINE = "trouble"`), where the script for TC-205-02 fails its gate:

```text
TC-205-01 | OK | checks AC1
TC-205-02 | FAILED | PW3: it uses a CSS/XPath locator instead of the locator map; PW5: it waits for a fixed time
TC-205-03 | OK | checks AC3
TC-205-04 | OK | checks AC4
TC-205-05 | OK | checks AC1
Saved tests/test_us_205.py
```

and the trace again:

```text
US-205 v2 (v2 design)
  test_tc_205_01 <- TC-205-01 <- AC1 | $50.00, SAVE10 -> $45.00
      AC1: SAVE10 gives 10% off a subtotal of $50.00 or more.
  TC-205-02: NOT IN THE TEST FILE
  test_tc_205_03 <- TC-205-03 <- AC3 | $60.00, BOGUS -> $60.00
      AC3: Unknown codes show "Coupon code not recognised".
  test_tc_205_04 <- TC-205-04 <- AC4 | $60.00, SAVE10 then WELCOME5 -> $54.00
      AC4: Only one coupon per order: entering a second coupon shows "Only one coupon per order" and the first coupon stays applied.
  test_tc_205_05 <- TC-205-05 <- AC1 | $100.00, SAVE10 -> $90.00
      AC1: SAVE10 gives 10% off a subtotal of $50.00 or more.
4 of 5 test cases automated
```

Because the script loops over the **design**, the missing test can't hide: TC-205-02 is reported as not in the file, and the count says **4 of 5**. Pytest alone would have said `4 passed`. Notice which criterion lost its test: AC2, the $49.99 boundary. A missing test is never just a number; the trace says which rule is now unchecked. (Turn offline mode back on and run `python make_tests.py` again afterwards, to restore all five tests.)

### 12. Worked example: mapping without an agent

Section 8 compared generating code with an agent and mapping steps with a table. This lesson-only script does the mapping, for the same design and data, with no AI call:

```python
# keyword_map_extra.py - build the same tests by mapping each step with a table: no AI call
import json
import re

from ai import write_file

# The keyword table: a step pattern -> the Playwright line it becomes (locators from locators.json)
KEYWORDS = [
    (r"Add items totalling \$(\d+\.\d\d)", 'page.goto(shop_url + "?subtotal={0}")'),
    (r"Enter ([A-Z0-9]+)", 'page.get_by_label("Coupon code").fill("{0}")'),
    (r"Click Apply", 'page.get_by_role("button", name="Apply").click()'),
]


def map_step(step):
    for pattern, line in KEYWORDS:
        match = re.fullmatch(pattern, step)
        if match:
            return line.format(*match.groups())
    return None


with open("designs/US-205-v2.json", encoding="utf-8") as f:
    design = json.load(f)
with open("runs/US-205/2-data-v2.json", encoding="utf-8") as f:
    data = {row["tc_id"]: row for row in json.load(f)}

parts = ["# tests/test_us_205_mapped_extra.py - made by keyword_map_extra.py. Don't edit by hand.\n"
         "from playwright.sync_api import Page, expect\n"]
for tc in design["test_cases"]:
    lines = [map_step(step) for step in tc["steps"]]
    if None in lines:
        print(f"{tc['id']} | NOT MAPPED | no keyword for: {tc['steps'][lines.index(None)]}")
        continue
    row = data[tc["id"]]
    if row["expected_message"]:
        lines.append(f'expect(page.get_by_test_id("message")).to_have_text({json.dumps(row["expected_message"])})')
    lines.append(f'expect(page.get_by_test_id("total")).to_have_text("${row["expected_total"]}")')
    name = "test_" + tc["id"].lower().replace("-", "_")
    body = "\n".join("    " + line for line in lines)
    parts.append(f"\n\n# {tc['id']} checks {', '.join(tc['ac_ids'])}: {tc['title']}\n"
                 f"def {name}(page: Page, shop_url):\n{body}\n")
    print(f"{tc['id']} | MAPPED | {len(lines)} lines")
write_file("tests/test_us_205_mapped_extra.py", "".join(parts))
print("Saved tests/test_us_205_mapped_extra.py")
```

**What this code does:**

- `KEYWORDS` is the keyword table: three step patterns from lesson 03's cart vocabulary, each with the Playwright line it becomes. The locators are the ones in `locators.json`.
- `map_step()` returns the line for a step, or `None` if no keyword matches. A test case with any unmapped step is reported as **NOT MAPPED** and left out, the same rule as a script that fails its gate.
- The `expect` lines come from the **data row** (`expected_message` if there is one, then `expected_total`), the oracle-checked values from lesson 04.
- It writes `tests/test_us_205_mapped_extra.py`, with the same traceability comments and a "Don't edit by hand" header.

`python keyword_map_extra.py` printed:

```text
TC-205-01 | MAPPED | 4 lines
TC-205-02 | MAPPED | 5 lines
TC-205-03 | MAPPED | 5 lines
TC-205-04 | MAPPED | 7 lines
TC-205-05 | MAPPED | 4 lines
Saved tests/test_us_205_mapped_extra.py
```

Now compare the two generated files with a diff tool (here `diff tests/test_us_205.py tests/test_us_205_mapped_extra.py`):

```text
1c1
< # tests/test_us_205.py - made by make_tests.py from the US-205 v2 design. Don't edit by hand.
---
> # tests/test_us_205_mapped_extra.py - made by keyword_map_extra.py. Don't edit by hand.
```

**Only the header line differs.** Every function, every locator and every expected value is identical, character for character. For US-205, the keyword table produces exactly the code the script writer's saved replies contain.

What does that tell you? For a design that follows a small vocabulary, an agent adds nothing a table can't do, and the table is free, instant and gives the same output every run. That's Section 8's rule of thumb seen in practice: **map what's regular; generate (and review) what isn't.** The agent earns its call when steps are varied. US-312's steps ("Add 10 items to the cart", "Go to checkout") match none of the three keywords (lesson 03's vocabulary check found 0 of 4 in the vocabulary), so each of its test cases would come out NOT MAPPED until someone extends the table. Many teams start exactly there: an agent drafts code for new kinds of steps, a person reviews it, and the reviewed pattern becomes a new row in the table.

### 13. Running both files, and breaking the shop for real

Both generated files run with the same command, because both are in `tests/` and use `tests/conftest.py`'s `shop_url`. Run in the cloud workspace for this lesson, `python -m pytest -v tests` printed these lines (the header is left out):

```text
tests/test_us_205.py::test_tc_205_01 PASSED                              [ 10%]
tests/test_us_205.py::test_tc_205_02 PASSED                              [ 20%]
tests/test_us_205.py::test_tc_205_03 PASSED                              [ 30%]
tests/test_us_205.py::test_tc_205_04 PASSED                              [ 40%]
tests/test_us_205.py::test_tc_205_05 PASSED                              [ 50%]
tests/test_us_205_mapped_extra.py::test_tc_205_01 PASSED                 [ 60%]
tests/test_us_205_mapped_extra.py::test_tc_205_02 PASSED                 [ 70%]
tests/test_us_205_mapped_extra.py::test_tc_205_03 PASSED                 [ 80%]
tests/test_us_205_mapped_extra.py::test_tc_205_04 PASSED                 [ 90%]
tests/test_us_205_mapped_extra.py::test_tc_205_05 PASSED                 [100%]
============================== 10 passed in 2.05s ==============================
```

The names have no `[chromium]` at the end, unlike the handout's checkpoint, because this session used a small stand-in for pytest-playwright's `page` fixture. With pytest-playwright installed, as in class, each name ends in `[chromium]`.

Then the shop was broken in two copies of the folder, the class demo and Section 4's second bug, and `python -m pytest -q --tb=no tests` was run in each.

The "20% off" bug (`cents * 0.9` changed to `cents * 0.8`):

```text
F..FFF..FF                                                               [100%]
=========================== short test summary info ============================
FAILED tests/test_us_205.py::test_tc_205_01 - AssertionError: Locator expecte...
FAILED tests/test_us_205.py::test_tc_205_04 - AssertionError: Locator expecte...
FAILED tests/test_us_205.py::test_tc_205_05 - AssertionError: Locator expecte...
FAILED tests/test_us_205_mapped_extra.py::test_tc_205_01 - AssertionError: Lo...
FAILED tests/test_us_205_mapped_extra.py::test_tc_205_04 - AssertionError: Lo...
FAILED tests/test_us_205_mapped_extra.py::test_tc_205_05 - AssertionError: Lo...
6 failed, 4 passed in 32.24s
```

The boundary bug (`cents >= 5000` changed to `cents > 5000`):

```text
F....F....                                                               [100%]
=========================== short test summary info ============================
FAILED tests/test_us_205.py::test_tc_205_01 - AssertionError: Locator expecte...
FAILED tests/test_us_205_mapped_extra.py::test_tc_205_01 - AssertionError: Lo...
2 failed, 8 passed in 12.11s
```

Both results confirm what Section 4 says, now from real runs: the discount bug fails TC-205-01, TC-205-04 and TC-205-05 (AC1 and AC4), and the boundary bug fails **only** TC-205-01. The mapped file fails in exactly the same places as the generated one, which is one more sign the two files are the same tests.

### 14. Reading a failure as a requirement

Put Sections 11 and 13 together. When the boundary bug turned TC-205-01 red, the trace answers every question a developer would ask, without opening a single file:

| Question | Answer, from the trace |
|---|---|
| Which test failed? | `test_tc_205_01` |
| Which test case? | TC-205-01, *SAVE10 on exactly $50.00* |
| Which rule? | AC1: *SAVE10 gives 10% off a subtotal of $50.00 or more.* |
| With which values? | $50.00, SAVE10, expecting $45.00 |
| What does that point to? | The words **or more**: the shop treats exactly $50.00 as not qualifying |

That's the whole point of traceability: a red test becomes a sentence about a requirement. On Thursday the pipeline does this automatically and puts the answer in a report.

### 15. Common mistakes and how to spot them

- **Editing generated files.** Symptom: fixes lost at the next run. Fix: change the inputs, regenerate.
- **No traceability comment.** Symptom: a red test nobody can explain. Fix: test case ID and AC ids above every function.
- **Unchecked code in the file.** Symptom: a test with fixed waits in the suite. Fix: append only after the gate passes.
- **Trusting a green run with missing tests.** Symptom: `4 passed`, and nobody notices the fifth. Fix: count automated test cases.
- **Never seeing a failure.** Symptom: a suite that's always green. Fix: break the shop once, on purpose.
- **Counting from the file instead of the design.** Symptom: "5 tests, 5 passed" when the design had 6. Fix: loop over the design's test cases and report each missing one.
- **Calling an agent for regular steps.** Symptom: one call per test case for steps a three-row table could map. Fix: map what's regular; generate what isn't.

## Practice Exercises

All exercises use your `04-from-test-cases-to-executable-tests` folder after Topic 3, in offline mode (`$env:AI_OFFLINE = "1"`) unless stated. Back up any file you change and restore it afterwards.

**Exercise 1: Follow the thread (easy, ✍️).** Pick TC-205-02. Using Section 3's table, write down each file and the exact text in it that leads to `test_tc_205_02`'s two `expect` lines.

**Exercise 2: Read the file (easy).** Open `tests/test_us_205.py`. Which criterion has two tests? Which tests check a message but no discount? Which tests would you expect to fail if the shop's "Coupon code not recognised" message changed?

**Exercise 3: A boundary bug (medium).** Back up `shop/cart.html`, then change `if (cents >= 5000)` to `if (cents > 5000)`. Predict which tests fail and which acceptance criterion that points to. Run `python -m pytest -v tests`. Restore the backup.

**Exercise 4: The missing fifth (medium).** Run `python make_tests.py` in practice mode (`$env:AI_OFFLINE = "trouble"`), then `python -m pytest -v tests`. How many tests ran, and does the result tell you one is missing? Add a counting line at the end of `make_tests.py` (Section 7). Switch back to offline mode and generate again.

**Exercise 5: Same input, same file? (medium, 🤖 Claude).** In Claude Code mode, delete `replies/script_writer/` and run `python make_tests.py`; copy `tests/test_us_205.py` to `first.py` (outside `tests/`). Delete `replies/script_writer/` again, run again, and compare the two files in VS Code. What changed? Do the tests still pass? Why would that matter in a code review? Delete `first.py` afterwards.

**Exercise 6: Trace a broken run (easy).** Change `cents >= 5000` to `cents > 5000` in a **copy** of the folder, run `python -m pytest -q --tb=no tests` there, and use `traceability_extra.py`'s output to write the two-line bug report a developer would need.

**Exercise 7: Extend the keyword table (medium).** Add keywords so that US-312's steps map (`Add (\d+) items to the cart`, `Go to checkout`). Which Playwright lines would they become? You have no gift-wrap page or locator map, so write the lines you'd expect and mark them as not runnable. What else would `keyword_map_extra.py` need before it could generate US-312's tests?

**Exercise 8: Mapped tests in practice mode (medium).** Run `python plan_data.py` in practice mode (it fails D4 and saves nothing new), then `python keyword_map_extra.py`. Which data does the mapper use? Is that what you want? How would you make the mapper refuse to run when the data's last run failed?

**Exercise 9: A missing test in the trace (harder).** In practice mode, `make_tests.py` leaves TC-205-02 out. Change `traceability_extra.py` so its last line also names the criteria that have **no** automated test at all (here, AC2). Why is "AC2 has no automated test" more useful than "4 of 5"?

## Knowledge Check

1. What does mapping add to the checked scripts?
2. What does the comment above `test_tc_205_04` tell you, and why does it matter when the test fails?
3. Why did TC-205-04 fail when the discount was wrong, although it's about AC4?
4. Why must `tests/test_us_205.py` never be edited by hand?
5. When should code be mapped rather than generated by an agent?
6. pytest says `4 passed`. Why might that not be good news?
7. In practice mode, how does `traceability_extra.py` notice the missing test, and what does pytest alone report?
8. What does the diff between the generated file and the mapped file show, and what does that tell you about US-205?
9. When is an agent worth its call for writing scripts?
10. Why do the test names in this lesson's run lack `[chromium]`?
11. The boundary bug fails only TC-205-01. What does the trace tell a developer about it?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. One runnable file with a shared header, and a traceability comment linking each function to its test case and criteria.
2. That it's TC-205-04 and checks AC4; a failure then points straight at a requirement.
3. It also checks the total ($54.00), which depends on the discount rule in AC1.
4. It's generated: the next run overwrites it. Change the inputs and regenerate.
5. When steps follow a small, fixed vocabulary: mapping gives the same output every run, costs no calls, and is reviewed once.
6. A test case may have failed its gate and been left out; count automated test cases against the design.
7. It loops over the design's test cases and finds TC-205-02 has no function in the file, printing "4 of 5 test cases automated". Pytest alone just says `4 passed`.
8. Only the header line differs: every function is identical. US-205's steps follow a small vocabulary, so a keyword table produces the same code with no AI call.
9. When the steps are varied and don't fit a table yet; then a person reviews what it writes, and reviewed patterns can become new table rows.
10. This session used a small stand-in for pytest-playwright's `page` fixture; with pytest-playwright, as in class, each test is run per browser and named `[chromium]`.
11. Test case TC-205-01 (SAVE10 on exactly $50.00), criterion AC1 ("$50.00 or more"), values $50.00 → $45.00: the shop no longer treats exactly $50.00 as qualifying.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Mapping** | Turning agent output into a file the test runner can run |
| **Traceability** | Following a test back to its test case, criterion and story version |
| **Generated file** | A file made by code; you change its inputs, never the file |
| **Keyword-driven testing** | Building tests from plain-language steps using a fixed table of code |
| **Regenerate** | Run the generator again after changing its inputs |
| **Keyword table** | A table from step patterns to code lines, used to map steps without an agent |
| **NOT MAPPED** | A test case with a step the keyword table doesn't know; it's left out and reported |
| **Trace** | The full thread from a test function to its test case, criteria, data and requirement text |

## Summary

- **Mapping** collects only checked scripts into one test file, with a **traceability comment** above each.
- The thread runs **finding → PO answer → v2 story → test case → data → test**, kept intact by stable IDs.
- A failing test **points at a requirement**; read the pattern of failures, not one line.
- Generated files are **never edited by hand**: change the inputs and regenerate.
- **Map what's regular, generate what isn't**, and break the system once to prove the tests can fail.
- Build the **trace from the design**, so a missing test is named, not just counted.
- For US-205, a **keyword table** produced exactly the agent's code; real runs confirmed which tests each shop bug fails.

## Additional Resources

- [pytest: Get started](https://docs.pytest.org/en/stable/getting-started.html): how pytest finds `test_` functions in `test_*.py` files.
- [Playwright Python: Writing tests](https://playwright.dev/python/docs/writing-tests): the `page` fixture and `expect` assertions used in the generated file.
