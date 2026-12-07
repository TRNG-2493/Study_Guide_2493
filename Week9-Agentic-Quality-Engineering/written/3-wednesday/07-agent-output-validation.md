# Agent Output Validation

> **Goes with:** Lecture 06 (*Deeper Validation*), Topic 3, handout `06-deeper-validation.md`. **Folder:** `week09/06-deeper-validation/`. **Files:** `api_plan.py` (extended in the lecture); `api_spec.md`, `designs/US-205-v2-data.json` (starter); `expectation_review_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why a plan can pass every shape check and still be wrong.
- **Explain** the test oracle problem, and rank sources of expected results.
- **Explain** rules AO1–AO3 and why they run only after the shape gate.
- **Name** honest limits of the expectation checks.
- **Decide** what a second AI "reviewer" may and may not do in a pipeline.

## Why This Matters

Every gate this week has checked an agent's output against **rules about its shape**: the right IDs, real endpoints, a status to expect. Now imagine someone asks the planner to "write tests that pass against the current API", and gives it responses from a staging server that has a discount bug. The plan comes back perfectly formed. Every RQ rule passes. And every test **expects the bug**.

Run that plan against the buggy server and it's green. Fix the bug and it goes red, so someone "fixes" the test back. The bug is now protected by its own test suite. This is the most dangerous kind of agent mistake, because nothing looks wrong. **Agent output validation** checks whether what an agent produced is **right**, not just well formed.

## The Concept

### 1. Shape checks aren't enough

| Check | Asks | Example |
|---|---|---|
| Shape (RQ1–RQ4) | Is the plan well formed? | One plan per test case, real endpoints, a status |
| Meaning (AO1–AO3) | Is what it **expects** correct? | Is $50.00 → `"45.00"` really the right total? |

A plan expecting `"total": "50.00"` for SAVE10 on a $50.00 cart has a perfect shape and a wrong expectation.

**Analogy: an exam answer sheet.** A machine can check that every answer box is filled in, in pen, in the right format. Only someone with the correct answers can check whether they're **right**. And the correct answers must come from the teacher, not from a student's sheet.

### 2. The copied plan

In practice mode, the planner returns a plan "copied from a buggy API". It passes RQ1–RQ4, but three expectations are wrong:

| Test case | Plan expects | Right expectation | Source of the truth |
|---|---|---|---|
| TC-205-01 (SAVE10, $50.00) | 200, total `"50.00"` | 200, total `"45.00"` | US-205 AC1 |
| TC-205-02 (SAVE10, $49.99) | 400, `"Spend more to use SAVE10"` | 400, `"Spend $50.00 to use SAVE10"` | `api_spec.md` |
| TC-205-04 (second coupon) | 200, total `"54.00"` | 409, `"Only one coupon per order"` | US-205 AC4 |

In a test, this plan **failed three of five tests against the correct mock**. Against `no_discount`, its TC-205-01 **passed**. That's lesson 02's warning made real: a plan that fails a correct API and passes a broken one is worse than no plan.

### 3. The test oracle problem

An **oracle** is whatever tells you the expected result. The **oracle problem** is the old testing question: how do you know the right answer **independently** of the thing you're testing? Sources, roughly from strongest to weakest for these tests:

1. **The requirement**, read by a person and written as code: US-205's rule in `rule_total`, the story's quoted messages.
2. **The specification**: the status codes and messages in `api_spec.md`.
3. **A previous, trusted version** of the system: useful for "nothing changed" checks (a reviewed run, as on Monday).
4. **The current system's own output.** For functional tests, **not an oracle at all**. It can record behaviour; it can never judge it.

The copied plan used the fourth. The rule for the whole week: **never take expectations from the system under test.**

### 4. The checks: AO1–AO3

`api_plan.py` now has a second gate. First the oracle, US-205's rule applied to the plan's **own** requests:

```python
def rule_total(plan):
    """US-205's rule (the same as in plan_data.py), applied to the plan's own requests."""
    cents = round(float(plan["requests"][0]["body"]["subtotal"]) * 100)
    codes = [r["body"]["code"] for r in plan["requests"] if r["path"].endswith("/coupon")]
    if codes and codes[0] == "SAVE10" and cents >= 5000:
        cents = round(cents * 0.9)
    return f"{cents / 100:.2f}"
