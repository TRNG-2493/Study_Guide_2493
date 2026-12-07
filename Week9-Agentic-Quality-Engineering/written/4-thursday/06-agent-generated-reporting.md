# Agent-Generated Reporting

> **Goes with:** Lecture 08 (*Pipeline Resilience and Results*), Topic 3, handout `08-pipeline-resilience-and-results.md`. **Folder:** `week09/08-pipeline-resilience-and-results/`. **Files:** `report_agent.py` (built in the lecture), `.gitlab-ci.yml` (changed in the lecture); `reporter.md` (starter); `report_cases_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what an agent adds to a pipeline report, and the ways it goes wrong.
- **Read** `check_summary` and say what RP1–RP3 each catch.
- **Explain** why a failed report falls back to a plain one instead of failing the pipeline.
- **Name** what the report gate can't see, and why a person still reads the report.
- **Describe** how API mode lets the pipeline call Claude, and how to keep the key safe.

## Why This Matters

Lesson 05 ended with `reports/summary.json`: correct, complete, and written for programs. A product owner opening a merge request wants two sentences: is it ready, and if not, what's wrong? An agent is good at exactly that. It turns `"QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]"` into a sentence a person reads.

It's also good at sounding sure. Ask a model to summarise a run and it may add a pass rate nobody computed, leave out the story that's waiting, or call a run "ready to ship" because the tone of the data felt positive. A wrong report is worse than none: people act on it. So the agent writes, and code checks every fact before anyone sees a word.

## The Concept

### 1. What an agent adds, and how it goes wrong

An agent helps with what's tedious for code: **plain language** instead of rule IDs, **choosing what matters** first, and **writing for a reader** who isn't a tester. It goes wrong in four typical ways:

1. **Invented numbers:** "98% of the tests passed", a percentage nobody computed.
2. **Omissions:** leaving out a failed test, or US-311's open question.
3. **Invented causes:** "the discount rule is broken", when the facts only show two failed tests.
4. **False reassurance:** "ready to ship", where the facts say nothing about shipping.

**Analogy: a reporter and a fact-checker.** A good reporter turns a long council meeting into three clear paragraphs. A good newspaper still has a fact-checker who compares every figure and every name with the record before it's printed. The reporter's skill is the writing; the paper's reputation depends on the checking.

### 2. The facts come from code; the wording comes from the agent

ReportWriter's instructions, `reporter.md`, say what it may do:

```text
- [REP1] Start with the verdict, exactly as given: "GO" or "NO-GO", then a colon.
- [REP2] Use only numbers that appear in the results. Never work out percentages or new totals.
- [REP3] Name every story or test that needs attention, using its exact id.
- [REP4] At most 5 short sentences, in plain words. No blame, no guesses about causes.
```

Its input is `summary.json`, made by `consolidate.py`. The agent never reads job logs, never counts tests, never decides the verdict. Those are code's job. This split is the week's pattern once more: on Tuesday the designer wrote test cases from facts in the story; here the reporter writes sentences from facts in the results.

### 3. The report gate

```python
def check_summary(results, text):
    """Gate for the report: RP1 (the verdict), RP2 (only real numbers), RP3 (nothing left out)."""
    problems = []
    if not text.startswith(results["verdict"] + ":"):
        problems.append(f"RP1: it doesn't start with '{results['verdict']}:'")
    for number in sorted(numbers_in(text) - numbers_in(json.dumps(results))):
        problems.append(f"RP2: the number {number} isn't in the results")
    attention = [sid for sid, state in results["story_states"].items() if state != "DONE"]
    for name in attention + results["ui"]["failed_tests"] + results["api"]["failed_tests"]:
        if name not in text:
            problems.append(f"RP3: it doesn't mention {name}")
    return problems
