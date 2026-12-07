# Project 3 Review: Agentic Quality Engineering

> **Goes with:** the whole week: Lectures 01-08, handouts `01`-`08`. **Folder:** `week09/08-pipeline-resilience-and-results/`. **Files:** every file from Lectures 01-08, plus `consolidate.py` and `report_agent.py` (built in Lecture 08); `f1_boundary_extra.py` (this lesson only).
> It holds the finished code of every lecture, so every command and file named here is in that folder.

## Learning Objectives

By the end of this lesson you will be able to:

- **Describe** the week's agentic QE pipeline end to end, and say which code checks each agent.
- **Assemble** an evidence pack: the commands to run and the files that prove each claim.
- **Review** an agentic pipeline against a rubric, giving each finding evidence, an impact and a fix.
- **Recognise** the most common findings from this week, and the fix for each.
- **Prepare** a short Project 3 demonstration that shows what the pipeline catches and what it can't.

## Why This Matters

Over four days you built, one lecture at a time, a pipeline where AI agents design and prioritise test cases, improve requirements, plan test data, write Playwright tests and API plans, and summarise the results, while a GitLab pipeline runs, checks and reports on all of it. Each lecture added one agent and one gate.

A review asks a different question from a build: *taken as a whole, can this be trusted?* That depends less on any single part than on how they fit. Does every agent output pass through a gate? Does every gate check against something the agent didn't write? Does every failure reach someone who can act? Is anything assumed rather than checked?

For **Project 3 (AI Augmented QE)**, today is when you review your own pipeline, and a colleague's, against the same standard. There are no new techniques today: just the habit of looking at a whole system and asking what it would let through.

## The Concept

### 1. The pipeline on one page

Each arrow is a handoff; each bracket is the code that checks it.

```text
inbox/stories.csv --[ingest.py]--> stories/*.json
  story --TestCaseDesigner--[check_reply R1-R5]--> test cases --TestPrioritiser--[check_priorities P2-P3]--> DONE
        (chain.py: DONE / WAITING / WAITING_FOR_PO / FAILED / ERROR; retry.py; test_chain.py)
  story --RequirementsAnalyst--[check_findings A1-A3]--> findings --(questions)--> WAITING_FOR_PO
  findings + po_answers.json --RequirementsEnhancer--[check_rewrite E1-E3]--> stories_v2 --designer--> coverage
  test cases --TestDataPlanner--[check_data D1, D4 + expected_total]--> data rows
  test cases --ScriptWriter--[check_script PW1-PW5]--> tests/test_us_205.py (make_tests.py)
  test cases --ApiPlanner--[check_plan RQ1-RQ4, check_expectations AO1-AO3]--> API plan
  API plan --send_all--> mock_api.py --[check_response RS1-RS2, schema RS3]--> PASS / FAIL
  mock_api.py --[verify_contracts.py CT1-CT2]--> KEPT / BROKEN per consumer
  CI: agent-chain -> ui-tests + api-tests -> quality-gate [QG1-QG3] -> team-report: ReportWriter [RP1-RP3]
```

Three properties should hold everywhere, and they're what a reviewer looks for first:

- **No agent output is used before code checks it.** Even the team report.
- **Every check's answer comes from somewhere the agent didn't write:** the story, `api_spec.md`, the PO's answers, our own `expected_total` and `rule_total`, the consumers' contracts.
- **Every check says why:** a rule ID, the item and the reason.

### 2. Rules the agent reads, and rules the code checks

Every agent's instructions (`analyst.md`, `script_writer.md`, ...) list rules with IDs. Only some of them are also checked by code. That difference is the most useful thing to know in a review:

| Agent | Rules in its instructions | Checked by code |
|---|---|---|
| TestCaseDesigner | H1–H4, R3–R5 | R1–R5 (`check_reply`; R1 and R2 check the output's story and AC ids) |
| TestPrioritiser | P1–P3 | P2–P3 (`check_priorities`) |
| RequirementsAnalyst | A1–A5 | A1–A3 (`check_findings`) |
| RequirementsEnhancer | E1–E4 | E1–E3 (`check_rewrite`) |
| TestDataPlanner | D1–D5 | D1, D4 (`check_data`) |
| ScriptWriter | PW1–PW6 | PW1–PW5 (`check_script`) |
| ApiPlanner | RQ1–RQ5 | RQ1–RQ4 (`check_plan`), plus AO1–AO3 |
| ReportWriter | REP1–REP4 | RP1–RP3 (`check_summary`) |

A rule that's only in the instructions is a **request**; a rule in the code is a **guarantee**. Some requests are fine to leave unchecked (PW6, "no imports", is harmless if broken). Others carry real risk. H2, "test the limit and just below it", is the one Section 8 comes back to.

### 3. The evidence pack

A reviewer shouldn't have to take anything on trust. An **evidence pack** is the set of commands and files that prove each claim. For the course pipeline, run in offline mode (`$env:AI_OFFLINE = "1"`) unless noted, with these real results:

```text
python ingest.py                     5 saved, 3 REJECTED          bad rows never reach an agent
python chain.py                      4 DONE, US-311 WAITING_FOR_PO the chain and its gates
python -m pytest -q test_chain.py    4 passed                     the reviewed run and the invariants
python requirements.py               2 IMPROVED, 2 CLEAR, 1 WAITING_FOR_PO
python plan_data.py                  5 rows, totals from our rule  data checked against expected_total
python make_tests.py                 5 OK, tests saved            generated Playwright tests, each with its AC
python api_run.py                    5 PASS                       the control run against a correct mock
python verify_contracts.py           both KEPT                    every consumer still served
python ci_local.py                   Verdict: GO, Pipeline passed the whole pipeline
MOCK_BUG=no_discount: ci_local.py    Verdict: NO-GO, QG3          the pipeline fails on a real bug, naming it
```

And the files a reviewer opens: `reports/summary.json` (verdict, reasons and facts), `reports/summary.txt` (with its "written by" line), `reports/ui.xml` and `reports/api.xml`, `reports/chain.json`, and the `runs/` folder with each story's checked outputs.

Notice the last line. A pipeline that has only ever been shown green hasn't shown that it works. The evidence pack must include **at least one run where it should fail, and does**, with the reason that explains why.

### 4. The review rubric

| Criterion | Strong (what the evidence shows) | Weak (typical evidence) |
|---|---|---|
| 1 Gates | every agent output is checked by code before use; checks cover meaning as well as format | outputs used directly; only "is it JSON?" |
| 2 Independence | expected results come from the story, spec or our own rule code | expected results copied from the system under test |
| 3 Tested checks | every gate has tests, including a good case that must pass | gates with no tests, or only "should fail" cases |
| 4 Failure behaviour | ERROR, FAILED, WAITING kept apart; retries small and visible; missing = fail | one exit code for everything; silent retries; absent reports ignored |
| 5 Traceability | every test traces to a test case and an AC; every reason names a rule and an item | tests nobody can map to a requirement |
| 6 Human checkpoints | PO questions, approvals and report reading are explicit; the pipeline says who acts | people asked to approve everything, or nothing |

Two things about using it:

- **Weak on one criterion can undo strong on the others.** Excellent gates with copied expectations (criterion 2) pass the bugs they copied.
- **The rubric is for findings, not scores.** "Criterion 4: weak" is useless. "Criterion 4: `run_all.py` exits 0 when a story is FAILED (log line 41), so a broken design would merge" is something a person can fix.

### 5. Writing a finding

Every finding has four parts. Here's one about an illustrative trainee pipeline (invented for this course):

```text
Example finding (criterion 2, Independence)
Evidence:  api_plan.json expects 400 "Invalid coupon code" for BOGUS; api_spec.md says
           "Coupon code not recognised". The planner's prompt included three responses from staging.
Impact:    the plan fails a correct API and passes one that returns staging's message.
           A developer "fixing" the API to match would ship the wrong message.
Fix:       remove the staging responses from the prompt; add an AO1-style check of every expected
           error against api_spec.md; add a test with one wrong message that must be blocked.
```

- **Evidence** is specific enough that someone else finds it in a minute.
- **Impact** says what would go wrong in practice, not just which rule is broken.
- **Fix** names the change, *where* it goes (often upstream of the symptom), and the test that keeps it fixed.

Order findings by impact. A reader who stops after three should have read the three that matter most.

### 6. The most common findings from this week

Each of these came up while the course's code was built and tested. Expect several in any Project 3 pipeline, including yours.

1. **A job that always passes.** A CI script that prints FAILED and ends normally exits 0. Fix: `sys.exit(1)` on the states that need fixing, as `ci_chain.py` does.
2. **A rule only in the instructions.** H2 asks for a just-below-the-limit case; nothing checks it (Section 8). Fix: a check in code, or accept the risk in writing.
3. **Copied expectations.** Lecture 06's copied plan failed a correct API and passed a broken one. Fix: expected results from the story and spec; AO1–AO3.
4. **A check on format, not meaning.** `check_data` accepts a TC-205-02 row of $50.00 → $45.00: the total is right **for that subtotal**, but TC-205-02 is the $49.99 case. Fix: compare D2's subtotal with the test case.
5. **A loose check.** `get_by_text("Apply")` passes PW3, although it isn't one of the given locators. Fix: test every rule with a near miss.
6. **A meaning change nobody checks.** An enhancer reply that reversed a criterion's meaning still came out IMPROVED: code checks E2 ("only facts from the story and the answers") only for invented numbers. A reversed meaning with no new number passes. Fix: the PO reads every rewrite.
7. **Stale outputs.** A v1 design passes `check_reply` against the v2 story; a saved "GO" report reaches a NO-GO run (caught by RP1). Fix: record versions; check reports against this run's facts.
8. **Absent treated as passed.** A missing `ui.xml`, pytest's "no tests collected", `ci_chain.py`'s `(0 checked)`. Fix: QG2, exit 5, and asking whether zero can ever be right.
9. **Retries that hide failures.** `retry: 2` on a test job gives a real bug three chances to look like a pass. Fix: retry infrastructure only, and keep attempts visible.
10. **Scope lists with gaps.** `retry.py` is in neither `AGENT_FILES` nor `rules: changes`, though every AI call goes through it. `analyst.md` isn't either; the CI chain doesn't use it, so whether a job should check it is an open design question. Fix: update both lists together; full runs on `main`.
11. **Fluent but unchecked prose.** "Ready to ship!" passes RP1–RP3. Fix: a person reads the report; code checks what it can count.

Look at the fixes together, and a pattern appears: almost every fix is **a check with an independent input, plus a test for the check**. That's the week in one sentence.

### 7. Where to look first

Reviews are limited by time. Look first where problems hurt most and hide best:

1. **Where expectations come from.** Read the prompts. Do they contain any output from the system under test?
2. **The exit codes under a known bug.** Turn on a bug mode. Does the pipeline go red, and does the reason name the bug?
3. **The gates' tests.** Is there a good case that must pass, and a case per rule that must fail?
4. **What happens when something is absent.** Delete a report, or run a test file that collects nothing. Does the verdict fail?
5. **The rules only in the instructions.** Compare each agent's rule list with its gate (Section 2). Which unchecked rule would hurt most if broken?
6. **The human checkpoints.** Where does a person decide, and how are they told?

Six checks, about half an hour, and they find most of the serious problems.

### 8. The checks, worked on the course pipeline

1. **Expectations.** `api_planner.md` holds the rules and the spec; it contains no API responses. Expected totals are checked against our own `rule_total` (AO2), and data rows against `expected_total`. Result: independent.
2. **A known bug.** With `MOCK_BUG=no_discount`, `api-tests` fails `test_api[TC-205-01]` and `[TC-205-05]`, and the verdict is `NO-GO` with `QG3: api tests failed: ...`. Every bug mode fails `api-tests`: `missing_coupon` through RS3, the others through RS1 or RS2.
3. **The gates' tests.** `test_chain.py` checks the reviewed run and the invariants, including that trouble never stops the run. Most other gates were tested by hand in class, with good and bad replies, but have no pytest file. Result: partly strong.
4. **Absent things.** Deleting `reports/ui.xml` gives `QG2: no ui test results`; `pytest -k nomatch` exits 5. Result: absences fail.
5. **Instruction-only rules.** H2 stands out. In a test, TC-205-02 was changed from $49.99 to $30.00. `check_reply` passed it. Then the mock's minimum spend was moved to $40.00 (`if cents < 4000:`): the shipped $49.99 case failed, and the $30.00 version passed. Result: the most serious finding (F1 below).
6. **People.** US-311 stops at WAITING_FOR_PO in `chain.py` (and `reports/chain.json`), and US-313 in `requirements.py`, each with its question; the PO's answers live in `po_answers.json`; `summary.txt` says who wrote it. Result: present and explicit.

### 9. Read one output from every agent

Code review alone misses problems that live in agent outputs. Read, by eye, one saved output from every agent, asking what its gate can't:

- **TestCaseDesigner:** would you have designed these cases? Which boundary is missing?
- **TestPrioritiser:** do the priorities match the risk, or just the order?
- **RequirementsAnalyst and Enhancer:** are the questions real? Does any rewrite quietly change the requirement?
- **TestDataPlanner and ScriptWriter:** does each row and script test **its** test case, not a nearby one?
- **ApiPlanner:** does each request test what its test case says?
- **ReportWriter:** would a busy product owner understand it in ten seconds, and is the tone honest?

Some of what you notice becomes a finding against the instructions; some becomes a new rule for the gate. That's how gates get sharper over time.

### 10. Reviewing the course pipeline

A good model review is honest about its own subject. None of these is a secret: each was named as a limit in its lesson.

```text
F1 (criterion 1)  H2 is instruction-only. A design with a $30.00 case instead of $49.99 passes
                  check_reply, and misses a minimum spend moved to $40.00. Fix: check that every
                  numeric limit in an AC has a case at the limit and one cent below.
F2 (criterion 1)  check_data's D4 checks the total against the row's own subtotal, not the test
                  case's (D2 is unchecked). Fix: compare the row's subtotal with the test case.
F3 (criterion 4)  Contracts aren't in the pipeline, and verify_contracts.py exits 0 even when a
                  consumer is BROKEN. RS3 still fails missing_coupon, but nobody is told who breaks.
                  Fix: a contract-tests job that exits 1 on BROKEN (Lecture 07, Your Turn).
F4 (criterion 4)  The scope lists miss retry.py (and no job checks analyst.md: an open choice);
                  a deleted story crashes ci_chain.py; a job can pass with (0 checked).
                  Mitigation: full runs on main.
F5 (criterion 4)  A missing saved reply crashes the chain (FileNotFoundError) instead of becoming
                  ERROR, and chain.json isn't written. The job still fails, and QG2 still gives NO-GO.
F6 (criterion 6)  RP1-RP3 can't see tone or number-words ("ready to ship", "all ten tests").
                  Mitigation: the fallback, the "written by" line, and a person reads the report.
F7 (criterion 4)  ci_local.py imitates GitLab's logic, not its environment: no images, and old
                  reports stay in the folder. A real GitLab run must pass before it's trusted.
F8 (criterion 6)  The pipeline checks the plumbing with saved replies. In API mode, a budget,
                  the masked key and a review of new replies are needed before live use.
```

Two observations. First, every finding has a next step; none says "the pipeline is bad". Second, F1 has the real impact, and it isn't in the CI code at all: it's in what the designer was **asked** to do and what nobody checked. That's typical. The most important findings in agentic pipelines are often about the agents' instructions, not the code around them.

### 11. Worked example: finding F1, from evidence to fix

A finding is only as strong as its evidence, so here is F1 turned into one command. This lesson-only script, in your `08-pipeline-resilience-and-results` folder, does in one go what Exercise 4 asks you to do by hand, without changing any file:

```python
# f1_boundary_extra.py - finding F1 from the review, run: a missing boundary case passes the gate and hides a moved limit
import copy
import json
import re
import types

from api_run import check_response, send_all
from check_reply import check_reply

with open("stories_v2/US-205.json", encoding="utf-8") as f:
    STORY = json.load(f)
with open("designs/US-205-v2.json", encoding="utf-8") as f:
    DESIGN = json.load(f)
with open("designs/US-205-v2-api-plan.json", encoding="utf-8") as f:
    PLAN = json.load(f)

# The "weak" design and plan: TC-205-02 tests $30.00 instead of $49.99 (H2 broken, nothing else changed)
WEAK_DESIGN = json.loads(json.dumps(DESIGN).replace("$49.99", "$30.00"))
WEAK_PLAN = copy.deepcopy(PLAN)
WEAK_PLAN[1]["requests"][0]["body"]["subtotal"] = "30.00"


def mock_with_limit(cents):
    """Load mock_api.py with its minimum spend changed in memory; the file itself is not touched."""
    with open("mock_api.py", encoding="utf-8") as f:
        source = f.read()
    assert "if cents < 5000:" in source
    module = types.ModuleType("mock_moved")
    exec(source.replace("if cents < 5000:", f"if cents < {cents}:"), module.__dict__)
    return module.start_mock


def h2_problems(story, design):
    """A suggested H2 check in code: every $ limit in an AC has a case at the limit and one cent below."""
    text = json.dumps(design["test_cases"])
    problems = []
    for ac in story["acceptance_criteria"]:
        for limit in re.findall(r"\$(\d+\.\d\d)", ac["text"]):
            below = f"{float(limit) - 0.01:.2f}"
            for amount in (limit, below):
                if f"${amount}" not in text:
                    problems.append(f"H2: {ac['id']} has a limit of ${limit}, but no case uses ${amount}")
    return sorted(set(problems))


print("1. The designer's gate (check_reply, R1-R5)")
for name, design in [("shipped design", DESIGN), ("weak design ($30.00)", WEAK_DESIGN)]:
    problems = check_reply(STORY, json.dumps(design))
    print(f"   {name:22} {'PASS' if not problems else 'FAIL: ' + '; '.join(problems)}")

print("2. The API tests, against the real mock and a mock with the limit moved to $40.00")
for mock_name, start in [("limit $50.00", mock_with_limit(5000)), ("limit $40.00", mock_with_limit(4000))]:
    base_url, server = start(None)
    for plan_name, plan in [("shipped plan", PLAN), ("weak plan", WEAK_PLAN)]:
        failed = []
        for case in plan:
            problems = check_response(case["expect"], send_all(base_url, case["requests"]))
            if problems:
                failed.append(f"{case['tc_id']} ({problems[0]})")
        print(f"   {mock_name}, {plan_name:13} {len(plan) - len(failed)} of {len(plan)} pass"
              + (f"; failed: {', '.join(failed)}" if failed else ""))
    server.shutdown()

print("3. A suggested H2 check in code (not part of the course pipeline)")
for name, design in [("shipped design", DESIGN), ("weak design ($30.00)", WEAK_DESIGN)]:
    problems = h2_problems(STORY, design)
    print(f"   {name:22} {'PASS' if not problems else 'FAIL'}")
    for problem in problems:
        print(f"      {problem}")
```

**What this code does:**

- It makes a **weak** design and plan from the shipped ones: TC-205-02 tests $30.00 instead of $49.99. Nothing else changes, so the case still covers AC2, still has an exact expected result, and still fits the maximum of five cases.
- `mock_with_limit` reads `mock_api.py`, changes `if cents < 5000:` to another limit **in memory**, and runs that copy. The file on disk is never edited, so there's nothing to restore. The `assert` stops the script if the line it relies on ever changes.
- Part 1 runs the designer's real gate, `check_reply`, on both designs. Part 2 runs both plans against the real mock and against a mock whose minimum spend has moved to $40.00, using `send_all` and `check_response` from `api_run.py`. Part 3 tries a **suggested** H2 check in code, `h2_problems`: every dollar limit in an acceptance criterion must appear in the test cases, together with the amount one cent below it.

Run in offline mode on the course computer (the mock API runs locally, so nothing goes over the network), `python f1_boundary_extra.py` printed:

```text
1. The designer's gate (check_reply, R1-R5)
   shipped design         PASS
   weak design ($30.00)   PASS
2. The API tests, against the real mock and a mock with the limit moved to $40.00
   limit $50.00, shipped plan  5 of 5 pass
   limit $50.00, weak plan     5 of 5 pass
   limit $40.00, shipped plan  4 of 5 pass; failed: TC-205-02 (RS1: status 200, expected 400)
   limit $40.00, weak plan     5 of 5 pass
3. A suggested H2 check in code (not part of the course pipeline)
   shipped design         PASS
   weak design ($30.00)   FAIL
      H2: AC1 has a limit of $50.00, but no case uses $49.99
      H2: AC2 has a limit of $50.00, but no case uses $49.99
```

### 12. Reading F1's evidence

Read the three parts in order, as a reviewer would.

**Part 1: the gate can't tell the two designs apart.** Both pass R1–R5. That's not a bug in `check_reply`: it checks the story ID, the AC ids, the number of cases, AC coverage and vague words, and the weak design meets every one. H2 ("the limit and just below it") is only in the designer's instructions (`instructions_v1.1.md`), so it's a **request**, exactly as Section 2's table says.

**Part 2: the weak design costs us a bug.** Against the real mock, both plans pass 5 of 5, so a green pipeline says nothing about which plan is better. Against the mock with the moved limit (a real kind of bug: someone "simplifies" a constant), only the shipped plan notices: TC-205-02 sends $49.99, gets a 200 with a discount instead of the 400 the spec promises, and RS1 fails. The weak plan sends $30.00, which is still under $40.00, gets the 400 it expects, and passes. The bug would merge with a GO verdict.

This is why F1 is first in Section 10's list. The CI code, the gates and the verdict all work as designed; the gap is in **what the designer was asked to do and nobody checked**. And the tests can't find it, because the tests are built from that design.

**Part 3: the fix is small, but test it like any gate.** `h2_problems` passes the shipped design and fails the weak one, naming the missing $49.99 case. It reports the problem twice, once for AC1 and once for AC2, because both criteria mention the $50.00 limit; a finding for each AC is fine, and arguably right. Before adopting it, apply the week's own rule and test it with near misses (Exercise 6):

- It searches the whole design as text, so a $49.99 that appears only in an expected result (for example "Total is not $49.99") would count as a case. A stricter version would look only in each test case's steps.
- It finds limits written as `$50.00`, not "fifty dollars" or "50 USD". A story written another way needs another pattern, or the check reports nothing: and a check that silently finds nothing is the "absent treated as passed" finding from Section 6.
- "One cent below" fits money limits with two decimals. Quantity limits (for example "up to 3 coupons") need their own "one below" rule.

With those limits written down, the check is a reasonable next step. It would sit in `check_reply` as **R6** (or as a separate gate after it), with tests for a good design that must pass and a weak one that must fail. That's F1's **Fix** line from Section 10, now with its evidence and its test.

### 13. Turning F1 into a finding someone can act on

Here's the finding in Section 5's format, written from the run above. Compare it with the one-line version in Section 10:

```text
F1 (criterion 1, Gates)
Evidence:  f1_boundary_extra.py: a design whose TC-205-02 uses $30.00 instead of $49.99 passes
           check_reply (R1-R5). With the mock's minimum spend moved to $40.00, the shipped plan
           fails TC-205-02 (RS1: status 200, expected 400); the weak plan passes 5 of 5.
Impact:    a design that skips the just-below-the-limit case passes every gate, and a moved
           limit then merges with a GO verdict. Every story with a numeric limit is exposed.
Fix:       check H2 in code (R6): every $ limit in an AC needs a case at the limit and one cent
           below; tests: the shipped design passes, the $30.00 design fails with "no case uses $49.99".
```

Three things make it actionable. The evidence is a command anyone can rerun. The impact names a realistic change (a moved constant), not just "H2 is broken". The fix says where the change goes (the designer's gate, **upstream** of the API tests) and how it will stay fixed.

### 14. When your pipeline is different

Your Project 3 pipeline won't look like the course's, and it shouldn't. The rubric still applies, because it's about properties, not parts:

- **Fewer agents** is fine. Two agents with strong gates beat seven with weak ones.
- **A different running example** needs its own independent rule code, as `expected_total` and `rule_total` encode US-205.
- **A different CI tool** has its own words for jobs, stages, allowed failures, retries, artifacts and conditions on changed files. Map each GitLab keyword from Thursday, and check the exit codes still mean the same.
- **Live model calls** raise the bar on criteria 4 and 6: budgets, timeouts, protected keys, and a review step for new replies.
- **No API branch, or no UI branch,** is fine, as long as the verdict knows which reports to expect.

### 15. Preparing your Project 3 demonstration

About ten minutes, showing five things:

1. **The flow.** One diagram like Section 1, for your pipeline.
2. **A clean run.** The verdict and the report, and what GO means for it.
3. **A caught bug.** Turn on a known fault (a bug mode, a broken page, a copied plan) and show the reason that names it.
4. **A limit.** Something your pipeline **can't** catch, shown honestly, with the fix that would close it.
5. **The people.** Where a person must decide: the PO's questions, the report, new replies.

Keep the commands for points 2 and 3 in a script you've rehearsed, and run the real pipeline rather than showing screenshots. Point 4 is the one most presentations leave out, and the one reviewers trust most: a team that can show where its pipeline is blind has actually tested it.

### 16. What comes next

This week treated AI agents as **producers of test work**: test cases, data, scripts, plans and reports, all checked before use. Week 10's **LLM Chatbot QE** turns that around, with an AI system as the **thing under test**. The habits carry over: independent expected results, rules with IDs, saved and replayed outputs, and verdicts with reasons.

### 17. Common mistakes and how to spot them

- **A review that's a summary.** Symptom: a description with no findings. Fix: rubric criteria, each with evidence.
- **No failing run in the evidence.** Symptom: every result is green. Fix: a run with a known bug, and its reason.
- **Trusting the instructions.** Symptom: "the agent is told to test boundaries". Fix: find the code that checks it, or record a finding.
- **Findings about symptoms.** Symptom: "TC-205-02 fails" instead of "the design missed the boundary". Fix: trace to the cause, often upstream.
- **Hidden limits.** Symptom: surprises after the demo. Fix: list known gaps as findings.
- **Evidence nobody can rerun.** Symptom: "we tried it and it passed". Fix: a command or script, and its real output, as in Section 11.
- **A new check without near misses.** Symptom: a fix for one gap that opens another. Fix: test every new rule with a case that must pass, a case that must fail, and a near miss.

## Practice Exercises

Exercises 1–3 are about your Project 3 pipeline. Exercises 4 and 5 use your `08-pipeline-resilience-and-results` folder; back up any file you change and restore it afterwards.

**Exercise 1: Build your evidence pack (easy, ✍️).** For your Project 3 pipeline, write the command table from Section 3: each command, its expected result and what it proves. Include at least one that should fail. Run them all and record the **real** results.

**Exercise 2: Requests or guarantees? (easy, ✍️).** For every agent in your pipeline, make Section 2's table: the rules in its instructions, and the rules its gate checks. Mark the unchecked rule you'd most want checked, and why.

**Exercise 3: Review a colleague's pipeline (medium, ✍️).** Swap evidence packs. Spend thirty minutes on the six checks in Section 7. Write at least three findings in Section 5's format, ordered by impact, and compare them with your colleague's own review. Which did they miss, and which did you?

**Exercise 4: See F1 for yourself (medium).** Back up `mock_api.py` and `designs/US-205-v2-api-plan.json`. In the mock, change `if cents < 5000:` to `if cents < 4000:` and run `python api_run.py`: which test catches it? Now change TC-205-02's `"subtotal": "49.99"` to `"30.00"` in the plan and run it again. Write the finding, then restore both files.

**Exercise 5: A second opinion (harder, 🤖 Claude).** Give Claude your pipeline's flow, its gates with their rule IDs, and your own findings, and ask: *"Acting as a reviewer, what could this agentic QE pipeline still let through? For each, say what evidence would confirm it."* For each suggestion decide: real, already covered, or generic. Confirm or rule out the two most serious with an actual run. Did it ever suggest using an agent as the gate?

**Exercise 6: Near misses for the H2 check (medium).** Copy `f1_boundary_extra.py` to `h2_cases_extra.py` and add three designs: TC-205-02's steps at $30.00 but its expected result still mentioning $49.99; the AC text changed to "fifty dollars"; and a design with $49.99 but no $50.00 case. Predict what `h2_problems` says for each, then run it. Which are wrong answers, and how would you fix the check?

**Exercise 7: Another moved limit (medium).** Change the script to try limits of $49.00 and $50.01 as well as $40.00. Which plan catches each? Write one sentence on why the shipped plan catches a limit moved **down** but needs TC-205-01 to catch one moved **up**.

**Exercise 8: The F1 finding for your pipeline (✍️).** Pick your own pipeline's most serious instruction-only rule (Exercise 2). Write it up as in Section 13, with a script or command as evidence.

## Knowledge Check

1. What three properties should hold at every step of an agentic QE pipeline?
2. What's the difference between a rule in an agent's instructions and a rule in its gate?
3. Why must an evidence pack include a run that should fail?
4. What are the parts of a finding?
5. Why can weakness on Independence undo strength on every other criterion?
6. Why does F1 have the most impact in the course pipeline's review, and where does its fix belong?
7. Why should a Project 3 demonstration show something the pipeline can't catch?
8. Why does the weak design pass `check_reply`?
9. Why do both plans pass 5 of 5 against the real mock, and what does that tell you about a green pipeline?
10. Why does the shipped plan catch the limit moved to $40.00 while the weak plan doesn't?
11. Name two near misses the suggested `h2_problems` check would get wrong.

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. No agent output is used before code checks it; every check's answer comes from somewhere the agent didn't write; every check says why, with a rule ID, the item and the reason.
2. A rule in the instructions is a request the agent may ignore; a rule in the gate is checked by code every time.
3. A pipeline only shown green hasn't shown that it can catch anything; a failing run with the reason that names the bug proves the checks work.
4. The criterion, the evidence, the impact, and the fix (what to change, where, and the test that keeps it fixed).
5. If expected results are copied from the system under test, every gate checks against wrong answers, so the bugs they copied pass.
6. A design without the just-below-the-limit case passes the gate, and a moved minimum-spend limit would pass every test. The fix belongs upstream: a check on the design (H2 in code), not a hand-edit to the plan.
7. Showing a limit honestly, with the fix that would close it, proves the pipeline has really been tested.
8. It meets R1–R5: the right story, real AC ids, five cases, every AC covered, no vague words. H2 is only in the instructions, so nothing checks for the $49.99 case.
9. The real mock is correct, so every reasonable plan passes. A green run shows the plan agrees with a correct system; it says nothing about which bugs the plan would catch.
10. $49.99 is between $40.00 and $50.00, so with the moved limit it gets a discount (200) instead of the 400 the spec promises. $30.00 is under both limits, so it gets the 400 either way.
11. Any two of: $49.99 appearing only in an expected result counts as a case; a limit written in words ("fifty dollars") isn't found, so nothing is reported; quantity limits don't fit "one cent below".

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Evidence pack** | The commands and files that prove each claim about a pipeline |
| **Rubric** | Review criteria, with what strong and weak evidence looks like |
| **Finding** | One review result: criterion, evidence, impact and fix |
| **Instruction-only rule** | A rule the agent is asked to follow that no code checks |
| **Independence** | Expected results and checks that don't come from the agent or the system under test |
| **Upstream** | Earlier in the pipeline, e.g. the design rather than the plan |
| **Known gap** | A limit of the pipeline recorded as a finding, with a next step |
| **Near miss** | A test input just on the wrong side of a rule, used to check that a check is not too loose |
| **R6 (suggested)** | An H2 check in code: every $ limit in an AC has a case at the limit and one cent below |

## Summary

- The week's pipeline is **agents and gates**, wrapped in CI: every output checked by code, every check **independent** of the agent, every check **saying why**.
- **Instructions request; gates guarantee.** Compare them for every agent.
- An **evidence pack** proves each claim with a command and a file, including **a run that fails** on a known bug.
- Review against **six criteria**, and write findings as **evidence, impact and fix**, ordered by impact.
- The course pipeline's most serious gap (**H2, the missing boundary check**) is in the design step, not the CI code; a good demonstration shows a **clean run, a caught bug, a limit and the people**.
- **F1, run:** the weak design passes the gate and every test against a correct system, and lets a moved limit through; a small H2 check in code catches it, once it has been tested with near misses.

## Additional Resources

- [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents): workflows, gates and when to keep people in the loop.
- [ISTQB Certified Tester Foundation Level syllabus v4.0.1](https://www.istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf): reviews, the test basis and independence of testing.
