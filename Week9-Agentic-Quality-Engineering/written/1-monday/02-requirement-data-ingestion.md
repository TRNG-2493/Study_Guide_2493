# Requirement/Data Ingestion

> **Goes with:** Lecture 01 (*Building Agent Chains*), Topic 2, handout `01-building-agent-chains.md`. **Folder:** `week09/01-building-agent-chains/`. **Files:** `ingest.py` (built in the lecture); `inbox/stories.csv` (starter); `csv_vs_split_extra.py`, `ingest_report_extra.py`, `coupons_ingest_extra.py`, `inbox/stories_mine.csv` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what ingestion is and name its five jobs.
- **Derive** ingestion rules from what the next step needs.
- **Tell** safe tidying apart from guessing, and reject bad rows with a reason.
- **Read** a CSV export correctly, including cells that span several lines.
- **Use** an AI tool to turn free text into structure, and check its output against the source.

## Why This Matters

So far every story was a hand-made JSON file. In real work, stories arrive as an **export** from a tracker such as Jira, usually a CSV file that someone downloaded, maybe edited in a spreadsheet, and dropped in a shared folder. Spaces creep in, a column is left empty, someone types "five" instead of 5.

Every agent and gate after ingestion trusts the story files completely. If a bad row slips through, the designer works on it, the gates check against it, and a sprint of testing can be built on a wrong requirement. Ingestion is the cheapest place in the whole pipeline to stop a problem.

## The Concept

### 1. What ingestion is

**Ingestion** is the first step of a pipeline. It reads raw input from outside, turns it into one clean, agreed format, and **rejects** anything it can't safely convert.

**Analogy: the goods-in desk at a warehouse.** A delivery arrives. Before anything goes on a shelf, a clerk opens each box, checks it against the order, relabels it with the warehouse's own codes, and sets aside anything wrong, with a note saying why. The shelves only ever hold checked, labelled stock. The clerk never "fixes" a damaged box by guessing what should have been inside.

Your `ingest.py` is that clerk. The shelves are the `stories/` folder, and the agents only ever take stock from the shelves.

Ingestion has **five jobs**:

1. **Read** the raw input correctly (the right format and text encoding).
2. **Normalise**: turn small, safe differences into one standard form (`us-312 ` becomes `US-312`).
3. **Validate**: check every rule the next step depends on.
4. **Reject with a reason**: anything that fails is not passed on, and the reason is printed.
5. **Report**: say what came in, what went out and what was rejected.

### 2. The next step decides the rules

Where do the ingestion rules come from? Not from taste: from what the **next step** relies on. Gate 1, `check_reply.py`, compares the designer's reply with the story:

| `check_reply.py` needs | So ingestion must guarantee |
|---|---|
| An exact `story_id` to compare with (R1) | The ID looks like `US-` plus three digits |
| AC IDs to compare with (R2, R4) | At least one acceptance criterion, numbered AC1, AC2, ... |
| A number to compare the test case count with (R3) | `max_cases` is a whole number |

Those are exactly the three rules in your `ingest.py`. A saved story is in **exactly** the Week 8 format, so the chain needs no changes at all.

### 3. Tidy, don't invent

Normalising and guessing are different things:

- **Safe:** removing a trailing space or fixing upper/lower case in an ID. Nobody *meant* the space.
- **A guess:** filling an empty `max_cases` with 5. Nobody *told* you 5, and gate 1's R3 would then check against a number nobody chose.

**Normalise what is clearly unintended; never invent what is missing.** A rejected row costs a person two minutes. A silently "fixed" row can cost a sprint of testing the wrong thing.

### 4. Reading a CSV correctly

**CSV** (comma-separated values) looks simple: one record per line, fields separated by commas. It isn't. Look at US-205 in `inbox/stories.csv`:

```text
US-205,Apply coupon at checkout,"SAVE10 gives 10% off a subtotal of $50.00 or more.
Subtotals under $50.00 are unchanged and show ""Spend $50.00 to use SAVE10"".
...",5
```

