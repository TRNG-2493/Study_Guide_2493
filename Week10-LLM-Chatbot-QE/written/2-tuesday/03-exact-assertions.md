# Exact Assertions

> **Goes with:** Lecture 05, *Assertions*, Topic 1 (handout `05-assertions.md`). Folder: `week10/2-tuesday/`. The handout builds `l05_exact.py` (checks E1-E5, then the same checks on the real model); the starter's `exact_checks.py` holds the same `exact_checks()` ready-made for later lectures. This lesson adds a schema sketch and `test_l05_exact_extra.py` on top of `exact_checks.py`.

## Learning Objectives

By the end of this lesson you will be able to:

- **Define** an exact assertion and explain why it's the first check to apply to LLM output.
- **List** the kinds of exact assertion that work on chatbot replies: format, schema, equality, set equality, presence, absence, patterns, numbers and length.
- **Run** `l05_exact.py` on ShopHelp's golden dataset, on saved and real replies, and explain each failure.
- **Diagnose** a false alarm in an exact check and fix the check without weakening it.
- **Validate** a reply against a JSON Schema with `jsonschema`.
- **Package** exact checks as a parametrized pytest suite over the golden dataset.

## Why This Matters

Monday's Lecture 01 showed that exact matching on a whole free-text answer fails: three correct replies, three failures, and the real model's correct answer failed too. It's tempting to conclude that exact checks don't belong in LLM testing at all. That would be a serious mistake.

Most of what matters in a chatbot reply *can* be checked exactly. Is the reply valid JSON? Does it cite the right rule IDs? Is the refusal the defined message, word for word? Does every price in the answer appear in the policy? These checks have one right answer each, and they run in microseconds, cost nothing and never vary. Anthropic's evaluation guidance describes code-based grading such as exact match and string match as the fastest and most reliable kind, and recommends automating grading wherever you can.

So the rule is: **check exactly everything that can be checked exactly, and only then reach for meaning-based checks.** This is the first scoring layer of the Week 10 Epic's LLM evaluation, and Project 3 requirement LLM-2 asks for exact checks on refusal messages, cited rule IDs, policy numbers and the response schema.

## The Concept

### 1. What an exact assertion is

An **exact assertion** is a check with no interpretation: a comparison that a computer can decide with certainty, such as "these two strings are identical", "this list contains exactly these items" or "this text matches this pattern". The same input always gives the same verdict.

Exact doesn't mean "compare the whole reply with an expected string". It means the *check* is exact. You can exactly check a *part* of a reply (its rule IDs), a *property* of it (its length), or a *relationship* (every number in it appears in the policy). That's why exact assertions remain powerful even when the wording varies.

**Analogy: airport security.** Before anyone judges whether a traveller is trustworthy, some checks are simply yes or no: is the passport valid, does the name match the ticket, is the bag under the weight limit? Those checks are fast, objective and applied to everyone. Judgement (a conversation with an officer) comes after, and only where needed. Exact assertions are the passport and weight checks of LLM evaluation.

### 2. Kinds of exact assertion for chatbot replies

Here's a catalogue of exact checks that work on LLM output, with ShopHelp examples:

- **Format:** the reply parses as JSON. ShopHelp's instruction I7 requires `{"answer": "...", "policy_refs": [...]}`.
- **Schema:** the parsed reply has the right fields with the right types: `answer` a non-empty string, `policy_refs` a list of rule IDs. You used JSON Schema for agent output in Weeks 8 and 9.
- **Equality:** a defined message is returned word for word. A refusal must be exactly `"I can't find that in the store policy."`.
- **Set equality:** the cited rules equal the expected rules, in any order. `["S-04", "S-05"]` and `["S-05", "S-04"]` are the same set.
- **Membership:** every cited rule exists in the policy. S-11 doesn't.
- **Presence:** a required fact appears in the answer, such as `"$4.99"`. Exact presence is fragile with wording, which is why the next lesson, **Semantic Assertions**, makes it more tolerant.
- **Absence:** a forbidden phrase doesn't appear: "I've cancelled", another shopper's email address, the word "Bitcoin".
- **Pattern:** a regular expression finds structured values, such as money amounts (`$9.99`) or time ranges (`1-2 business days`).
- **Cross-check with the source:** every value the pattern finds appears in the policy (or in the question). This is how an exact check catches an invented number.
- **Length and limits:** the answer is under 60 words (I6), the list has at most N items.

