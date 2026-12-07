# Weekly Knowledge Check: [Week9-Agentic-Quality-Engineering] — Monday: Agent Chaining

**Covers:** Requirement/data ingestion · Sequential agent chains · Conditional agent chains · Passing structured output between agents · Error handling · Retry strategies · Agent pipeline validation

**Questions:** 50 · **Formats:** Multiple Choice, True/False, Code Prediction, Fill-in-the-Blank

---

## Part 1: Multiple Choice

### 1. What is a sequential agent chain?
- [ ] A) A set of agents that all run at the same time on the same input
- [ ] B) A fixed series of steps, always in the same order, where each step's output is the next step's input
- [ ] C) A single large prompt that asks one agent to do every job
- [ ] D) A chain where a router picks the next step based on the previous output

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) A fixed series of steps, always in the same order, where each step's output is the next step's input

**Explanation:** A sequential chain runs fixed steps in order; some steps are agents and some are plain code such as ingestion and checks.
- **Why others are wrong:**
  - A) Running agents in parallel isn't chaining; nothing is handed from one step to the next.
  - C) One big prompt is the alternative that the lesson argues *against*.
  - D) Picking the next step based on output describes a *conditional* chain.
</details>

---

### 2. In Anthropic's *Building effective agents*, what is the name for a programmatic check on an intermediate step?
- [ ] A) A router
- [ ] B) A gate
- [ ] C) An orchestrator
- [ ] D) A stand-in

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) A gate

**Explanation:** The guide calls these checks **gates**. `check_reply.py` and `check_priorities.py` are the gates in this chain.
- **Why others are wrong:**
  - A) A router *chooses the next step*; it doesn't check the output.
  - C) The orchestrator is the code that runs the steps in order (`run_chain`).
  - D) A stand-in is a test double for the AI call.
</details>

---

### 3. Which is **not** one of the four reasons given for splitting work across agents instead of using one big prompt?
- [ ] A) Each agent has one focused job with short instructions
- [ ] B) Each step's output can be checked on its own
- [ ] C) It always reduces the number of AI calls
- [ ] D) Debugging is easier because you can find the first step that went wrong

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) It always reduces the number of AI calls

**Explanation:** Chaining *increases* calls (stories × agents) and time; that is the stated cost. The four benefits are one job per agent, checkable steps, reuse and easier debugging.
- **Why others are wrong:**
  - A) One job per agent is benefit 1.
  - B) Checkable steps is benefit 2.
  - D) Easier debugging is benefit 4.
</details>

---

### 4. TestPrioritiser's rule P4 says `high` means…
- [ ] A) A main path
- [ ] B) Cosmetic or rare
- [ ] C) Money, security or a boundary
- [ ] D) Anything the product owner flagged

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Money, security or a boundary

**Explanation:** P4 defines high = money, security or a boundary; medium = a main path; low = cosmetic or rare.
- **Why others are wrong:**
  - A) A main path is `medium`.
  - B) Cosmetic or rare is `low`.
  - D) The PO isn't part of the priority rules at all.
</details>

---

### 5. Why does `stand_in.py` take the **last** `US-` id it finds in the prompt?
- [ ] A) Because regular expressions always return matches in reverse order
- [ ] B) Because the designer's prompt includes `examples.txt`, which mentions other stories, and the real story always comes last
- [ ] C) Because story ids are sorted in descending order in the prompt
- [ ] D) Because the first id is always the prioritiser's id

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Because the designer's prompt includes `examples.txt`, which mentions other stories, and the real story always comes last

**Explanation:** `examples.txt` mentions US-150 and US-160. Taking the first match would return the wrong saved reply, which is a test-double bug a reviewer should spot.
- **Why others are wrong:**
  - A) `re.findall` returns matches in the order they appear.
  - C) Nothing sorts the ids; the prompt is instructions, then examples, then the story.
  - D) There is no "prioritiser id"; ids are story ids.
</details>

---

### 6. What changes in `chain.py` when the stand-in is replaced by a real API call?
- [ ] A) Every call to `call_agent` needs a new argument for the API key
- [ ] B) The gates must be rewritten
- [ ] C) Nothing; only `call_agent` changes, because the chain depends on its signature
- [ ] D) The chain must switch from sequential to conditional

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Nothing; only `call_agent` changes, because the chain depends on its signature

