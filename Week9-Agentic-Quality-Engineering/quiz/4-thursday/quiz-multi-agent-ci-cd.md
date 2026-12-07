# Weekly Knowledge Check: [Week9-Agentic-Quality-Engineering] — Thursday: Multi-Agent CI/CD

**Covers:** Integrating agents into CI/CD · Executing agent chains on code changes · Automated Playwright execution · Pipeline error handling · Consolidated validation results · Agent-generated reporting

**Questions:** 50 · **Formats:** Multiple Choice, True/False, Code Prediction, Fill-in-the-Blank

---

## Part 1: Multiple Choice

### 1. What is the **only** thing that decides whether a CI job passes or fails?
- [ ] A) What the job prints to the log
- [ ] B) Its exit code: zero means passed, anything else means failed
- [ ] C) Whether it produces a JUnit report
- [ ] D) How long it runs

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Its exit code: zero means passed, anything else means failed

**Explanation:** In CI nobody is watching, so every check you did by eye must become code with an exit code.
- **Why others are wrong:**
  - A) A job can print "FAILED" and still exit 0, and show green.
  - C) "The exit code decides, the report explains."
  - D) Duration matters only when a timeout fires.
</details>

---

### 2. Why does `pipeline.py` need the wrapper `run_chain_ci.py` before it can be a CI job?
- [ ] A) It can't read stories in CI
- [ ] B) It prints FAILED or ERROR rows but always exits 0, so the job would show green
- [ ] C) It needs an API key
- [ ] D) It only runs on Windows

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) It prints FAILED or ERROR rows but always exits 0, so the job would show green

**Explanation:** The wrapper turns the chain's worst state into a non-zero exit code. Scripts must fail loudly.
- **Why others are wrong:**
  - A) It reads stories fine.
  - C) Replay mode needs no API key.
  - D) Platform isn't the issue.
</details>

---

### 3. What is **replay mode**, and why is it the default in CI?
- [ ] A) Live model calls on every push, for fresh results
- [ ] B) Running the chain with saved, reviewed replies: deterministic, free, and needs no API key
- [ ] C) Re-running the last failed job
- [ ] D) Playing back a video of the UI tests

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Running the chain with saved, reviewed replies: deterministic, free, and needs no API key

**Explanation:** A failing replay job always means something changed in the code, not that the model answered differently.
- **Why others are wrong:**
  - A) That is generate mode, which is scheduled or manual.
  - C) That is a retry.
  - D) Videos are failure evidence, not a mode.
</details>

---

### 4. In `ci/v1.yml`, why is `gate-plans` in an **earlier stage** than `api-tests`?
- [ ] A) It is slower
- [ ] B) So a plan is checked before it's executed; if the gate blocks, `api-tests` is skipped
- [ ] C) Because stages run alphabetically
- [ ] D) So both run in parallel

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) So a plan is checked before it's executed; if the gate blocks, `api-tests` is skipped

**Explanation:** The pipeline validates before it acts: a wrong plan never produces misleading results.
- **Why others are wrong:**
  - A) Gates are fast; cost ordering puts cheap jobs first.
  - C) Stages run in the order you list them.
  - D) Separate stages run in sequence, not in parallel.
</details>

---

### 5. Which is a correct rule for running agents with **live models** in a pipeline?
- [ ] A) Run on every push so results are fresh
- [ ] B) Let the agent merge its own output when gates pass
- [ ] C) Run on a schedule or by hand, and treat the output as a proposal for human review
- [ ] D) Put the API key in the YAML so every job can use it

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Run on a schedule or by hand, and treat the output as a proposal for human review

**Explanation:** Also keep the key in a masked, protected CI/CD variable, cap the number of calls, set a timeout, and never let it merge its own output.
- **Why others are wrong:**
  - A) Live calls on every push cost money and aren't repeatable.
  - B) Agents never merge their own output.
  - D) Secrets never go in the YAML.
</details>

---