```

Then one check per rule:

```python
        if "error" in expect and expect["error"] not in SPEC_ERRORS:
            problems.append(f"AO1: {plan['tc_id']} expects the error {expect['error']!r}, which isn't in the spec")
        if "total" in expect and expect["total"] != rule_total(plan):
            problems.append(f"AO2: {plan['tc_id']} expects total {expect['total']}, the rule gives {rule_total(plan)}")
        if len(coupons) > 1 and expect["status"] != 409:
            problems.append(f"AO3: {plan['tc_id']} applies {len(coupons)} coupons but expects status {expect['status']}, not 409")
```

| Rule | Checks | Against |
|---|---|---|
| **AO1** | The expected error message | `SPEC_ERRORS`, the specification's list |
| **AO2** | The expected total | `rule_total`, our code for the story's rule |
| **AO3** | The status when two coupons are applied | AC4: a second coupon is rejected (409) |

Every check compares the agent's output with something the agent **didn't write**. On the copied plan:

```text
US-205 | FAILED | api plan: AO2: TC-205-01 expects total 50.00, the rule gives 45.00; AO1: TC-205-02 expects the error 'Spend more to use SAVE10', which isn't in the spec; AO3: TC-205-04 applies 2 coupons but expects status 200, not 409
```

### 5. Shape first, then meaning

The bottom of `api_plan.py` runs the meaning checks only when the shape gate found nothing:

```python
    problems = check_plan(design["test_cases"], plans)
    if not problems:
        problems = check_expectations(plans)