**Explanation:** `call_agent(agent, prompt)` returns text, exactly as a real API wrapper would, so code that *uses* it is unchanged.
- **Why others are wrong:**
  - A) API keys are handled as secrets and configuration, never passed through chain code.
  - B) The gates check reply text, which looks the same from a real call.
  - D) Sequential vs conditional is a design choice, not something the call type forces.
</details>

---

### 7. `chain.py` reported US-311 as PASS with 0 test cases. What was the real state of US-311?
- [ ] A) DONE
- [ ] B) FAILED, because the designer invented an AC
- [ ] C) Waiting for the product owner, because the designer said `needs_clarification`
- [ ] D) ERROR, because the designer timed out

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Waiting for the product owner, because the designer said `needs_clarification`

**Explanation:** The designer correctly asked how fast "fast" is. PASS only meant "no rule broke", not "work done", and the chain wasted a prioritiser call on an empty list.
- **Why others are wrong:**
  - A) No test cases were designed, so nothing was done.
  - B) The designer's reply passed its gate; nothing was invented.
  - D) No timeout happened in that run.
</details>

---

### 8. Which of these is the **first** of ingestion's five jobs?
- [ ] A) Normalise
- [ ] B) Validate
- [ ] C) Read the raw input correctly (format and encoding)
- [ ] D) Report

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Read the raw input correctly (format and encoding)

**Explanation:** The five jobs in order are read, normalise, validate, reject with a reason, and report.
- **Why others are wrong:**
  - A) Normalising is job 2; you can't normalise what you haven't read.
  - B) Validating is job 3.
  - D) Reporting is the last job.
</details>

---

### 9. According to the ingestion lesson, where do ingestion rules come from?
- [ ] A) From the CSV header row
- [ ] B) From the contract of the next step
- [ ] C) From whatever the tracker allows
- [ ] D) From the AI model's preferences

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) From the contract of the next step

**Explanation:** "The downstream contract defines the upstream checks." The `story_id` format, AC ids and whole-number `max_cases` exist because TestCaseDesigner's contract and `check_reply.py` rules R1–R4 depend on them.
- **Why others are wrong:**
  - A) The header names columns but doesn't say what values are valid.
  - C) Trackers allow messy data; that's why ingestion exists.
  - D) Models don't define your contract; you do.
</details>

---

### 10. A CSV opens fine in Excel, but `row["story_id"]` raises `KeyError: 'story_id'`. What is the most likely cause?
- [ ] A) The file uses semicolons instead of commas
- [ ] B) A byte-order mark (BOM) at the start of the file makes the first header `'﻿story_id'`
- [ ] C) The `story_id` column is empty in every row
- [ ] D) `csv.DictReader` cannot read files with more than three columns

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) A byte-order mark (BOM) at the start of the file makes the first header `'﻿story_id'`

**Explanation:** Tools like Excel's "CSV UTF-8" add invisible BOM bytes. Opening the file with `encoding="utf-8-sig"` skips them.
- **Why others are wrong:**
  - A) Semicolons would give one big header like `story_id;title;...`, a different symptom.
  - C) Empty values still give the key; they don't remove it.
  - D) `DictReader` handles any number of columns.
</details>

---

### 11. US-311's only acceptance criterion is "Search results should appear fast." What should ingestion do with it?
- [ ] A) Reject it because it is vague
- [ ] B) Rewrite it to "within 2 seconds"
- [ ] C) Accept it; ingestion checks shape, and vagueness is the designer agent's job to flag
- [ ] D) Skip it quietly like a blank row

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Accept it; ingestion checks shape, and vagueness is the designer agent's job to flag

**Explanation:** US-311 has a valid id, one criterion and a numeric `max_cases`. Judging quality belongs to the designer (which asks a question for AC1) and, in the end, a person.
- **Why others are wrong:**
  - A) Rejecting it for quality is a listed common mistake.
  - B) Inventing "2 seconds" is guessing, which ingestion must never do.
  - D) Only rows with no text at all are skipped quietly.
</details>

---