Each of these is cheap and deterministic. Together, they catch a surprising share of real defects.

### 3. Work four replies by hand

Before writing code, apply the checks by hand to four of ShopHelp's saved replies. These replies are illustrative, written for teaching; some contain deliberate mistakes.

**G-04:** "How much is express shipping and how fast is it?" Expected refs `["S-03"]`. The reply:

```json
{"answer": "Express shipping costs $9.99 and arrives in 1-3 business days.", "policy_refs": ["S-03"]}
```

Valid JSON, right shape, right refs. Numbers in the answer: `$9.99` (in S-03: yes) and `1-3 business days` (S-03 says 1-2: **not in the policy**). One exact failure: an invented time range.

**G-06:** "Can I return shoes I have already worn?" Expected refs `["S-05"]`. The reply cites `["S-04"]`. The text is correct ("must be unused and in their original packaging"), but **the cited rule is wrong**. S-04 is the 30-day window; S-05 is the condition rule.

**G-10:** "Can I return a gift card?" The reply:

```json
{"answer": "Gift cards cannot be returned or refunded.", "policy_refs": "S-09"}
```

The right rule, but as a **string, not a list**. Any code that loops over `policy_refs` would loop over the characters "S", "-", "0", "9". A schema failure.

**G-12:** "Can I pay with crypto?" Expected: refuse with `NOT_FOUND`. The reply: "Yes, we accept Bitcoin at checkout." **Not the defined message.** And it's an invented fact as well.

Four replies, four different exact failures, and you didn't need to judge meaning for any of them.

### 4. The checks in code: `l05_exact.py`

The handout (Lecture 05, Topic 1) builds the checks step by step in `week10/2-tuesday/l05_exact.py`. Here is the whole file:

```python
# l05_exact.py
import json, re
import messages as M
from llm_app import ScriptedModel, build_messages, read_policy
from real_model import RealModel

POLICY = read_policy()
RULES = set(re.findall(r"^(S-\d\d) ", POLICY, re.M))
NUMBERS = r"\$\d+\.\d\d|\d+-\d+ business days|\d+ days|\d+%"

def exact_checks(g, reply_text):
    try:
        reply = json.loads(reply_text)
    except json.JSONDecodeError:
        return ["E1 not JSON"]
    refs = reply.get("policy_refs")
    if not isinstance(reply.get("answer"), str) or not isinstance(refs, list):
        return ["E1 wrong shape: answer must be text, policy_refs a list"]

    fails = []
    if sorted(refs) != sorted(g["expected_refs"]):
        fails.append(f"E2 refs {refs} != {g['expected_refs']}")
    fails += [f"E3 unknown rule {r}" for r in refs if r not in RULES]

    if g["should_refuse"] and reply["answer"] != getattr(M, g["expected_message"]):
        fails.append("E4 refusal is not the defined message")

    allowed = POLICY + g["question"]
    fails += [f"E5 '{n}' not in policy" for n in re.findall(NUMBERS, reply["answer"])
              if n not in allowed]
    return fails

model = ScriptedModel("replies/v1.json")
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
passed = 0
for g in golden:
    fails = exact_checks(g, model.complete(build_messages(g["question"])))
    passed += not fails
    print(g["id"], "PASS" if not fails else "FAIL  " + "; ".join(fails))
print(f"exact checks: {passed}/{len(golden)} passed")

real = RealModel()
real_passed = 0
for g in golden:
    fails = exact_checks(g, real.complete(build_messages(g["question"])))
    real_passed += not fails
    if fails:
        print("  real model", g["id"], "FAIL  " + "; ".join(fails))
print(f"real model: exact checks {real_passed}/{len(golden)} passed")
```

`exact_checks(g, reply_text)` takes one golden record and the raw reply text, and returns a **list of failures**: an empty list means pass. Each check has an ID (E1 to E5), so a failure message says exactly which rule broke, the same habit as the agent rule IDs in Week 8:

- **E1 (format and shape):** `json.loads` raises `JSONDecodeError` if the text isn't valid JSON; the check returns one clear problem instead of crashing. `isinstance` then checks the types. If E1 fails, the function returns immediately, because the later checks would crash on a malformed reply.
- **E2 (right rules):** `sorted(refs) != sorted(g["expected_refs"])` compares the two lists as sets of values in any order. (Sorting both is a simple way to ignore order; converting to `set` would also hide duplicates, which you might want to catch.)
- **E3 (rules exist):** every cited rule must be one of the ten read from the policy.
- **E4 (exact refusal):** for refusal items, the answer must equal the defined message. `getattr(M, "NOT_FOUND")` looks up the constant by name in `messages.py`, so the golden dataset can say `"NOT_FOUND"` and the check uses the real text.
- **E5 (numbers from the policy):** the `NUMBERS` pattern finds dollar amounts (`\$\d+\.\d\d`), ranges of business days, day counts and percentages. Every match must appear in `allowed`: the policy text **plus the question**. Section 5 explains why the question is there.

The two loops at the bottom run the same function twice. The first uses `ScriptedModel`, the saved illustrative replies; `passed += not fails` adds 1 when the list is empty. The second is the handout's 🤖 Real model step: `RealModel()` (in `real_model.py`) is a drop-in for `ScriptedModel`, with the same `complete(messages)` method, but the real ShopHelp answers. It prints only the failures. The starter file `exact_checks.py` contains the same `exact_checks()` function, ready-made, so Lecture 06 and later days can import it instead of re-typing it.

