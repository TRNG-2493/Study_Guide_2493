# Interview Questions: Week 9 - Agentic Quality Engineering

Self-quiz bank: 100 questions, 20 per day, split 14 beginner (70%), 5 intermediate (25%) and 1 advanced (5%). Cover the answer, say yours out loud, then reveal it and check the **Keywords**. Every answer is based on this week's written lessons in `content/Week9-Agentic-Quality-Engineering/written/`.

---

## Day 1 (Monday): Agent Chaining

### Beginner (Foundational)

#### Q1: [Sequential Chains] What is a sequential agent chain, and what are the five steps of this week's chain?
**Keywords:** fixed order, output feeds next step, ingest, design, check, prioritise, check
<details>
<summary>Click to Reveal Answer</summary>

A sequential chain is a **fixed series of steps, always in the same order**, where each step's output is the next step's input. Some steps are AI agents; others are plain code, such as ingestion and checks.

This week's chain is: **ingest → design (TestCaseDesigner) → check → prioritise (TestPrioritiser) → check**.
</details>

---

#### Q2: [Sequential Chains] What is a gate, and where does it go in a chain?
**Keywords:** programmatic check, intermediate output, after every agent, `check_reply.py`, `check_priorities.py`
<details>
<summary>Click to Reveal Answer</summary>

A gate is a **programmatic check on an intermediate output** before the chain continues. It goes **after every agent**: `check_reply.py` after TestCaseDesigner and `check_priorities.py` after TestPrioritiser. The pattern is **agent, gate, agent, gate**: never use an agent's output before a check has passed it.
</details>

---

#### Q3: [Sequential Chains] Give two reasons to split work across two agents instead of writing one large prompt.
**Keywords:** focused job, check each output, reuse unchanged, easier debugging
<details>
<summary>Click to Reveal Answer</summary>

Any two of:
- Each agent has **one focused job** with short instructions.
- Each step's output can be **checked on its own**.
- Existing agents are **reused unchanged**.
- **Debugging is easier**, because you can find the first step that went wrong.
</details>

---

#### Q4: [Requirement Ingestion] What are the five jobs of ingestion?
**Keywords:** read, normalise, validate, reject with a reason, report
<details>
<summary>Click to Reveal Answer</summary>

1. **Read** the raw input correctly.
2. **Normalise** safe, unintended differences.
3. **Validate** against the rules the next step needs.
4. **Reject** anything that fails, **with a reason**.
5. **Report** what came in, what went out and what was rejected.

Ingestion is plain code with no AI call, so it's fast, cheap and repeatable, which is why it goes first.
</details>

---

#### Q5: [Requirement Ingestion] A CSV opens fine in Excel, but `row["story_id"]` raises `KeyError: 'story_id'`. What's the likely cause and fix? Why not just split each line on commas?
**Keywords:** BOM, `utf-8-sig`, `csv.DictReader`, quoted fields, line breaks inside cells
<details>
<summary>Click to Reveal Answer</summary>

A **byte-order mark (BOM)** at the start of the file makes the first header `'﻿story_id'`. Open the file with **`encoding="utf-8-sig"`** (and `newline=""`).

Splitting on commas is a bug because fields can contain **commas and line breaks inside double quotes**, and quotes inside fields are doubled. A naive split breaks multi-line criteria into fake rows. Use **`csv.DictReader`**, which handles these rules.
</details>

---

#### Q6: [Requirement Ingestion] Why is `" us-312"` normalised, but a missing `max_cases` rejected?
**Keywords:** clearly unintended, changes no meaning, never invent what is missing, guess hides a gap
<details>
<summary>Click to Reveal Answer</summary>

The spaces and lowercase are **clearly unintended**, so fixing them changes no meaning. A missing `max_cases` is information nobody gave you; filling in a default would be a **guess that hides a gap** in the requirement. The rule: **normalise what is clearly unintended; never invent what is missing.** The rejection is reported so people fix it at the source.
</details>

---

#### Q7: [Structured Output] Why do agents in a pipeline pass structured JSON to each other instead of free text?
**Keywords:** code can read, check, save, join, stable field names
<details>
<summary>Click to Reveal Answer</summary>

With structured JSON, **code can read, check, save and join** each agent's work. Free text can't be reliably checked or routed. IDs and field names stay **stable** across the pipeline, and types stay as types. The next agent gets only the fields it needs; the saved record keeps everything.
</details>

---

#### Q8: [Structured Output] What is a handoff envelope, and what do `produced_by` and `run_id` let you answer?
**Keywords:** envelope, payload, `run_id`, `step`, `story_id`, `produced_by`, provenance
<details>
<summary>Click to Reveal Answer</summary>

A handoff is an **envelope** of metadata (`run_id`, `step`, `story_id`, `produced_by`) around a checked **payload**, and it's checked when received (rules E1 to E3).
- **`produced_by`** tells you which agent, and which version of its instructions, made the output (provenance).
- **`run_id`** tells you which run it belongs to, so you can group one run's handoffs and compare runs.
</details>

---

#### Q9: [Conditional Chains] How does a conditional chain differ from a sequential one, and what are this chain's three final states?
**Keywords:** router, checked output, different paths, DONE, WAITING_FOR_PO, FAILED
<details>
<summary>Click to Reveal Answer</summary>

In a sequential chain every step runs for every input. In a conditional chain a **router** looks at each **checked output** and chooses the next step, or stops, so different inputs take **different paths**.

Final states:
- **DONE:** nobody needs to act; the work is complete.
- **WAITING_FOR_PO:** the product owner must answer the questions.
- **FAILED:** the people who own the agent look at its reply and instructions.
</details>

---

#### Q10: [Conditional Chains] Why does `route()` check `problems` before `status`, and why is `if "unclear" in reply_text` a bad rule?
**Keywords:** gate first, no field trusted, contract fields, free-text wording
<details>
<summary>Click to Reveal Answer</summary>

Until the gate passes, **no field in the reply can be trusted**, including `status`. Checking status first could send a broken reply's questions to the product owner.

Routing on free text depends on **wording that changes between runs** and can mean the opposite ("not unclear"). Route on **structured contract fields** such as `status`. Every router also needs an explicit **default route**.
</details>

---

#### Q11: [Error Handling] What's the difference between FAILED and ERROR in `chain_v4.py`?
**Keywords:** reply broke a rule, gate, no reply, exception, different investigation
<details>
<summary>Click to Reveal Answer</summary>

- **FAILED:** the agent **replied**, but the reply **broke a rule** (caught by a gate).
- **ERROR:** the step **couldn't produce a reply** at all, such as a timeout or a missing file (an exception).

They send people to different places: FAILED points at the agent's instructions; ERROR points at the network, environment or files.
</details>

---

#### Q12: [Error Handling] What are the three scopes of response to a failure?
**Keywords:** story-level, run-level, crash, pre-flight check
<details>
<summary>Click to Reveal Answer</summary>

- **Story-level:** stop this story, record why, continue with the others.
- **Run-level:** stop the whole run because nothing can succeed (for example a file every story needs is missing). Best caught by a **pre-flight check**.
- **Crash:** let a **code bug** stop the program loudly, so it gets fixed.
</details>

---

#### Q13: [Retry Strategies] Which failures should be retried, which re-asked once, and which never retried?
**Keywords:** transient, timeout, 429, `Retry-After`, re-ask once, unreadable reply, rule failures reported, permanent
<details>
<summary>Click to Reveal Answer</summary>

- **Retry:** transient call failures, such as timeouts, connection errors and **429s** (waiting for `Retry-After` if given).
- **Re-ask once, with feedback:** an **unreadable reply**.
- **Report, don't re-ask:** rule failures (like R2 or P4). They're information about the agent's quality.
- **Never retry:** permanent failures, such as exhausted credit or a missing template file.
</details>

---

#### Q14: [Pipeline Validation] What are the three levels of checking in an agent pipeline, and what is a run invariant?
**Keywords:** step checks, run validation, pipeline tests, invariant, V1, V5
<details>
<summary>Click to Reveal Answer</summary>

1. **Step checks:** gates on each output.
2. **Run validation:** invariants across everything one run produced.
3. **Pipeline tests:** known inputs and known faults with approved expected results.

A **run invariant** is a rule that must hold for every run, whatever the inputs. Examples: **V1**, every ingested story has exactly one result row; **V5**, a DONE story's final test case IDs are exactly its designed IDs.
</details>