### 12. In the sprint export, row 7 is a second US-205 with different text. What does the pipeline's policy do?
- [ ] A) Keeps the last copy silently
- [ ] B) Merges the two copies
- [ ] C) Keeps the first copy and rejects later copies with a reason
- [ ] D) Picks the copy with more acceptance criteria

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Keeps the first copy and rejects later copies with a reason

**Explanation:** Ingestion can't know which copy is right, so it keeps the first and reports the duplicate (`row 7 (US-205): duplicate story_id, row skipped`) for a person to resolve.
- **Why others are wrong:**
  - A) Silently keeping the last is called the *worst* choice, because the result depends on row order and nobody is told.
  - B) Merging would invent a story nobody wrote.
  - D) Choosing by AC count is a guess about intent.
</details>

---

### 13. What is a **known limit** of numbering acceptance criteria by position (AC1, AC2…)?
- [ ] A) It can't handle more than nine criteria
- [ ] B) If the PO reorders criteria in the tracker, AC ids swap and old traceability silently becomes wrong
- [ ] C) It makes `check_reply.py` rule R2 fail every time
- [ ] D) It only works with `csv.reader`, not `csv.DictReader`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) If the PO reorders criteria in the tracker, AC ids swap and old traceability silently becomes wrong

**Explanation:** "TC-205-03 covers AC2" can quietly point at a different criterion after a reorder. If the tracker gives criteria stable ids, ingest those instead.
- **Why others are wrong:**
  - A) `enumerate` numbers any count of lines.
  - C) R2 compares ids within one run, so it passes.
  - D) The numbering is independent of the reader type.
</details>

---

### 14. In a conditional chain, why does `route()` check `problems` **before** `status`?
- [ ] A) Because `status` is always `ok`
- [ ] B) Because until the gate passes, no field in the reply can be trusted, including `status`
- [ ] C) Because checking `problems` is faster
- [ ] D) Because Python evaluates `if` statements from the bottom up

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Because until the gate passes, no field in the reply can be trusted, including `status`

**Explanation:** "Check first, then decide." A broken reply with `needs_clarification` would otherwise send a question about an invented AC to the product owner.
- **Why others are wrong:**
  - A) `status` can be `needs_clarification` (US-311).
  - C) Speed isn't the reason; trust is.
  - D) Python evaluates top to bottom; the order is a design choice.
</details>

---

### 15. What are the three final states in `chain_v2.py`?
- [ ] A) PASS, FAIL, SKIP
- [ ] B) DONE, WAITING_FOR_PO, FAILED
- [ ] C) OK, BLOCKED, ERROR
- [ ] D) GREEN, AMBER, RED

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) DONE, WAITING_FOR_PO, FAILED

**Explanation:** DONE means nobody needs to act; WAITING_FOR_PO means the product owner must answer; FAILED means the agent's owners must look at its reply. (ERROR is added later by Error Handling.)
- **Why others are wrong:**
  - A) PASS/FAIL is the *sequential* chain's result, which hid what happened.
  - C) "BLOCKED" doesn't name who must act, and the lesson warns against that.
  - D) These are dashboard colours, not chain states.
</details>

---

### 16. Why is `if "unclear" in reply_text.lower():` a bad routing rule?
- [ ] A) `.lower()` is too slow
- [ ] B) It depends on free-text wording, which changes between runs and can mean the opposite ("it is not unclear")
- [ ] C) Python does not allow `in` on strings
- [ ] D) It only works for the prioritiser

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) It depends on free-text wording, which changes between runs and can mean the opposite ("it is not unclear")

**Explanation:** Always route on a field the contract defines, such as `status`, never on words that happen to appear in a reply.
- **Why others are wrong:**
  - A) Performance isn't the problem.
  - C) `"x" in some_string` is valid Python.
  - D) The rule could be used anywhere; it is fragile everywhere.
</details>

---

### 17. When is it reasonable to let an AI choose a route?
- [ ] A) Always, because AI is smarter than code
- [ ] B) Never
- [ ] C) When routing needs judgement on language, the classification can be done accurately, and the decision is structured and gated
- [ ] D) Only when the story has no `story_id`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) When routing needs judgement on language, the classification can be done accurately, and the decision is structured and gated