### 6. Why does this pipeline keep artifacts with `when: always`?
- [ ] A) To save storage
- [ ] B) Evidence is most needed when a job fails; otherwise a failing job's reports would be thrown away
- [ ] C) GitLab requires it
- [ ] D) So artifacts are kept only on success

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Evidence is most needed when a job fails; otherwise a failing job's reports would be thrown away

**Explanation:** Without `when: always`, the run folder, reports and questions vanish with the job's environment.
- **Why others are wrong:**
  - A) It keeps more, not less.
  - C) It is a choice, not a requirement.
  - D) That is the opposite of `always`.
</details>

---

### 7. A tester changes the designer's prompt template and the **replay-mode** pipeline stays green. What does that show?
- [ ] A) The new prompt works
- [ ] B) Only that nothing existing broke; replay uses saved replies from the old prompt, so a generate-mode run plus review is needed
- [ ] C) The pipeline is broken
- [ ] D) Prompts don't affect agents

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Only that nothing existing broke; replay uses saved replies from the old prompt, so a generate-mode run plus review is needed

**Explanation:** New replies must go through the gates and a human review before they're committed as saved replies.
- **Why others are wrong:**
  - A) The new prompt hasn't been tried yet.
  - C) Green is correct for replay.
  - D) Prompts are exactly what drive live replies.
</details>

---

### 8. At what **two levels** can a code change narrow the pipeline?
- [ ] A) Branches and tags
- [ ] B) Jobs (GitLab's `rules: changes`) and items inside a job (which stories the chain runs)
- [ ] C) Runners and images
- [ ] D) Stages and artifacts

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Jobs (GitLab's `rules: changes`) and items inside a job (which stories the chain runs)

**Explanation:** `select_scope.py` decides the story level from `git diff --name-only`.
- **Why others are wrong:**
  - A) Branches decide *when* pipelines run, not what's in scope.
  - C) Runners and images are infrastructure.
  - D) Stages order jobs; they don't narrow scope.
</details>

---

### 9. In a **merge request** pipeline, what does GitLab compare `rules: changes` against?
- [ ] A) The previous commit on the branch
- [ ] B) The merge request's target branch
- [ ] C) The first commit in the repository
- [ ] D) Nothing; it always runs

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The merge request's target branch

**Explanation:** Branch pipelines without a merge request compare with the previous commit. With no push event or a new branch, `rules: changes` is always true.
- **Why others are wrong:**
  - A) That is for branch pipelines.
  - C) Not used.
  - D) It narrows when there is something to compare with.
</details>

---

### 10. What does `select_scope.py` do when `CI_COMMIT_BEFORE_SHA` is **all zeros**?
- [ ] A) Selects no stories
- [ ] B) Treats the change list as unknown and selects every story and job
- [ ] C) Fails the pipeline
- [ ] D) Selects only US-205

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Treats the change list as unknown and selects every story and job

**Explanation:** With no previous commit to compare with, it can't know what changed, and running too little is the dangerous mistake. "Unknown means everything."
- **Why others are wrong:**
  - A) That is the dangerous mistake.
  - C) There's no error; just no comparison.
  - D) There is no reason to single out one story.
</details>

---

### 11. Why does a change to `prompts.py` select **every** story?
- [ ] A) It is the largest file
- [ ] B) It is a shared file: every story's prompt is built by it, so any story's results could change
- [ ] C) It contains every story's data
- [ ] D) It is listed in `.gitignore`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) It is a shared file: every story's prompt is built by it, so any story's results could change

**Explanation:** When a shared file changes, the selector widens to all stories. A US-312 change ran one story; a prompt change ran all four.
- **Why others are wrong:**
  - A) Size isn't the rule.
  - C) Stories live in `stories/`.
  - D) Ignored files aren't committed.
</details>

---

### 12. Which is **worse**: running too much or running too little?
- [ ] A) Running too much, because it costs time
- [ ] B) Running too little, because a broken change can merge with a green pipeline and nobody sees it
- [ ] C) They are equally bad
- [ ] D) Neither matters if the full suite runs weekly

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Running too little, because a broken change can merge with a green pipeline and nobody sees it

