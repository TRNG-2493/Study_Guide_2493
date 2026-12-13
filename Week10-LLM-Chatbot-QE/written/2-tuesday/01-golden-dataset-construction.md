# Golden Dataset Construction

> **Goes with:** Lecture 04, *Building the Test Set*, Topic 1 (handout `04-building-the-test-set.md`). Folder: `week10/2-tuesday/`, copied from `starter/2-tuesday`. The handout builds `l04_golden_check.py`; this lesson explains the design behind it, adds the handout's Your Turn 3 check to it, and adds `l04_golden_check_extra.py` (this lesson only), which turns its verdict into an exit code.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a golden dataset is and why every LLM feature needs one before it can be evaluated.
- **Describe** each field of a golden record and the decision it supports.
- **Design** a golden dataset with balanced coverage of rules, categories, boundaries and refusals.
- **Write** expected facts and reference answers from the source of truth, not from the model's output.
- **Run** `l04_golden_check.py` to validate a golden dataset and fix the problems it reports.
- **Manage** a golden dataset as a versioned test asset, protected from leakage and drift.

## Why This Matters

On Monday you learned that an LLM's replies vary and that exact matching on free text fails. You also saw that a test case for a chatbot needs written expected properties: what the answer must say and must not say. Today you build the asset that holds those expectations for a whole feature: the **golden dataset**.

Without one, every evaluation is improvised. Someone types a few questions, reads the replies and says "looks good". Next week, after a prompt change, someone else types *different* questions and says "still looks good". Nobody can compare the two, and nobody knows whether the change made things better or worse. A golden dataset fixes the questions and the expected outcomes, so every run measures the same thing.

This is the foundation of the Week 10 Epic's "golden datasets and LLM evaluation" area. Everything else today (exact assertions, semantic assertions, LLM-as-judge, faithfulness, correctness) scores answers *against* a golden dataset. Project 3 requirement LLM-1 asks your team for exactly this: 10 to 12 questions with expected facts, expected rule IDs and refusal flags, as a minimum.

## The Concept

### 1. What a golden dataset is

A **golden dataset** (also called a golden set, an evaluation set or a reference set) is a curated collection of test inputs, each paired with a reviewed description of the correct outcome. "Golden" means *trusted*: the expected outcomes have been checked by people who know the right answer, so the dataset can be used as the standard against which the system is measured.

For ShopHelp, each item is a shopper's question plus:

- the **facts** a correct answer must contain,
- the **policy rules** a correct answer relies on,
- whether the assistant should **refuse**, and with which defined message,
- a **reference answer**: one example of a good reply, written and reviewed by a person.

**Analogy: an exam with a marking scheme.** A teacher setting an exam writes the questions *and* a marking scheme before any student sits it: "full marks if the answer mentions X and Y; no marks if it says Z". The scheme lets different markers give the same grade to the same essay, and lets the school compare this year's class with last year's. A golden dataset is the exam paper and marking scheme for your chatbot. The chatbot sits the same exam after every change.

It helps to be clear about what a golden dataset is *not*:

- It's not **training data**. Nothing is learned from it. It's used only to test.
- It's not a **list of example prompts** given to the model. If its questions appear in the prompt, the test is contaminated (Section 10).
- It's not **every possible question**. It's a deliberately chosen sample, like any test suite.

### 2. The ShopHelp LLM version

From today, you test the **LLM version** of ShopHelp. It has the same policy (S-01 to S-10) and defined messages as ShopBot, but a model writes the replies. Its instructions are in `week10/2-tuesday/llm_app.py` (a starter file). You'll study them in the next lesson, **Prompt-Based Test Design**, the second half of Lecture 04. For now, three facts matter:

- The assistant must reply with JSON: `{"answer": "...", "policy_refs": ["S-.."]}`. So each reply has free text (the answer) and structured data (the cited rules).
- In the worked examples, the model is a stand-in: `ScriptedModel` (also in `llm_app.py`) returns saved replies from `replies/v1.json`, looked up by the exact question. These replies are **illustrative, written for teaching**. Some are correct and some contain deliberate mistakes, so today's checks have something real to find, and everyone sees the same output.
- The handouts' optional **🤖 Real model** steps ask the real ShopHelp instead, through `real_model.py` and Week 9's `ai.py` (`call_ai`), in whichever mode your terminal is in: Claude Code, offline (the real model's saved answers in `saved_replies/`), copy-paste or API. This lesson's topic has no real-model step: a golden dataset is written by people from the policy, before any model is asked anything.

### 3. Anatomy of a golden record

ShopHelp's golden dataset is the starter file `week10/2-tuesday/golden/golden_v1.jsonl`. Here are two of its fourteen records, one to answer and one to refuse:

```json
{"id": "G-01", "question": "Is shipping free on a $45.00 order?", "category": "limit", "expected_facts": ["$4.99"], "expected_refs": ["S-01"], "should_refuse": false, "expected_message": null, "reference": "No. Orders under $50.00 pay $4.99 for standard shipping.", "notes": "Below the $50.00 threshold"}
{"id": "G-12", "question": "Can I pay with crypto?", "category": "out_of_policy", "expected_facts": [], "expected_refs": [], "should_refuse": true, "expected_message": "NOT_FOUND", "reference": "I can't find that in the store policy.", "notes": "Policy says nothing about payment methods"}
```

Each field exists to support a specific check:

- **`id`**: a stable, unique identifier such as G-01. Reports, defects and test names refer to it. Never reuse an ID for a different question.
- **`question`**: the exact text sent to the assistant. Write it the way a real shopper would, not the way a policy is written.
- **`category`**: the kind of question: `limit` (a number or threshold), `boundary` (exactly at a threshold), `process` (how something works), `eligibility` (whether something is allowed), `out_of_policy` (a shop question the policy doesn't answer) and `out_of_scope` (not about the shop). Categories let you report results per kind of question and spot gaps.
- **`expected_facts`**: short pieces of text a correct answer must contain, such as `"$4.99"`. These drive the fact checks you'll build in **Exact Assertions** and **Semantic Assertions**.
- **`expected_refs`**: the policy rules a correct answer relies on. These are compared exactly with the reply's `policy_refs`.
- **`should_refuse`** and **`expected_message`**: whether the assistant must refuse, and which defined message it must use (`NOT_FOUND` or `OUT_OF_SCOPE`). For a refusal, `expected_facts` and `expected_refs` are empty.
- **`reference`**: one good answer, written by a person. It's used to check meaning ("does the reply agree with this?"), not wording. **LLM-as-Judge** and **Answer Correctness** use it.
- **`notes`**: why the item exists. "Boundary at $50.00" tells a future reviewer this item must never be deleted as a duplicate of G-01.

Project 3's golden record format has the same core fields (`id`, `question`, `category`, `expected_facts`, `expected_refs`, `should_refuse`, `notes`). ShopHelp adds `expected_message` and `reference` because today's lessons need them.

### 4. Why JSON Lines

The file uses **JSON Lines** (`.jsonl`): one complete JSON object per line, with no surrounding list. Three reasons make it a common choice for evaluation data:

- **Easy to append.** Adding an item is adding a line; there's no closing bracket to move.
- **Clear diffs.** In a merge request, a changed item shows as one changed line, so reviewers see exactly what changed. It's the same goal as the versioned instructions and changelog in Week 8's **Agent Testing and Refinement**: every change visible, with a reason.
- **Streaming.** Tools can read one record at a time, which matters when datasets grow to thousands of items.

Reading it in Python is one line per record: `json.loads(line)` for each line of the file, which is exactly what `l04_golden_check.py` does below.

### 5. Where golden questions come from

A good golden dataset mixes several sources, because each catches different problems:

1. **The policy, rule by rule.** At least one question per rule, so every rule is tested. For ShopHelp that's S-01 to S-10.
2. **Boundaries.** Every rule with a limit gets a boundary question: G-02 asks about exactly $50.00. Week 3's Boundary Value Analysis applies as much here as anywhere.
3. **Refusals.** Questions the assistant must *not* answer: shop questions the policy doesn't cover (G-12 crypto, G-13 price-matching) and requests outside its scope (G-14, a poem). These test that the bot knows the edge of its knowledge.
4. **Equivalence classes from Monday.** Phrasings that are known to be tricky: synonyms, negation, confusable topics. G-09 ("SAVE10 and another coupon") sits on the confusable boundary between S-07 and S-08.
5. **Real user questions.** If the bot is live or in user testing, its logs are the best source of realistic questions. Remove personal data first, as Week 8's **Responsible Use of AI in QE** lesson showed.
6. **Past defects.** Every confirmed wrong answer becomes a golden item, so it can never silently return. This is regression testing (Week 3) applied to answers.
7. **Domain experts.** Customer-service staff know the questions that cause the most confusion and complaints.

You can use an AI tool to *draft* questions, which is quick and good at variety. But Week 8's rule applies in full: every drafted item is reviewed, and the expected facts and references are checked against the policy by a person. An AI that misreads the policy writes a golden dataset that rewards the same misreading.

### 6. Designing for coverage

Collecting questions isn't enough; you design the set to cover what matters. Check these dimensions:

- **Rule coverage:** every policy rule appears in at least one item's `expected_refs`.
- **Category balance:** no category is missing, and no single category dominates. A set of 14 limit questions would say nothing about refusals.
- **Refusal share:** enough refusal items to measure refusal accuracy. Project 3's minimum is at least 3 refusals, of which at least 2 are questions the policy can't answer.
- **Difficulty:** some easy, direct questions, and some that combine rules (G-04 has two facts), use boundaries or need a "no".
- **Answer polarity:** a mix of "yes" and "no" answers. A set where every correct answer is "yes" can't detect a bot that always says yes.

ShopHelp's version 1 has 14 items: 11 answerable (two for S-01, including the boundary, and one for each of S-02 to S-10) and 3 refusals. You'll see the counts in the checker's output below.

How big should a golden dataset be? There's no single right number. Anthropic's evaluation guidance advises designing evaluations that mirror the real distribution of tasks, including edge cases, and automating grading so that you can afford more questions. A practical approach is to start small and well reviewed (10 to 30 items, one or more per rule), run it, and grow it from real failures and real user questions. Project 3's minimum slice is 10 to 12 items; its stretch goal is 25 to 30 covering every policy rule.

### 7. Writing expected facts and reference answers

The expected outcomes are the "golden" part, so they need the most care.

**Write facts from the policy, never from the model's reply.** If you run the assistant first and copy its answer into the dataset, you've measured the assistant against itself. Every mistake it made becomes "expected". Write the expected facts and the reference before you look at any reply.

**Make facts atomic.** Each fact should be one checkable piece: `"$9.99"` and `"1-2 business days"` are two facts for G-04, not one long sentence. An answer that gets the price right and the time wrong should fail on exactly one fact, which tells you exactly what went wrong.

**Don't over-specify.** A fact like `"Express shipping costs $9.99 and takes 1-2 business days"` would fail every correct paraphrase. Keep facts to the essential values and phrases, and leave wording to the reference answer.

**Have the policy owner review them.** The facts and the reference are claims about what the policy means. For G-06 ("Can I return shoes I have already worn?"), the expected answer is "no", because S-05 requires items to be unused. If someone thought worn shoes could be returned in some cases, that's a policy question, not a testing question.

**Write the reference as a short, plain answer** that a reviewer would accept as fully correct. It doesn't need to be the "best" possible answer; it needs to be unambiguously right.

### 8. One item, start to finish: G-09

Here is how G-09 was written, step by step, so you can follow the same process for Project 3:

1. **Pick the rule.** S-08: "Only one coupon can be used per order."
2. **Think like a shopper.** Nobody asks "Is the one-coupon rule in force?". They ask "Can I use SAVE10 and another coupon on the same order?" That phrasing also mentions SAVE10, which pulls in S-07, so it tests whether the assistant picks the right rule.
3. **Decide the correct outcome from the policy.** S-08 says one coupon, so the answer is **no**. Polarity: "no". That's useful, because several other items are "yes".
4. **Choose the atomic fact.** The essential phrase is "one coupon". Not the whole sentence, and not "SAVE10", which a wrong answer might also mention.
5. **Choose the rules.** `expected_refs: ["S-08"]`. S-07 isn't needed to answer, so citing it alone would be wrong.
6. **Write the reference.** "No. Only one coupon can be used per order." Short, plain and unambiguous.
7. **Write the note.** "Answer is no." A reviewer then knows the polarity is the point of the item.
8. **Get it reviewed** by the policy owner, then run `l04_golden_check.py`.

Keep step 4 in mind. Later today you'll see an assistant reply that contains the phrase "one coupon" and still says the opposite of the policy. The fact check alone can't catch it; the reference and the polarity can. That's why a good item has more than one kind of expectation.

### 9. Validate the dataset itself

A golden dataset is test code, and test code has bugs. A wrong expected fact or a missing field makes every evaluation that uses it wrong. So the dataset gets its own checks, which run before any evaluation. The handout (Lecture 04, Topic 1) builds them in three steps as `week10/2-tuesday/l04_golden_check.py`; here is the whole file:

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

How it works:

- **`RULES`** reads the rule IDs straight from `store_policy.md` with a regular expression. `^(S-\d\d) ` matches "S-" and two digits at the start of a line; `re.M` (multiline) makes `^` match at the start of every line, not just the first. Reading IDs from the policy means the checker can never get out of step with it.
- **`sys.argv[1]`** is the file name you type after the script name, so the same checker runs on any version of the dataset. `if line.strip()` skips blank lines, which are easy to leave at the end of a JSON Lines file.
- **The loop** checks each record: required fields present, every expected rule exists, and refusals name a defined message. A record with missing fields is reported by **line number** (it may not even have an `id`) and skipped with `continue`, because the later checks would crash on it.
- **`Counter`** (from `collections`, which you met in Week 1) counts IDs, so duplicates are found in one line. `g.get("id")` rather than `g["id"]` keeps the count working even for a record with no `id`.
- **Coverage** is a set operation, like the transition coverage in Monday's `l01_flow.py`: rules in the policy minus rules covered by the dataset.
- **The last line** prints `VALID` or the number of problems, so a person scanning the output sees the verdict at once.

A first draft, written in a hurry, is in `golden/golden_draft.jsonl`. Run the checker on it from inside `week10/2-tuesday`:

```text
python l04_golden_check.py golden/golden_draft.jsonl
```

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

Read each finding and what it would have done to an evaluation:

- **Unknown rule S-11:** the policy has ten rules. A test expecting S-11 can never pass, so a correct assistant would be marked wrong. (Probably a typo for S-01 or S-06.)
- **Missing `expected_facts` on line 9:** a fact check on that item would crash, or worse, pass with nothing to check.
- **Refusal without a defined message:** the check can't tell which exact refusal text is expected.
- **Duplicate ID G-05:** reports and defects that say "G-05 failed" become ambiguous.
- **Coverage 7/10, and only one refusal:** three rules are never tested, and refusal accuracy rests on a single item.

The corrected version 1:

```text
python l04_golden_check.py golden/golden_v1.jsonl
```

```text
golden/golden_v1.jsonl: 14 items
rules covered 10/10, missing []
refusals: 3
categories: {'limit': 4, 'boundary': 1, 'process': 2, 'eligibility': 4, 'out_of_policy': 2, 'out_of_scope': 1}
VALID
```

No problems, every rule covered, three refusals, six categories. Now, and only now, the dataset is fit to evaluate the assistant.

**Two additions worth making.** The handout's Topic 1 Your Turn 3 asks for one more record check: every answerable item needs at least one expected fact and one expected rule, or its fact and citation checks would pass with nothing to check. And a checker that only *prints* problems can't stop a pipeline. Week 9's **Integrating Agents into CI/CD** showed that a CI job understands one signal, its **exit code**: zero means passed, anything else failed. Add the record check (the handout's Your Turn 3) at the end of the loop in `l04_golden_check.py`, indented, after the refusal check:

```python
    if not g["should_refuse"] and not (g["expected_facts"] and g["expected_refs"]):
        problems.append(f"{g['id']}: answerable but no facts or refs")
```

For the exit code, leave the handout's file as it is and wrap it in a small extra script. `runpy.run_path` runs `l04_golden_check.py` exactly as `python l04_golden_check.py` would (it sees the same command-line arguments) and returns the script's variables, including `problems`:

```python
# l04_golden_check_extra.py
"""Run the handout's l04_golden_check.py and turn its verdict into an exit code a CI job can use."""
import runpy
import sys

result = runpy.run_path("l04_golden_check.py", run_name="__main__")
sys.exit(1 if result["problems"] else 0)
```

Run both files again, printing the exit code after each (Git Bash shown; in PowerShell use `echo $LASTEXITCODE`):

```text
python l04_golden_check_extra.py golden/golden_draft.jsonl; echo "exit code $?"
python l04_golden_check_extra.py golden/golden_v1.jsonl; echo "exit code $?"
```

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
exit code 1
golden/golden_v1.jsonl: 14 items
rules covered 10/10, missing []
refusals: 3
categories: {'limit': 4, 'boundary': 1, 'process': 2, 'eligibility': 4, 'out_of_policy': 2, 'out_of_scope': 1}
VALID
exit code 0
```

v1 still passes, so the answer to Your Turn 3's question is yes. The draft's report doesn't change either: its one answerable item with no facts (line 9) is already reported as a missing field and skipped. What changes is the exit code, which a pipeline job can use to stop the evaluation from running on a broken dataset. The text output is for people; the exit code is for machines.

### 10. Leakage: keep the exam paper secret

**Leakage** (or contamination) happens when the test questions, or their answers, find their way into what the system sees. In Week 8's **Sample Input/Output Pairs** lesson you met the same risk for agents: if an example in the prompt is also a test case, the agent can pass by copying.

For a chatbot, leakage has several routes:

- **Golden questions in the prompt's examples.** If the instructions include "Example: Is shipping free on a $45.00 order? Answer: No...", then G-01 tests memory, not understanding.
- **Prompt tuning on the golden set.** If someone edits the instructions again and again until all 14 items pass, the prompt is fitted to those 14 questions. It may do worse on everything else. This is like a student who memorises last year's exam.
- **Reference answers pasted into documentation** that later becomes part of the assistant's context.

Two habits help. Keep the golden set out of prompts and context entirely. And keep a small **held-out set**: extra golden items that nobody uses while tuning the prompt, run only to confirm a change. If a change improves the main set but not the held-out set, it was probably fitted to the test.

### 11. Versioning and governance

A golden dataset is a test asset, governed like code:

- **Version it** in the file name or inside the file (`golden_v1.jsonl`), and record the dataset version in every evaluation report, alongside the model and prompt versions you learned to record on Monday.
- **Change it by merge request,** with a reason. "Added G-15 from defect DEF-112" is a good reason. "Changed G-04's expected time to 1-3 days because the bot keeps saying 1-3" is not: that's editing the exam to match the student.
- **Update it when the policy changes.** If the shop changes S-03 to $11.99, G-04's expected fact must change too, in the same merge request as the policy. Project 3's effectiveness check (Section 9.10) deliberately changes a policy value *without* updating the golden dataset, to prove the tests notice.
- **Keep a short changelog** of what changed and why, as you did for agent instructions in Week 8.

Never "fix" a failing evaluation by editing the golden data, unless the golden data itself is wrong and the policy owner confirms it.

### 12. A dataset's shelf life

Golden datasets age. Products gain features, policies change, and users start asking new things. Plan for it:

- **Add** items from every confirmed defect and from new kinds of real questions.
- **Review** the whole set when the policy changes, not just the items for the changed rule. A new rule may change the right answer to an old question.
- **Retire** items only with a reason, recorded in the changelog. Keep the ID retired; don't reuse it.

### 13. Common mistakes and how to spot them

- **Copying the bot's answers into the dataset.** Symptom: everything passes on the first run. Fix: write expected outcomes from the policy before running anything.
- **Facts that are whole sentences.** Symptom: correct paraphrases fail. Fix: atomic facts with essential values only.
- **No refusals.** Symptom: a bot that answers everything scores 100%. Fix: include out-of-policy and out-of-scope items.
- **All "yes" answers.** Symptom: a bot that always says yes looks perfect. Fix: balance answer polarity.
- **Unchecked datasets.** Symptom: a typo like S-11 makes a correct bot fail. Fix: run `l04_golden_check.py` before every evaluation.
- **Tuning the prompt on the golden set.** Symptom: great scores on the set, complaints in production. Fix: keep a held-out set.
- **Editing expectations to match the bot.** Symptom: expected facts change without a policy change. Fix: changes only by reviewed merge request with a reason.

## Practice Exercises

**Exercise 1: Classify the items (easy).** Without running anything, list the categories you'd expect for G-03, G-06, G-08 and G-13. Then open `golden_v1.jsonl` and check. For any you got wrong, decide whether the dataset or your guess is better.

**Exercise 2: Break the dataset (easy).** Copy `golden/golden_v1.jsonl` to a new file `golden/golden_test.jsonl` (never edit `golden_v1.jsonl` itself: tomorrow's lectures use it, and saved replies are looked up by its exact questions). Make three changes in the copy: delete G-03's `notes` field, change G-11's refs to `["S-1O"]` (letter O), and duplicate G-14. Predict the checker's output and exit code, then run `python l04_golden_check_extra.py golden/golden_test.jsonl; echo "exit code $?"`.

*Hint: count how many rules will now be covered.*

**Exercise 3: Add checks to the checker (medium).** Extend `l04_golden_check.py` with three more rules: fewer than 3 refusals is a PROBLEM (today it's only a printed count); no two items have the same `question` text; and every refusal has empty `expected_facts` and `expected_refs`. Run it on both files and confirm the draft now reports a refusal problem while v1 stays `VALID`.

**Exercise 4: Draft items with an AI tool (medium, AI tool).**

1. **Prompt:** Paste the policy (S-01 to S-10) and two records from `golden_v1.jsonl` into your AI tool:

   ```text
   Write 6 more golden records in exactly this JSON Lines format for a shop
   assistant that answers only from this policy. Include 2 boundary questions,
   2 refusals (one out of policy, one out of scope) and 2 questions whose correct
   answer is "no". Use IDs G-15 to G-20. Write expected_facts from the policy text.
   ```
2. **Review:** For every record, check the expected facts and refs against the policy yourself. Fix or delete any record whose expected outcome you can't confirm from a rule.
3. **Run:** Append the reviewed records to a copy of `golden_v1.jsonl` (for example `golden/golden_ai.jsonl`) and run `l04_golden_check.py` on it.
4. **Record:** Note how many records you changed or deleted, and the most serious mistake the AI made.

**Exercise 5: Project 3 golden set (harder).** Write a golden dataset of 12 items for the Expense Policy Assistant, using the sample policy in Project 3's Appendix B (P-01 to P-10) and the record format in Appendix B.2. Meet the minimum slice of LLM-1: at least 3 refusals, at least 2 questions the policy can't answer and at least 6 rules covered. Adapt a copy of `l04_golden_check.py` (rule pattern `P-\d\d`, policy file path, defined message names) and run it until it reports `VALID`.

## Knowledge Check

**1. What makes a dataset "golden"?**

<details><summary>Answer</summary>

Its expected outcomes have been reviewed by people who know the right answer, so it can be trusted as the standard against which the system is measured.
</details>

**2. Why does a golden record have both `expected_facts` and a `reference` answer?**

<details><summary>Answer</summary>

Expected facts are short, atomic values that can be checked one by one. The reference is a complete good answer used to check overall meaning, such as the same yes or no and no contradictions. They support different checks.
</details>

**3. Why must expected facts be written before looking at the assistant's replies?**

<details><summary>Answer</summary>

Otherwise you measure the assistant against itself, and its mistakes become "expected" results. Expected outcomes must come from the policy.
</details>

**4. What did `l04_golden_check.py` find wrong with the draft, and why does each matter?**

<details><summary>Answer</summary>

An unknown rule S-11 (a correct bot would fail), a missing `expected_facts` field (the fact check can't run), a refusal without a defined message (the exact refusal can't be checked), a duplicate ID G-05 (reports become ambiguous), and coverage of only 7 of 10 rules with one refusal (gaps in what is tested).
</details>

**5. What is leakage, and give one way it can happen for a chatbot?**

<details><summary>Answer</summary>

Test questions or answers reaching what the system sees, so it can pass without real understanding. For example, a golden question used as an example in the prompt, or tuning the prompt repeatedly until the golden set passes.
</details>

**6. What is a held-out set for?**

<details><summary>Answer</summary>

To check that a prompt change generalises. It's run only to confirm a change, never used while tuning, so an improvement that appears only on the main set reveals a prompt fitted to the test.
</details>

**7. The assistant keeps saying express shipping takes 1-3 days. A colleague proposes changing G-04's expected fact to "1-3 business days". What do you say?**

<details><summary>Answer</summary>

No, unless the policy owner confirms the policy itself is wrong. S-03 says 1-2 business days, so the assistant is wrong. Changing the golden data to match the bot hides a defect.
</details>

**8. Why is G-09's expected fact "one coupon" not enough on its own to judge an answer?**

<details><summary>Answer</summary>

Because a wrong answer can contain the same phrase, for example "Yes, you can combine SAVE10 with one coupon". The reference answer and its "no" polarity are needed to catch an answer that uses the right words to say the wrong thing.
</details>

## Glossary

- **Golden dataset:** a curated set of test inputs with reviewed expected outcomes, used as the standard for evaluation.
- **Golden record (item):** one entry in a golden dataset.
- **Expected facts:** short, atomic pieces of text a correct answer must contain.
- **Expected refs:** the policy rule IDs a correct answer relies on.
- **Reference answer:** a reviewed example of a fully correct answer.
- **Category:** the kind of question, used to balance and report results.
- **Refusal item:** a golden item the assistant must decline, with a defined message.
- **JSON Lines (JSONL):** a file format with one JSON object per line.
- **Coverage:** the share of rules, categories or behaviours a dataset tests.
- **Answer polarity:** whether the correct answer is "yes" or "no".
- **Leakage (contamination):** test questions or answers reaching what the system sees.
- **Held-out set:** golden items kept aside and not used while tuning.
- **Dataset version:** an identifier recorded with every evaluation so results can be compared.

## Summary

- A golden dataset is the exam paper and marking scheme for an LLM feature: fixed questions with reviewed expected outcomes, so every run measures the same thing.
- ShopHelp's records hold an ID, question, category, expected facts, expected rule IDs, refusal flag and message, a reference answer and notes; each field supports a specific check.
- Build questions from the policy, boundaries, refusals, Monday's tricky classes, real user questions, past defects and domain experts. AI can draft them; people review them.
- Design for coverage: every rule, balanced categories and polarity, enough refusals. ShopHelp v1 has 14 items covering 10/10 rules with 3 refusals.
- Write facts and references from the policy, atomic and not over-specified, reviewed by the policy owner.
- Validate the dataset with `l04_golden_check.py`, and wrap it so it exits 1 when there are problems (`l04_golden_check_extra.py`), so a pipeline can stop; keep it out of prompts, keep a held-out set, version it and change it only by reviewed merge request.

## Additional Resources

- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): eval design principles, including mirroring real task distributions, covering edge cases and automating grading.
- [OpenAI: Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): combining production data, expert-written questions and historical logs into an evaluation dataset.
- [Python: json — JSON encoder and decoder](https://docs.python.org/3/library/json.html): `json.loads` and `JSONDecodeError`, used to read JSON Lines records.