**Explanation:** Route on structure with code; use an AI only for judgement on language, with an allowed-values reply, a way out such as `"unclear"`, and a gate.
- **Why others are wrong:**
  - A) An AI router costs a call, can misroute, and needs a gate.
  - B) Anthropic's guide treats model classification as valid when it is accurate.
  - D) Stories without ids are rejected at ingestion.
</details>

---

### 18. In the handoff envelope, which field holds the agent's checked output?
- [ ] A) `run_id`
- [ ] B) `produced_by`
- [ ] C) `step`
- [ ] D) `payload`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) `payload`

**Explanation:** The envelope is the "shipping label" (`run_id`, `step`, `story_id`, `produced_by`) and the `payload` is the parcel's contents.
- **Why others are wrong:**
  - A) `run_id` identifies the run.
  - B) `produced_by` names the agent and version.
  - C) `step` names the pipeline step, e.g. `1-design`.
</details>

---

### 19. A saved handoff for US-312 has its `story_id` edited to `US-315`. `replay.py US-312` is run. Which check fires?
- [ ] A) E1: missing field
- [ ] B) E2: wrong step
- [ ] C) E3: wrong story
- [ ] D) P2: wrong number of priorities

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) E3: wrong story

**Explanation:** The run prints `['E3: expected US-312, got US-315']`, and the prioritiser is never called with the wrong story's data.
- **Why others are wrong:**
  - A) All envelope fields are still present.
  - B) The step is still `1-design`, which is what replay expects.
  - D) P2 is a payload rule; the door check stops it before the prioritiser runs.
</details>

---

### 20. Which of these is a **breaking** change to a handoff format?
- [ ] A) Adding a new `priority` field to each test case
- [ ] B) Renaming `ac_ids` to `acs`
- [ ] C) Adding an optional `notes` field
- [ ] D) Recording a new agent version in `produced_by`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Renaming `ac_ids` to `acs`

**Explanation:** Renaming, removing or changing a field's type breaks every reader, often quietly, because `.get()` returns `None`. The rename made R4 blame the designer's coverage instead of the rename.
- **Why others are wrong:**
  - A) Adding a field is additive; older readers ignore it.
  - C) Also additive.
  - D) Versioning `produced_by` is a recommended habit, not a format change.
</details>

---

### 21. What does OpenAI's Structured Outputs feature **not** replace?
- [ ] A) The need for a JSON Schema
- [ ] B) Your gates, which check cross-step rules like "every AC id must be one of this story's AC ids"
- [ ] C) The model
- [ ] D) The API key

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Your gates, which check cross-step rules like "every AC id must be one of this story's AC ids"

**Explanation:** A schema constrains shape, but rules that compare one output with another step's data (R2, P2) still need your gates. You must also handle refusals, incomplete responses and API errors.
- **Why others are wrong:**
  - A) Structured Outputs *uses* a schema you supply.
  - C) It is a feature of the model's API, not a replacement for it.
  - D) Keys are unrelated to output structure.
</details>

---

### 22. What is the difference between FAILED and ERROR in `chain_v4.py`?
- [ ] A) They mean the same thing
- [ ] B) FAILED means the agent replied but broke a rule; ERROR means the step couldn't produce a reply at all
- [ ] C) FAILED is for the designer; ERROR is for the prioritiser
- [ ] D) ERROR means a human must answer a question

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) FAILED means the agent replied but broke a rule; ERROR means the step couldn't produce a reply at all

**Explanation:** "Bad output is not an error." Gates report bad replies as FAILED; exceptions such as timeouts or missing files become ERROR. Mixing them sends people to the wrong place.
- **Why others are wrong:**
  - A) Treating them as the same is the mistake the lesson warns about.
  - C) Either agent can produce either state.
  - D) That's WAITING_FOR_PO.
</details>

---

### 23. Which exceptions does `run_step` turn into a `StepError`?
- [ ] A) Every exception (`except Exception`)
- [ ] B) `KeyError`, `TypeError` and `NameError`
- [ ] C) `TimeoutError`, `ConnectionError` and `FileNotFoundError`
- [ ] D) Only `json.JSONDecodeError`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `TimeoutError`, `ConnectionError` and `FileNotFoundError`