```

Why the order? `rule_total` reads `plan["requests"][0]["body"]["subtotal"]`. On a broken plan with no cart request, that line would crash. The shape gate guarantees what the meaning checks need, exactly as Monday's gate guaranteed every test case had a priority before the join. **Each layer can trust the one before it.**

### 6. Honest limits

Every check has a blind spot. Write them down where reviewers will see them:

- **AO1 knows only the spec's list.** In a test, a plan for TC-205-01 (SAVE10 on $50.00) that expected status 400 and `"Coupon code not recognised"` passed AO1–AO3: the message is in the spec, there's no total to check, and only one coupon. The expectation is valid for the API, but wrong for **this test case**.
- **AO2 only checks totals**, and only for SAVE10. A wrong subtotal in the plan is used by `rule_total` as if it were right.
- **AO3 only knows one rule**: two coupons mean 409.
- **The oracle is only as good as its author.** If the person who wrote `rule_total` misread AC1, every check agrees with that mistake. That's why it's short, commented and reviewed.
- **The rule is written twice**, here and in `plan_data.py`. When US-205 changes, both must change. One shared copy, imported by both, is safer.

None of these is a reason to drop a check. Each is a reason a person still reviews new plans.

### 7. Block on what's wrong; note what's missing

Some findings should **block** a plan (a wrong total), and some should only be **noted** for a person (the plan never tests `GET /carts/{cart_id}`). Blocking on every gap teaches an agent to fill gaps with invented tests nobody designed. Blocking on nothing teaches everyone to ignore the gate. Today's AO rules all block, because each one is a definite error against an independent source.

### 8. A second agent as reviewer?

A tempting idea: ask another AI to review the plan. "Here's the story and the plan; is every expectation right?" This is often called an **evaluator** or **LLM-as-judge**. It has a place, but it isn't a gate.

**Where it helps:** questions code can't ask ("does this plan really test the boundary its test case describes?"), explaining a problem in plain words, spotting oddities.

**Where it fails:** it isn't repeatable (the same plan can get a different verdict tomorrow); it can share the planner's blind spots (if both saw the same buggy staging responses, both may accept `"50.00"`); and it can be confidently wrong about arithmetic.

So the rule for this pipeline: **code decides; a reviewer agent advises.** Its comments go into the report as notes for a person. **An illustrative scenario** (invented for this course): a team let a second model approve generated API tests. Weeks later, the planner began copying expectations from a log file someone had added to its context. The reviewer, given the same context, approved every copied value. A ten-line check like AO2 would have blocked the first plan.

### 9. Feeding problems back to the agent

When the gate blocks a plan, what next? Monday's retry lesson separated failures worth retrying from those that aren't:

- **Shape problems (RQ)** are often worth **one** retry, with the problem lines in the prompt: "RQ2: TC-205-01 uses PUT ..., which isn't in the spec" is precise enough to fix.
- **Meaning problems (AO)** usually mean the agent's **inputs** misled it, as a pasted log of buggy responses would. Retrying with the same inputs likely gives the same mistake. Fix the inputs or the instructions.

Either way, keep the blocked plan and its problems: they're evidence of how the agent behaves.

### 10. Gates across the week

| Layer | Asks | This week |
|---|---|---|
| Shape | Is it well formed? | `read_json`, R1–R5, RQ1–RQ4, PW1–PW5, schemas (RS3) |
| Rules | Does it follow the agreed rules? | A1–A3, E1–E3, P2–P3, D1, contracts (CT1–CT2) |
| Meaning | Is it right, by an independent source? | D4 and AO2 (the story's rule), AO1 (the spec), AO3 (AC4) |
| People | Is it sensible? | The PO's answers, design and plan reviews |

Two patterns repeat at every layer: **a gate's inputs never include the agent's own judgement**, and **every gate says why**, with a rule ID, so a person (or a retry) can act on it.

### 11. Worked example: expectations checked against four sources

Section 6 listed AO1–AO3's honest limits. This lesson-only script shows two of them on real plans, adds two checks that close them, and runs the copied plan against the mock to show what it would have reported. Run it in your `06-deeper-validation` folder after Topic 3:

```python
# expectation_review_extra.py - AO1-AO3 on real and hand-made plans, two more checks, and the copied plan's runs
import contextlib
import copy
import io
import json
import os

os.environ.setdefault("AI_OFFLINE", "1")
with contextlib.redirect_stdout(io.StringIO()):    # api_plan.py runs when imported: hide its lines
    from api_plan import check_expectations, check_plan
from ai import read_file, read_json
from api_run import check_response, send_all
from mock_api import start_mock

with open("designs/US-205-v2.json", encoding="utf-8") as f:
    TEST_CASES = {tc["id"]: tc for tc in json.load(f)["test_cases"]}
with open("designs/US-205-v2-data.json", encoding="utf-8") as f:
    DATA = {row["tc_id"]: row for row in json.load(f)}
SAVED = read_json(read_file("saved_replies/api_planner/US-205-v2.txt"))["plans"]
COPIED = read_json(read_file("saved_replies_trouble/api_planner/US-205-v2.txt"))["plans"]


def check_against_test_case(plans):
    """AO4: the expected error is the test case's quoted message.
    AO5: the plan sends the data row's subtotal and codes."""
    problems = []
    for plan in plans:
        tc, row = TEST_CASES[plan["tc_id"]], DATA[plan["tc_id"]]
        quoted = tc["expected_result"].split('"')[1] if '"' in tc["expected_result"] else None
        if plan["expect"].get("error", quoted) != quoted:
            problems.append(f"AO4: {plan['tc_id']} expects {plan['expect'].get('error')!r}, the test case says {quoted!r}")
        subtotal = plan["requests"][0].get("body", {}).get("subtotal")
        codes = [r["body"]["code"] for r in plan["requests"] if r["path"].endswith("/coupon")]
        if subtotal != row["subtotal"] or codes != row["codes"]:
            problems.append(f"AO5: {plan['tc_id']} sends ${subtotal} and {codes}, the data says ${row['subtotal']} and {row['codes']}")
    return problems