---

### Intermediate (Application)

#### Q15: [Sequential Chains] Each of 4 steps succeeds 90% of the time. How often does the chain succeed, and what does that mean for design? Also, `chain.py` reports US-311 as PASS with 0 test cases. What's wrong?
**Hint:** Chances multiply. What did the designer actually say?
**Keywords:** 0.9⁴ ≈ 66%, reliability multiplies, gate every step, `needs_clarification`, wasted call, PASS hides nothing happened
<details>
<summary>Click to Reveal Answer</summary>

0.9 × 0.9 × 0.9 × 0.9 = **0.6561, about 66%**. Reliability **multiplies** along a chain, so you gate every step.

For US-311, the designer said `needs_clarification`, so the real state is "waiting for the product owner". The sequential chain still called the prioritiser on an empty list (a **wasted call**), and **PASS hides that no work was done**. That's what conditional chains and real states fix.
</details>

---

#### Q16: [Structured Output] The prioritiser returns valid priorities in a different order from the test cases. What goes wrong, and why doesn't the gate catch it?
**Hint:** What does P1 to P4 actually check?
**Keywords:** position join, wrong test cases, gate still passes, join on `tc_id`
<details>
<summary>Click to Reveal Answer</summary>

With a **position join**, priorities are attached to the **wrong test cases**. The gate (P1 to P4) checks that every test case has exactly one valid priority, which is still true, so it **passes**. Only **joining on IDs (`tc_id`)** gives the right result. Join on IDs, never positions.
</details>

---

#### Q17: [Error Handling] One story's timeout makes `chain_v3.py` lose all four results. How do you fix it, and what mistakes must you avoid in the fix?
**Hint:** Where does the `try` go, and what does it catch?
**Keywords:** `try` around one story, named exceptions, `StepError`, `from err`, never swallow, bugs crash
<details>
<summary>Click to Reveal Answer</summary>

Nothing caught the `TimeoutError`, so it propagated out of `run_all` before any rows were returned. Fix:
- Put the **`try` around one story**, not the whole loop.
- Catch only **expected, external failures** (`TimeoutError`, `ConnectionError`, `FileNotFoundError`) and raise a **`StepError`** with step, story and kind, using **`from err`** to keep the original cause.

Avoid **`except Exception: pass`**: it swallows bugs too and stories silently vanish. Let real bugs crash. Then check the stories you didn't break match a clean run exactly.
</details>

---

#### Q18: [Retry Strategies] Five layers of your system each make 3 attempts. What happens during an outage, and what must you ask before adding any retry?
**Hint:** Multiply, then think about side effects.
**Keywords:** 3⁵ = 243, retry amplification, one place, SDKs already retry, idempotent, "what if this runs twice?"
<details>
<summary>Click to Reveal Answer</summary>

Up to **3⁵ = 243** attempts can reach the deepest layer for one request (**retry amplification**), making the outage worse. Retry in **one place**, and remember some SDKs already retry. Cap attempts and use exponential backoff with jitter.

Before adding a retry, ask **"What happens if this runs twice?"** The step must be **idempotent**, because a timeout doesn't prove the first attempt had no effect.
</details>

---

#### Q19: [Pipeline Validation] With a position-join bug in the code, four of five pipeline tests still passed. What does that tell you, and how do you make the tests trustworthy?
**Hint:** Ran properly vs data is right.
**Keywords:** checks states not content, golden run, assert on content, fault injection, test the tests
<details>
<summary>Click to Reveal Answer</summary>