**Explanation:** These are the expected, external failures that should stop one story. Anything else is most likely a bug and should crash.
- **Why others are wrong:**
  - A) Catching everything would hide bugs.
  - B) Those are typical *bug* exceptions, which are deliberately left to crash.
  - D) Unreadable JSON is a gate result ("Not JSON"), not a step error.
</details>

---

### 24. With exponential backoff, `base` = 1 s and no jitter, what are the waits after the first three failures?
- [ ] A) 1, 1, 1 seconds
- [ ] B) 1, 2, 3 seconds
- [ ] C) 1, 2, 4 seconds
- [ ] D) 2, 4, 8 seconds

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 1, 2, 4 seconds

**Explanation:** `wait = base × 2^(attempt − 1)` gives 1 × 2⁰, 1 × 2¹, 1 × 2² = 1, 2, 4.
- **Why others are wrong:**
  - A) That is fixed backoff.
  - B) That is linear growth, not doubling.
  - D) That starts the exponent at 1 instead of 0.
</details>

---

### 25. Which failure should a retry strategy **never** retry?
- [ ] A) A timeout
- [ ] B) A 429 "too many requests"
- [ ] C) A dropped network connection
- [ ] D) An exhausted credit balance

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) An exhausted credit balance

**Explanation:** It is permanent: OpenAI's guidance gives "add credits" as the fix, and waiting doesn't help.
- **Why others are wrong:**
  - A) Timeouts are transient and worth retrying.
  - B) 429s are transient; honour `Retry-After` if given.
  - C) Connection drops are transient.
</details>

---

### 26. Five layers each make up to 3 attempts. How many attempts can reach the deepest layer for one original request?
- [ ] A) 15
- [ ] B) 27
- [ ] C) 125
- [ ] D) 243

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) 243

**Explanation:** Retries multiply: 3⁵ = 243. The Amazon Builders' Library advice is to retry at a single point in the stack.
- **Why others are wrong:**
  - A) 3 × 5 adds the layers instead of multiplying them.
  - B) 27 = 3³, three layers.
  - C) 125 = 5³, which swaps base and exponent.
</details>

---

### 27. Why does V1 in `validate_run.py` compare **sorted lists** rather than sets?
- [ ] A) Sets can't hold strings
- [ ] B) Lists keep duplicates, so a story reported twice is caught
- [ ] C) Sorting makes the check faster
- [ ] D) Sets are not supported by `json`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Lists keep duplicates, so a story reported twice is caught

**Explanation:** `["US-205", "US-205", ...]` isn't equal to `["US-205", ...]`, but as sets they would be equal and the duplicate would be missed.
- **Why others are wrong:**
  - A) Sets hold strings fine.
  - C) Sorting adds work; correctness is the reason.
  - D) The comparison happens in Python after loading, not in JSON.
</details>

---

### 28. In Section 6 of Agent Pipeline Validation, the position-join bug was injected. How many of the five tests caught it?
- [ ] A) All five
- [ ] B) Four
- [ ] C) One: the content test on US-205's priorities
- [ ] D) None

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) One: the content test on US-205's priorities

**Explanation:** Four tests passed a real bug, because they checked that the pipeline *ran properly*, not that the *data was right*. Golden runs must check content too.
- **Why others are wrong:**
  - A) / B) Only `test_us205_priorities_match_expected` failed; the run printed `1 failed, 4 passed`.
  - D) The content test did fail, naming TC-205-01 and TC-205-04.
</details>

---

## Part 2: True / False

### 29. True or False: A gate that records problems but doesn't stop the chain is still doing its job well.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** "A gate that doesn't stop anything is just a log message." In `chain.py`, step 3 ran even after step 2 found problems, wasting a call on known-bad output.
</details>

---

### 30. True or False: Filling a missing `max_cases` with a default of 5 is a safe normalisation.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** It is a guess. "Normalise what is clearly unintended; never invent what is missing." The row should be rejected so a person fixes the source.
</details>

---

### 31. True or False: Ingestion is deliberately plain code with no AI call.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** Plain code is fast, cheap and fully repeatable. Put the cheapest, most certain checks first.
</details>

---

### 32. True or False: When an AI tool turns meeting notes into a story row that ingestion accepts, the row is safe to use.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Ingestion only proves the shape. In the lesson, the model invented the exact guest message and dropped the `UNCLEAR:` marker. "The AI drafts, ingestion checks the shape, and a person checks the meaning."
</details>