**Explanation:** Running too much wastes *visible* time; running too little hides failures. Widen when unsure, and run everything on main and on a schedule.
- **Why others are wrong:**
  - A) Wasted time is visible and fixable.
  - C) Hidden failures cost far more.
  - D) A week of hidden failures is still dangerous.
</details>

---

### 13. Why does `run_chain_ci.py` **copy** the stories in scope into a folder rather than just filtering a list?
- [ ] A) Copying is faster
- [ ] B) So the chain and `validate_run` see the same stories; otherwise V1 would report "missing" results for stories correctly left out
- [ ] C) To create a backup
- [ ] D) Because Git requires it

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) So the chain and `validate_run` see the same stories; otherwise V1 would report "missing" results for stories correctly left out

**Explanation:** `run_all` gained an optional `stories_dir`, so both sides agree on the scope.
- **Why others are wrong:**
  - A) Speed isn't the reason.
  - C) It isn't a backup.
  - D) Git doesn't care.
</details>

---

### 14. A **model upgrade** in generate mode is described as what kind of change?
- [ ] A) A change Git can see in `prompts.py`
- [ ] B) A shared change that Git can't see
- [ ] C) A change limited to one story
- [ ] D) A change to the UI only

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) A shared change that Git can't see

**Explanation:** It can affect every story, yet no file in the diff changes, so file-based scope can't detect it.
- **Why others are wrong:**
  - A) No tracked file changes.
  - C) It affects every agent call.
  - D) It affects agent replies, not the UI.
</details>

---

### 15. Why does the `ui-tests` job use a **different image** from the other jobs?
- [ ] A) It needs a newer Python
- [ ] B) Browsers need system libraries and browser builds that a plain Python image doesn't have
- [ ] C) To run faster
- [ ] D) Because GitLab forbids Playwright in Python images

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Browsers need system libraries and browser builds that a plain Python image doesn't have

**Explanation:** Playwright's image provides them; jobs without browsers keep the smaller image.
- **Why others are wrong:**
  - A) The Python version isn't the reason.
  - C) A bigger image isn't faster.
  - D) There's no such rule.
</details>

---

### 16. Why must the `playwright` Python package be **pinned** to the image's version?
- [ ] A) To get the newest features
- [ ] B) The image's browsers are built for one Playwright version; a different package version might not launch them
- [ ] C) Pinning makes installs optional
- [ ] D) GitLab rejects unpinned packages

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The image's browsers are built for one Playwright version; a different package version might not launch them

**Explanation:** Otherwise tests fail for reasons unrelated to the code.
- **Why others are wrong:**
  - A) Pinning prevents automatic upgrades.
  - C) The package is still installed.
  - D) No such rule exists.
</details>

---

### 17. In a JUnit report, what is the difference between a **failure** and an **error**?
- [ ] A) They are the same
- [ ] B) A failure is an assertion that didn't hold; an error is a test that couldn't run properly, such as a crashed fixture
- [ ] C) A failure is a timeout; an error is an assertion
- [ ] D) Errors only appear in API tests

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) A failure is an assertion that didn't hold; an error is a test that couldn't run properly, such as a crashed fixture

**Explanation:** The distinction tells you whether the product or the test setup is the problem.
- **Why others are wrong:**
  - A) They point at different causes.
  - C) This reverses the meanings.
  - D) Any test can error.
</details>

---

### 18. Why did **failing** UI tests take about 5.6 s each while passing ones took about 0.5 s?
- [ ] A) The browser crashed
- [ ] B) `expect(...).to_have_text` returns as soon as the text matches, but on a mismatch keeps checking until its 5-second timeout runs out
- [ ] C) Failing tests retry three times
- [ ] D) Screenshots take five seconds

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `expect(...).to_have_text` returns as soon as the text matches, but on a mismatch keeps checking until its 5-second timeout runs out