Those tests checked that the pipeline **ran properly** (states, IDs, valid values), not that the **data is right**. Golden-run tests must **assert on content** too (such as US-205's priorities). Prove each test can fail with **fault injection**: break the pipeline or tamper with a run on purpose and check the tests and `validate_run.py` notice.
</details>

---

### Advanced (Deep Dive)

#### Q20: [Agent Chaining] You're replacing the stand-in with a real AI API. Walk through what changes, what stays the same, and how you keep the chain reliable and testable.
**Hint:** `call_agent`'s signature, where retries live, and what still needs gates and people.
**Keywords:** only `call_agent` changes, signature, stand-in for tests, retry in one place, re-ask once, gates stay, structured outputs, golden run, human review sample
<details>
<summary>Click to Reveal Answer</summary>

- **Only `call_agent` changes.** The chain depends on its **signature** (agent name and prompt in, reply text out), not on how the reply is produced. `make_retrying_call` has the same signature, so it wraps the real call without changing the pipeline's shape.
- **Keep the stand-in for tests.** Saved replies plus seeded jitter keep the pipeline deterministic, so golden runs and `test_pipeline.py` still work in under a second, with an injected do-nothing `sleep`.
- **Retries in one place:** retry transient failures with a cap, backoff and jitter; re-ask once only for unreadable replies; report rule failures. Keep retries visible.
- **Gates stay.** Even if the API guarantees JSON Schema replies, schemas can't check cross-data rules (R2: AC ids must exist in this story; P2: one priority per given test case), and you still handle refusals, incomplete replies and errors.
- **Errors:** `StepError` per story, FAILED vs ERROR, bugs crash, run-level problems caught by pre-flight checks.
- **Validation proves the pipeline worked; human review proves the work is right.** Keep sampling DONE stories.
</details>

---

## Day 2 (Tuesday): Test Design & Automation Agents

### Beginner (Foundational)

#### Q21: [Requirements Analysis] What does a requirements analysis agent do, and what must it never do?
**Keywords:** findings, question for the PO, never rewrite, never answer its own questions, never invent criteria
<details>
<summary>Click to Reveal Answer</summary>

It reads a requirement and reports **findings**: problems that would stop exact test design, each with a **question for the PO**. It must **never rewrite the story, answer its own questions or invent criteria**. The RequirementsAnalyst **finds and asks**. It sits after ingestion and before design.
</details>

---

#### Q22: [Requirements Analysis] Name the four finding types, with an example of each.
**Keywords:** ambiguous, missing, untestable, conflict
<details>
<summary>Click to Reveal Answer</summary>

- **Ambiguous:** "10 or more items": units or products?
- **Missing:** US-205 doesn't say what happens with a second coupon.
- **Untestable:** "fast" with no number.
- **Conflict:** two ACs giving different thresholds.

Only **untestable** and **conflict** findings block the story (WAITING_FOR_PO); the others travel with it.
</details>

---

#### Q23: [Requirements Analysis] Why does `lint_story.py` run before the analysis agent, and what can it never find?
**Keywords:** fixed patterns, free, reliable, code notes, rule A6, gaps, only reading
<details>
<summary>Click to Reveal Answer</summary>

Some problems follow **fixed patterns** (vague words, thresholds). Code finds them **for free, instantly and reliably**. Its **code notes** go into the prompt, and **rule A6** makes the agent cover every one.

The linter can't find **gaps**: what isn't written (like how long a saved cart is kept in US-315). Only **reading** finds those, which is the agent's real value. The linter's silence doesn't mean "no problems".
</details>

---

#### Q24: [Requirements Enhancement] What's the difference between the analyst and the enhancer, and why is the enhancer riskier?
**Keywords:** analysis asks, enhancement proposes, only people change requirements, adds facts nobody decided
<details>
<summary>Click to Reveal Answer</summary>

**Analysis asks; enhancement proposes; only people change requirements.** The analyst finds problems and asks questions. The enhancer proposes new wording for each finding.

The enhancer is riskier because its proposals can **add facts nobody decided** (numbers, messages, behaviours). Once applied, those facts become the requirement and every later test treats them as real.
</details>

---

#### Q25: [Requirements Enhancement] What is the human gate in enhancement, and what does `apply_proposals` do with a proposal not mentioned in the approval file?
**Keywords:** approval file, PO, skipped, silence means no, never edit v1, deep copy, change record
<details>
<summary>Click to Reveal Answer</summary>

The **PO's approval file** is the human gate: a step that can't proceed without a person's recorded decision. `apply_proposals` applies **only** IDs listed in `approved`; a proposal never mentioned is **skipped**, because **silence means no**.

It also never edits v1 (it deep-copies and bumps the version), refuses stale proposals whose `original` no longer matches, and writes a **change record** of who approved each change.
</details>

---

#### Q26: [Requirements Enhancement] What is an advisory gate, and why is the enhancer's gate advisory?
**Keywords:** informs a human decision, doesn't block, notes for the PO
<details>
<summary>Click to Reveal Answer</summary>

An advisory gate is a check whose result **informs a human decision** instead of blocking automatically. Every proposal goes to the PO anyway, so `check_proposals.py`'s problems are shown to her as **notes** beside each proposal.
</details>

---

#### Q27: [Test Case Design] Using boundary value analysis, which values must you test for "$50.00 or more"?
**Keywords:** 2-value BVA, $50.00, $49.99, closest neighbour, 3-value adds $50.01
<details>
<summary>Click to Reveal Answer</summary>

With **2-value BVA**: **$50.00** (the boundary) and **$49.99** (its closest neighbour in the adjacent partition; one cent for money). **3-value BVA** adds **$50.01**. `check_boundaries` turned the linter's threshold note into these values and caught a missing $49.99.
</details>

---

#### Q28: [Test Case Design] Why does the coverage matrix take its rows from the story, not from the design?
**Keywords:** forgotten AC, NOT COVERED, traceability
<details>
<summary>Click to Reveal Answer</summary>

If rows came from the design, an **AC the design forgot wouldn't appear** at all. Starting from the story makes every AC appear, so a gap shows as **NOT COVERED**. It's a traceability tool: requirement to tests, and back.
</details>

---

#### Q29: [Test Data Generation] Why does the data contract give items a SKU and quantity, but no price?
**Keywords:** can't invent prices, catalogue, single source, checker reads same catalogue
<details>
<summary>Click to Reveal Answer</summary>

So the agent **chooses products but can't invent prices**. The **catalogue** is the only source of prices, and `check_data.py` reads the same catalogue to recompute every subtotal and expected total.
</details>

---

#### Q30: [Test Data Generation] Python says `17.49 + 25.00 + 7.50 == 49.99` is `False`. Why, and what's the fix? Why is `Decimal(17.49)` still wrong?
**Keywords:** binary fractions, 49.989999999999995, `Decimal` from strings, copies float error
<details>
<summary>Click to Reveal Answer</summary>

Floats are **binary fractions**; most decimal fractions can't be stored exactly, so the sum is `49.989999999999995`. Use **`Decimal` built from strings**, such as `Decimal("17.49")`. `Decimal(17.49)` copies the float's binary error exactly (17.4899999...). Round money with `quantize` (for example `ROUND_HALF_UP`).
</details>

---

#### Q31: [Test Data Generation] What is a test oracle, and why must it be independent of the agent?
**Keywords:** decides correct result, written by a person, from the story's rule, checking the agent against itself
<details>
<summary>Click to Reveal Answer</summary>

A test oracle is the **source that decides whether a result is correct**. Here it's code **written by a person from the story's rule** (`oracle.py`). If the agent produced both the data and the expected results, you'd be **checking the agent against itself**. Keep one small oracle per rule, reviewed by a second person.
</details>

---

#### Q32: [Playwright Script Agent] Name four common problems in AI-written browser tests.
**Keywords:** no test case ID, hard-coded URLs, fragile locators, fixed waits, weak assertions
<details>
<summary>Click to Reveal Answer</summary>

Any four of:
- **No test case ID** in the test name.
- **Hard-coded URLs** (instead of a `shop_url`/`base_url` fixture).
- **Fragile CSS or text locators.**
- **Fixed waits** such as `time.sleep`.
- **Weak assertions** that search the whole page instead of the right element.

Rules PW1 to PW7 address each one, checked by `check_script.py`.
</details>

---

#### Q33: [Playwright Script Agent] What is a locator map, and why is `expect(...).to_have_text(...)` better than `time.sleep(2)` then a check?
**Keywords:** contract between page and tests, defined once, PW4, web-first assertion, retries until timeout, flaky
<details>
<summary>Click to Reveal Answer</summary>

A **locator map** is a named list of the locators tests may use: a **contract between page and tests**, using user-facing locators and test IDs. The agent copies from it instead of inventing its own, and **PW4** checks that.

`expect(...).to_have_text(...)` is a **web-first assertion**: it **retries until the condition is met** (up to a 5-second default timeout), waiting exactly as long as needed. A fixed sleep is too long when the page is fast and too short when it's slow, making tests slow and **flaky**.
</details>

---

#### Q34: [Mapping to Executable Tests] What is the main advantage of mapping over generating scripts with an agent, and why does `translate` use `re.fullmatch`?
**Keywords:** step library, reviewed once, deterministic, free, `fullmatch`, partial match, silent guess
<details>
<summary>Click to Reveal Answer</summary>

The **step library is reviewed once**, and every test built from it inherits that review. Mapping is also **deterministic, free and fast**; generated scripts need a call, a check, a run and a review each.

`re.fullmatch` succeeds only if the **whole step matches**. `re.search` would match part of a step and silently drop the rest (like "now" in "Enter SAVE10 now"), which is a **hidden guess**.
</details>

---

### Intermediate (Application)

#### Q35: [Requirements Enhancement] Code flagged PROP-2 on US-205. Why was that partly luck, and what does it teach you about the human gate?
**Hint:** What does EN4 look for?
**Keywords:** EN4 flags new numbers, "save10"/"SAVE10", "not case-sensitive", code catches numbers, people catch rules, review sheet, rubber stamp
<details>
<summary>Click to Reveal Answer</summary>

**EN4 flags new numbers.** It found "10" in the example codes "save10"/"SAVE10", not the real new behaviour, "**not case-sensitive**". Without the example, the same invented rule passes. **Code catches new numbers; people catch new rules.**

So the human gate must be real. A short **review sheet** shows the agent's `needs_po` flag and the code's note side by side; where they disagree (as on PROP-2), the PO looks closest. That keeps the gate quick without it becoming a **rubber stamp**.
</details>

---

#### Q36: [Test Case Design] Monday's US-205 design passes `check_reply` against story v2. Why is it still wrong, and how do you prevent it?
**Hint:** Which version was it made from?
**Keywords:** made for v1, stale design, open question already answered, missing test, record story version, remake everything
<details>
<summary>Click to Reveal Answer</summary>

It was **made for v1**. It keeps an open question for AC4 that v2 has answered, and has no test for the PO's decision (v2 adds TC-205-05). It's a **stale design**, and rule checks can't see it because the design doesn't record its story version.

Prevent it by **recording the story version in the design handoff and checking it**, and by the rule that **when a story changes, everything made from it is made again**.
</details>

---

#### Q37: [Test Data Generation] The mug's price changes in the catalogue. What happens to saved test data, and what should the pipeline do?
**Hint:** Nothing in the data file changed. Did the truth?
**Keywords:** subtotal wrong, expected total wrong, D3, D4, `check_data` every run, replan affected cases
<details>
<summary>Click to Reveal Answer</summary>

Nothing in the saved data changes, but every cart containing a mug now has the **wrong subtotal and the wrong expected total** (rules **D3 and D4**). The pipeline should run **`check_data` on every run** against the current catalogue and **replan only the affected cases**. In the lesson, one change made three of five carts wrong without touching the data file.
</details>

---

#### Q38: [Playwright Script Agent] The gate passes and the generated test passes. What else must you do before trusting it? Later the shop renames its Apply button: do you edit the 50 generated tests?
**Hint:** Has it ever failed? Where is the source?
**Keywords:** make it fail on purpose, right reason, person checks assertion target, change the locator map, regenerate
<details>
<summary>Click to Reveal Answer</summary>

**Make it fail on purpose**: break the page the way a real bug would (for example the threshold) and check it fails **for the right reason**. Then a **person confirms the assertion targets the right element**, because PW6 only checks text.

For the rename, **don't edit generated files**. Change the source, **the locator map**, once and **regenerate**. Hand edits get overwritten or leave tests inconsistent.
</details>

---

#### Q39: [Mapping to Executable Tests] A test case has one unmapped step. What does the mapper do, and why test that each expected result matches exactly one pattern?
**Hint:** Partial tests, and library order.
**Keywords:** skip whole test case, report every unmapped step, never guess, overlapping patterns, order decides, overlap test
<details>
<summary>Click to Reveal Answer</summary>

It **skips the whole test case and reports every unmapped step**; a test with a missing step would run and mean nothing. Unmapped steps are **reported, never guessed** (US-315's sign-in steps are listed for people to decide on: extend the library, send them to the ScriptWriter, or use existing step vocabulary).

If two patterns could match the same text, the **library's order would decide** which code is generated, so a reordering or new pattern could silently change tests. The **overlap test** fails as soon as that becomes possible.
</details>

---

### Advanced (Deep Dive)

#### Q40: [Test Design & Automation] Trace US-205's AC4 from requirement to executable test, and explain which agents, gates and people protect each link.
**Hint:** AC4 → FIND → PROP → TC → data → test function.
**Keywords:** FIND-3, PROP-3, approval, TC-205-05, `2-data`, `test_tc_205_05`, story version, oracle, fullmatch, deliberate break
<details>
<summary>Click to Reveal Answer</summary>

**AC4 → FIND-3 → PROP-3 (approved by Priya) → TC-205-05 → `2-data` → `test_tc_205_05`.**

- **Analysis:** `lint_story` notes plus the RequirementsAnalyst's findings, gated by `check_findings` (A1 to A6). Blocking findings send the story to the PO.
- **Enhancement:** the RequirementsEnhancer proposes wording (EN1 to EN5); `check_proposals` is advisory; the **PO's approval file** is the human gate; `apply_proposals` makes v2 with a change record.
- **Design:** TestCaseDesigner (unchanged, v1.1) is gated by `check_reply`, `check_boundaries` and the coverage matrix; the handoff records the **story version**.
- **Data:** TestDataPlanner uses only catalogue SKUs; `check_data` and the **person-written oracle** recompute totals; design and data story versions must match, joined on `tc_id`.
- **Execution:** the mapper uses `re.fullmatch` against a reviewed step library built on the locator map, generating whole tests only.
- **Proof:** removing the page's AC4 rule made exactly `test_tc_205_05` fail, and the traceability table names the requirement.

If the story changes again, everything from the design onward is remade.
</details>

---

## Day 3 (Wednesday): API Testing Agents

### Beginner (Foundational)

#### Q41: [API Agent Architecture] What is the core rule of this week's API testing agent architecture, and why separate planning from acting?
**Keywords:** agent plans, code sends and checks, safety, repeatability, independent verdicts
<details>
<summary>Click to Reveal Answer</summary>

**The agent plans requests; code sends them and checks the responses.** The agent never sends requests or judges its own results.
- **Safety:** a plan is data that can be checked before anything happens.
- **Repeatability:** a checked plan can be rerun and compared.
- **Independent verdicts:** code checks responses against expectations written before the call.
</details>

---

#### Q42: [API Agent Architecture] Why does the Coupon API return 409 for a second coupon but 422 for a subtotal under $50.00?
**Keywords:** 409 Conflict, current state, 422 Unprocessable Content, valid but can't be processed
<details>
<summary>Click to Reveal Answer</summary>

- **409 Conflict:** the request **conflicts with the resource's current state** (the cart already has a coupon).
- **422 Unprocessable Content:** the request is **valid but can't be processed** (the cart doesn't qualify); repeating it unchanged fails the same way.

The spec makes these choices explicit, so they're testable.
</details>

---

#### Q43: [API Agent Architecture] Why is `safety.py` an allow-list, why must every request have a timeout, and why do plans contain paths rather than full URLs?
**Keywords:** refused by default, block-list, hangs, fail clearly, executor builds URL, can't point at wrong server, mock or test environment
<details>
<summary>Click to Reveal Answer</summary>

- **Allow-list:** everything except named hosts and methods is **refused by default**; a block-list only stops what someone remembered to list.
- **Timeout:** by default requests don't time out, so a silent server can make code **hang**. A pipeline must fail clearly.
- **Paths, not URLs:** the **executor builds the URL from configuration**, so a plan **can't point at the wrong server**, and the same plan runs against a mock or a test environment unchanged. Never production, and credentials never go in prompts.
</details>

---

#### Q44: [Mocked APIs] What are a stub, a spy and a fake, and why is `mock_api.py` really a fake?
**Keywords:** canned answers, records calls, working simplified implementation, real coupon rules, state
<details>
<summary>Click to Reveal Answer</summary>

- **Stub:** canned answers (Monday's `stand_in.py` is a stub for the model).
- **Spy:** a stub that also records calls.
- **Fake:** a **working, simplified implementation**.

`mock_api.py` applies **real coupon rules and keeps state**, so it's a fake. That's needed when the double must apply rules, as it must for coupon logic.
</details>

---

#### Q45: [Mocked APIs] What does it mean for a mutant to be killed or to survive, and why does the control row matter?
**Keywords:** mutant, bug mode, killed, survived, gap, control row, NOTHING, no score
<details>
<summary>Click to Reveal Answer</summary>

A **mutant** is a small, deliberate bug (a mock bug mode). It's **killed** if a check fails when it's on, and **survives** if no check fails. A survivor is a specific bug your tests would miss.

The **control row** is the run with no mutant and must show **NOTHING**. If the plan fails against a correct API, it fails whether there's a bug or not, so the detection score is meaningless; `detect.py` refuses to score it.
</details>

---

#### Q46: [Request Generation] What six parts does a complete planned request have, and where must expected values come from?
**Keywords:** ID, test case, method, path, body, expected response, RQ7, test cases not previous responses
<details>
<summary>Click to Reveal Answer</summary>

An **ID**, the **test case** it belongs to, a **method**, a **path** with parameters filled in, a **body** (if the endpoint takes one), and the **expected response** (status and the body fields that matter).

Expected values come **from the test cases** (and so the story), **never from a previous response**: rule **RQ7**. Test data (carts) comes from the spec.
</details>

---

#### Q47: [Request Generation] What regular expression does `/carts/{cart_id}/coupon` become, and why `[^/]+`?
**Keywords:** `^/carts/([^/]+)/coupon$`, one path segment, can't swallow extra segments
<details>
<summary>Click to Reveal Answer</summary>

`^/carts/([^/]+)/coupon$`. `[^/]+` matches one or more characters that **aren't a slash**, so the placeholder matches **exactly one path segment** and can't swallow extra segments.
</details>

---

#### Q48: [Response Validation] What five layers does `check_response` check, in order, and why does a wrong status not stop the checks while a wrong content type does?
**Keywords:** status, content type, JSON body, fields present, exact values, RS1–RS5
<details>
<summary>Click to Reveal Answer</summary>

**RS1** status → **RS2** content type → **RS3** body is JSON → **RS4** expected fields present → **RS5** values exactly right.

With a wrong status, the body usually **explains what happened**, so it's worth checking. If the response isn't JSON, **its fields can't be read at all**, so there's nothing more to check.
</details>

---

#### Q49: [Response Validation] What's the difference between FAIL, ERROR and BLOCKED?
**Keywords:** wrong answer, no usable answer, refused by allow-list, different owners
<details>
<summary>Click to Reveal Answer</summary>

- **FAIL:** the API answered wrongly (or the expectation is wrong).
- **ERROR:** no usable answer, such as a timeout twice or no connection.
- **BLOCKED:** the allow-list refused the request; it was never sent.

They have **different owners**, so they're reported separately.
</details>

---

#### Q50: [Schema Validation] What's the difference between a schema check and a value check? What does `^[0-9]+\.[0-9]{2}$` accept?
**Keywords:** shape, fields, types, formats, exact values, "90.00", rejects "90.0" and numbers
<details>
<summary>Click to Reveal Answer</summary>

A **schema check** tests **shape**: which fields exist, their types and formats. A **value check** tests that specific fields have the **exact values** a test case expects. A response can have the right shape and wrong values, or the reverse. Use both.

The pattern accepts strings of one or more digits, a dot and exactly two digits, such as `"90.00"` or `"4.50"`. It rejects `"90.0"`, `"90"` and any number type.
</details>

---

#### Q51: [Schema Validation] Why does `schema_problems` choose the schema by status, and why use `iter_errors`?
**Keywords:** 2xx cart, error object, meaningless failures, every problem in one run, location
<details>
<summary>Click to Reveal Answer</summary>

The API's design says **2xx responses are carts** and every other status is an **error object**. Checking an error body against the cart schema (or the reverse) would give meaningless failures.

`Draft7Validator.iter_errors` reports **every problem in one run**, with its location, instead of fixing one, rerunning and finding the next.
</details>

---

#### Q52: [Contract Testing] What is a consumer-driven contract, and why do contracts use rules like `money` instead of exact values?
**Keywords:** owned by consumer, requests it sends, fields it reads, loose rules, provider verifies, fail only when consumer breaks
<details>
<summary>Click to Reveal Answer</summary>

A file **owned by a consumer** listing the requests it sends to a provider and **only the response fields it reads**, with **loose rules** rather than exact values. The provider verifies itself against it.

Loose rules make it **fail only when the consumer would break**. Exact values would turn it into a functional test that breaks whenever a business rule changes (say, 15% off), even though the consumer would work fine.
</details>

---

#### Q53: [Contract Testing] What is a provider state, how does this contract express it, and who should own a consumer's contract?
**Keywords:** state needed before interaction, `given`, setup requests, consumer team owns
<details>
<summary>Click to Reveal Answer</summary>

A **provider state** is the state the provider must be in for an interaction to make sense, such as "a cart that already has a coupon". This contract expresses it with **`given`**: setup requests sent before the interaction's own request, each replayed on a fresh provider.

The **consumer team** owns it, because only they know which fields their code reads. A provider-written contract describes what the provider assumes, which is the gap contracts exist to close.
</details>

---

#### Q54: [Agent Output Validation] What is the test oracle problem, and what's the difference between shape gates (RQ1–RQ7) and meaning checks (AO1–AO4)?
**Keywords:** expected result independent of system under test, story is the oracle, form, meaning, completeness, coverage notes, oracle totals, story messages
<details>
<summary>Click to Reveal Answer</summary>

The **oracle problem** is knowing the expected result **independently of the system under test**. Here **the story is the oracle**, encoded by a person in `oracle.py` and in the ACs' quoted messages.

- **RQ1 to RQ7** check **form**: endpoints, fields, statuses, IDs fit the spec.
- **AO1 to AO4** check **meaning**: every test case planned, spec coverage (as notes), totals match the oracle, messages come from the story.

`review_plan.py` runs **shape first, then meaning**.
</details>

---

### Intermediate (Application)

#### Q55: [Mocked APIs] The good plan killed 7 of 8 mutants, but `round_down` survived. Why, what input kills it, and where does the lasting fix belong?
**Hint:** Did any planned amount actually need rounding?
**Keywords:** every amount divided exactly, $50.01, 45.009, 45.01 half-up, 45.00 down, upstream, designer's boundary choice
<details>
<summary>Click to Reveal Answer</summary>

Every planned amount **divided exactly** (90.00, 45.00, 54.00), so rounding never happened. Cart C5001 (**$50.01**) gives $45.009, which rounds to **45.01 half-up** and **45.00 down**, so a request expecting 45.01 kills it.

The lasting fix belongs **upstream**, in the designer's boundary choice (3-value BVA or the case budget), so the same gap doesn't reappear for the next story. Report every survivor by name with its cause; don't celebrate the score.
</details>

---

#### Q56: [Response Validation] On one shared mock, a correct API made TC-205-04 fail with 409. Separately, against `flaky_500`, every test passes. What's going on in each case?
**Hint:** Isolation, and what a successful retry hides.
**Keywords:** shared state, TC-205-05 already applied a coupon, fresh target per test case, retry once, retries recorded, real bug
<details>
<summary>Click to Reveal Answer</summary>

**Shared mock:** TC-205-05 had already applied a coupon to C60, so TC-205-04 hit the "one coupon" rule. That's a test isolation failure, not an API bug. Fix: **one fresh target per test case**.

**`flaky_500`:** the executor retries 5xx **once**, and the retry succeeds, so tests pass, but **five of six requests needed a retry** (recorded in the details). The API fails the first call after each restart, a **real bug**. A retry that succeeds is still a symptom, which is why retries are always recorded and one check (the contract verifier) doesn't retry.
</details>

---

#### Q57: [Request Generation] A POST that applies a coupon times out and the executor retries it. The retry gets 409 "Only one coupon per order". What happened?
**Hint:** Did the first attempt really fail?
**Keywords:** first attempt reached server, coupon applied, answer lost, not idempotent, limit and record retries
<details>
<summary>Click to Reveal Answer</summary>

The first attempt probably **reached the server and applied the coupon** before the answer was lost. The retry then hit the one-coupon rule, so a **correct API looks broken**. State-changing requests **aren't idempotent**, so retries must be limited (timeouts and 5xx only, once) and **recorded**.
</details>

---

#### Q58: [Schema & Contract] Compare how schema validation and contract testing handle `add_currency`, `missing_discount` and `rename_total`.
**Hint:** Provider's strict description vs what each consumer reads.
**Keywords:** `additionalProperties: false`, additive change, checkout-ui, email-receipt, `verify_all.py`, provider updates its own schema
<details>
<summary>Click to Reveal Answer</summary>

- **`add_currency`:** fails the provider's strict schema (`additionalProperties: false`) but **passes the contract**, correctly: checkout-ui doesn't read `currency`, and an additive change can't break it.
- **`missing_discount`:** passed response validation (no test case checks `discount`) but **failed the schema**, which requires every cart field. It **passed checkout-ui's contract but broke email-receipt's**, which `verify_all.py` caught because it checks every consumer.
- **`rename_total`:** caught by the schema and by contracts. But if the API team also **updates its own schema**, the schema check passes; only a consumer-side contract notices that consumers still read `total`.

Strict schemas describe the provider; consumer contracts describe consumers' needs.
</details>

---

#### Q59: [Agent Output Validation] A copied plan passed every RQ rule. Why was it still wrong, why is that more dangerous than a failing plan, and why won't a retry fix it?
**Hint:** Where did its expectations come from?
**Keywords:** expectations from staging, form fine meaning wrong, passed round_down, skipped TC-205-05, freezes the bug, fix inputs or instructions
<details>
<summary>Click to Reveal Answer</summary>

Its expectations came from **an older staging build**, not the story, so its $50.01 total (45.00) and error message disagreed with the story, and it **skipped TC-205-05**. Form was fine; **meaning wasn't**. It failed a correct API twice and **passed the `round_down` bug**.

Agreeing with a bug is dangerous because it **passes, so nobody investigates**. It freezes the bug in place, and a developer may "fix" correct code to match it.

A retry with the same misleading inputs is likely to repeat the mistake. **Fix the inputs or the instructions** (here, the pasted staging responses).
</details>

---

### Advanced (Deep Dive)

#### Q60: [API Testing Agents] Your manager asks why the API agent's output needs functional checks, a schema, contracts, meaning checks and a mutated mock. Isn't one enough?
**Hint:** Use the detection matrix: which check catches which mutant, and what can none of them see?
**Keywords:** layered checks, detection matrix, boundary only functional, missing_discount schema, add_currency contract, flaky_500 contract, oracle, mock drift, reviewer agent advises
<details>
<summary>Click to Reveal Answer</summary>

Each check sees something the others can't:
- **Functional response checks (RS1 to RS5)** are the only ones that catch **business-rule bugs** like `boundary` and `round_down`. A schema and a contract can't, because a well-formed wrong answer is still well-formed.
- **Schema validation** catches shape changes no test case looks at (`missing_discount`, `total_number`).
- **Contracts** say whether a change **breaks a real consumer** (`add_currency` is safe; `missing_discount` breaks email-receipt) and, without retries, caught `flaky_500`.
- **Meaning checks (AO1 to AO4)** stop a plan whose expectations aren't from the **independent oracle**. Without them, every other layer checks against wrong answers.
- **The mutated mock and detection matrix** prove the checks work: a clean control row, then name each survivor and trace it upstream.

Limits: guard against **mock drift** by running the same plans and contracts against a test environment regularly; write down each check's blind spots (AO4 is a substring check). A reviewer agent may **advise**, but code decides and people review.
</details>

---

## Day 4 (Thursday): Multi-Agent CI/CD

### Beginner (Foundational)

#### Q61: [Agents in CI/CD] What is the only thing that decides whether a CI job passes, and why does `pipeline.py` need a wrapper before it can be a job?
**Keywords:** exit code, 0 means passed, always exits 0, `run_chain_ci.py`, worst state
<details>
<summary>Click to Reveal Answer</summary>

Its **exit code**: 0 means passed; anything else means failed. What it prints doesn't matter. `pipeline.py` prints FAILED or ERROR rows but **always exits 0**, so the job would be green. **`run_chain_ci.py`** turns the **worst state** into a non-zero exit code. In CI nobody is watching, so every eye check must become code with an exit code.
</details>

---

#### Q62: [Agents in CI/CD] What's the difference between replay mode and generate mode, and when does each run?
**Keywords:** saved reviewed replies, deterministic, free, no API key, live model, schedule or manual, proposals for review, protected secret, budget
<details>
<summary>Click to Reveal Answer</summary>

- **Replay mode:** runs the chain with **saved, reviewed replies**. It's **deterministic and free** and needs no API key, so a failing job always means something changed. It's the **default on every push**.
- **Generate mode:** runs agents with a **live model**. It runs **on a schedule or by hand**, needs a **masked, protected** API key, a call cap and timeout, and its output is a **proposal for human review**, never merged by itself.
</details>

---

#### Q63: [Agents in CI/CD] Why does `gate-plans` run in an earlier stage than `api-tests`, and why are artifacts kept with `when: always`?
**Keywords:** validate before acting, skipped, misleading results, evidence when failing
<details>
<summary>Click to Reveal Answer</summary>

So a plan is **checked before it's executed**. If the gate blocks the plan, `api-tests` is **skipped**, and a wrong plan never produces misleading results.

Evidence is most needed **when a job fails**. Without `when: always`, a failing job's reports, run folder and questions would be thrown away with its environment.
</details>

---

#### Q64: [Agent Chains on Code Changes] What are the two levels at which a change can narrow the pipeline, and what does GitLab compare `rules: changes` against?
**Keywords:** jobs, `rules: changes`, stories, `select_scope.py`, target branch, previous commit
<details>
<summary>Click to Reveal Answer</summary>

- **Jobs:** whether a job runs at all, via GitLab's **`rules: changes`**.
- **Items inside a job:** which **stories** the chain runs, via **`select_scope.py`**.

In a merge request pipeline, GitLab compares with the MR's **target branch**; in branch pipelines without an MR, with the **previous commit** on the branch.
</details>

---

#### Q65: [Agent Chains on Code Changes] What does `select_scope.py` do when it can't tell what changed, or when `prompts.py` changes?
**Keywords:** all zeros, unknown means everything, shared file, all stories, running too little is dangerous
<details>
<summary>Click to Reveal Answer</summary>

If `CI_COMMIT_BEFORE_SHA` is all zeros (or the diff fails), the change list is **unknown, and unknown means everything**: every story and job runs.

`prompts.py` is a **shared file**: every story's prompt is built by it, so **all stories** are selected. **Running too little is the dangerous mistake**; widen when unsure.
</details>

---

#### Q66: [Automated Playwright Execution] Why does the `ui-tests` job use Playwright's Docker image, and why pin the `playwright` package to the image's version?
**Keywords:** browsers, system libraries, image built for one version, can't launch, update together
<details>
<summary>Click to Reveal Answer</summary>

Browsers need **system libraries and browser builds** that a plain Python image doesn't have; Playwright's image provides them (other jobs keep the smaller image).

The image's browsers are **built for one Playwright version**. A different package version may not launch them, failing tests for reasons unrelated to the code. **Update the image tag and the pin together**, in their own merge request.
</details>

---

#### Q67: [Automated Playwright Execution] In a JUnit report, what's a failure versus an error? Does a report full of failures fail the job?
**Keywords:** assertion didn't hold, couldn't run, fixture crashed, exit code decides, report explains
<details>
<summary>Click to Reveal Answer</summary>

A **failure** is an assertion that didn't hold; an **error** is a test that couldn't run properly, such as a crashed fixture.

The report doesn't fail the job: **the exit code decides, the report explains**. pytest exits 1 when tests fail, and that fails the job. `--junitxml` plus `artifacts: reports: junit` shows results on the merge request.
</details>

---

#### Q68: [Pipeline Error Handling] What exit codes does `run_chain_ci.py` use, and why separate codes?
**Keywords:** worst state wins, ERROR 2, FAILED 1, WAITING_FOR_PO 3, different responses
<details>
<summary>Click to Reveal Answer</summary>

**Worst state wins:** **ERROR → 2**, **FAILED → 1**, **WAITING_FOR_PO → 3**. Each needs a different response: an ERROR may be transient and worth retrying, a FAILED answer won't change on retry, and a WAITING story is a warning for the PO. One code for everything makes outages, broken prompts and PO questions look the same.
</details>

---

#### Q69: [Pipeline Error Handling] Why does `command | tee file` hide failures, and what does pytest's exit code 5 mean?
**Keywords:** last command's exit code, `set -o pipefail`, no tests collected, renamed file, must fail
<details>
<summary>Click to Reveal Answer</summary>

Without `pipefail`, a pipe's exit code is that of its **last command**, `tee`, which almost always succeeds. **`set -o pipefail`** makes the pipe fail if any command fails.

pytest's **exit 5** means **no tests were collected**. It must fail the job: a job that tested nothing hasn't passed, and treating it as a pass hides a renamed file or a filter that matches nothing.
</details>

---

#### Q70: [Pipeline Error Handling] What's the difference between `allow_failure: true` and `allow_failure: exit_codes: [3]`? Why retry `agent-chain` only on exit code 2?
**Keywords:** any failure becomes warning, only WAITING allowed, orange warning, retry only ERROR, transient, rule failures repeat
<details>
<summary>Click to Reveal Answer</summary>

`allow_failure: true` lets **any** failure become a warning, hiding real failures. `exit_codes: [3]` allows **only** a waiting story (an orange warning); every other code still fails the pipeline.

Exit 2 (ERROR) means a step couldn't answer, which **might be transient**. Rule-breaking answers would **repeat on retry**, wasting time and making red jobs look random.
</details>

---

#### Q71: [Consolidated Validation] What are the three verdict levels, and what does each ask of a person?
**Keywords:** PASS, WARN, FAIL, review as usual, someone must look, don't merge
<details>
<summary>Click to Reveal Answer</summary>

- **PASS:** nothing found; review as usual.
- **WARN:** nothing failed, but **someone must look** (for example a story waiting for the PO).
- **FAIL:** something failed, was blocked or didn't report; **don't merge**.

Each finding has a rule ID (QG1 to QG6) and the item it's about.
</details>

---

#### Q72: [Consolidated Validation] What's the difference between a skipped job and a missing report, and why does a missing report fail the run?
**Keywords:** not in scope by design, should have run, no evidence, scope artifact, what isn't known can't pass, QG1
<details>
<summary>Click to Reveal Answer</summary>

A **skipped job** wasn't in the pipeline because the change couldn't affect it; its report is absent **by design**. A **missing report** belongs to an in-scope job that left none, so there's **no evidence it passed**. The saved **scope** artifact tells them apart.

A missing report fails the run (**QG1**) because **what isn't known can't pass**: the job may have crashed before running any tests.
</details>

---

#### Q73: [Agent-Generated Reporting] What are the four typical ways an agent-written summary goes wrong?
**Keywords:** invented numbers, invented causes, omissions, false reassurance
<details>
<summary>Click to Reveal Answer</summary>

1. **Invented numbers.**
2. **Invented causes.**
3. **Omissions** (leaving out a failure or a waiting story).
4. **False reassurance** (implying all is well when something failed).

The ReportWriter's rules (REP1 to REP4) match these, each with checks RP1 to RP5.
</details>

---

#### Q74: [Agent-Generated Reporting] Who does what in agent-generated reporting, and why does a failed summary trigger a fallback instead of failing the pipeline?
**Keywords:** code collects and counts, agent writes, code checks, `key_facts.py`, fallback summary, results still valid
<details>
<summary>Click to Reveal Answer</summary>

**Code collects and counts** (`facts.py`, `key_facts.py`); the **agent writes**; **code checks** what it wrote. Counting and arithmetic are where models make mistakes, so the agent only copies numbers like `total_tests`.

The summary **isn't the test result**; the run's results are still valid. Blocking a merge over wording would be wrong, and publishing a bad summary worse, so a **code-written fallback** replaces it. A person still reads summaries.
</details>

---

### Intermediate (Application)

#### Q75: [Agents in CI/CD] A tester changes the designer's prompt template, and the replay-mode pipeline stays green. Why, and what else is needed?
**Hint:** Which replies did replay mode use?
**Keywords:** saved replies from old prompt, new instructions untried, generate mode, gates, human review, commit new saved replies
<details>
<summary>Click to Reveal Answer</summary>

Replay mode uses **saved replies produced by the old prompt**, so the new instructions **haven't been tried**; green only shows nothing existing broke. A **generate-mode** run must produce new replies, which go through the **gates and a human review** before they're committed as new saved replies.
</details>

---

#### Q76: [Agent Chains on Code Changes] A scoped pipeline for a US-312 change is green. Your lead asks, "So everything's fine?" How do you answer?
**Hint:** What was out of scope?
**Keywords:** only what the change touched, US-311, API, contracts, UI not in scope, too little worse than too much, full runs on main and schedule
<details>
<summary>Click to Reveal Answer</summary>

No. The scoped run checked **only what the change touched**: one story, with no API or UI jobs. US-311 (waiting for the PO), the API, contracts and UI weren't in scope. **Running too little** is worse than too much, because a broken change can merge green. **Full runs on main and on a schedule** are the safety net, and the saved scope shows exactly what was checked.
</details>

---

#### Q77: [Automated Playwright Execution] Failing UI tests took about 5.6 s each and passing ones about 0.5 s. Why? And what keeps generated tests honest and debuggable in CI?
**Hint:** Auto-waiting on a mismatch.
**Keywords:** auto-waits, 5-second timeout, `check_generated.py`, regenerate and compare, traces and screenshots on failure only, reruns visible
<details>
<summary>Click to Reveal Answer</summary>

`expect(...).to_have_text` **auto-waits**: it returns as soon as the text matches, but on a mismatch keeps checking until its **5-second timeout**.

To keep tests honest and debuggable:
- **`check_generated.py`** regenerates each file from the design and fails if anything differs (no hand edits).
- Keep **screenshots, traces and videos only on failure**, inside `reports/`, with `when: always`.
- Use **ID-based test names** for traceability, and make **reruns visible** as flaky.
</details>

---

#### Q78: [Consolidated Validation] In the blocked-plan run, the verdict listed four QG1 "missing report" findings before the QG3 blocked plan. What's the problem, and how did the gate catch `flaky_500` when the API tests passed?
**Hint:** Root cause ordering; non-retrying sources.
**Keywords:** later stages skipped, reports genuinely missing, root cause last, chase symptoms, causes first, QG2 contracts, QG5 retries
<details>
<summary>Click to Reveal Answer</summary>

The plan gate failed, so later stages were skipped and their reports were genuinely missing. But the **root cause (QG3) came last**, so a reader may chase crashed jobs that never crashed. Order findings so **causes come first**.

Under `flaky_500`, the **contract tests, which don't retry, failed (QG2)**, and **QG5** reported that five API requests needed a retry. Together they show the API fails its first request after every start. Every source counts equally.
</details>

---

#### Q79: [Agent-Generated Reporting] The bad summary said "40 checks ran". A subtle summary correctly diagnosed "off by one" but was still rejected. Explain both.
**Hint:** RP1, and REP1's "only facts".
**Keywords:** RP1, 40 not in facts, 47 tests, 6 API requests, added number $50.00, added cause, REP1, possible causes labelled
<details>
<summary>Click to Reveal Answer</summary>

**"40 checks ran":** **RP1** found 40 isn't in the facts. The run had **47 tests** (39 unit, 6 UI, 2 contract) plus **6 API requests**.

**The subtle summary** added a number ($50.00) and a cause that **weren't in the facts**, which **REP1** forbids. A correct guess today is the same habit as a confident wrong one tomorrow. If diagnoses are wanted, put the evidence in the facts and allow clearly labelled "possible causes". (IDs are removed before RP1 counts numbers, and checked separately by RP2.)
</details>

---

### Advanced (Deep Dive)

#### Q80: [Multi-Agent CI/CD] A merge request changes `prompts.py` while the Coupon API is flaky. Walk through what the pipeline should do, job by job, and what the merge request finally shows.
**Hint:** Scope, replay, gates before actions, retries, non-retrying checks, verdict, report.
**Keywords:** shared file, all stories, replay mode, exit codes, gate-plans first, retry once and record, contracts don't retry, QG2, QG5, FAIL, when: always, fallback summary, generate mode for new prompt
<details>
<summary>Click to Reveal Answer</summary>

1. **Scope:** `prompts.py` is a **shared file**, so `select_scope.py` selects **all stories** and writes `reports/scope.json`.
2. **Agent chain (replay mode):** runs deterministically; `run_chain_ci.py` returns the worst state. US-311 is WAITING (exit 3, allowed as a warning). `retry: exit_codes` applies only to ERROR (2).
3. **Gate before action:** `gate-plans` validates plans (RQ, then AO) before `api-tests`.
4. **API tests:** fresh mock per test case, allow-list checked, timeouts and 5xx retried **once and recorded**. Tests may pass after retries.
5. **Contracts:** the verifier **doesn't retry**, so it catches the 500s.
6. **UI tests:** Playwright image, JUnit XML, `check_generated.py`, evidence on failure.
7. **Consolidated verdict:** **FAIL** with **QG2** (contracts) and **QG5** (repeated retries), causes first, facts saved beside it.
8. **Report stage (`when: always`):** ReportWriter summary checked by RP1 to RP5; a code-written **fallback** replaces it if it fails. `notify-on-failure` runs because the pipeline failed.

Also, replay mode didn't try the **new prompt**. A **generate-mode** run, gates and human review are needed before new saved replies are committed. People decide the merge; nobody overrides a FAIL quietly.
</details>

---

## Day 5 (Friday): Project 3 Review

### Beginner (Foundational)

#### Q81: [Review] What three properties should hold at every step of an agentic QE pipeline?
**Keywords:** no output before a gate, gate inputs independent of the agent, every gate says why
<details>
<summary>Click to Reveal Answer</summary>

1. **No agent output is used before a gate checks it.**
2. **Every gate's inputs are independent of the agent** (story, spec, oracle, approvals, contracts).
3. **Every gate says why**, with a rule ID, the item and the reason.
</details>

---

#### Q82: [Review] What are the six review criteria for a Project 3 pipeline?
**Keywords:** gates, independence, tested checks, failure behaviour, traceability, human checkpoints
<details>
<summary>Click to Reveal Answer</summary>

**Gates, independence, tested checks, failure behaviour, traceability and human checkpoints.** Independence can undo strength on every other criterion.
</details>

---

#### Q83: [Review] What is an evidence pack, and why must it include a run that should fail?
**Keywords:** commands and files proving each claim, known bug, finding names the bug, checks work
<details>
<summary>Click to Reveal Answer</summary>

An evidence pack is the **commands and files that prove each claim** about a pipeline. It must include a **run with a known bug** and the finding that names it, because a pipeline that has only been shown green **hasn't shown it can catch anything**.
</details>

---

#### Q84: [Review] What are the four parts of a review finding?
**Keywords:** criterion or rule, evidence, impact, fix and test
<details>
<summary>Click to Reveal Answer</summary>

1. **Criterion or rule.**
2. **Evidence**, specific enough to find quickly.
3. **Impact:** what would go wrong in practice.
4. **Fix:** what to change, where, and **the test that keeps it fixed**.

Findings are ordered by impact.
</details>

---

#### Q85: [Review] Why are rule IDs (R2, P4, RQ7, AO3, QG1 and so on) so important in this week's pipeline?
**Keywords:** vocabulary of every review, gate says why, traceable findings
<details>
<summary>Click to Reveal Answer</summary>

**Rule IDs are the vocabulary of every review.** Every gate reports the rule ID, the item and the reason, so a failure can be traced to an exact check and a reviewer can write a precise finding without reading the code.
</details>

---

#### Q86: [Review] Name the five places to look first when reviewing a pipeline.
**Keywords:** where expectations come from, exit codes under a known bug, gates' tests, absence, human checkpoints
<details>
<summary>Click to Reveal Answer</summary>

1. **Where expectations come from.**
2. **The exit codes under a known bug.**
3. **The gates' tests**, including a known-good case.
4. **What happens when something is absent.**
5. **The human checkpoints.**
</details>

---

#### Q87: [Review] What does "independence" mean in review, and why can weakness there undo every other strength?
**Keywords:** expectations and checks not dependent on agent or system under test, copied expectations, tests pass the bugs
<details>
<summary>Click to Reveal Answer</summary>

**Independence** means expectations and checks **don't depend on the agent or the system under test**. If expectations are copied from the system under test, the gates check against wrong answers, and the tests **pass the bugs they copied**, however good the gates, exit codes and reports are.
</details>

---

#### Q88: [Review] What pattern do most of the week's fixes share?
**Keywords:** check with an independent input, test for the check
<details>
<summary>Click to Reveal Answer</summary>

**A check with an independent input, plus a test for the check.** For example: the oracle for totals, the catalogue for prices, the approval file for story changes, contracts for consumers, each with tests that prove the check can fail.
</details>

---

#### Q89: [Review] What is a known gap, and why record it as a finding?
**Keywords:** limit of the pipeline, owner, next step, hidden limits, surprises after the demo
<details>
<summary>Click to Reveal Answer</summary>

A **known gap** is a limit of the pipeline recorded as a finding, **with an owner and a next step**. Hidden limits become surprises after the demo; recorded ones show the pipeline has been tested honestly.
</details>

---

#### Q90: [Review] Why is "test RQ-07 fails" a weak finding? What should a finding name instead?
**Keywords:** symptom, cause, root cause, upstream, "the planner copied expectations"
<details>
<summary>Click to Reveal Answer</summary>

It describes a **symptom**. A good finding traces to the **cause**, often **upstream**, for example "**the planner copied expectations**". The **root cause** is the first failure that explains the others, and it's usually where the fix belongs.
</details>

---

#### Q91: [Review] What four things should a good Project 3 demonstration show?
**Keywords:** clean run, caught bug, limit, the people
<details>
<summary>Click to Reveal Answer</summary>

**A clean run, a caught bug, a limit and the people** (the human checkpoints).
</details>

---

#### Q92: [Review] Name two common mistakes in a pipeline review and their fixes.
**Keywords:** review that's a summary, no failing run, symptoms, hidden limits, unprioritised, no owner
<details>
<summary>Click to Reveal Answer</summary>

Any two of:
- **A review that's a summary:** use rubric criteria, each with evidence.
- **No failing run in the evidence:** include a run with a known bug and its finding.
- **Findings about symptoms:** trace each to its cause.
- **Hidden limits:** list known gaps with owners.
- **Unprioritised findings:** order by impact.
- **No owner or next step:** every finding has a fix and a test.
</details>

---

#### Q93: [Review] What is a mutation matrix, and how does it help a review?
**Keywords:** which checks catch which deliberate bugs, `detect.py`, survivors, control row
<details>
<summary>Click to Reveal Answer</summary>

A **mutation matrix** is a table of **which checks catch which deliberate bugs** (built by `detect.py`). In a review it's evidence that checks work: a clean control row, killed mutants, and named **survivors** that become findings (like `round_down`).
</details>

---

#### Q94: [Review] Where are the human checkpoints in this week's pipeline?
**Keywords:** PO answers questions, PO approves proposals, review of agent outputs, sample of DONE stories, new saved replies, merge decision
<details>
<summary>Click to Reveal Answer</summary>

- The **PO answers** blocking findings (WAITING_FOR_PO).
- The **PO approves** enhancement proposals in the approval file.
- People **review agent outputs**: findings, assertion targets, summaries.
- A **sample of DONE stories** gets human review every run.
- New **saved replies** from generate mode are reviewed before they're committed.
- People make the **merge decision**; the verdict informs it.
</details>

---

### Intermediate (Application)

#### Q95: [Review] In the course pipeline's review, why does F1 have the most impact, and where does its fix belong?
**Hint:** Which mutant survived every check?
**Keywords:** round_down, passes every check, upstream, designer's instructions, `max_cases`, $50.01 case, hand edit blocked
<details>
<summary>Click to Reveal Answer</summary>

A rounding bug (**`round_down`**) **passes every check**, so it would ship. The fix belongs **upstream**, in the **designer's instructions or `max_cases`**, so the design includes a **$50.01** case. Adding it to the plan by hand is **blocked by the gate**, correctly, because every request must belong to a designed test case. The course pipeline's own most serious gap is in the design, not the code.
</details>

---

#### Q96: [Review] A plan's API tests fail against a correct API because the planner was given pasted staging responses. Write this as a proper finding.
**Hint:** Criterion, evidence, impact, fix (with test).
**Keywords:** independence, RQ7/AO3, evidence with file and rule, impact passes bugs, fix inputs, test for the check
<details>
<summary>Click to Reveal Answer</summary>

- **Criterion:** Independence (RQ7 / AO3 / AO4).
- **Evidence:** the planner's prompt includes staging responses; the plan's $50.01 total (45.00) and error message disagree with the story; it fails a correct API and passes `round_down`.
- **Impact:** tests freeze the API's bugs in place, and correct code may be "fixed" to match.
- **Fix:** remove system output from the planner's inputs so expectations come only from test cases and the oracle; keep AO3/AO4 blocking; add a validator test with a copied-expectations plan that must be blocked.

It names the cause (copied expectations), not the symptom (failing tests).
</details>

---

#### Q97: [Review] You're reviewing a teammate's Project 3 and every screenshot in their evidence pack is green. What do you ask for, and why?
**Hint:** Can it go red?
**Keywords:** run with a known bug, finding names the bug, exit codes under the bug, gates' tests, absence
<details>
<summary>Click to Reveal Answer</summary>

Ask for **a run with a known bug** (for example a mock mutant or a broken page threshold) and the **finding that names it**, plus the **exit codes under that bug** and the **gates' tests**. Also ask what happens when a report or reply is **absent**. A pipeline only ever shown green hasn't shown it can catch anything.
</details>

---

#### Q98: [Review] Reviewers keep noticing the same problem in an agent's outputs during human review. What should you do?
**Hint:** Turn repeated observations into code.
**Keywords:** read one output from every agent, new gate rule, rule ID, test for the check, upstream instructions
<details>
<summary>Click to Reveal Answer</summary>

Turn **what reviewers keep noticing into a new gate rule**, with a rule ID and a test for it (a known-good and a known-bad case). If the problem comes from the agent's inputs or instructions, fix it **upstream** too, with a versioned change. Keep **reading one output from every agent**, because people still find what checks can't.
</details>

---

#### Q99: [Review] Why should a Project 3 demonstration show something the pipeline can't catch? Give an example of a limit from this week.
**Hint:** Blind spots written beside checks.
**Keywords:** honest limit, reason, fix that would close it, AO4 substring, schema can't see behaviour, summary checks countable claims only
<details>
<summary>Click to Reveal Answer</summary>

Showing a limit honestly, **with its reason and the fix that would close it**, proves the pipeline has really been tested, and it's what reviewers trust most.

Examples: **AO4** is a substring check, so an expected error of "Spend" passes; a **schema can't see behaviour** (the boundary bug); **summary checks see countable claims only**, so a misleading emphasis can pass; a **scoped** green run says nothing about unscoped stories.
</details>

---

### Advanced (Deep Dive)

#### Q100: [Agentic QE] In an interview: "Agents write our tests now. Why should we trust any of it?" Defend an agentic QE pipeline using this week's work.
**Hint:** Use the six review criteria, each with evidence.
**Keywords:** gates, independence, tested checks, failure behaviour, traceability, human checkpoints, evidence pack, known gaps
<details>
<summary>Click to Reveal Answer</summary>

You don't trust the agents; you trust **what checks them**, and you show the evidence:
- **Gates:** no output is used before a gate (`check_reply`, `check_findings`, `check_data`, `check_script`, `check_requests`, `review_plan`, summary checks), each saying why with rule IDs.
- **Independence:** expectations come from the story, oracle, catalogue, spec, approvals and consumer contracts, never from the agent or the system under test.
- **Tested checks:** golden runs, validator tests with good and bad examples, and a mutated mock with a clean control row prove the checks can fail.
- **Failure behaviour:** FAILED vs ERROR vs WAITING with their own exit codes, retries in one place and recorded, missing reports fail, a consolidated PASS/WARN/FAIL verdict.
- **Traceability:** AC → finding → approved proposal → test case → data → test function, with handoffs saved per run.
- **Human checkpoints:** the PO decides requirement changes and questions, people review samples, new saved replies and summaries, and people own the merge.

Then show a clean run, a caught bug, a **known gap** (for example `round_down` before the $50.01 fix) and the people. That honesty is the strongest evidence.
</details>