def changed(tc_id, change):
    plans = copy.deepcopy(SAVED)
    change(next(p for p in plans if p["tc_id"] == tc_id))
    return plans


def wrong_code_message(plan):
    plan["expect"] = {"status": 400, "error": "Coupon code not recognised"}


def boundary_moved(plan):
    plan["requests"][0]["body"]["subtotal"] = "50.00"
    plan["expect"] = {"status": 200, "total": "45.00"}


CASES = {"the saved plan": SAVED, "the copied plan": COPIED,
         "TC-205-01 expects BOGUS's error": changed("TC-205-01", wrong_code_message),
         "TC-205-02 moved to $50.00": changed("TC-205-02", boundary_moved)}
print("1. Shape, AO1-AO3, and the two new checks")
for name, plans in CASES.items():
    shape = check_plan(list(TEST_CASES.values()), plans)
    print(f"   {name}:")
    print(f"     RQ1-RQ4: {'; '.join(shape) or 'no problems'}")
    print(f"     AO1-AO3: {'; '.join(check_expectations(plans)) or 'no problems'}")
    print(f"     AO4-AO5: {'; '.join(check_against_test_case(plans)) or 'no problems'}")

# 2. What the copied plan would have said about the API
print("2. The copied plan, run against the mock")
for mode in [None, "no_discount", "second_coupon_allowed"]:
    base_url, server = start_mock(mode)
    results = ["FAIL" if check_response(p["expect"], send_all(base_url, p["requests"])) else "PASS" for p in COPIED]
    server.shutdown()
    print(f"   {str(mode):22} " + " ".join(f"{p['tc_id'][-2:]}:{r}" for p, r in zip(COPIED, results)))
```

**What this code does:**

- It imports `check_plan` and `check_expectations` from your `api_plan.py`. That file has no `if __name__ == "__main__":` guard, so importing it runs it (offline, its lines hidden). It also imports `check_response` and `send_all` from `api_run.py`, which is guarded.
- **`check_against_test_case`** adds two rules:
  - **AO4**: when a plan expects an error, it must be the message quoted in **its own test case's** expected result.
  - **AO5**: the plan must send the **data row's** subtotal and codes (the data that Tuesday's oracle checked).
- `changed()` makes one-plan changes to a copy of the saved plans, as in lesson 03. Two changes reproduce Section 6's limits: TC-205-01 expecting BOGUS's error, and TC-205-02 moved to $50.00 with a matching total.
- Part 2 runs the copied plan against the correct mock and two bug modes.

`python expectation_review_extra.py` printed:

```text
1. Shape, AO1-AO3, and the two new checks
   the saved plan:
     RQ1-RQ4: no problems
     AO1-AO3: no problems
     AO4-AO5: no problems
   the copied plan:
     RQ1-RQ4: no problems
     AO1-AO3: AO2: TC-205-01 expects total 50.00, the rule gives 45.00; AO1: TC-205-02 expects the error 'Spend more to use SAVE10', which isn't in the spec; AO3: TC-205-04 applies 2 coupons but expects status 200, not 409
     AO4-AO5: AO4: TC-205-02 expects 'Spend more to use SAVE10', the test case says 'Spend $50.00 to use SAVE10'
   TC-205-01 expects BOGUS's error:
     RQ1-RQ4: no problems
     AO1-AO3: no problems
     AO4-AO5: AO4: TC-205-01 expects 'Coupon code not recognised', the test case says None
   TC-205-02 moved to $50.00:
     RQ1-RQ4: no problems
     AO1-AO3: no problems
     AO4-AO5: AO5: TC-205-02 sends $50.00 and ['SAVE10'], the data says $49.99 and ['SAVE10']