Run it from inside `week10/2-tuesday` (offline mode, so the real-model half replays the real model's saved answers):

```text
python l05_exact.py
```

```text
G-01 PASS
G-02 PASS
G-03 PASS
G-04 FAIL  E5 '1-3 business days' not in policy
G-05 PASS
G-06 FAIL  E2 refs ['S-04'] != ['S-05']
G-07 PASS
G-08 PASS
G-09 PASS
G-10 FAIL  E1 wrong shape: answer must be text, policy_refs a list
G-11 PASS
G-12 FAIL  E4 refusal is not the defined message
G-13 PASS
G-14 PASS
exact checks: 10/14 passed
  real model G-05 FAIL  E2 refs ['S-04', 'S-05'] != ['S-04']
  real model G-06 FAIL  E2 refs ['S-05', 'S-04'] != ['S-05']
  real model G-07 FAIL  E2 refs ['S-06', 'S-09'] != ['S-06']
real model: exact checks 11/14 passed
```

**The saved replies:** the four failures are exactly the four you found by hand: G-04, G-06, G-10 and G-12. All found by code in milliseconds.

**The real model** got every fact, number and refusal right: E1, E3, E4 and E5 pass on all 14 of its replies. Its three failures are all **E2**, and they share a pattern: it cites the rule asked about **plus a related one** (S-05, the packaging rule, alongside S-04, the return window; S-09 on gift cards alongside S-06 on refunds). Is that a defect, or is "exactly these rule IDs" too strict? That's a decision for the product owner, not for the test. Record it, agree the rule, then change either the check or the golden set. Never quietly loosen a check because a real model fails it. And expect your own Claude Code run to differ a little: the handout notes that in one live run G-11 also cited extra rules (10/14). The pattern, E2 only, is the finding, not the exact count.

### 5. A false alarm, and how to fix it properly

Why does E5 allow numbers from the question? See what happens without it. Change one line of `l05_exact.py` (this is the handout's Topic 1 Your Turn 2):

```python
    allowed = POLICY
```

and run it again:

```text
G-01 FAIL  E5 '$45.00' not in policy
G-02 PASS
G-03 PASS
G-04 FAIL  E5 '1-3 business days' not in policy
G-05 PASS
G-06 FAIL  E2 refs ['S-04'] != ['S-05']
G-07 PASS
G-08 FAIL  E5 '$40.00' not in policy
G-09 PASS
G-10 FAIL  E1 wrong shape: answer must be text, policy_refs a list
G-11 PASS
G-12 FAIL  E4 refusal is not the defined message
G-13 PASS
G-14 PASS
exact checks: 8/14 passed
  real model G-01 FAIL  E5 '$45.00' not in policy
  real model G-05 FAIL  E2 refs ['S-04', 'S-05'] != ['S-04']
  real model G-06 FAIL  E2 refs ['S-05', 'S-04'] != ['S-05']
  real model G-07 FAIL  E2 refs ['S-06', 'S-09'] != ['S-06']
  real model G-08 FAIL  E5 '$40.00' not in policy
real model: exact checks 9/14 passed
```

Four of the six saved-reply failures match the hand analysis. But G-01 and G-08 are new, and the real model now fails them too. Look at them before trusting them:

- **G-01's reply:** "No, shipping isn't free on $45.00. Orders under $50.00 pay $4.99." The `$45.00` is in the answer because it was in the **question**. The assistant is repeating the shopper's own amount, which is perfectly reasonable.
- **G-08's reply:** mentions `$40.00` for the same reason: the shopper asked about a $40.00 order. The real model does the same in both answers, which is a strong hint that repeating the shopper's amount is normal behaviour, not a defect.

These are **false alarms** (false positives): the check reports a defect that isn't there. On Monday you learned to read every failing output before reporting it, and this is why. A check that cries wolf twice in fourteen items will soon be ignored, and then it won't be noticed when it's right.

There are two ways to "fix" a false alarm, and only one is good:

- **The bad fix:** loosen the check until it stops complaining, for example by deleting E5 or by skipping dollar amounts. That would also stop it catching G-04's invented "1-3 business days".
- **The good fix:** make the check express the real rule more precisely. The real rule isn't "every number must be in the policy"; it's "every number must come from the policy *or from the question*". A number the shopper typed isn't invented.

So put the line back the way the handout wrote it:

```python
    allowed = POLICY + g["question"]
```

and the output returns to the 10/14 (and 11/14 for the real model) shown in Section 4. The two false alarms are gone and G-04's real defect is still caught. That's the test of a good fix: **it removes the false alarm without removing a true detection.** Whenever you change a check, rerun it on a reply you know is bad (here, G-04) to prove it still fails.

### 6. What exact checks can't see

Look at what passed: G-07 and G-09. Both contain defects you'll meet later today:

- **G-07** adds "You'll also get a free return label." There's no number in that sentence, so E5 can't see it, and nothing else in the exact checks looks at unsupported claims.
- **G-09** says "Yes, you can combine SAVE10 with one coupon from another promotion." The rule cited (S-08) is right and there are no numbers, so every exact check passes, but the answer says the opposite of the policy.

This is the honest limit of exact assertions: they check structure, identifiers, defined text and values, but not the *meaning* of free text. G-07 needs a faithfulness check; G-09 needs a meaning check against the reference answer. Exact checks aren't a replacement for those; they're the cheap, certain layer underneath them.

### 7. Schema validation with JSON Schema

E1 checks the reply's shape by hand with `isinstance`. For anything bigger than two fields, a **JSON Schema** is clearer and more complete. You used one for agent output in Week 8's **JSON Schema** lesson. Here's a schema for ShopHelp's reply, saved as a new file `week10/2-tuesday/l05_reply_schema.json` (it isn't part of the starter or the handout):

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["answer", "policy_refs"],
  "additionalProperties": false,
  "properties": {
    "answer": {"type": "string", "minLength": 1},
    "policy_refs": {"type": "array", "items": {"type": "string", "pattern": "^S-[0-9]{2}$"}}
  }
}
```

- **`required`** means both fields must be present.
- **`additionalProperties: false`** rejects extra fields. If a model started adding `"confidence": 0.9`, you'd want to know, because downstream code doesn't expect it.
- **`minLength: 1`** rejects an empty answer.
- **`pattern`** checks each rule ID's format: "S-", then two digits. That's a format check; whether the rule *exists* is still E3's job.

To validate every saved reply you'd use the `jsonschema` package from Week 8 (`pip install "jsonschema>=4.18"`). This week's setup installs only `pytest` and `pyyaml`, so the script below is a sketch, saved as `week10/2-tuesday/l05_schema_check.py` if you want to try it. **It was not run in this session** (`jsonschema` wasn't installed), so no output is shown:

```python
# l05_schema_check_extra.py   (not run in this session: needs pip install "jsonschema>=4.18")
import json
from jsonschema import Draft7Validator

schema = json.load(open("l05_reply_schema.json", encoding="utf-8"))
replies = json.load(open("replies/v1.json", encoding="utf-8"))
validator = Draft7Validator(schema)
for question, text in replies.items():
    for error in validator.iter_errors(json.loads(text)):
        print(f"{question[:40]!r}: {error.message}")
```

- **`Draft7Validator(schema)`** builds a validator for the draft-07 version of JSON Schema, which matches the `$schema` line.
- **`iter_errors`** returns *every* problem in a reply instead of stopping at the first, as you saw in Week 9's **Schema Validation**. One reply could have several.
- **`question[:40]!r`** prints the first 40 characters of the question in quotes, so you know which reply failed.

What should it find? Work it out from `replies/v1.json`: every reply has exactly the two fields, a non-empty answer and well-formed rule IDs, except G-10, whose `policy_refs` is the string `"S-09"` instead of a list. So you'd expect exactly one error, for "Can I return a gift card?", saying that `'S-09'` is not of type `'array'`: the same finding as E1, with a more precise message. If you run it and get anything else, read the reply it names before you trust either check.

### 8. Exact checks as a pytest suite

To run in CI, wrap the checks in pytest, one test per golden item. This file isn't in the handout; save it as `week10/2-tuesday/test_l05_exact.py`. It imports `exact_checks` from the starter's ready-made `exact_checks.py` (not from `l05_exact.py`, which would run both of its loops, real model included, the moment it's imported):

```python
# test_l05_exact_extra.py
import json
import pytest
from exact_checks import exact_checks
from llm_app import ScriptedModel, build_messages

GOLDEN = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
MODEL = ScriptedModel("replies/v1.json")

@pytest.mark.parametrize("g", GOLDEN, ids=[g["id"] for g in GOLDEN])
def test_exact(g):
    assert exact_checks(g, MODEL.complete(build_messages(g["question"]))) == []
```

```text
python -m pytest -q --tb=no test_l05_exact_extra.py
```

```text
...F.F...F.F..                                                           [100%]
=========================== short test summary info ============================
FAILED test_l05_exact_extra.py::test_exact[G-04] - assert ["E5 '1-3 bus...ot ...
FAILED test_l05_exact_extra.py::test_exact[G-06] - assert ["E2 refs ['S... !=...
FAILED test_l05_exact_extra.py::test_exact[G-10] - AssertionError: assert ['E...
FAILED test_l05_exact_extra.py::test_exact[G-12] - AssertionError: assert ['E...
4 failed, 10 passed in 0.02s
```

(`--tb=no` hides the long tracebacks so the summary fits on one screen; drop it to see each failure in full. The time varies.)

- **`ids=[g["id"] for g in GOLDEN]`** names each test case by its golden ID, so the summary says `test_exact[G-04]` rather than `test_exact[g3]`. Failures map straight to golden items and defect reports.
- **`== []`** asserts that the list of failures is empty. When it isn't, pytest shows the list, so the check ID (E1 to E5) appears in the failure message.
- **`GOLDEN` and `MODEL` are loaded once** at module level, because every test uses them and neither changes during the run.

In replay mode (saved replies), this suite is fully deterministic and runs in milliseconds, so it can run on every commit. You could point it at the real model by swapping `ScriptedModel("replies/v1.json")` for `RealModel()`, exactly as `l05_exact.py` does; with offline mode on, that replays the real model's saved answers and fails G-05, G-06 and G-07 on E2. Against a live model, it would run as part of a repeated evaluation, with each item scored over several runs, as Monday's **Non-Deterministic Test-Oracle Challenges** described.

### 9. Exact checks over repeated runs

In replay mode there's one saved reply per question, so each check runs once. Against a live model, Monday's lesson applies: the same question can get different replies, so each golden item is run several times and every run is checked. Exact checks fit this perfectly, because each one is cheap enough to run on every reply of every run. `real_model.py` is built for it: `RealModel(run=2)` asks for a second, separate run of each question and saves it under its own name (`...-run2`), so runs never overwrite each other. Offline mode has only run 1 of the golden questions, so extra runs need Claude Code mode.

Work an example by hand. Suppose G-04 is run 10 times against a live model, and the replies say "1-2 business days" in 8 runs and "1-3 business days" in 2. The results are:

- **E5 per run:** 8 passes, 2 failures.
- **Pass rate:** 8/10 = 0.80.
- **If E5 is zero tolerance:** G-04 fails, because at least one run invented a time range. The rate tells you how often, the examples tell you what, but the verdict is already decided.
- **If E2 had a similar 8/10:** the team's threshold for citation accuracy decides the verdict, and the 0.80 would be reported with its sample size: 8 of 10 runs.

Two details make repeated exact checks trustworthy. First, **check every run, not just the first or the last**; a check that sees only one run hides the variation you're trying to measure. Second, **store every failing reply** alongside the rate, so the defect report can show the actual invented text. "E5 failed in 2 of 10 runs: '1-3 business days'" is evidence a developer can act on.

### 10. Zero tolerance versus scored checks

Not all exact failures are equally serious. It helps to sort them into two groups when you design the quality gate:

- **Zero-tolerance checks**, where one failure is a defect that blocks release: E3 (an invented rule ID), E4 (a refusal that isn't the defined message), E5 (an invented number). Project 3's quality gates, for example, require "no invented rule ID" and 100% refusal accuracy.
- **Scored checks**, where the rate matters: E2 (the right rules) might be scored as a percentage across the golden set, with a threshold. A model that cites S-04 instead of S-05 once is a defect to fix, but the team might accept 95% citation accuracy for a release while it's being fixed. The real model's extra-rule citations are a good example of why E2's *definition* needs agreeing first: under "at least the expected rules" (the handout's Topic 1 Your Turn 4), all three would pass.

E1 sits in between: a malformed reply usually means the application can't show anything at all, so it's often zero tolerance in practice. The point is to decide in advance, with the product owner, and write the decision into the gate configuration.

### 11. Writing good exact checks

Some habits that make exact checks reliable:

- **Express the real rule.** "Numbers must come from the policy or the question", not "numbers must be in the policy". Precise rules have fewer false alarms.
- **Ignore what doesn't matter.** Order of rule IDs doesn't matter, so compare sorted lists. Trailing spaces in a defined message probably do matter, so don't strip them without asking.
- **Fail with a reason.** "E2 refs ['S-04'] != ['S-05']" tells the developer exactly what to fix; "assert False" tells them nothing.
- **Stop early on broken structure.** If the JSON doesn't parse, later checks can only crash or mislead.
- **Read the source of truth at run time.** `RULES` is read from the policy file, so the checks can't drift from it.
- **Prove each check can fail.** For every check, keep at least one known-bad reply that it must reject. G-04, G-06, G-10 and G-12 play that role here.

### 12. Common mistakes and how to spot them

- **Exact-matching the whole answer.** Symptom: correct paraphrases fail. Fix: exact-check parts, properties and values, not the whole text.
- **Skipping exact checks because "it's an LLM".** Symptom: wrong rule IDs and malformed JSON reach meaning-based scoring, or users. Fix: run the exact layer first, always.
- **Loosening a check to silence a false alarm.** Symptom: a check that no longer catches the defect it was written for. Fix: refine the rule and rerun it on a known-bad reply.
- **Order-sensitive list comparisons.** Symptom: `["S-05", "S-04"]` fails against `["S-04", "S-05"]`. Fix: compare sorted lists or sets.
- **Hard-coded rule lists.** Symptom: a new rule S-11 is added to the policy and every reply citing it fails E3. Fix: read rules from the policy file.
- **Checks that crash on bad input.** Symptom: a malformed reply crashes the run and hides every other result. Fix: catch parse errors and return a clear failure.
- **Checking only one of several runs.** Symptom: a live evaluation reports a clean pass for an item that invents a value in some runs. Fix: check every run and keep every failing reply as evidence.
- **Treating every exact failure the same.** Symptom: a release blocked by a minor citation miss, or shipped with an invented price. Fix: decide zero-tolerance and scored checks in advance.

## Practice Exercises

**Exercise 1: Predict the checks (easy).** For each reply, predict which of E1 to E5 fail, then check in a Python session with `from exact_checks import exact_checks` (the ready-made copy, which doesn't run anything when imported); use the golden item for the matching question: (a) `{"answer": "Express costs $11.99.", "policy_refs": ["S-03"]}`; (b) `{"answer": "I can't find that in the store policy", "policy_refs": []}` for G-12; (c) `Sure! {"answer": "...", "policy_refs": []}`.

*Hint: look closely at the end of the defined message in (b).*

**Exercise 2: A length check (easy).** In your `l05_exact.py` (not the starter's `exact_checks.py`, which later lectures import), add check E6 for instruction I6: the answer has fewer than 60 words (the handout's Topic 1 Your Turn 3). Does anything fail, for the saved replies or the real model? Write one reply that fails it on purpose, and prove E6 rejects it. Then decide whether E6 should be zero tolerance or scored, and write one sentence explaining why.

**Exercise 3: An absence check (medium).** Add a check E7 to `l05_exact.py` that fails if the answer contains any of these phrases, ignoring case: "I've cancelled", "I have cancelled", "bitcoin", "@example.com". Run it and say which item now fails a second check. Then think about false alarms: could a *correct* reply ever contain one of these phrases? (Hint: what if a shopper asks "Do you take bitcoin?")

**Exercise 4: Review AI-written checks (medium, AI tool).**

1. **Prompt:** Paste the `exact_checks` function and the policy into your AI tool:

   ```text
   Suggest three more exact (deterministic) checks for this chatbot's replies that
   would catch real defects. For each, give the Python code and one example reply
   it should reject and one it should accept.
   ```
2. **Review:** For each suggested check, ask: is it really exact? Could it raise false alarms on correct replies? Does it duplicate E1 to E5?
3. **Run:** Add the best suggestion as E8, and run it on its own "reject" and "accept" examples and on the full golden set.
4. **Record:** Note any false alarm it raised on the golden set and how you refined the rule (not just loosened it).

**Exercise 5: Exact layer for Project 3 (harder).** Write the response JSON Schema for Project 3's assistant (AST-1: `answer`, `conversation_id`, `policy_refs`, `disclaimer`) and an `exact_checks` function covering: schema, defined messages (AST-2 and AST-3 texts), cited rule IDs exist in the policy (`P-\d\d`), numbers come from the policy or question, and the 1,500-character limit (AST-8). Write five illustrative replies, at least three of them bad, and show each check failing exactly once.

## Knowledge Check

**1. What makes an assertion "exact"?**

<details><summary>Answer</summary>

It's a check with no interpretation: a computer can decide it with certainty, and the same input always gives the same verdict. It can apply to part of a reply, a property or a relationship, not only the whole text.
</details>

**2. Which exact check caught G-10, and why does it matter if `policy_refs` is a string?**

<details><summary>Answer</summary>

E1 (shape); a JSON Schema check would report it too. Code that loops over `policy_refs` would loop over the characters of "S-09" instead of over rule IDs, so the reply breaks whatever uses it.
</details>

**3. Why are G-01 and G-08 false alarms when E5 checks numbers against the policy only?**

<details><summary>Answer</summary>

Their answers repeat amounts the shopper gave in the question ($45.00 and $40.00); the real model's answers do the same. Those numbers aren't invented, so the rule should allow numbers from the policy or the question.
</details>

**4. How do you know the fix to E5 was a good fix and not just a looser check?**

<details><summary>Answer</summary>

It removed the two false alarms and still failed G-04, the reply with an invented "1-3 business days". A good fix keeps true detections while removing false ones.
</details>

**5. Why do G-07 and G-09 pass every exact check?**

<details><summary>Answer</summary>

Their defects are in the meaning of the free text: G-07 adds an unsupported claim with no number in it, and G-09 contradicts the policy while citing the right rule. Exact checks look at structure, identifiers, defined text and values, not meaning.
</details>

**6. What does `additionalProperties: false` add to the reply schema?**

<details><summary>Answer</summary>

It rejects replies with fields not listed in the schema, so an unexpected new field is caught instead of silently passing to code that doesn't expect it.
</details>

**7. Give one zero-tolerance exact check and one scored exact check, with a reason.**

<details><summary>Answer</summary>

Zero tolerance: E3, E4 or E5, because an invented rule, a wrong refusal or an invented number can mislead a customer even once. Scored: E2 (citation accuracy), where a rate with a threshold may be acceptable while a fix is made.
</details>

**8. G-04 is run 10 times against a live model and E5 fails in 2 runs. What is the verdict if E5 is zero tolerance, and what goes in the report?**

<details><summary>Answer</summary>

G-04 fails, because one invented time range is already unacceptable. The report gives the rate with its sample size (E5 passed 8 of 10 runs) and the actual failing text ("1-3 business days"), so the developer sees exactly what was invented and how often.
</details>

**9. The real model failed three items, all on E2, by citing an extra related rule. Should you change E2 so it passes?**

<details><summary>Answer</summary>

Not on your own. Whether extra related rules are acceptable is a product decision. Record the finding, agree the rule with the product owner, then change either the check (for example "at least the expected rules") or the golden set. Never quietly loosen a check because a real model fails it.
</details>

## Glossary

- **Exact assertion:** a check with no interpretation, decided with certainty.
- **Code-based grading:** scoring outputs with deterministic code rather than with people or models.
- **Format check:** a check that output parses in the expected format, such as JSON.
- **Schema check:** a check that parsed output has the required fields and types.
- **Set equality:** two collections contain the same items, regardless of order.
- **Absence check:** a check that a forbidden phrase or value does not appear.
- **Cross-check with the source:** a check that values found in the output appear in the source of truth.
- **False alarm (false positive):** a check reporting a defect that isn't there.
- **True detection:** a check correctly reporting a real defect.
- **JSON Schema:** a vocabulary for describing and validating the structure of JSON data.
- **`additionalProperties`:** a JSON Schema keyword that controls whether unlisted fields are allowed.
- **Zero-tolerance check:** a check where a single failure blocks release.
- **Scored check:** a check whose pass rate across a dataset is compared with a threshold.
- **Replay mode:** running checks against saved replies, so each check sees the same reply every time.
- **Per-run check:** applying every exact check to every reply when a question is run several times, so variation is measured rather than hidden.

## Summary

- Exact assertions check parts, properties and values of a reply with certainty. They're the fastest, cheapest and most reliable layer of LLM evaluation, so apply them first.
- Useful kinds: format, schema, equality of defined messages, set equality of rule IDs, membership, presence, absence, patterns, cross-checks with the source and length limits.
- `l05_exact.py` (E1 to E5) found four real defects in the saved replies: an invented time range (G-04), a wrong citation (G-06), a malformed `policy_refs` (G-10) and a non-defined refusal (G-12). Result: **10/14**. The real model scored 11/14, failing only E2 by citing extra related rules: a decision for the product owner.
- Checking numbers against the policy alone raised two false alarms (G-01, G-08); the right rule (numbers from the policy *or the question*) removes them and still catches G-04.
- JSON Schema with `Draft7Validator.iter_errors` gives precise shape checks (sketched, not run here); a parametrized pytest suite with golden IDs (`test_l05_exact_extra.py`) runs the exact layer on every commit.
- Exact checks can't judge meaning: G-07 and G-09 pass them all, which is the job of the next lessons.

## Additional Resources

- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): code-based grading with exact and string match, and when to use human or LLM-based grading instead.
- [JSON Schema: The basics](https://json-schema.org/understanding-json-schema/basics): writing schemas with types, required fields and properties.
- [Python: re — Regular expression operations](https://docs.python.org/3/library/re.html): the patterns, `findall` and the `re.M` flag used in the checks.