**Explanation:** That is auto-waiting at work: fast when right, waits the full timeout when wrong.
- **Why others are wrong:**
  - A) The tests ran and reported assertion failures.
  - C) pytest didn't rerun them.
  - D) Screenshots are quick; the wait is the assertion.
</details>

---

### 19. What does `check_generated.py` protect against?
- [ ] A) Slow tests
- [ ] B) Generated test files that someone edited by hand, or that no longer match the design
- [ ] C) Missing browsers
- [ ] D) Flaky network calls

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Generated test files that someone edited by hand, or that no longer match the design

**Explanation:** It regenerates the file from the design and fails if anything differs. Change the design, never the output.
- **Why others are wrong:**
  - A) / C) / D) These are unrelated to whether a generated file matches its source.
</details>

---

### 20. Why keep traces and videos **only for failing** tests?
- [ ] A) They can't be recorded for passing tests
- [ ] B) They're large; keeping them for passing tests wastes storage and buries the failure evidence
- [ ] C) GitLab deletes them otherwise
- [ ] D) Passing tests have no screens

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) They're large; keeping them for passing tests wastes storage and buries the failure evidence

**Explanation:** Keep them inside `reports/`, with `when: always`.
- **Why others are wrong:**
  - A) They can be recorded for any test.
  - C) Retention is set by you.
  - D) Every test drives a page.
</details>

---

### 21. Why does `run_chain_ci.py` use **different** exit codes for ERROR, FAILED and WAITING_FOR_PO?
- [ ] A) To make logs colourful
- [ ] B) Each needs a different response: ERROR might be transient, FAILED won't change on retry, WAITING is a warning for the PO
- [ ] C) GitLab requires three codes
- [ ] D) So pytest can read them

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Each needs a different response: ERROR might be transient, FAILED won't change on retry, WAITING is a warning for the PO

**Explanation:** ERROR = 2, FAILED = 1, WAITING_FOR_PO = 3. The worst state wins.
- **Why others are wrong:**
  - A) Colours aren't the point.
  - C) GitLab only cares about zero vs non-zero by default.
  - D) pytest has its own codes.
</details>

---

### 22. What does pytest's **exit code 5** mean, and how should CI treat it?
- [ ] A) All tests passed; pass the job
- [ ] B) No tests were collected; fail the job, because a job that tested nothing hasn't passed
- [ ] C) Interrupted by the user; ignore it
- [ ] D) Internal pytest error; retry

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) No tests were collected; fail the job, because a job that tested nothing hasn't passed

**Explanation:** Treating it as a pass would hide a renamed file or a filter that matches nothing. Exit 4 (bad command) must also fail.
- **Why others are wrong:**
  - A) All passed is exit 0.
  - C) / D) Neither is code 5.
</details>

---

### 23. What is the difference between `allow_failure: true` and `allow_failure: exit_codes: [3]`?
- [ ] A) None
- [ ] B) The first allows any failure; the second allows only exit code 3 (waiting for PO) and every other code still fails
- [ ] C) The second retries code 3
- [ ] D) The first only allows code 0

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The first allows any failure; the second allows only exit code 3 (waiting for PO) and every other code still fails

**Explanation:** The plain form turns real failures into warnings too. The exit-code form makes WAITING an orange warning only.
- **Why others are wrong:**
  - A) They differ sharply.
  - C) Retrying is `retry`, not `allow_failure`.
  - D) Code 0 is always success.
</details>

---

### 24. Why is the `agent-chain` job retried **only** for exit code 2?
- [ ] A) Code 2 is the most common
- [ ] B) Exit 2 means a step couldn't answer, which might be transient; other failures would repeat on retry
- [ ] C) GitLab only supports retrying one code
- [ ] D) Code 2 means waiting for PO

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Exit 2 means a step couldn't answer, which might be transient; other failures would repeat on retry