---

### 33. True or False: WAITING_FOR_PO is a failure state.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** It is the chain doing its job well: it names who must act, gives them the questions file, and resumes when the PO updates the story at the source.
</details>

---

### 34. True or False: Joining test cases to priorities by list position is safe as long as `check_priorities` passes.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** A reversed but valid priority list passes P1–P4, yet a position join gives TC-205-01 `low` and TC-205-04 `medium`. Always join on IDs.
</details>

---

### 35. True or False: A template typo such as `$storyid` should be caught per story and reported as an ERROR row.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** A bug affects every story, so thirty ERROR rows would bury one cause. Let bugs crash ("fail fast"); the traceback points straight at the fix.
</details>

---

### 36. True or False: Re-asking with feedback is used for replies that are readable but break a contract rule such as R2 or P4.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** The pipeline re-asks once only for *unreadable* replies ("Not JSON", "Not valid JSON"). Rule failures are reported as FAILED, because they are information about the agent's quality.
</details>

---

### 37. True or False: A run that passes every pipeline test and `validate_run` is guaranteed to have correct expected results.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Automated checks prove structure and consistency. Whether expected results and priorities are right for the business still needs human review of a sample of DONE stories.
</details>

---

### 38. True or False: Re-running ingestion on the same export is idempotent, so you never need to clear the `stories/` folder.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** The same export gives the same files, but ingestion only *writes*; it never deletes. A story accepted last sprint would still sit in `stories/` and be processed again. Empty the folder before each import.
</details>

---

## Part 3: Code Prediction

### 39. What does this print?
```python
try:
    raise TimeoutError("designer did not answer in time (US-315)")
except TimeoutError as err:
    print("Caught:", err)
print("The program carries on")
```
- [ ] A) Only a traceback ending in `TimeoutError`
- [ ] B) `Caught: designer did not answer in time (US-315)` then `The program carries on`
- [ ] C) Only `The program carries on`
- [ ] D) `Caught: TimeoutError`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `Caught: designer did not answer in time (US-315)` then `The program carries on`

**Explanation:** The `except` block catches the exception and prints its message; execution then continues after the `try`.
- **Why others are wrong:**
  - A) There would be a traceback only if nothing caught the exception.
  - C) The `except` block runs and prints first.
  - D) `print(err)` prints the message, not the class name.
</details>

---

### 40. A prioritiser reply for US-205 lists TC-205-01, TC-205-02, TC-205-02 again, and an invented TC-205-09 with priority `"urgent"`. How many problems does `check_priorities` return?
```python
for tc_id in given:
    if got.count(tc_id) != 1:
        problems.append(f"P2: {tc_id} has {got.count(tc_id)} priorities, expected 1")
# then P3 for invented ids, then P4 for invalid values
```
- [ ] A) 2
- [ ] B) 3
- [ ] C) 4
- [ ] D) 5

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) 5

**Explanation:** P2 fires three times (TC-205-02 has 2; TC-205-03 and TC-205-04 have 0), P3 fires for invented TC-205-09, and P4 fires for `"urgent"`.
- **Why others are wrong:**
  - A) / B) / C) Each forgets that `count != 1` catches both duplicates *and* missing ids, or skips the P3/P4 problems on TC-205-09.
</details>

---

### 41. What does `re.fullmatch(r"US-\d{3}", sid)` return for each value after `.strip().upper()`: `"us-312 "`, `"US-31"`, `"US-3120"`?
- [ ] A) Match, match, match
- [ ] B) Match, no match, no match
- [ ] C) No match, no match, match
- [ ] D) No match, match, no match

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Match, no match, no match

**Explanation:** `"us-312 "` normalises to `US-312` (exactly three digits). `US-31` has only two digits, and `US-3120` has four; `fullmatch` requires the whole string to match.
- **Why others are wrong:**
  - A) `\d{3}` means *exactly* three digits.
  - C) Normalisation runs before the match, so `us-312 ` passes.
  - D) Two digits can't satisfy `\d{3}`.
</details>

---