In the real file, this one **row** spans four lines, because its acceptance-criteria cell is wrapped in quotes. Quotes **inside** the cell are doubled (`""Spend $50.00...""`). Splitting the file on line breaks and commas would break both. Python's `csv` module handles them, so `ingest.py` opens the file like this:

```python
with open("inbox/stories.csv", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
```

- `csv.DictReader` gives each row as a dictionary: `row["title"]` is the title.
- `encoding="utf-8-sig"` drops the invisible marker (a **BOM**) that Excel puts at the start of a file. Without it, the first column is called `﻿story_id`, and `row["story_id"]` fails with a `KeyError` on a file that looks perfect.
- `newline=""` lets `csv` handle line breaks inside cells itself.

### 5. The rules in code

The heart of `ingest.py` is one `if` / `elif` chain, one rule per branch:

```python
    if not (len(sid) == 6 and sid.startswith("US-") and sid[3:].isdigit()):
        print(f"{sid} | REJECTED | story_id is not like US-123")
    elif not acs:
        print(f"{sid} | REJECTED | no acceptance criteria")
    elif not row["max_cases"].strip().isdigit():
        print(f"{sid} | REJECTED | max_cases is not a whole number")
    else:
        ...save stories/{sid}.json...
```

The first rule that fails prints its reason; only a row that passes all three reaches `else` and is saved. Every line of output names the story, so a person can find the row. On the class export, five rows are saved and three rejected: `US-316` (no ACs), `US-317` (`five`), and `US 318` (a space, not a dash).

### 6. Shape, not quality

US-311 says "Search results should appear fast." Should ingestion reject it? **No.** It has the right **shape**: an ID, one AC, a whole-number `max_cases`. Judging whether "fast" is testable is the **designer's** job, and the designer did exactly that: it answered `needs_clarification` and asked how many seconds.

If ingestion rejected vague stories, the product owner would get "REJECTED" instead of a precise question. **Ingestion checks shape; agents and people check meaning.**

### 7. Policy decisions people must make

Code runs the rules; people decide what the rules are. Some decisions your `ingest.py` doesn't make yet:

- **A duplicate ID.** Keep the first and reject the rest, or stop the whole run? Silently keeping the *last* copy is the worst choice: the result then depends on row order, and nobody is told.
- **AC numbering.** `ingest.py` numbers criteria by position. If the product owner reorders two criteria, AC2 and AC3 swap IDs, and "TC-205-03 covers AC2" silently becomes wrong. If your tracker gives criteria their own IDs, ingest those instead.
- **Stale files.** Ingestion writes files but never deletes them. A story removed from the export still sits in `stories/` and is processed again. Empty the folder before a fresh import.
- **Re-running.** The same export gives the same files, byte for byte. A step that gives the same result however often you run it is **idempotent**, which makes it safe to re-run.

### 8. Data, not just requirements

The topic says *requirement/data* ingestion. Agents need supporting data too: a coupon table, a product list, test accounts. The five jobs are the same; only the rules change. Here's an illustrative coupon export (invented for this lesson, not in your folder):

```text
code,percent_off,min_subtotal
SAVE10,10,50.00
save20 ,20,100.00
FREESHIP,0,
WELCOME5,5%,25,00
```

- `save20 ` looks like a tidy-up. But are coupon codes case-sensitive in this shop? US-205 doesn't say. That's a question for the product owner, not a decision for code.
- `FREESHIP` has an empty minimum. "No minimum" or "unknown"? Don't guess.
- `WELCOME5`: `5%` is text, and `25,00` uses a comma as the decimal point, which splits the row into **four** fields.

Same lesson: **know the next step's needs, check every row, reject with a reason, and send questions to people.**

### 9. Free text: let an AI draft, then check it

Some requirements arrive as meeting notes, with no structure at all. Turning prose into structure is what language models do well, but they also happily fill gaps. Use Week 8's techniques: a role, clear rules, a locked format, and a way out for unclear parts ("if something is marked *to confirm*, start that criterion with `UNCLEAR:`").

Then **check the draft against the source**. A typical problem: the notes say a message is "to confirm", and the draft invents an exact message text anyway. Ingestion's code can't catch that, because the row has the right shape. Only a person comparing it with the notes can.