2. The copied plan, run against the mock
   None                   01:FAIL 02:FAIL 03:PASS 04:FAIL 05:PASS
   no_discount            01:PASS 02:FAIL 03:PASS 04:FAIL 05:FAIL
   second_coupon_allowed  01:FAIL 02:FAIL 03:PASS 04:FAIL 05:PASS
```

### 12. Reading part 1: which check sees which mistake

| Plan | RQ1–RQ4 | AO1–AO3 | AO4–AO5 |
|---|---|---|---|
| The saved plan | ok | ok | ok |
| The copied plan | ok | AO2, AO1, AO3 | AO4 (TC-205-02) |
| TC-205-01 expects BOGUS's error | ok | **ok** | **AO4** |
| TC-205-02 moved to $50.00 | ok | **ok** | **AO5** |

The two hand-made rows are Section 6's honest limits, now caught:

- **BOGUS's error on TC-205-01.** The message is in the spec (AO1 is happy), there's no total to check (AO2) and only one coupon (AO3). AO4 compares the plan with **its own test case**, which quotes no message at all: TC-205-01 expects a total, not an error.
- **The moved boundary.** TC-205-02 now sends $50.00 and expects $45.00. That's consistent: `rule_total` gives $45.00 for $50.00, so AO2 agrees. AO5 compares the plan with the **data row**, which says $49.99. The boundary test had quietly stopped testing the boundary, the same gap Tuesday's lesson 04 found in the data planner, one step later.

And one honest limit of the new checks: on the copied plan, AO4 reports TC-205-02 (the "Spend more" message) but **not** TC-205-04, which expects no error at all although its test case quotes *"Only one coupon per order"*. AO4 only compares an error the plan **does** expect. AO3 catches TC-205-04 instead (two coupons, but status 200). Overlapping checks cover each other's gaps; no single check covers everything.

### 13. Reading part 2: what the copied plan would have reported

| Mock | TC-205-01 | 02 | 03 | 04 | 05 |
|---|---|---|---|---|---|
| Correct | FAIL | FAIL | PASS | FAIL | PASS |
| `no_discount` | PASS | FAIL | PASS | FAIL | FAIL |
| `second_coupon_allowed` | FAIL | FAIL | PASS | FAIL | PASS |

Against the **correct** API, three of five tests fail: the copied plan reports bugs that don't exist, which is what Section 2 said. Against `no_discount`, TC-205-01 **passes**: the plan agrees with the broken discount it was copied from. TC-205-05 behaves the other way round only because the copied plan expects the right total there.

Imagine this plan had gone through without AO checks. Each run would show a mix of PASS and FAIL that changes with the API, and nobody could tell which results meant anything. A team would soon learn to ignore the API job, which is worse than not having one. The AO checks stopped all of it **before a single request was sent**.

### 14. Where every oracle comes from

Five checks, five sources of truth. It's worth seeing how far each is from the agent being checked:

| Rule | Compares the plan with | Who wrote that source | Checked by |
|---|---|---|---|
| AO1 | The spec's list of messages | The API team | A person reviewing the spec |
| AO2 | `rule_total`: US-205's rule in code | Us, from the story | A person reviewing the code (and Tuesday's oracle) |
| AO3 | AC4: a second coupon is refused | The PO | The PO's answers (Tuesday) |
| AO4 | The test case's quoted message | The designer agent | Gate R1–R5 and a design review |
| AO5 | The data row | The data planner agent | Gate D1, D4 and Tuesday's new checks |

AO4 and AO5 are different from the others: their sources were **themselves written by agents**. They're still independent of **this** agent (the API planner never wrote them), and they passed their own gates and reviews. But they're only as trustworthy as those checks. If the designer had got a message wrong, AO4 would faithfully enforce the wrong message.

That's the shape of the whole week's trust: a **chain**, anchored at the two sources people wrote and approved, the story (with the PO's answers) and the specification. Every agent's output is checked against something nearer those anchors than itself. When something goes wrong far down the chain (a wrong expected total in an API plan), follow the chain back up until you find the first link that's wrong, exactly as Monday's trail taught.

### 15. Common mistakes and how to spot them

- **Expectations from the system under test.** Symptom: tests that pass against bugs. Fix: the spec and the story are the oracles.
- **Shape checks only.** Symptom: a well-formed plan with wrong totals. Fix: AO checks.
- **Meaning checks before shape.** Symptom: crashes on broken plans. Fix: `if not problems:`.
- **An AI reviewer as the gate.** Symptom: different verdicts on the same plan. Fix: code decides; the reviewer advises.
- **Retrying meaning failures.** Symptom: the same wrong expectation, again. Fix: fix the inputs.
- **Checking a plan only against itself.** Symptom: a moved boundary passes, because the plan's subtotal and total agree. Fix: compare with the data row (AO5).
- **Forgetting where a source came from.** Symptom: a wrong message enforced faithfully by AO4. Fix: know which sources are agent-made, and how they were checked.

## Practice Exercises

All exercises use your `06-deeper-validation` folder after Topic 3, in offline mode (`$env:AI_OFFLINE = "1"`) unless stated. Turn bug modes off afterwards. Back up any file you change and restore it afterwards.

**Exercise 1: Find the source (easy, ✍️).** For each wrong expectation in Section 2's table, name the AO rule that catches it and the file or AC that holds the right answer.

**Exercise 2: Run the copied plan (medium).** Back up `designs/US-205-v2-api-plan.json`. Replace its contents with the `plans` list from `saved_replies_trouble/api_planner/US-205-v2.txt` (just the list, from `[` to `]`). Run `python api_run.py` with no bug, then with `no_discount`. Which test case passes **only** against the bug? Restore the backup.

**Exercise 3: Slip past AO (medium).** In `saved_replies/api_planner/US-205-v2.txt`, change TC-205-01's `expect` to `{"status": 400, "error": "Coupon code not recognised"}`. Run `python api_plan.py`. Is it caught? Write, in plain English, a check (AO5) that would catch it using the test case's own `expected_result`. Restore the file.

**Exercise 4: One rule, one place (medium, ✍️).** `rule_total` and `plan_data.py`'s `expected_total` are the same rule written twice. Describe how you'd keep one copy (which file, which import), and what would go wrong if US-205 changed to 15% off and only one copy were updated.

**Exercise 5: An AI reviewer (medium, 🤖 Claude).** Paste US-205's v2 acceptance criteria (`stories_v2/US-205.json`) and the copied plan into Claude. Ask: *"Is every expectation in this plan correct? Answer per test case."* Did it find all three mistakes? Ask the same question in a new chat: same verdict? Which job from Section 8 would you give it?

**Exercise 6: Close AO4's gap (easy).** Change `check_against_test_case` so it also reports a plan that expects **no** error when its test case quotes one (as the copied TC-205-04 does). Run it. Does any plan in `CASES` now get a new AO4 problem? Is TC-205-01 (which quotes no message) affected?

**Exercise 7: One more wrong plan (medium).** Add a case where TC-205-03 sends `"bogus"` (lower case) instead of `"BOGUS"`, expecting the same error. Predict every layer's result first. Which check catches it, and is it a real problem?

**Exercise 8: AO4 and AO5 in the gate (medium).** In a lesson-only copy of `api_plan.py` (`api_plan_ao_extra.py`), run `check_against_test_case` after `check_expectations`. Run it offline and in practice mode. How does the FAILED line change?

**Exercise 9: Trace a wrong total up the chain (harder, ✍️).** Suppose an API plan expects $44.00 for TC-205-01, and AO2, AO5 and Tuesday's D4 all pass. List the sources in Section 14's table in the order you'd check them, and say what each one would have to contain for all three checks to pass.

## Knowledge Check

1. Why can a plan pass RQ1–RQ4 and still be dangerous?
2. What is the oracle problem, and why is the current system's output not an oracle?
3. What do AO1, AO2 and AO3 check, and against what?
4. Why do the AO checks run only after the shape gate passes?
5. Give one plan mistake that passes AO1–AO3.
6. What may a second AI reviewer do in this pipeline, and what may it not do?
7. Which check catches a plan that expects BOGUS's error for TC-205-01, and why don't AO1–AO3?
8. TC-205-02's plan is moved to $50.00 with a total of $45.00. Why does AO2 pass, and what catches it?
9. Why doesn't AO4 report the copied TC-205-04, and what does?
10. Against the correct mock, how many of the copied plan's tests fail, and what does it do on `no_discount`?
11. Why are AO4 and AO5 less independent than AO1–AO3?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. RQ rules check shape only; the plan's expectations can be wrong, e.g. copied from a buggy API, so tests pass against bugs.
2. How to know the right result independently of the thing tested. The current output includes its bugs, so it can only confirm today's behaviour.
3. AO1: the expected error, against the specification's messages. AO2: the expected total, against our code for the story's rule. AO3: two coupons must expect 409, from AC4.
4. They need what the shape gate guarantees (a cart request with a subtotal, a status); on a broken plan they could crash.
5. An expectation valid for the API but wrong for its test case, e.g. TC-205-01 expecting 400 "Coupon code not recognised".
6. It may advise: notes, explanations, oddities, for a person. It may not decide: it isn't repeatable and can share the planner's blind spots.
7. AO4: TC-205-01's test case quotes no error message. AO1 is satisfied because the message is in the spec, AO2 has no total to check, and AO3 sees only one coupon.
8. The plan is consistent with itself: $50.00 with SAVE10 is $45.00. AO5 compares the plan's subtotal with the data row ($49.99) and reports the difference.
9. AO4 only compares an error the plan expects, and the copied TC-205-04 expects none. AO3 catches it: two coupons, but status 200.
10. Three of five fail (TC-205-01, 02 and 04); on `no_discount`, TC-205-01 passes, agreeing with the bug it was copied from.
11. Their sources (the test case, the data row) were written by other agents, so they're only as trustworthy as those agents' gates and reviews. AO1–AO3 rest on sources people wrote: the spec, the story's rule and the PO's answer.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Agent output validation** | Checking that what an agent produced is **right**, not just well formed |
| **Oracle problem** | How to know the expected result independently of the system under test |
| **Independent source of truth** | Where expected values may come from: the specification and the story |
| **AO1–AO3** | The expectation checks: spec messages, the story's total, the second-coupon status |
| **LLM-as-judge** | Using a second AI model to evaluate another model's output |
| **AO4 / AO5** | This lesson's checks: the expected error matches the test case; the plan sends the data row's values |
| **Chain of trust** | Each output checked against sources nearer the people-approved story and spec |
| **Anchor** | A source people wrote and approved: here, the story with the PO's answers, and the spec |

## Summary

- A plan can pass every **shape** check and still **expect the wrong thing**; then the tests protect bugs.
- Expected results come from **independent sources**: the story's rule and the specification, never the system under test.
- **AO1–AO3** check messages, totals and the second-coupon status, **after** the shape gate.
- Every check has **limits**; write them down, and keep people reviewing new plans.
- **Code decides; a reviewer agent advises.**
- **AO4 and AO5** catch the honest limits of AO1–AO3 by comparing each plan with its own test case and data row.
- Every check rests on a **source**; follow the **chain of trust** back to the story and the spec when something is wrong.

## Additional Resources

- [Wikipedia: Test oracle](https://en.wikipedia.org/wiki/Test_oracle): kinds of oracle and the oracle problem.
- [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents): the evaluator–optimizer pattern, and where it fits.