**Explanation:** Retrying rule-breaking answers wastes time and makes red jobs look random. The practice pipeline recovered from a timeout on retry.
- **Why others are wrong:**
  - A) Frequency isn't the reason.
  - C) `retry: exit_codes` accepts a list.
  - D) Waiting is code 3.
</details>

---

### 25. In the practice run, why was `notify-on-failure` **skipped**?
- [ ] A) It had a syntax error
- [ ] B) The job's final exit code (3) was allowed, so GitLab counted it as successful and `when: on_failure` jobs didn't start
- [ ] C) Notifications are disabled in CI
- [ ] D) The job timed out

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The job's final exit code (3) was allowed, so GitLab counted it as successful and `when: on_failure` jobs didn't start

**Explanation:** An allowed failure is a warning, not a failure, as far as `when` is concerned.
- **Why others are wrong:**
  - A) / C) / D) None of these happened; the skip followed from `allow_failure`.
</details>

---

### 26. Why should each **inner** timeout be shorter than the one above it?
- [ ] A) To make jobs finish faster overall
- [ ] B) So the most specific timeout fires first, with the most useful message (which request, which step)
- [ ] C) GitLab rejects equal timeouts
- [ ] D) Outer timeouts are never used

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) So the most specific timeout fires first, with the most useful message (which request, which step)

**Explanation:** Otherwise you get a generic "job timed out" that explains nothing.
- **Why others are wrong:**
  - A) Total time is set by the outermost limit.
  - C) No such rule.
  - D) They are the safety net.
</details>

---

### 27. What are the three verdict levels of the quality gate?
- [ ] A) GREEN, AMBER, RED
- [ ] B) PASS, WARN, FAIL
- [ ] C) DONE, WAITING, ERROR
- [ ] D) OK, SKIPPED, BROKEN

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) PASS, WARN, FAIL

**Explanation:** PASS: review as usual. WARN: nothing failed, but someone must look. FAIL: something failed, blocked or didn't report; don't merge.
- **Why others are wrong:**
  - A) Colours, not verdicts.
  - C) These are chain states.
  - D) Not the gate's levels.
</details>

---

### 28. What is the difference between a **skipped** job and a **missing** report?
- [ ] A) None
- [ ] B) Skipped: not needed because the change couldn't affect it, absent by design; missing: should have run but left no report, so there's no evidence it passed
- [ ] C) Skipped means crashed
- [ ] D) Missing means the job wasn't in scope

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Skipped: not needed because the change couldn't affect it, absent by design; missing: should have run but left no report, so there's no evidence it passed

**Explanation:** The saved scope (`reports/scope.json`) is what tells the two apart. A missing report fails the run (QG1).
- **Why others are wrong:**
  - A) Confusing them hides crashes.
  - C) / D) These swap the meanings.
</details>

---

### 29. In the clean run, the pipeline was **green** but the verdict was **WARN**. Why?
- [ ] A) A test was flaky
- [ ] B) US-311 is waiting for the product owner: nothing failed, but a person must act (QG4)
- [ ] C) A report was missing
- [ ] D) The plan was blocked

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) US-311 is waiting for the product owner: nothing failed, but a person must act (QG4)

**Explanation:** "Waiting warns."
- **Why others are wrong:**
  - A) Retries would be QG5.
  - C) A missing report is FAIL (QG1).
  - D) A blocked plan is FAIL (QG3).
</details>

---

### 30. Under `flaky_500`, the API tests passed. How did the consolidated verdict still catch the problem?
- [ ] A) The UI tests failed
- [ ] B) The contract tests (which don't retry) failed (QG2), and QG5 reported that five API requests needed a retry
- [ ] C) The schema check failed
- [ ] D) It didn't catch it

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The contract tests (which don't retry) failed (QG2), and QG5 reported that five API requests needed a retry

**Explanation:** Together they show the API fails the first request after every start. Every source counts.
- **Why others are wrong:**
  - A) The UI isn't affected by the API mock.
  - C) The retried responses were well-formed.
  - D) The verdict was FAIL.