**The AI drafts, ingestion checks the shape, and a person checks the meaning.** That's Week 8's human validation, placed at the very start of the pipeline.

### 10. Worked example: the class export, read two ways

Section 4 said splitting a CSV by hand breaks. Here's the proof on your own file. This lesson-only script reads `inbox/stories.csv` the tempting way (one line = one row, split on commas) and the right way (`csv.DictReader`), then shows what a forgotten `utf-8-sig` does:

```python
# csv_vs_split_extra.py - read the class export two ways: by hand, and with the csv module
import csv
import io

with open("inbox/stories.csv", encoding="utf-8-sig", newline="") as f:
    text = f.read()

# The tempting way: one line = one row, commas separate the fields
lines = text.splitlines()[1:]                      # skip the header line
print(f"By hand: {len(lines)} 'rows'")
for line in lines[:3]:
    fields = line.split(",")
    print(f"  {len(fields)} fields, first field {fields[0]!r}")

# The right way: csv understands quoted cells, line breaks inside them and doubled quotes
with open("inbox/stories.csv", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
print(f"With csv: {len(rows)} rows")
first = rows[0]
print(f"  {first['story_id']}: {len(first['acceptance_criteria'].splitlines())} criteria, "
      f"max_cases {first['max_cases']!r}")
print(f"  second criterion: {first['acceptance_criteria'].splitlines()[1]}")

# What a BOM does if you forget utf-8-sig. The class file has none, but Excel adds one
# when it saves "CSV UTF-8", so add one here in memory and read it with plain utf-8
with_bom = ("\ufeff" + text).encode("utf-8")
header = next(csv.reader(io.StringIO(with_bom.decode("utf-8"))))
print(f"First column name, plain utf-8:   {header[0]!r}")
header = next(csv.reader(io.StringIO(with_bom.decode("utf-8-sig"))))
print(f"First column name, utf-8-sig:     {header[0]!r}")
```

`python csv_vs_split_extra.py` prints:

```text
By hand: 14 'rows'
  3 fields, first field 'US-205'
  1 fields, first field 'Subtotals under $50.00 are unchanged and show ""Spend $50.00 to use SAVE10"".'
  1 fields, first field 'Unknown codes show ""Coupon code not recognised"".'
With csv: 8 rows
  US-205: 4 criteria, max_cases '5'
  second criterion: Subtotals under $50.00 are unchanged and show "Spend $50.00 to use SAVE10".
First column name, plain utf-8:   '\ufeffstory_id'
First column name, utf-8-sig:     'story_id'
```

**Reading the result:**

- **14 "rows" by hand, 8 with `csv`.** The file has 15 physical lines (a header and 14 more), but US-205, US-312, US-313 and US-315 each spread their criteria over several lines inside one quoted cell. By hand, the second "row" is a sentence fragment with one field, and it would become a story whose ID is `Subtotals under $50.00...`. Your three rules would reject it, but with a misleading reason, and the real US-205 would lose three of its four criteria.
- **The doubled quotes are gone with `csv`.** `""Spend $50.00 to use SAVE10""` in the file becomes `"Spend $50.00 to use SAVE10"` in the criterion, exactly the text gate 1 and later the generated tests will compare with.
- **The BOM is invisible but real.** The class file has no BOM, so the script adds one in memory, the way Excel's "CSV UTF-8" format does. Read with plain `utf-8`, the first column is called `'﻿story_id'`, so `row["story_id"]` raises `KeyError` on a file that looks perfect in any editor. With `utf-8-sig` the marker is dropped.

### 11. Worked example: a dry run with a report

`ingest.py` saves files as it goes and prints one line per row. Two of Section 7's policy questions, duplicates and stale files, need the whole export in view before any file is written. A **dry run** applies the rules and reports what *would* happen, without writing anything:

```python
# ingest_report_extra.py - a dry run of ingestion: same three rules, plus a report
# Usage: python ingest_report_extra.py [path to a CSV export]   (default: inbox/stories.csv)
import csv
import glob
import os
import sys


def ingestion_problem(row):
    """The same three rules as ingest.py, in the same order. None means the row is fine."""
    sid = row["story_id"].strip().upper()
    acs = [line.strip() for line in (row["acceptance_criteria"] or "").splitlines() if line.strip()]
    if not (len(sid) == 6 and sid.startswith("US-") and sid[3:].isdigit()):
        return "story_id is not like US-123"
    if not acs:
        return "no acceptance criteria"
    if not (row["max_cases"] or "").strip().isdigit():
        return "max_cases is not a whole number"
    return None


path = sys.argv[1] if len(sys.argv) > 1 else "inbox/stories.csv"
with open(path, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

accepted, rejected, seen = [], [], {}
for number, row in enumerate(rows, start=1):
    sid = row["story_id"].strip().upper()
    problem = ingestion_problem(row)
    if problem is None and sid in seen:
        problem = f"duplicate of row {seen[sid]}"
    if problem:
        rejected.append((number, sid, problem))
    else:
        seen[sid] = number
        accepted.append(sid)

on_disk = sorted(os.path.basename(p)[:-5] for p in glob.glob("stories/*.json"))
stale = [sid for sid in on_disk if sid not in accepted]

print(f"Export: {path}")
print(f"Rows read: {len(rows)} | accepted: {len(accepted)} | rejected: {len(rejected)}")
for number, sid, problem in rejected:
    print(f"  row {number}: {sid} | REJECTED | {problem}")
print(f"Story files in stories/ that this export doesn't contain: {', '.join(stale) or 'none'}")
```

`ingestion_problem()` repeats `ingest.py`'s three rules in the same order (the class `ingest.py` runs at import, so it can't be imported without running). The report adds two checks: a **duplicate** after tidying (`us-205` and `US-205` are the same story), and **stale files**: story files in `stories/` that this export doesn't contain.

On the class export, `python ingest_report_extra.py` prints:

```text
Export: inbox/stories.csv
Rows read: 8 | accepted: 5 | rejected: 3
  row 6: US-316 | REJECTED | no acceptance criteria
  row 7: US-317 | REJECTED | max_cases is not a whole number
  row 8: US 318 | REJECTED | story_id is not like US-123
Story files in stories/ that this export doesn't contain: none
```

The same five accepted and three rejected as `ingest.py`, and no stale files, because `stories/` holds exactly the five accepted stories.

Now make a changed export. Copy `inbox/stories.csv` to `inbox/stories_mine.csv` (never edit the starter file), delete the US-313 row (both of its lines), and add this line at the end:

```text
us-205,Apply coupon at checkout (copy),SAVE10 gives 10% off a subtotal of $50.00 or more.,3
```

`python ingest_report_extra.py inbox/stories_mine.csv` prints:

```text
Export: inbox/stories_mine.csv
Rows read: 8 | accepted: 4 | rejected: 4
  row 5: US-316 | REJECTED | no acceptance criteria
  row 6: US-317 | REJECTED | max_cases is not a whole number
  row 7: US 318 | REJECTED | story_id is not like US-123
  row 8: US-205 | REJECTED | duplicate of row 1
Story files in stories/ that this export doesn't contain: US-313
```

Two problems that `ingest.py` would never mention:

1. **Row 8 is a second US-205.** After tidying, `us-205` is `US-205`. The report keeps the first and rejects the copy, naming the row it duplicates.
2. **US-313 is stale.** It's no longer in the export, but `stories/US-313.json` is still on disk, so the next `python chain.py` would test it again.

What would `ingest.py` itself do with this export? In a spare copy of the folder, with `stories_mine.csv` copied over `inbox/stories.csv`, `python ingest.py` printed:

```text
US-205 | saved | stories/US-205.json
US-311 | saved | stories/US-311.json
US-312 | saved | stories/US-312.json
US-315 | saved | stories/US-315.json
US-316 | REJECTED | no acceptance criteria
US-317 | REJECTED | max_cases is not a whole number
US 318 | REJECTED | story_id is not like US-123
US-205 | saved | stories/US-205.json
```