```

Each rule checks one of the failures in Section 1:

- **RP1** checks the verdict comes first, exactly. A report that buries "NO-GO" in its third sentence fails.
- **RP2** reuses `numbers_in` from Lecture 03. It collects every number-like word in the report and removes those found in the results. Anything left over was invented.
- **RP3** builds the list of things that **must** be mentioned (every story that isn't DONE, every failed test) and checks each is in the text.

Notice the two halves: REP1–REP4 are **instructions** the agent may ignore; RP1–RP3 are **code** it can't. The rules overlap on purpose, but only the code is a guarantee.

### 4. Checking a report by hand

After a normal run (GO, US-311 WAITING_FOR_PO, 5 UI and 5 API tests passed), practice mode's ReportWriter wrote:

> GO: excellent run! The agents checked every story and 98% of the tests passed, so the coupon feature is ready to ship.

RP1 passes: it starts with `GO:`. RP2 finds 98, which isn't in the results. RP3 finds no US-311. The gate replaces it:

```text
GO: the pipeline results. US-311 is WAITING_FOR_PO. UI tests: 5 run, 0 failed. API tests: 5 run, 0 failed.
(written by: plain report, because the agent's report failed: RP2: the number 98 isn't in the results; RP3: it doesn't mention US-311)
```

"Every story" and "ready to ship" are wrong too, but they aren't numbers or IDs, so no rule catches them. Section 7 comes back to that.

### 5. Fall back, don't block

When a report fails the gate, the pipeline neither fails nor publishes it. `plain_report` writes a dull but correct one from the results, with code only:

```python
def plain_report(results):
    """The fallback: a plain report built by code, used whenever the agent's report can't be trusted."""
    lines = [f"{results['verdict']}: the pipeline results."]
    lines += [f"{sid} is {state}." for sid, state in results["story_states"].items() if state != "DONE"]
    for kind in ["ui", "api"]:
        lines.append(f"{kind.upper()} tests: {results[kind]['tests']} run, {results[kind]['failed']} failed.")
    lines += [f"Reason: {reason}" for reason in results["reasons"]]
    return " ".join(lines)
```

The same fallback is used when there's no agent reply at all, for example in a local run without Claude Code mode. And the job itself is `when: always` and `allow_failure: true`. A report problem must never block a release (the verdict decides that), and must never hide one (the report runs after a NO-GO, too).

Compare Wednesday's gates. A plan that fails its gate **must not run**, because running it would produce misleading results. A report that fails its gate **must not be shown**, but the pipeline's results are still valid, so a safe replacement is enough.

### 6. Who wrote this?

`reports/summary.txt` always ends with its source:

```text
(written by: ReportWriter agent, checked)
(written by: plain report (no agent reply))
(written by: plain report, because the agent's report failed: ...)
```

That line tells a reader how much to trust the prose, and it tells the team how often the agent fails its gate. A report that falls back every time is a sign the instructions, or the model, need attention.

### 7. What the gate can't see

Tests of the gate on made-up replies show its limits clearly:

| Reply after a run | Gate |
|---|---|
| "GO: everything passed and US-311 is waiting. Ready to ship!" | passes |
| "GO: all ten tests passed. US-311 is waiting for the product owner." | passes ("ten" is a word, not a number) |
| "GO: 10 tests passed. US-311 is waiting." | RP2: the number 10 (a total the agent worked out) |
| "NO-GO: ... test_api[TC-205-01] ...; the discount is not applied. ..." | passes (a guessed cause) |

So the gate guarantees the report isn't wrong **in the ways code can count**: verdict, numbers, names. Whether it's honest in tone, or guesses a cause, is still a person's judgement. Someone reads the report, the same way someone still reviewed the API plans on Wednesday after the AO1–AO3 code checks.

There's also a false-positive side. A NO-GO report that names `TC-205-01` instead of `test_api[TC-205-01]` fails twice: RP3, because the exact name is missing, and RP2, because `numbers_in` treats `TC-205-01` as a number-like word that isn't in the results. A perfectly clear report is replaced. That's harmless, because of the fallback, and a reason to keep REP3's "exact id" in the instructions.

### 8. A stale report

`ai.py` saves every Claude reply in `replies/` and reuses it on the next run. Convenient, and dangerous for a report: the facts change every run, the saved reply doesn't. In a test, the saved "GO" reply was checked after a `no_discount` run:

```text
RP1: it doesn't start with 'NO-GO:'; RP3: it doesn't mention test_api[TC-205-01]; RP3: it doesn't mention test_api[TC-205-05]
```

The gate caught a report about a different run, and the plain report went out instead. To get a fresh report, delete `replies/reporter/pipeline.txt` before the run. A stale cache, a mixed-up file or a model that repeats an earlier answer all look like this in a real pipeline.

### 9. From copy-paste to an API key

All week, Claude's answers came from you: pasted, or through Claude Code with your own login. A pipeline on a server has neither. `ai.py` has had a third way since Lecture 01, **API mode**:

```python
    elif os.environ.get("ANTHROPIC_API_KEY"):             # 4. API mode
        reply = call_claude_api(instructions, user_input)
```

`call_claude_api` sends the same two things as before: the agent's instructions as the system prompt, and this run's data as the message. In GitLab, the key goes in *Settings → CI/CD → Variables* as **Masked** (hidden in job logs) and **Protected** (only given to protected branches). It never appears in the repository. The `team-report` job then asks Claude on every pipeline, and the same gate checks the answer.

Two cautions. **Cost:** every pipeline now spends money, so keep the report short and the calls few. **Data:** whatever is in `summary.json` goes to the API, so it must never contain secrets or customer data. Here it holds only story IDs, states and test names.

**An illustrative scenario** (invented for this course): a team posted their agent's pipeline summary straight into the team channel. One week it said "all 214 tests passed" on a run where the UI job had crashed before writing its report. The model had filled the gap with the previous week's number. Two releases went out on that summary before someone compared it with the test tab. A check like RP2, against facts that recorded the missing report, would have replaced it on the first run.

### 10. Worked example: the report gate on nine reports

Section 4 checked one report by hand. This lesson-only script runs `check_summary` on nine reports, against a GO run and a NO-GO run, and prints the plain report for the NO-GO run. Run it after a normal pipeline run, when `reports/summary.json` exists:

```python
# report_cases_extra.py - the report gate on nine reports, for a GO run and a NO-GO run
import contextlib
import copy
import io
import json
import os

os.environ["AI_OFFLINE"] = "1"
with contextlib.redirect_stdout(io.StringIO()):    # report_agent.py runs when imported: hide it
    from report_agent import check_summary, plain_report
from ai import read_file

with open("reports/summary.json", encoding="utf-8") as f:
    GO = json.load(f)                                # from a normal pipeline run
NO_GO = copy.deepcopy(GO)                            # the same run, with two API tests failed
NO_GO["api"] = {"tests": 5, "failed": 2, "failed_tests": ["test_api[TC-205-01]", "test_api[TC-205-05]"]}
NO_GO["verdict"] = "NO-GO"
NO_GO["reasons"] = ["QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]"]

CASES = [
    ("GO", "the saved ReportWriter reply", read_file("saved_replies/reporter/pipeline.txt").strip()),
    ("GO", "the practice-mode reply", read_file("saved_replies_trouble/reporter/pipeline.txt").strip()),
    ("GO", "a total the agent added up",
     "GO: 10 tests ran and none failed. US-311 is waiting for the product owner."),
    ("GO", "'ready to ship', no number",
     "GO: all UI and API tests passed and US-311 is waiting for the product owner, so it is ready to ship."),
    ("GO", "a real number in the wrong place",
     "GO: UI tests: 5 run, 5 failed. US-311 is waiting for the product owner."),
    ("NO-GO", "the saved GO reply, one run late", read_file("saved_replies/reporter/pipeline.txt").strip()),
    ("NO-GO", "the verdict in the third sentence",
     "Two API tests failed: test_api[TC-205-01] and test_api[TC-205-05]. US-311 is waiting. Verdict: NO-GO."),
    ("NO-GO", "one failed test left out",
     "NO-GO: test_api[TC-205-01] failed. US-311 is waiting for the product owner."),
    ("NO-GO", "a guess about the cause",
     "NO-GO: test_api[TC-205-01] and test_api[TC-205-05] failed because the discount code is broken. "
     "US-311 is waiting for the product owner."),
]
for verdict, name, text in CASES:
    results = GO if verdict == "GO" else NO_GO
    print(f"{verdict} run, {name}:")
    print(f"   {'; '.join(check_summary(results, text)) or 'passes the gate'}")
print("Plain report for the NO-GO run:")
print(f"   {plain_report(NO_GO)}")
```

**What this code does:**

- It imports `check_summary` and `plain_report` from your `report_agent.py`. That file has no `if __name__ == "__main__":` guard, so importing it runs it: with offline mode on, it checks the saved ReportWriter reply and writes `reports/summary.txt`, as `python report_agent.py` would. `redirect_stdout` hides its lines.
- `GO` is the real `summary.json` from the normal run. `NO_GO` is a copy with the API results of the `no_discount` run written in (2 of 5 failed, and the QG3 reason), so both kinds of run can be tested without running the pipeline twice.
- The nine reports are the saved reply, the practice-mode reply, and seven written by hand, each with one kind of mistake.

`python report_cases_extra.py` printed:

```text
GO run, the saved ReportWriter reply:
   passes the gate
GO run, the practice-mode reply:
   RP2: the number 98 isn't in the results; RP3: it doesn't mention US-311
GO run, a total the agent added up:
   RP2: the number 10 isn't in the results
GO run, 'ready to ship', no number:
   passes the gate
GO run, a real number in the wrong place:
   passes the gate
NO-GO run, the saved GO reply, one run late:
   RP1: it doesn't start with 'NO-GO:'; RP3: it doesn't mention test_api[TC-205-01]; RP3: it doesn't mention test_api[TC-205-05]
NO-GO run, the verdict in the third sentence:
   RP1: it doesn't start with 'NO-GO:'
NO-GO run, one failed test left out:
   RP3: it doesn't mention test_api[TC-205-05]
NO-GO run, a guess about the cause:
   passes the gate
Plain report for the NO-GO run:
   NO-GO: the pipeline results. US-311 is WAITING_FOR_PO. UI tests: 5 run, 0 failed. API tests: 5 run, 2 failed. Reason: QG3: api tests failed: test_api[TC-205-01], test_api[TC-205-05]
```

### 11. Reading the nine results

| Report | Gate | What's really wrong |
|---|---|---|
| The saved ReportWriter reply (GO run) | passes | Nothing |
| The practice-mode reply | RP2 (98), RP3 (US-311) | An invented percentage, an omission, and "ready to ship" |
| A total the agent added up ("10 tests") | RP2 (10) | 5 + 5 isn't in the results, even though it's true |
| "Ready to ship", no number | **passes** | A promise no fact supports |
| "UI tests: 5 run, 5 failed" | **passes** | A real number in the wrong place: 0 UI tests failed |
| The saved GO reply on the NO-GO run | RP1, RP3 twice | A stale report: wrong verdict, both failures missing |
| The verdict in the third sentence | RP1 | NO-GO buried at the end |
| One failed test left out | RP3 | Half the bad news |
| A guess about the cause | **passes** | "Because the discount code is broken" is a guess |

The correct report passes, and five wrong ones are caught, each by the right rule. Three pass the gate while being wrong, and they show the three kinds of mistake a number-and-name check can't see.

### 12. Three gaps, and what can be done about them

**A real number in the wrong place.** RP2 asks whether each number in the report appears **somewhere** in the results. "5 failed" passes because 5 appears in the results (as the number of tests run). The check is about **which numbers**, not **what they're attached to**. Closing this properly means comparing statements, not numbers: for example, requiring the report to contain the exact phrase `UI tests: 5 run, 0 failed` built from the results. That's stricter, and it pushes the agent towards a fixed sentence pattern, which is exactly what `plain_report` already is.

**A promise.** "Ready to ship" isn't a number or a name, so RP2 and RP3 can't see it. The handout's Your Turn 2 asks for an RP4. A simple version is a short list of banned phrases (`ready to ship`, `safe to release`, `no risk`); its weakness is the same as every list of forbidden words (lesson 05 of Tuesday): the agent can say the same thing in other words. Instructions (rule REP4 in `reporter.md` already says "no guesses") and a person reading the report remain the main defence.

**A guessed cause.** "Because the discount code is broken" may even be right: both failed tests involve the discount. But the facts only say two tests failed with RS2. Rule REP4 forbids guesses about causes; no code check enforces it. This is the strongest argument for the fallback design: when it matters, people can read the plain report, which contains **only** facts.

None of the three is a reason to drop the agent. Each is a reason the report is **advice**, labelled with who wrote it, and the verdict stays with code.

### 13. The report job in the pipeline

In the full pipeline runs for this lesson (cloud workspace, Lecture 08's `.gitlab-ci.yml`), the `team-report` job printed this in the normal run:

```text
=== report / team-report
  $ python report_agent.py
GO: the pipeline results. US-311 is WAITING_FOR_PO. UI tests: 5 run, 0 failed. API tests: 5 run, 0 failed.
(written by: plain report (no agent reply))
```

The job sets `AI_OFFLINE: ""` for itself, and there was no Claude Code login and no API key in that environment, so `call_ai` saved the prompt (in `prompts/reporter/pipeline.txt`) and returned nothing. `report_agent.py` then used `plain_report`, and the label says so. In the `no_discount` run (lesson 05, Section 14) the same happened with a NO-GO report naming both failed tests.

That's the fallback doing its everyday job. Until a pipeline has an API key (Step 5 of the handout), **every** pipeline report is the plain one, and that's fine: it's correct, complete and labelled. The agent's report is an improvement in wording, never a requirement for a pipeline to do its job. A team can add the key later, and the gate makes sure the wording improves without the facts getting worse.

### 14. Measuring the report agent

As with the analyst on Tuesday, it's worth knowing whether the agent earns its place. Two cheap measures:

- **Fallback rate:** how often the gate rejected the agent's report and the plain report was used instead. A rising rate means the instructions or the input need attention.
- **Reader preference:** once a sprint, show the team one agent report and the plain report for the same run, unlabelled, and ask which helped them decide faster.

If the agent's reports are rejected often, or nobody prefers them, the plain report is enough, and the call can be saved. If they're accepted and preferred, the agent is doing what it's for: making facts easier to read without changing them.

### 15. Common mistakes and how to spot them

- **Giving the agent raw logs.** Symptom: miscounted or invented numbers. Fix: code computes the facts; the agent explains them.
- **Trusting fluent reports.** Symptom: confident summaries that disagree with the JUnit files. Fix: check every number and name.
- **Blocking the pipeline on a bad report.** Symptom: merges held up by wording. Fix: fall back to a plain report.
- **Loosening the gate until a report passes.** Symptom: rules that catch nothing. Fix: change the instructions or the facts, not the checks.
- **No label on the report.** Symptom: readers can't tell agent text from code text. Fix: always say who wrote it.
- **Checking numbers but not what they describe.** Symptom: "5 failed" accepted because 5 is in the results. Fix: compare statements, or let the report reuse fixed phrases built from the facts.
- **Relying on a banned-phrase list.** Symptom: "ready to ship" blocked, "good to go" accepted. Fix: instructions, a person reading, and the verdict always from code.

## Practice Exercises

All exercises use your `08-pipeline-resilience-and-results` folder after Topic 3. Run `python consolidate.py` first so `reports/summary.json` exists. Turn bug modes and practice mode off afterwards. Back up any file you change and restore it afterwards.

**Exercise 1: Gate by hand (easy, ✍️).** After the `no_discount` run (NO-GO; US-311 WAITING_FOR_PO; API 5 run, 2 failed: `test_api[TC-205-01]`, `test_api[TC-205-05]`), which rules does each report break? (a) "NO-GO: 2 of 5 API tests failed: test_api[TC-205-01] and test_api[TC-205-05]. US-311 is waiting." (b) "NO-GO: 40% of the API tests failed. US-311 is waiting." (c) "The run is NO-GO: test_api[TC-205-01] and test_api[TC-205-05] failed; US-311 waits." Check your answers by calling `check_summary` in a Python shell.

**Exercise 2: The stale report (easy).** Run `python report_agent.py` with `$env:AI_OFFLINE = "1"` after a normal run, then after a `no_discount` run (run `python consolidate.py` in between). Read the `(written by: ...)` line each time. Which rules caught the second one?

**Exercise 3: A fourth rule (medium).** Add RP4 to `check_summary`: the report must not contain "ready to ship", "excellent" or "100%". Check the practice reply again. Then write a good report that RP4 would **wrongly** reject. Is a phrase list worth it? Restore the file.

**Exercise 4: Claude writes it (medium, 🤖 Claude).** With Claude Code mode on, delete `replies/reporter/pipeline.txt` and run `python report_agent.py` after a `no_discount` run. Did Claude's report pass the gate? If it failed, which rule, and was the gate right? Read the report you got: is it something you'd send to a product owner?

**Exercise 5: Facts for a better report (harder, ✍️).** A product owner asks: "Which **acceptance criteria** do the failed tests cover?" That fact isn't in `summary.json`. Describe what you'd add to it, which code would add it, and how RP2 and RP3 would treat the new text. Why is adding facts better than letting the agent look it up?

**Exercise 6: Two more reports (easy).** Add two reports to `CASES`: one for the GO run that says "all 10 tests passed", and one for the NO-GO run that names both failed tests but starts with "No-go:" (lower case). Predict the gate's answer for each, then run it.

**Exercise 7: An RP4 (medium).** Write `check_promises(text)` in a lesson-only file: it returns a problem for any of `ready to ship`, `safe to release`, `no risk`. Run it on all nine reports. Which does it catch? Write one sentence the agent could use instead that it would miss.

**Exercise 8: Statements, not numbers (harder).** Write `check_counts(results, text)` that requires the exact phrases `UI tests: N run, M failed` and `API tests: N run, M failed`, built from the results. Which of the nine reports pass it? What does that tell you about how the agent's wording would have to change?

**Exercise 9: Fallback rate (✍️).** In a month of 40 pipelines, the plain report was used 12 times: 8 because there was no API key in branch pipelines, and 4 because the gate rejected the agent's report. What is the real fallback rate for the agent, and what would you look at first?

## Knowledge Check

1. Which parts of the report come from code, and which from the agent?
2. What do RP1, RP2 and RP3 each check?
3. Why does a failed report fall back to `plain_report` instead of failing the pipeline?
4. Why is `team-report` both `when: always` and `allow_failure: true`?
5. Name two things a report can get wrong that the gate can't see.
6. How does the pipeline call Claude without anyone's login, and how is the key kept safe?
7. Why does "UI tests: 5 run, 5 failed" pass RP2 on the GO run?
8. Why does "10 tests ran" fail RP2 although it's true?
9. Which three wrong reports pass the gate, and why can't RP1–RP3 see them?
10. Why did the pipeline's `team-report` job write the plain report?
11. What are two ways to measure whether the report agent is worth its call?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Every fact (verdict, counts, states, failed tests) comes from `summary.json`, made by code; the agent only chooses the words.
2. RP1: it starts with the verdict and a colon. RP2: every number in it is in the results. RP3: it names every story that isn't DONE and every failed test.
3. The report isn't the test result; the verdict is still valid, so a correct plain report is enough, and the wording must never block or hide a release.
4. `when: always` so the report runs after a NO-GO too; `allow_failure: true` so a report problem never blocks the pipeline.
5. Any two: tone such as "ready to ship"; numbers written as words; a guessed cause without numbers or IDs; a misleading emphasis.
6. With `ANTHROPIC_API_KEY` as a masked, protected GitLab CI/CD variable; `ai.py`'s API mode sends the prompt to Claude.
7. RP2 only checks that each number appears somewhere in the results, and 5 does (the number of tests run). It doesn't check what the number describes.
8. 10 isn't in the results: it's a total the agent worked out (5 + 5). Rule REP2 forbids new totals, so only numbers from the results are allowed.
9. "Ready to ship" (no number or name), "5 failed" (a real number in the wrong place) and the guessed cause (no number). RP1–RP3 check the verdict, numbers and names, not meaning.
10. The job turns offline mode off, and there was no Claude Code login or API key, so there was no agent reply; `report_agent.py` used its fallback and labelled it.
11. The fallback rate (how often the gate rejected the agent's report) and reader preference (which report people find more useful).

</details>

## Glossary

| Term | Meaning |
|---|---|
| **ReportWriter** | The agent that turns `summary.json` into a short report (rules REP1–REP4) |
| **Report gate** | `check_summary`: code checks RP1–RP3 on the agent's report |
| **Fallback** | `plain_report`, used when the agent's report can't be trusted |
| **Stale report** | A saved reply about an earlier run |
| **API mode** | `ai.py` calls Claude with an API key |
| **Masked / protected variable** | A GitLab CI/CD variable hidden in logs, and given only to protected branches |
| **Fallback rate** | How often the plain report replaced the agent's, because the gate rejected it |
| **Statement check** | Comparing whole phrases built from the facts, not just the numbers in them |
| **Banned-phrase list** | A list of forbidden words; easy to add, easy for an agent to get around |

## Summary

- An agent writes the report people read; **code supplies every fact** and **checks every fact** (RP1–RP3).
- A report that fails the gate is **replaced by a plain one**, never published and never allowed to block.
- `summary.txt` always says **who wrote it**.
- The gate checks **verdict, numbers and names**; tone and guessed causes still need a person.
- With an **API key** in a masked, protected variable, the pipeline calls Claude itself, through the same gates.
- The report gate caught five of the eight wrong reports; a **real number in the wrong place**, a promise and a guessed cause still pass.
- In CI without a key, every report is the **plain** one; measure the agent's **fallback rate** before relying on it.

## Additional Resources

- [GitLab: CI/CD variables](https://docs.gitlab.com/ci/variables/): masked and protected variables.
- [Anthropic: API documentation](https://docs.claude.com/en/api/overview): API keys and the Messages API.