</details>

---

### 31. Which of these is **not** one of the four typical ways an agent-written summary goes wrong?
- [ ] A) Invented numbers
- [ ] B) Invented causes
- [ ] C) False reassurance
- [ ] D) Using too many headings

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) Using too many headings

**Explanation:** The four are invented numbers, invented causes, omissions, and false reassurance. Formatting isn't one of them.
- **Why others are wrong:**
  - A), B), C) These are three of the four.
</details>

---

### 32. Why does **code** compute `total_tests` instead of letting the agent add up the suites?
- [ ] A) The agent can't read numbers
- [ ] B) Counting and arithmetic are where models make mistakes; code computes it exactly and RP1 checks the agent copied it
- [ ] C) To save tokens
- [ ] D) Because JUnit doesn't report counts

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Counting and arithmetic are where models make mistakes; code computes it exactly and RP1 checks the agent copied it

**Explanation:** Code collects and counts; the agent writes; code checks what it wrote.
- **Why others are wrong:**
  - A) It reads them; it may add them wrongly.
  - C) Accuracy is the reason.
  - D) JUnit does report counts; code reads them.
</details>

---

### 33. The bad summary said "40 checks ran". Which rule caught it, and what was the truth?
- [ ] A) RP2; 40 was correct
- [ ] B) RP1: 40 isn't in the facts. The run had 47 tests (39 unit, 6 UI, 2 contract) plus 6 API requests
- [ ] C) RP3; there were 53 tests
- [ ] D) It wasn't caught

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) RP1: 40 isn't in the facts. The run had 47 tests (39 unit, 6 UI, 2 contract) plus 6 API requests

**Explanation:** RP1 checks every number in the summary against the facts. The bad reply failed seven checks in total.
- **Why others are wrong:**
  - A) RP2 checks IDs, and 40 was wrong.
  - C) Neither the rule nor the count is right.
  - D) It was caught.
</details>

---

### 34. When the summary fails its checks, what happens?
- [ ] A) The pipeline fails and blocks the merge
- [ ] B) The bad summary is published with a warning
- [ ] C) A code-written fallback summary replaces it; the pipeline isn't blocked
- [ ] D) The agent is asked again until it passes

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) A code-written fallback summary replaces it; the pipeline isn't blocked

**Explanation:** "Fall back, don't block." The summary isn't the test result; the run's results are still valid. Publishing the bad summary would be worse.
- **Why others are wrong:**
  - A) Blocking a merge over wording would be wrong.
  - B) It is never published.
  - D) Looping re-asks adds cost and hides quality problems.
</details>

---

## Part 2: True / False

### 35. True or False: A JUnit report full of failures is what fails the GitLab job.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** The job's exit code decides its status: pytest exits 1 when tests fail. The report explains the result.
</details>

---

### 36. True or False: `ci_local.py` reproduces GitLab exactly, including containers and a fresh clone per job.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** It runs no containers, uses no runners, makes no fresh clone and skips `pip install` lines. It only practises the pipeline's logic locally.
</details>

---

### 37. True or False: Jobs should be ordered by cost so common mistakes are reported in seconds.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** Fast feedback: cheap gates first, expensive browser tests later.
</details>

---

### 38. True or False: A green scoped pipeline for a US-312 change means everything in the project is fine.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** It only checked what the change touched. US-311, the API, contracts and UI weren't in scope. Full runs on main and on a schedule give the complete picture.
</details>

---

### 39. True or False: The scope (which jobs and stories ran) should be saved as an artifact.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** People can see what was checked, and the report stage can tell a skipped job's absent report from a crashed job's missing one.
</details>

---

### 40. True or False: A missing report should be treated as a pass if every other report passed.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** What isn't known can't pass. The job may have crashed before running any tests.
</details>

---

### 41. True or False: The subtle summary's diagnosis ("off by one") was correct, so it should have been accepted.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** It added a number ($50.00) and a cause not in the facts, which REP1 forbids. A correct guess today is the same habit as a confident wrong one tomorrow.
</details>