US-205 is "saved" **twice**, and the second save wins: `stories/US-205.json` now holds the copy's title, **one** criterion and `max_cases` 3. Three of US-205's acceptance criteria have disappeared, every line says `saved`, and nothing looks wrong. That's Section 7's "worst choice" happening for real: the result depends on row order, and nobody is told. And `stories/US-313.json` is still there.

**The fix is a policy, then code.** Agree with the team that a duplicate is rejected and named, and that stale files are listed (or the folder is emptied before every import), then build that into ingestion. The dry run is the cheap way to see the problem before you decide.

### 12. Worked example: supporting data

Section 8's coupon export, run for real. The rules come from what a coupon check will need: a code in standard form, a whole-number percentage, and a minimum like `50.00`:

```python
# coupons_ingest_extra.py - ingestion rules for supporting data: an illustrative coupon export
import csv
import io

# Invented for this lesson (it's not a file in your folder): the coupon export from Section 8
EXPORT = """code,percent_off,min_subtotal
SAVE10,10,50.00
save20 ,20,100.00
FREESHIP,0,
WELCOME5,5%,25,00
"""


def coupon_problems(row):
    """Every rule the coupon checks rely on. An empty list means the row is fine."""
    if None in row:                       # DictReader puts extra fields under the key None
        return [f"{len(row) - 1 + len(row[None])} fields, expected 3 (a comma inside a number?)"]
    problems = []
    code = row["code"]
    if code != code.strip().upper():
        problems.append(f"code {code!r} is not in standard form: are codes case-sensitive? ask the PO")
    if not row["percent_off"].isdigit() or not 1 <= int(row["percent_off"]) <= 100:
        problems.append(f"percent_off {row['percent_off']!r} is not a whole number from 1 to 100")
    whole, dot, cents = row["min_subtotal"].partition(".")
    if row["min_subtotal"] == "":
        problems.append("min_subtotal is empty: 'no minimum' or 'unknown'? ask the PO")
    elif not (whole.isdigit() and dot and len(cents) == 2 and cents.isdigit()):
        problems.append(f"min_subtotal {row['min_subtotal']!r} is not like 50.00")
    return problems


for row in csv.DictReader(io.StringIO(EXPORT)):
    problems = coupon_problems(row)
    print(f"{row['code']!r:11} | {'REJECTED | ' + '; '.join(problems) if problems else 'accepted'}")
```

`python coupons_ingest_extra.py` prints:

```text
'SAVE10'    | accepted
'save20 '   | REJECTED | code 'save20 ' is not in standard form: are codes case-sensitive? ask the PO
'FREESHIP'  | REJECTED | percent_off '0' is not a whole number from 1 to 100; min_subtotal is empty: 'no minimum' or 'unknown'? ask the PO
'WELCOME5'  | REJECTED | 4 fields, expected 3 (a comma inside a number?)
```

Three things are different from the story rules, on purpose:

- **All problems, not the first one.** `coupon_problems()` collects every broken rule. FREESHIP breaks two, and a person fixing the export wants both at once. `ingest.py` stops at the first rule because its rules depend on each other (there's no point checking `max_cases` of a row without an ID); these don't.
- **Some rejections are questions.** `save20 ` could be tidied, but only if codes aren't case-sensitive, and US-205 doesn't say. FREESHIP's `0` percent might be fine: a free-shipping coupon isn't a percentage discount at all, so the data model may need another field. The message says who must decide.
- **A comma in a number splits the row.** `25,00` (a comma as the decimal point) gives four fields. `csv.DictReader` doesn't fail: it puts the extra value under the key `None`. Check for that key, or the row quietly loses its last field.

### 13. Where ingestion fits in the chain's outcomes

By the end of Monday the chain has four final states for a story: DONE, WAITING_FOR_PO, FAILED and ERROR. A rejected row is different: it never becomes a story, so it never reaches the chain at all.

| Outcome | Where it happens | What it means | Who acts |
|---|---|---|---|
| **REJECTED** | Ingestion | The export row has the wrong shape | Whoever owns the tracker data (often the PO) |
| **WAITING_FOR_PO** | After gate 1 | The story is valid but not testable yet | The product owner |
| **FAILED** | A gate | An agent's answer broke a rule | The agent's maintainer |
| **ERROR** | Getting an answer | A call failed or a reply was unreadable | Whoever runs the chain |
| **DONE** | End of the chain | Ready for a tester | A tester |

Keep REJECTED separate from the others. A rejected row costs nothing downstream: no agent is called and no usage is spent. That's another reason to reject early and loudly.

### 14. Common mistakes and how to spot them

- **Splitting CSV lines by hand.** Symptom: more stories than expected, with sentence fragments as IDs. Fix: `csv.DictReader`.
- **Forgetting `utf-8-sig`.** Symptom: `KeyError: 'story_id'`. Fix: open with `encoding="utf-8-sig"`.
- **Silent defaults.** Symptom: nothing is ever rejected, yet test counts look odd. Fix: replace any invented value with a rejection.
- **Checking quality in ingestion.** Symptom: vague stories rejected before the designer can ask a question. Fix: shape only.
- **Removing quotes while editing the CSV.** Symptom: US-205 becomes four rows. Fix: a cell with line breaks must stay in `"..."`.
- **Letting the last duplicate win.** Symptom: a story suddenly has fewer criteria, and every line says `saved`. Fix: find duplicates after tidying and reject all but the first, by row number (Section 11).
- **Forgetting the files you didn't write.** Symptom: a story removed from the tracker is still tested. Fix: list stale files, or empty `stories/` before each import.
- **Ignoring extra fields.** Symptom: a value silently missing from a row. Fix: check for `DictReader`'s `None` key.

## Practice Exercises

All exercises use your `01-building-agent-chains` folder. Back up `inbox/stories.csv` before you change it, and restore it afterwards.

**Exercise 1: Rule by rule (easy, ✍️).** For each rejected row in the checkpoint, name the `check_reply.py` rule (R1–R5) that would have gone wrong later if ingestion had let it through.

**Exercise 2: Add a story (easy).** Add a row for *US-319 Wishlist: shoppers can add up to 50 items; adding a 51st shows "Wishlist is full"; max 3 tests*, with the two ACs on separate lines inside one quoted cell. Run `python ingest.py`. Then open `stories/US-319.json`: are both ACs there, numbered AC1 and AC2?

**Exercise 3: A fourth rule (medium).** Add a rule that rejects a row whose `title` is empty. Where in the `if` / `elif` chain does it go, and does the order matter? Test it with a row that has an empty title.

**Exercise 4: Duplicates (medium).** Add a second US-313 row with a different title. Run `python ingest.py`. Which version ends up in `stories/US-313.json`, and was anyone told? Write a rule that rejects the second copy with a reason.

**Exercise 5: Free text with Claude (medium, 🤖).** Paste these notes into Claude with a prompt that follows Section 9's rules, and ask for one CSV row (header `story_id,title,acceptance_criteria,max_cases`, story ID US-320):

```text
- save cart: signed-in people can save the cart and get it back next time.
  Guests get a message telling them to sign in (Priya to confirm the text). keep tests small, 3 max
- also talked about wishlists, not this sprint
```

Compare the reply with the notes, line by line. Did it invent the guest message? Did it keep the `UNCLEAR:` marker and leave out wishlists?

**Exercise 6: Dry run first (easy).** Add the US-319 row from the handout's Your Turn 2 to your `inbox/stories_mine.csv`, then run `python ingest_report_extra.py inbox/stories_mine.csv` before running `ingest.py`. Is it accepted? How many rows are accepted now?

**Exercise 7: Report every problem (medium).** Change `ingestion_problem()` into `ingestion_problems()`, returning a list of every broken rule, like `coupon_problems()`. Which row in the class export breaks more than one rule? Is the extra information worth it for stories, given that the rules depend on each other?

**Exercise 8: Decide the duplicate policy (medium, ✍️).** Your team has three options for a duplicate ID: keep the first, keep the last, or stop the whole import. For each, write one situation where it's the right choice and one where it's dangerous. Which would you choose for this course's tracker, and why?

**Exercise 9: A row with an extra field (harder).** In your `stories_mine.csv`, add a row whose `max_cases` is written `3,5`. Predict what `csv.DictReader` gives for `max_cases` and for the key `None`, then run `ingest_report_extra.py`. Is the row accepted? Should it be? Add a fourth rule that rejects any row with extra fields.

## Knowledge Check

1. Name ingestion's five jobs.
2. Where do ingestion's rules come from?
3. Why is filling an empty `max_cases` with 5 wrong, when uppercasing `us-312` is fine?
4. Why must a CSV be read with the `csv` module and not split on commas?
5. Why is US-311 ("should appear fast") accepted?
6. An AI turned meeting notes into a perfectly shaped row. Why isn't that enough?
7. How many rows does the class export have, and why does splitting it by line give a different number?
8. What is a dry run, and why is it useful for ingestion?
9. Two rows tidy to the same ID. What does `ingest.py` do, and why is that dangerous?
10. What is a stale story file, and how does one get processed by mistake?
11. Why does `coupon_problems()` report every problem, while `ingest.py` stops at the first?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Read, normalise, validate, reject with a reason, report.
2. From what the next step needs: `check_reply.py` needs an exact story ID, AC IDs and a whole-number `max_cases`.
3. The space and lower case were clearly unintended; the 5 is invented, and R3 would check against a number nobody chose.
4. Quoted cells can contain line breaks and commas, and quotes inside them are doubled; splitting by hand breaks them.
5. Its shape is right. Judging "fast" is the designer's job, and the designer asks the product owner a precise question.
6. Code checks only shape. The AI may have invented details (like an exact message) that aren't in the notes; only a person comparing it with the source can see that.
7. Eight rows (plus a header). Four rows have criteria on several lines inside one quoted cell, so splitting by line gives 14 "rows", several of them sentence fragments.
8. Applying the rules and reporting what would happen, without writing any files. It shows problems that need the whole export in view (duplicates, stale files) before anything changes.
9. It saves both, so the second overwrites the first: the story's content now depends on row order, and every line says `saved`. In the lesson's example, US-205 lost three of its four criteria.
10. A file left in `stories/` from an earlier import whose story is no longer in the export. Ingestion never deletes files, and the chain processes every file in the folder.
11. The coupon rules are independent, so the person fixing the export benefits from seeing all of them at once. The story rules depend on each other (an ID comes first), so stopping at the first one is enough.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Ingestion** | Reading raw input, tidying it, checking it, and rejecting what can't be converted |
| **Export** | A file a tool produces from its data, e.g. a tracker's CSV of stories |
| **CSV** | Comma-separated values: a plain-text table, one record per row |
| **Normalise** | Turn safe, unintended differences into one standard form |
| **BOM** | An invisible marker at the start of some files; read with `utf-8-sig` |
| **Idempotent** | Gives the same result however many times you run it |
| **Dry run** | Applying the rules and reporting the result without writing anything |
| **Duplicate ID** | Two rows that become the same ID after tidying |
| **Stale file** | An old output file whose input is no longer in the export |
| **REJECTED** | An export row that never becomes a story; it never reaches the chain |

## Summary

- **Ingestion** is the pipeline's goods-in desk: read, normalise, validate, reject with a reason, report.
- Its rules come from **what the next step needs**: `check_reply.py` needs an exact ID, AC IDs and a whole-number `max_cases`.
- **Tidy, don't invent.** Never fill a missing value; reject it with a reason.
- Read CSV with `csv.DictReader` and `utf-8-sig`; quoted cells can span lines.
- Ingestion checks **shape**, not quality. When an AI drafts structure from free text, a person checks the meaning.
- A **dry run** shows duplicates and stale files before anything is written; decide the policy, then build it in.
- Supporting data follows the same five jobs; when a rejection is really a **question**, say who must answer it.

## Additional Resources

- [Python `csv` module](https://docs.python.org/3/library/csv.html): `DictReader`, quoting, and why to open files with `newline=""`.
- [Python codecs: `utf-8-sig`](https://docs.python.org/3/library/codecs.html#module-encodings.utf_8_sig): reading files that start with a BOM.
