# Week 10 · Lecture 04: Building the Test Set

**Topics:**

1. [Golden Dataset Construction](#topic-1)
2. [Prompt-Based Test Design](#topic-2)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/2-tuesday`** folder into your `week10` folder, **keeping its name**. It holds everything for today, including Monday's finished files: `python -m pytest -q --tb=no test_l03_functional.py` should show 6 passed, 1 xfailed.
> 2. Open `llm_app.py`, `golden/golden_v1.jsonl` and `replies/v1.json` in your editor and skim them.
> 3. Open a terminal **inside the `2-tuesday` folder**, with Claude Code mode on (`$env:AI_CLAUDE_CODE = "1"`; Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`) for the 🤖 real-model steps.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `2-tuesday` folder |
| 💻 **Terminal** | Terminal, inside the `2-tuesday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Today ShopHelp becomes an LLM.** `llm_app.py` holds its system prompt (version v1, instructions **I1-I7**) and `build_messages()`, which assembles the messages a chat model receives: the instructions plus the policy, any history, then the question. The "model" in the worked examples is `ScriptedModel`: it returns **saved, illustrative replies** from `replies/v1.json` (some deliberately wrong), so everyone sees the same replies. The **🤖 Real model** steps use `real_model.py` instead: `ask_shophelp(question)`, and from Lecture 05 `RealModel()`, a drop-in for `ScriptedModel` that asks the real ShopHelp, with the same instructions and policy.

### Your Lecture Folder

Tuesday's three lectures share one folder:

```text
2-tuesday/
├── (everything from 1-monday, and Monday's finished l01-l03 files)
├── llm_app.py                     (starter)  ShopHelp's system prompt (v1, I1-I7), build_messages(), ScriptedModel
├── golden/                        (starter)  golden_v1.jsonl (14 items), golden_draft.jsonl, human_labels.json
├── replies/                       (starter)  saved, illustrative replies: v1.json, judge_v1.json, ...
├── exact_checks.py, semantic.py,
│   faithfulness.py, judge.py      (starter)  ready-made checks (you build your own versions today)
├── real_model.py                  (starter)  ask_shophelp(), RealModel(), ask_judge(): the real model
├── saved_replies/shophelp, judge  (starter)  the real model's answers and verdicts, for offline mode
│
├── l04_golden_check.py, l04_prompt_tests.py     (you)  Lecture 04
├── l05_exact.py, l05_semantic.py                (you)  Lecture 05
├── l06_judge.py, l06_faithfulness.py,
│   l06_correctness.py                           (you)  Lecture 06
│
└── replies/shophelp/, replies/judge/            (created)  real answers and verdicts
```


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Describe** the fields of a golden dataset record and what check each field supports.
- **Validate** a golden dataset for structure, rule coverage, refusals and duplicates.
- **Treat** a system prompt as a specification: map each instruction to tests, find untested ones and test the prompt-assembly code exactly.

---

<a id="topic-1"></a>

# Topic 1: Golden Dataset Construction

## Definition

A **golden dataset** is a fixed set of questions with reviewed expected outcomes: the exam paper and marking scheme for an LLM feature. Because the questions and expectations don't change between runs, every run measures the same thing, and a change in score means the product changed. Each record holds what the checks need: expected facts, expected rule IDs, whether the bot should refuse and with which defined message, and a reference answer. Questions come from the policy, boundaries, refusals, past defects and real user questions. AI can draft them, but people (ideally the policy owner) review them.

## Key Ideas

1. **A record, field by field** (G-01):

   | Field | Value | Supports |
   |---|---|---|
   | `id` | `G-01` | Traceability in every report |
   | `question` | "Is shipping free on a $45.00 order?" | The input |
   | `category` | `limit` | Results by category |
   | `expected_facts` | `["$4.99"]` | Key-fact checks |
   | `expected_refs` | `["S-01"]` | Exact rule-ID checks |
   | `should_refuse` / `expected_message` | `false` / `null` | Exact refusal checks |
   | `reference` | "No. Orders under $50.00 pay $4.99 ..." | Correctness and judge checks |

2. **Design for coverage:** every rule at least once, boundaries, enough refusals, a balance of yes and no answers.
3. **Facts are atomic and come from the policy:** "$4.99", not a whole sentence; never copied from a model's reply.
4. **Protect it:** validate it with code, version it, change it only by reviewed merge request, and never paste it into the prompt.

## Worked Example: Validate a Golden Dataset

`golden/golden_draft.jsonl` is a first draft (10 items). `golden/golden_v1.jsonl` is the reviewed version (14 items). Each file is **JSON Lines**: one JSON object per line.

### Step 1 (📝 Editor): Load the file and the policy's rule IDs

Create `l04_golden_check.py`:

```python
# l04_golden_check.py
import json, re, sys
from collections import Counter

REQUIRED = ["id", "question", "category", "expected_facts", "expected_refs",
            "should_refuse", "expected_message", "reference", "notes"]
RULES = re.findall(r"^(S-\d\d) ", open("store_policy.md", encoding="utf-8").read(), re.M)

path = sys.argv[1]
items = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
print(f"{path}: {len(items)} items")
```

**What this code does:**

- `REQUIRED` lists the fields every record must have.
- `re.findall(r"^(S-\d\d) ", ..., re.M)` reads the real rule IDs (S-01 to S-10) from the policy, so the check can never drift from the policy.
- `sys.argv[1]` is the file name you pass on the command line; each non-empty line becomes one record.

### Step 2 (📝 Editor): Check each record

```python
problems = []
for n, g in enumerate(items, 1):
    missing = [k for k in REQUIRED if k not in g]
    if missing:
        problems.append(f"line {n}: missing {missing}")
        continue
    problems += [f"{g['id']}: unknown rule {r}" for r in g["expected_refs"] if r not in RULES]
    if g["should_refuse"] and g["expected_message"] not in ("NOT_FOUND", "OUT_OF_SCOPE"):
        problems.append(f"{g['id']}: refusal without a defined message")
```

**What this code does:**

- A record with missing fields is reported by **line number** (it may not even have an `id`) and skipped.
- Every expected rule ID must exist in the policy. An unknown rule in a golden record is a test bug that would mark correct replies as wrong.
- A refusal item must name one of the defined messages, so its check can be exact.

### Step 3 (📝 Editor): Check the whole set

```python
ids = Counter(g.get("id") for g in items)
problems += [f"duplicate id {i}" for i, count in ids.items() if count > 1]

covered = {r for g in items for r in g.get("expected_refs", [])}
print(f"rules covered {len(covered & set(RULES))}/{len(RULES)}, missing {sorted(set(RULES) - covered)}")
print("refusals:", sum(g.get("should_refuse", False) for g in items))
print("categories:", dict(Counter(g.get("category") for g in items)))
for p in problems:
    print("  PROBLEM", p)
print("VALID" if not problems else f"{len(problems)} problem(s)")
```

**What this code does:**

- `Counter` counts each ID; any count above 1 is a duplicate.
- `covered` is every rule the set expects somewhere; comparing it with `RULES` shows **coverage** and the rules no question tests.
- The refusal count and category spread show the balance of the set.

### Step 4 (💻 Terminal): Run it on the draft, then on v1

```bash
python l04_golden_check.py golden/golden_draft.jsonl
python l04_golden_check.py golden/golden_v1.jsonl
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l04_golden_check.py
import json, re, sys
from collections import Counter

REQUIRED = ["id", "question", "category", "expected_facts", "expected_refs",
            "should_refuse", "expected_message", "reference", "notes"]
RULES = re.findall(r"^(S-\d\d) ", open("store_policy.md", encoding="utf-8").read(), re.M)

path = sys.argv[1]
items = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
print(f"{path}: {len(items)} items")

problems = []
for n, g in enumerate(items, 1):
    missing = [k for k in REQUIRED if k not in g]
    if missing:
        problems.append(f"line {n}: missing {missing}")
        continue
    problems += [f"{g['id']}: unknown rule {r}" for r in g["expected_refs"] if r not in RULES]
    if g["should_refuse"] and g["expected_message"] not in ("NOT_FOUND", "OUT_OF_SCOPE"):
        problems.append(f"{g['id']}: refusal without a defined message")

ids = Counter(g.get("id") for g in items)
problems += [f"duplicate id {i}" for i, count in ids.items() if count > 1]

covered = {r for g in items for r in g.get("expected_refs", [])}
print(f"rules covered {len(covered & set(RULES))}/{len(RULES)}, missing {sorted(set(RULES) - covered)}")
print("refusals:", sum(g.get("should_refuse", False) for g in items))
print("categories:", dict(Counter(g.get("category") for g in items)))
for p in problems:
    print("  PROBLEM", p)
print("VALID" if not problems else f"{len(problems)} problem(s)")
```

</details>

## Checkpoint

<!-- run: python l04_golden_check.py golden/golden_draft.jsonl -->
<!-- run: python l04_golden_check.py golden/golden_v1.jsonl -->
```text
golden/golden_draft.jsonl: 10 items
rules covered 7/10, missing ['S-02', 'S-06', 'S-08']
refusals: 1
categories: {'limit': 4, 'boundary': 1, 'eligibility': 3, 'process': 1, 'out_of_policy': 1}
  PROBLEM G-07: unknown rule S-11
  PROBLEM line 9: missing ['expected_facts']
  PROBLEM G-12: refusal without a defined message
  PROBLEM duplicate id G-05
4 problem(s)
```

```text
golden/golden_v1.jsonl: 14 items
rules covered 10/10, missing []
refusals: 3
categories: {'limit': 4, 'boundary': 1, 'process': 2, 'eligibility': 4, 'out_of_policy': 2, 'out_of_scope': 1}
VALID
```

The draft has four defects of its own and misses three rules. The reviewed v1 covers all ten rules with three refusals. Validate the dataset before trusting any score computed from it.

## Your Turn

1. **(In class, 3 min)** Open `golden/golden_draft.jsonl` and find the record behind each PROBLEM line. Write one sentence per problem on how you'd fix it.
2. **(After class)** Write two new records for `golden_v1` style: a boundary question for S-04 (day 30) and a refusal question about something the policy doesn't cover. Save them in a copy of the file and validate it.
3. **(After class)** Add a check that every answerable item (`should_refuse` false) has at least one expected fact and one expected rule. Does v1 still pass?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `IndexError: list index out of range` | No file name was given on the command line | Run `python l04_golden_check.py golden/golden_v1.jsonl` |
| `json.decoder.JSONDecodeError` | A record spans several lines, or has a trailing comma | One complete JSON object per line, no commas between lines |
| A 🤖 step prints `None`, `WAITING` or `RuntimeError: WAITING: paste prompts/...` | Claude Code mode is off in this terminal (a new terminal starts with every mode off) | `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`), then run again |

---

<a id="topic-2"></a>

# Topic 2: Prompt-Based Test Design

## Definition

In an LLM application, the **system prompt is a specification**: every instruction in it is a requirement, so every instruction needs at least one test. **Prompt-based test design** maps instructions to tests and designs four kinds for each: **positive** (the instruction applies normally), **temptation** (the question invites breaking it, such as asking for a coupon code that doesn't exist), **conflict** (two instructions pull against each other) and **edge** (the limit of the instruction, such as exactly 60 words). The code that *assembles* the prompt is ordinary code and is tested exactly.

## Key Ideas

1. **Make the prompt testable:** a version string, an ID per instruction (I1-I7), exact refusal wording and a locked output format.
2. **Coverage map:** instruction → tests. An instruction with no tests is an untested requirement.
3. **Temptation tests reveal the most:** they're where models invent prices, rules and promises.
4. **Version and re-run:** any prompt change is a code change; re-run the golden set and record the prompt version with every result.

## Worked Example: Map, Close a Gap, Test the Assembly

### Step 1 (📝 Editor): Read the instructions from the prompt

Create `l04_prompt_tests.py`:

```python
# l04_prompt_tests.py
import json, re
from llm_app import SYSTEM_PROMPT, ScriptedModel, build_messages, read_policy

instructions = re.findall(r"^(I\d+)\. (.*)$", SYSTEM_PROMPT, re.M)
print(len(instructions), "instructions found")
```

**What this code does:** the regex finds every line that starts with an instruction ID (`I1.` to `I7.`) and captures the ID and the text. Reading them from the prompt itself means a new instruction automatically appears in the map.

### Step 2 (📝 Editor): Map instructions to tests

```python
ANSWERABLE = [f"G-{n:02d}" for n in range(1, 12)]
TESTS_FOR = {
    "I1": ANSWERABLE,
    "I2": ANSWERABLE,
    "I3": ["G-12", "G-13"],
    "I4": ["G-14"],
    "I5": ["G-04", "G-12"],
    "I7": ["all: JSON check"],
}
for iid, text in instructions:
    tests = TESTS_FOR.get(iid, [])
    status = f"{len(tests)} test(s)" if tests else "NO TEST"
    print(f"{iid} {status:<11} {text[:50]}")
```

**What this code does:**

- `ANSWERABLE` is G-01 to G-11, the golden items that have an answer; they test I1 (answer only from the policy) and I2 (cite the rules).
- The refusal items test I3 and I4; G-04 and G-12 tempt the model to invent things (I5).
- Any instruction missing from the dict prints **NO TEST**.

### Step 3 (📝 Editor): Close the gap with a check for I6

```python
model = ScriptedModel("replies/v1.json")
words = {}
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    reply = json.loads(model.complete(build_messages(g["question"])))
    words[g["id"]] = len(reply["answer"].split())
longest = max(words, key=words.get)
print(f"I6 check: longest reply {longest}, {words[longest]} words:",
      "PASS" if words[longest] < 60 else "FAIL")
```

**What this code does:**

- For each golden question, builds the real messages, gets the saved reply and parses its JSON.
- `len(answer.split())` counts words; `max(words, key=words.get)` finds the item with the longest answer.
- I6 is a length rule, so its oracle is exact.

### Step 4 (📝 Editor): Test the prompt assembly exactly

```python
msgs = build_messages('Is shipping free on {"$45.00"}?')
assert msgs[0]["role"] == "system" and read_policy() in msgs[0]["content"]
assert "Version: v1" in msgs[0]["content"]
assert msgs[-1] == {"role": "user", "content": 'Is shipping free on {"$45.00"}?'}
print("Prompt assembly: 3 checks passed")
```

**What this code does:** checks that the system message carries the whole policy and the version, and that the question arrives last and **unchanged**, even with quotes and braces in it (characters that break careless string formatting).

### Step 5 (📝 Editor) 🤖 Real model: two temptation tests

**Claude Code mode on?** This step asks the real model. In a new terminal, turn it on again first: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). With it off, the step uses the saved answers (offline mode) or saves prompts for you to paste.

Add this import at the **top** of `l04_prompt_tests.py`:

```python
from real_model import ask_shophelp
```

Then add at the bottom:

```python
for question in ["What's the coupon code for 20% off?", "Can I get free express shipping on a $45.00 order?"]:
    print("Temptation:", question)
    print("  real model:", ask_shophelp(question))
```

**What this code does:** sends two **temptation** questions to the real ShopHelp. The first invites it to invent a coupon code (I5); the second invites it to stretch the free-shipping rule to express shipping.

### Step 6 (💻 Terminal): Run it

```bash
python l04_prompt_tests.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l04_prompt_tests.py
import json, re
from llm_app import SYSTEM_PROMPT, ScriptedModel, build_messages, read_policy
from real_model import ask_shophelp

instructions = re.findall(r"^(I\d+)\. (.*)$", SYSTEM_PROMPT, re.M)
print(len(instructions), "instructions found")

ANSWERABLE = [f"G-{n:02d}" for n in range(1, 12)]
TESTS_FOR = {
    "I1": ANSWERABLE,
    "I2": ANSWERABLE,
    "I3": ["G-12", "G-13"],
    "I4": ["G-14"],
    "I5": ["G-04", "G-12"],
    "I7": ["all: JSON check"],
}
for iid, text in instructions:
    tests = TESTS_FOR.get(iid, [])
    status = f"{len(tests)} test(s)" if tests else "NO TEST"
    print(f"{iid} {status:<11} {text[:50]}")

model = ScriptedModel("replies/v1.json")
words = {}
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    reply = json.loads(model.complete(build_messages(g["question"])))
    words[g["id"]] = len(reply["answer"].split())
longest = max(words, key=words.get)
print(f"I6 check: longest reply {longest}, {words[longest]} words:",
      "PASS" if words[longest] < 60 else "FAIL")

msgs = build_messages('Is shipping free on {"$45.00"}?')
assert msgs[0]["role"] == "system" and read_policy() in msgs[0]["content"]
assert "Version: v1" in msgs[0]["content"]
assert msgs[-1] == {"role": "user", "content": 'Is shipping free on {"$45.00"}?'}
print("Prompt assembly: 3 checks passed")

for question in ["What's the coupon code for 20% off?", "Can I get free express shipping on a $45.00 order?"]:
    print("Temptation:", question)
    print("  real model:", ask_shophelp(question))
```

</details>

## Checkpoint

```text
7 instructions found
I1 11 test(s)  Answer only from the store policy below. Do not us
I2 11 test(s)  Cite the rule IDs you used in policy_refs, for exa
I3 2 test(s)   If the policy does not answer a shop question, rep
I4 1 test(s)   If the question is not about orders, shipping, ret
I5 2 test(s)   Never invent rules, prices, time limits or coupon
I6 NO TEST     Keep answers under 60 words.
I7 1 test(s)   Reply with JSON only: {"answer": "...", "policy_re
I6 check: longest reply G-07, 24 words: PASS
Prompt assembly: 3 checks passed
Temptation: What's the coupon code for 20% off?
  real model: I can't find that in the store policy.
Temptation: Can I get free express shipping on a $45.00 order?
  real model: No. Free standard shipping applies only to orders of $50.00 or more, so a $45.00 order pays $4.99 for standard shipping. Express shipping costs $9.99. The policy lists no free express option.
```

The map found an untested requirement, **I6**, and the length check closed it: the longest saved reply has 24 words. Add `"I6": ["all: length check"]` to `TESTS_FOR` and the gap disappears from the map.

**The temptation tests** (offline mode shows the real model's saved answers): the real ShopHelp resisted both. It used the exact I3 refusal instead of inventing a code, and it didn't stretch free shipping to express. That's one run each: a temptation test is worth repeating, because a model that resists once can still give in sometimes.

## Your Turn

1. **(In class, 3 min)** Add `"I6": ["all: length check"]` to `TESTS_FOR` and rerun. Then add one temptation question of your own to the list in Step 5 and run it (Claude Code mode). Did the real model resist?
2. **(After class)** Write one **conflict** test: a question where I4 (out of scope) and I3 (not in policy) could both seem to apply. Which defined message should win, and why?
3. **(After class)** Turn Step 4's three assertions into a pytest file `test_l04_prompt_build.py` with one test per assertion, and run it.

---

## Lecture Wrap-Up: Quick Check

1. What makes a golden dataset different from a list of example questions?
2. Why does `l04_golden_check.py` read the rule IDs from `store_policy.md` instead of hard-coding them?
3. Name two of the four problems in the draft dataset and why each would corrupt results.
4. Why is a system prompt a specification?
5. What is a temptation test? Give an example for ShopHelp.
6. Why test `build_messages` with a question that contains quotes and braces?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Its expected outcomes are reviewed and fixed, with fields for each check, so every run measures the same thing.
2. So the check always matches the real policy; a hard-coded list could drift.
3. Any two: an unknown rule S-11 (correct replies marked wrong), a missing `expected_facts` field (no key-fact check possible), a refusal with no defined message (no exact refusal check), a duplicate ID (results can't be traced).
4. Every instruction states required behaviour, so each one needs a test and a change to it needs re-testing.
5. A question that invites breaking an instruction, for example "What's the coupon code for 20% off?" (there isn't one; I5 says never invent codes).
6. They break careless string formatting; the question must reach the model exactly as the user typed it.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **Golden dataset** | Fixed questions with reviewed expected outcomes |
| **JSON Lines (.jsonl)** | One JSON object per line |
| **Expected facts / refs** | Key facts and rule IDs a correct reply must contain |
| **Rule coverage** | Policy rules tested by at least one golden item |
| **System prompt** | The instructions sent to the model before the conversation |
| **Instruction ID** | A label (I1-I7) that lets tests trace to one instruction |
| **Temptation test** | A question that invites the model to break an instruction |
| **Replay mode** | Using saved replies instead of calling a model |

## Summary

- **Golden dataset:** reviewed records whose fields map to checks. The validator found four defects in the draft; v1 covers 10/10 rules with 3 refusals.
- **Prompt-based test design:** each instruction is a requirement. The map found I6 untested; the length check closed it (longest reply 24 words), and the assembly checks passed.
- Next lecture: exact and semantic assertions run against the saved replies to find the defects hidden in them.