---

### 42. True or False: The report stage should use the default `when: on_success`.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** It should be `when: always`. A report is most needed when something failed; `on_success` skips it exactly then.
</details>

---

## Part 3: Code Prediction

### 43. A shell step in CI is written like this. `pytest` fails with exit code 1. What is the step's exit code, without `set -o pipefail`?
```bash
pytest -q tests/ | tee reports/pytest.log
```
- [ ] A) 1
- [ ] B) 0
- [ ] C) 5
- [ ] D) 2

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 0

**Explanation:** Without `pipefail`, a pipe's exit code is that of its last command, `tee`, which almost always succeeds. `set -o pipefail` makes the pipe fail if any command fails.
- **Why others are wrong:**
  - A) That is what you'd get *with* `pipefail`.
  - C) 5 is pytest's "no tests collected".
  - D) Nothing returns 2 here.
</details>

---

### 44. The chain's rows are DONE, WAITING_FOR_PO, FAILED, DONE. With "worst state wins" (ERROR 2, FAILED 1, WAITING 3), what does `run_chain_ci.py` exit with?
- [ ] A) 0
- [ ] B) 1
- [ ] C) 3
- [ ] D) 2

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 1

**Explanation:** FAILED is worse than WAITING, so the worst state is FAILED → exit 1. WAITING alone would give 3.
- **Why others are wrong:**
  - A) 0 only if every story is DONE.
  - C) WAITING is outranked by FAILED.
  - D) There is no ERROR row.
</details>

---

### 45. Given this GitLab config, the `agent-chain` job exits with **1**. What happens?
```yaml
agent-chain:
  retry:
    max: 1
    exit_codes: [2]
  allow_failure:
    exit_codes: [3]
```
- [ ] A) It is retried once
- [ ] B) It becomes an orange warning
- [ ] C) It fails, with no retry and no warning
- [ ] D) It passes

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) It fails, with no retry and no warning

**Explanation:** Exit 1 (FAILED) is neither retryable (only 2) nor allowed (only 3). A rule-breaking answer would repeat on retry.
- **Why others are wrong:**
  - A) Only exit 2 is retried.
  - B) Only exit 3 is a warning.
  - D) Non-zero, not allowed, means failed.
</details>

---

### 46. The quality gate's QG5 warns on "repeated retries". Tests are written for `api_retried=1` and `api_retried=2`. What verdicts do they expect?
- [ ] A) WARN, WARN
- [ ] B) PASS, WARN
- [ ] C) PASS, PASS
- [ ] D) WARN, FAIL

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) PASS, WARN

**Explanation:** One retry stays PASS; two become WARN. Testing both sides pins the threshold so it can't change without a test failing.
- **Why others are wrong:**
  - A) One retry is tolerated.
  - C) Two retries must warn.
  - D) Retries warn; they don't fail.
</details>

---

## Part 4: Fill-in-the-Blank

### 47. To make a shell pipe fail when any command in it fails, add `set -o _____`.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `pipefail`

**Explanation:** Without it, `command | tee file` reports `tee`'s success. `|| true` hides failures on purpose and should be rare.
</details>

---

### 48. pytest writes results that GitLab shows on the merge request when run with the `--_____` option.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `junitxml`

**Explanation:** `--junitxml=reports/ui.xml` writes a JUnit XML report. ID-based names like `test_tc_205_02` matter because GitLab uses only the first of any duplicated names.
</details>

---

### 49. To read a JUnit report with code, the lesson uses Python's `xml.etree._____` module.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `ElementTree`

**Explanation:** Read reports with code, and keep the traceability table beside them so each result maps to a test case and AC.
</details>

---

### 50. Before RP1 looks for numbers in a summary, story and request _____ (like US-205 or RQ-205-02) are removed, so their digits aren't treated as numeric claims.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** IDs

**Explanation:** IDs are checked separately by RP2.
</details>