### 42. What does `route()` return for each call?
```python
def route(design, problems):
    if problems:
        return "FAILED"
    if design["status"] == "needs_clarification":
        return "WAITING_FOR_PO"
    return "PRIORITISE"

route({"status": "needs_clarification"}, ["R1: story_id does not match the story"])
route({"status": "ok"}, [])
```
- [ ] A) `WAITING_FOR_PO`, `PRIORITISE`
- [ ] B) `FAILED`, `PRIORITISE`
- [ ] C) `FAILED`, `DONE`
- [ ] D) `WAITING_FOR_PO`, `DONE`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `FAILED`, `PRIORITISE`

**Explanation:** The gate wins over the status: any problem returns FAILED. With no problems and `ok`, the default route is PRIORITISE.
- **Why others are wrong:**
  - A) Reading the status first is the ordering mistake.
  - C) / D) `route()` decides the *next step*; DONE is only reached after the prioritiser's gate passes.
</details>

---

### 43. With `sleep=waits.append`, `seed=42`, `base=1.0`, the designer times out twice and then answers. What is in `waits` (rounded)?
```python
wait = base * 2 ** (attempt - 1) + rng.uniform(0, base)   # first two rng values ≈ 0.64, 0.03
```
- [ ] A) `[1.0, 2.0]`
- [ ] B) `[1.64, 2.03]`
- [ ] C) `[1.64, 2.03, 4.0]`
- [ ] D) `[]`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `[1.64, 2.03]`

**Explanation:** Two failures mean two waits: 1 + 0.64 and 2 + 0.03. The third attempt succeeds, so there is no third wait.
- **Why others are wrong:**
  - A) That ignores the jitter.
  - C) There is no wait after a successful attempt.
  - D) `waits.append` records each wait instead of sleeping.
</details>

---

### 44. What does this position join produce for TC-205-01 when the prioritiser returns priorities in **reverse** order (04 low, 03 high, 02 high, 01 medium)?
```python
pairs = list(zip([tc["id"] for tc in test_cases], [p["priority"] for p in priorities]))
```
- [ ] A) `('TC-205-01', 'medium')`
- [ ] B) `('TC-205-01', 'low')`
- [ ] C) `('TC-205-01', 'high')`
- [ ] D) `KeyError`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `('TC-205-01', 'low')`

**Explanation:** `zip` pairs by position, so TC-205-01 gets the first item, which is TC-205-04's `low`. The ID-based `merge` gives the correct `medium`.
- **Why others are wrong:**
  - A) `medium` is the right answer only with an ID join.
  - C) `high` belongs to the boundary cases in the middle.
  - D) `zip` doesn't look anything up, so it can't raise `KeyError`.
</details>

---

## Part 4: Fill-in-the-Blank

### 45. To skip an invisible byte-order mark when reading a CSV, open it with `encoding="_____"`.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `utf-8-sig`

**Explanation:** `utf-8-sig` skips a BOM if there is one and does nothing if there isn't. Also pass `newline=""` so the `csv` module handles line breaks inside quoted cells.
</details>

---

### 46. A process that gives the same result however many times it runs is called _____.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** idempotent

**Explanation:** Ingestion and `save_handoff` are idempotent. Before adding a retry, ask "what happens if this runs twice?"
</details>

---

### 47. Adding a small random amount to each backoff wait so clients drift apart is called _____.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** jitter

**Explanation:** Without jitter, clients that failed together retry together and jam the service again. Seed the generator (`random.Random(42)`) to keep tests repeatable.
</details>

---

### 48. `raise StepError(...) _____ err` keeps the original exception attached as the cause (exception chaining).

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `from`

**Explanation:** `raise NewError(...) from err` keeps the original exception attached, so a full traceback still shows the real underlying cause.
</details>

---

### 49. A rule that must hold for every run, whatever the inputs (e.g. "every ingested story has exactly one result row"), is called a run _____.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** invariant

**Explanation:** Invariants V1–V6 catch plumbing faults: nothing lost, states known, trails complete, test cases survive every step, and priorities present. They don't judge quality.
</details>

---

### 50. In `test_pipeline.py`, `@pytest.fixture(_____=True)` makes a fixture run around every test without being requested.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `autouse`

**Explanation:** The autouse fixture clears `stand_in.SCRIPT` before and after each test (split by `yield`), so trouble scripted in one test can't leak into the next.
</details>
