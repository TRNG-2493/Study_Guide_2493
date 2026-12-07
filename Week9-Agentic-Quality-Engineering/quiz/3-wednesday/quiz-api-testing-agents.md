# Weekly Knowledge Check: [Week9-Agentic-Quality-Engineering] — Wednesday: API Testing Agents

**Covers:** API testing agent architecture · Testing agents against mocked APIs · Request generation · Response validation · Schema validation · Contract testing · Agent output validation

**Questions:** 50 · **Formats:** Multiple Choice, True/False, Code Prediction, Fill-in-the-Blank

---

## Part 1: Multiple Choice

### 1. What is the core rule of this week's API testing agent architecture?
- [ ] A) The agent sends requests and judges its own results
- [ ] B) The agent plans requests; code sends them and checks the responses
- [ ] C) Code plans requests; the agent sends them
- [ ] D) The agent sends requests only to production

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The agent plans requests; code sends them and checks the responses

**Explanation:** The agent never sends requests or judges its own results. That separation gives safety, repeatability and independent verdicts.
- **Why others are wrong:**
  - A) Marking its own work removes the independent verdict.
  - C) Planning is the agent's job; sending is code's.
  - D) Agent-planned tests never run in production.
</details>

---

### 2. Which is **not** one of the three reasons given for separating planning from acting?
- [ ] A) Safety: a plan is data that can be checked before anything happens
- [ ] B) Repeatability: a checked plan can be rerun and compared
- [ ] C) Independent verdicts: code checks responses against expectations written before the call
- [ ] D) Speed: the agent can send requests faster than code

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) Speed: the agent can send requests faster than code

**Explanation:** The three reasons are safety, repeatability and independent verdicts. Speed isn't one of them.
- **Why others are wrong:**
  - A), B), C) These are exactly the three stated reasons.
</details>

---

### 3. In the Coupon API spec, what does a **409** mean when applying a coupon?
- [ ] A) The coupon code isn't recognised
- [ ] B) The cart doesn't exist
- [ ] C) The request conflicts with the cart's current state: it already has a coupon
- [ ] D) The subtotal is under $50.00

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) The request conflicts with the cart's current state: it already has a coupon

**Explanation:** MDN describes 409 as a conflict with the target resource's current state, which fits "this cart already has a coupon".
- **Why others are wrong:**
  - A) An unknown code is 400.
  - B) No such cart is 404.
  - D) Under $50.00 is 422.
</details>

---

### 4. Why does the API return **422** for a subtotal under $50.00?
- [ ] A) The request body is malformed
- [ ] B) The request was understood and valid but can't be processed, and repeating it unchanged fails the same way
- [ ] C) The server crashed
- [ ] D) The coupon was applied twice

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The request was understood and valid but can't be processed, and repeating it unchanged fails the same way

**Explanation:** The cart doesn't qualify. The spec makes this design choice explicit and testable; another team might use 400 for all of them.
- **Why others are wrong:**
  - A) A malformed body (no `code`) is 400.
  - C) Server crashes are 5xx.
  - D) A second coupon is 409.
</details>

---

### 5. Why is `safety.py` an **allow-list** rather than a block-list?
- [ ] A) Allow-lists are shorter
- [ ] B) It refuses everything except named hosts and methods, so a new or unexpected host is refused by default
- [ ] C) Block-lists can't hold IP addresses
- [ ] D) The agent writes the allow-list

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) It refuses everything except named hosts and methods, so a new or unexpected host is refused by default

**Explanation:** A block-list only stops what someone remembered to list. The config allows hosts `127.0.0.1` and `localhost`, and methods GET and POST.
- **Why others are wrong:**
  - A) Length isn't the reason.
  - C) Either list can hold any host.
  - D) The allow-list lives in a config file people control.
</details>

---

### 6. Why does the agent's plan contain only **paths**, not full URLs?
- [ ] A) URLs are too long for the model
- [ ] B) The executor builds the URL from configuration, so a plan can't point at the wrong server and runs unchanged on a mock or test environment
- [ ] C) Paths are easier to hash
- [ ] D) The spec has no base path

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The executor builds the URL from configuration, so a plan can't point at the wrong server and runs unchanged on a mock or test environment

**Explanation:** Plans contain paths, not hosts. The host comes from configuration and is checked by the allow-list.
- **Why others are wrong:**
  - A) Length isn't the concern; safety is.
  - C) Hashing is unrelated.
  - D) The spec's `base_path` is `/api`.
</details>

---

### 7. Where should agent-planned API tests run?
- [ ] A) In production, read-only
- [ ] B) On a mock and in test environments, with the allow-list naming those hosts
- [ ] C) Anywhere the agent chooses
- [ ] D) Only on a developer's laptop

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) On a mock and in test environments, with the allow-list naming those hosts

**Explanation:** Even read-only requests in production can cost money, use rate limits or expose data. Credentials never go into prompts.
- **Why others are wrong:**
  - A) Read-only still has costs and risks.
  - C) The agent never chooses the host.
  - D) Test environments in CI are fine too.
</details>

---

### 8. By Martin Fowler's list of test doubles, why is `mock_api.py` really a **fake** rather than a stub?
- [ ] A) It returns the same canned answer for every request
- [ ] B) It is a working, simplified implementation with real coupon rules and state
- [ ] C) It records calls for later verification
- [ ] D) It runs only in production

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) It is a working, simplified implementation with real coupon rules and state

**Explanation:** A fake is needed when the double must apply rules. Monday's `stand_in.py`, which returns saved replies, is a stub for the model.
- **Why others are wrong:**
  - A) Canned answers describe a stub.
  - C) Recording calls describes a spy or mock in Fowler's sense.
  - D) It runs on `127.0.0.1` only.
</details>

---

### 9. In mutation testing, what does it mean for a mutant to **survive**?
- [ ] A) The mutant crashed the mock
- [ ] B) No check fails when the mutant is switched on, so it is a bug your tests would miss
- [ ] C) Every check failed
- [ ] D) The mutant was removed from the list

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) No check fails when the mutant is switched on, so it is a bug your tests would miss

**Explanation:** A survivor points to a specific gap in the plan or upstream. If a check fails, the mutant is "killed".
- **Why others are wrong:**
  - A) A crash would show up as ERROR, which counts as caught.
  - C) That means the mutant was killed.
  - D) Survivors stay in the list; they are the interesting ones.
</details>

---

### 10. A plan scored "Killed 8 of 8", but its **control** row (correct API) showed `functional`. What does that mean?
- [ ] A) The plan is perfect
- [ ] B) The plan fails against a correct API, so it fails with or without a bug; the score is meaningless
- [ ] C) The mock is broken
- [ ] D) The plan needs more mutants

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The plan fails against a correct API, so it fails with or without a bug; the score is meaningless

**Explanation:** A detection rate needs a clean control row (NOTHING). `detect.py` now refuses to score such a plan.
- **Why others are wrong:**
  - A) "A perfect score you can't trust."
  - C) The control is the *correct* mock; the plan is wrong.
  - D) More mutants wouldn't fix a dirty control.
</details>

---

### 11. Why did the `round_down` mutant survive the original plan?
- [ ] A) The schema allowed it
- [ ] B) Every planned amount divided exactly (90.00, 45.00, 54.00), so rounding never happened
- [ ] C) The executor retried it
- [ ] D) It was blocked by the allow-list

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Every planned amount divided exactly (90.00, 45.00, 54.00), so rounding never happened

**Explanation:** Cart C5001 ($50.01) gives $45.009: 45.01 half-up, 45.00 rounded down. A request expecting 45.01 kills it. The lasting fix belongs upstream, in the designer's boundary choice.
- **Why others are wrong:**
  - A) The schema checks shape; both totals are well-formed strings.
  - C) Retries only affect 5xx and timeouts.
  - D) BLOCKED requests never reach the API.
</details>

---

### 12. Why was `flaky_500` caught by the contract verifier but **not** by the functional check?
- [ ] A) The contract has stricter values
- [ ] B) The executor retries once on a server error and the retry succeeds; the contract verifier doesn't retry, so it sees the 500
- [ ] C) Functional checks ignore status codes
- [ ] D) The contract runs on production

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The executor retries once on a server error and the retry succeeds; the contract verifier doesn't retry, so it sees the 500

**Explanation:** Retries hide persistent failures. Note them, count them, and keep a check that doesn't retry.
- **Why others are wrong:**
  - A) Contracts use *loose* rules, not exact values.
  - C) RS1 checks status first.
  - D) Everything runs against the mock.
</details>

---

### 13. What is **mock drift**?
- [ ] A) A mock whose port changes between runs
- [ ] B) The mock and the real API behaving differently, so passing tests against the mock mean nothing
- [ ] C) Jitter in mock response times
- [ ] D) A mock that adds extra fields

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The mock and the real API behaving differently, so passing tests against the mock mean nothing

**Explanation:** Guard against it by checking the mock with the same contracts and schemas, running the plan against a test environment regularly, and keeping the mock small and built from the spec.
- **Why others are wrong:**
  - A) A free port each run is normal.
  - C) Timing isn't drift.
  - D) Additive fields can be safe; drift is about diverging behaviour.
</details>

---

### 14. Why does TC-205-05 become **two** requests that must stay in order?
- [ ] A) The API needs authentication first
- [ ] B) The first applies SAVE10 and the second tries again; swapped, nothing would test the refusal
- [ ] C) The spec requires a GET before every POST
- [ ] D) Two requests double the coverage score

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The first applies SAVE10 and the second tries again; swapped, nothing would test the refusal

**Explanation:** It tests that a second coupon is refused (409). Five US-205 test cases became six requests.
- **Why others are wrong:**
  - A) The mock has no authentication.
  - C) No such rule exists.
  - D) Coverage isn't scored by request count.
</details>

---

### 15. Where must a plan's **expected values** come from (rule RQ7)?
- [ ] A) From a previous response of the API
- [ ] B) From the test cases, and so from the story
- [ ] C) From the agent's best guess
- [ ] D) From the schema

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) From the test cases, and so from the story

**Explanation:** Copying expectations from a response would freeze whatever the API does, bugs included.
- **Why others are wrong:**
  - A) That is what made the "copied plan" dangerous.
  - C) Guesses aren't an oracle.
  - D) A schema describes shape, not expected values.
</details>

---

### 16. A plan expects **201** for applying a coupon. Which rule catches it?
- [ ] A) RQ3: method and path
- [ ] B) RQ4: body fields
- [ ] C) RQ5: the expected status must be one the spec lists for that endpoint
- [ ] D) RQ6: numbering

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) RQ5: the expected status must be one the spec lists for that endpoint

**Explanation:** 201 is a real HTTP status, but this endpoint never returns it, so the test could never pass.
- **Why others are wrong:**
  - A) The method and path can still be valid.
  - B) The body can still be correct.
  - D) Numbering is unrelated.
</details>

---

### 17. Which plan mistake passes **all** of RQ1 to RQ7?
- [ ] A) A request to `/orders/1`
- [ ] B) A body with an extra `discount` field
- [ ] C) Using valid cart C100 for the $50.00 boundary test case
- [ ] D) Expecting status 201

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Using valid cart C100 for the $50.00 boundary test case

**Explanation:** The gate checks that a plan *fits the spec*, not that it *tests the right thing*. Wrong-but-valid carts, wrong-but-listed statuses and missing test cases need meaning checks.
- **Why others are wrong:**
  - A) RQ3 rejects paths not in the spec.
  - B) RQ4 requires exactly the listed body fields.
  - D) RQ5 rejects it.
</details>

---

### 18. A POST that applies a coupon times out and the executor retries it. What can go wrong?
- [ ] A) Nothing; POSTs are always idempotent
- [ ] B) The first attempt may have applied the coupon, so the retry gets 409 and a correct API looks broken
- [ ] C) The allow-list blocks the retry
- [ ] D) The schema check crashes

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The first attempt may have applied the coupon, so the retry gets 409 and a correct API looks broken

**Explanation:** A timeout doesn't prove the request had no effect. State-changing requests aren't idempotent, so retries must be limited and recorded.
- **Why others are wrong:**
  - A) This POST changes state.
  - C) The host and method are still allowed.
  - D) A 409 error body is well-formed.
</details>

---

### 19. In what order does `check_response` check the five layers?
- [ ] A) Values, fields, body, content type, status
- [ ] B) Status, content type, JSON body, fields present, exact values
- [ ] C) Schema, contract, status, values, headers
- [ ] D) Content type, status, values, fields, body

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Status, content type, JSON body, fields present, exact values

**Explanation:** RS1 status, RS2 content type, RS3 JSON, RS4 fields present, RS5 values exact.
- **Why others are wrong:**
  - A) You can't check values before knowing the body is JSON.
  - C) Schema and contract are separate checks, not RS layers.
  - D) Status comes first.
</details>

---

### 20. Why does a wrong **status** not stop the checks, while a wrong **content type** does?
- [ ] A) Status is less important
- [ ] B) With a wrong status the body usually explains what happened; if the response isn't JSON, its fields can't be read at all
- [ ] C) Content type is checked by the allow-list
- [ ] D) The spec says so

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) With a wrong status the body usually explains what happened; if the response isn't JSON, its fields can't be read at all

**Explanation:** For the boundary bug, TC-205-02 shows both a wrong status and the error body that explains it.
- **Why others are wrong:**
  - A) Status is RS1, the first check.
  - C) The allow-list checks host and method only.
  - D) It is a design choice in the checker.
</details>

---

### 21. What is the difference between **FAIL**, **ERROR** and **BLOCKED** in the executor's results?
- [ ] A) They are synonyms
- [ ] B) FAIL: wrong answer; ERROR: no usable answer (e.g. timeout twice); BLOCKED: refused by the allow-list and never sent
- [ ] C) FAIL: timeout; ERROR: wrong answer; BLOCKED: 404
- [ ] D) BLOCKED means waiting for the PO

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) FAIL: wrong answer; ERROR: no usable answer (e.g. timeout twice); BLOCKED: refused by the allow-list and never sent

**Explanation:** Each has a different owner. Under the `slow` mutant, timed-out rows are ERROR, not FAIL.
- **Why others are wrong:**
  - A) Treating them as the same sends people to the wrong place.
  - C) This swaps FAIL and ERROR.
  - D) WAITING_FOR_PO is Monday's chain state.
</details>

---

### 22. Why does each test case get a **fresh mock**?
- [ ] A) To make runs slower and more realistic
- [ ] B) So no test case depends on another's leftovers; on a shared mock, TC-205-04 failed with 409
- [ ] C) Because the mock crashes after one request
- [ ] D) To change the port

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) So no test case depends on another's leftovers; on a shared mock, TC-205-04 failed with 409

**Explanation:** TC-205-05 had already applied a coupon to C60, so a correct API made TC-205-04 fail. Isolation matters.
- **Why others are wrong:**
  - A) Speed isn't the goal.
  - C) The mock handles many requests.
  - D) The port is incidental.
</details>

---

### 23. Before calling a FAIL an **API bug**, what three things do you check the expectation against?
- [ ] A) The schema, the contract and the mock
- [ ] B) The test case, the story's acceptance criterion and an independent oracle
- [ ] C) The previous run, the agent's reply and the logs
- [ ] D) The allow-list, the config and the spec

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The test case, the story's acceptance criterion and an independent oracle

**Explanation:** Only if all three agree with the expectation is the API wrong. Otherwise the plan is wrong.
- **Why others are wrong:**
  - A) These check shape and consumer needs, not the expected value.
  - C) Previous runs and the agent's reply aren't independent.
  - D) These govern safety and form.
</details>

---

### 24. The `missing_discount` bug passed response validation but failed **schema** validation. Why?
- [ ] A) The schema has exact values
- [ ] B) No US-205 test case lists `discount` in its expected body, but the schema requires every field in every cart response
- [ ] C) The response wasn't JSON
- [ ] D) The status was wrong

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) No US-205 test case lists `discount` in its expected body, but the schema requires every field in every cart response

**Explanation:** "A schema checks shape; response validation checks values. Use both."
- **Why others are wrong:**
  - A) Schemas describe types and formats, not exact values.
  - C) The body was valid JSON, just missing a field.
  - D) The status was still 200.
</details>

---

### 25. Why can't the schema catch the **boundary** bug?
- [ ] A) The schema is too strict
- [ ] B) The buggy API returns a well-formed 422 error object; the shape is right, only the behaviour is wrong
- [ ] C) The boundary bug crashes the mock
- [ ] D) The schema isn't run on error responses

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The buggy API returns a well-formed 422 error object; the shape is right, only the behaviour is wrong

**Explanation:** "A well-formed wrong answer is still well-formed." Business rules need functional checks.
- **Why others are wrong:**
  - A) Strictness doesn't help with meaning.
  - C) It returns a normal response.
  - D) Error responses are checked against the error schema.
</details>

---

### 26. When is `additionalProperties: false` **harmful**?
- [ ] A) In the API team's own schema
- [ ] B) As a consumer check, because a harmless additive field (like `currency`) would fail tests that don't depend on it
- [ ] C) Never
- [ ] D) Only for error objects

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) As a consumer check, because a harmless additive field (like `currency`) would fail tests that don't depend on it

**Explanation:** It's right for the provider's exact description, wrong for a consumer's needs. Contract testing handles the consumer's side.
- **Why others are wrong:**
  - A) That is where it is *useful*.
  - C) The `add_currency` change shows the harm.
  - D) The concern applies to any consumer-side check.
</details>

---

### 27. Why did `add_currency` **fail the schema but pass the contract**?
- [ ] A) The contract was out of date
- [ ] B) The provider's strict schema allows no extra fields; the checkout page doesn't read `currency`, so its contract doesn't mention it
- [ ] C) `currency` was the wrong type
- [ ] D) The contract ignores all fields

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The provider's strict schema allows no extra fields; the checkout page doesn't read `currency`, so its contract doesn't mention it

**Explanation:** Adding a field can't break what a consumer reads. The contract correctly passed a safe change.
- **Why others are wrong:**
  - A) The contract was correct for what the consumer reads.
  - C) The problem was an *extra* field, not a type.
  - D) The contract checks the fields the consumer reads.
</details>

---

### 28. `missing_discount` passed checkout-ui's contract. Why did `verify_all.py` still fail?
- [ ] A) `verify_all.py` is stricter about values
- [ ] B) The email-receipt consumer reads `discount`, and its contract says so
- [ ] C) The mock was restarted
- [ ] D) checkout-ui's contract was skipped

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The email-receipt consumer reads `discount`, and its contract says so

**Explanation:** Verifying against every consumer catches a change that is safe for one and breaking for another. `verify_all.py` exits 1 so a pipeline can stop.
- **Why others are wrong:**
  - A) It uses the same loose rules.
  - C) Every interaction gets a fresh provider anyway.
  - D) Both contracts were checked.
</details>

---

### 29. Who should **own** a consumer's contract?
- [ ] A) The provider team
- [ ] B) The consumer team, because only they know which fields their code reads
- [ ] C) The AI agent
- [ ] D) The QA lead alone

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The consumer team, because only they know which fields their code reads

**Explanation:** A contract written by the provider describes what the provider *assumes*, which is the gap contracts exist to close. Providers run them on every change.
- **Why others are wrong:**
  - A) That defeats the purpose.
  - C) Agents can *draft* contracts from consumer code, but don't own them.
  - D) Ownership sits with the consuming team.
</details>

---

### 30. The **copied plan** passed every RQ rule. Why was it still wrong?
- [ ] A) It used a disallowed host
- [ ] B) Its expectations came from an older staging build, so its $50.01 total and an error message disagreed with the story, and it skipped TC-205-05
- [ ] C) It had invalid JSON
- [ ] D) It used the wrong numbering

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Its expectations came from an older staging build, so its $50.01 total and an error message disagreed with the story, and it skipped TC-205-05

**Explanation:** Form was fine; meaning wasn't. It even passed the `round_down` bug, freezing it in place.
- **Why others are wrong:**
  - A) / C) / D) Any of these would have failed an RQ rule.
</details>

---

## Part 2: True / False

### 31. True or False: By default, Python's `requests` library times out after 30 seconds.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** By default requests don't time out, so a server that never answers can hang the code. Every request must set a timeout (the config uses 5 seconds).
</details>

---

### 32. True or False: A plan that agrees with the API's bug is more dangerous than one that fails.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** It passes, so nobody investigates. It freezes the bug in place, and a developer who "fixes" correct code to match it makes the bug permanent.
</details>

---

### 33. True or False: The API returns `"total": 90.0` and the plan expects `"90.00"`. This should PASS because the values are numerically equal.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Comparisons are exact, including type. A number where a string was expected is a type change that can break consumers.
</details>

---

### 34. True or False: When every functional test passes against the `flaky_500` mock, there is nothing worth reporting.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Five of six requests needed a retry. A retry that succeeds is still a symptom of a real bug.
</details>

---

### 35. True or False: A schema generated from the API's current responses is a reliable description of correct behaviour.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Generated schemas describe current behaviour, bugs included. Review them against the spec.
</details>

---

### 36. True or False: Contract tests use loose rules like `money` rather than exact values like `"90.00"`.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** So they fail only when a consumer would break. Exact values would turn the contract into a functional test that breaks whenever a business rule changes.
</details>

---

### 37. True or False: Contract testing catches the `boundary` bug.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Contracts check statuses and loose field rules, not business rules. Boundaries belong to the functional tests the ApiRequestPlanner plans.
</details>

---

### 38. True or False: A reviewer agent's comments should be treated as notes, not as decisions.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** A reviewer agent can share blind spots with the planner and isn't repeatable. It advises; it never decides.
</details>

---

### 39. True or False: When a plan is blocked for an AO3 problem, a simple retry with the same inputs usually fixes it.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Meaning problems usually come from misleading inputs or instructions (like pasted staging responses). Fix the inputs or instructions instead.
</details>

---

## Part 3: Code Prediction

### 40. `endpoint_for` turns a spec path template into a regular expression. What does `/carts/{cart_id}/coupon` become?
- [ ] A) `^/carts/(.*)/coupon$`
- [ ] B) `^/carts/([^/]+)/coupon$`
- [ ] C) `/carts/\w/coupon`
- [ ] D) `^/carts/{cart_id}/coupon$`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `^/carts/([^/]+)/coupon$`

**Explanation:** `[^/]+` matches one or more non-slash characters, so the placeholder matches exactly one path segment and can't swallow extra segments.
- **Why others are wrong:**
  - A) `.*` could match `C100/extra/stuff`.
  - C) `\w` matches a single character and has no anchors.
  - D) Braces would be matched literally.
</details>

---

### 41. Which strings does the schema pattern `^[0-9]+\.[0-9]{2}$` accept? `"90.00"`, `"4.50"`, `"90.0"`, `"90"`
- [ ] A) All four
- [ ] B) `"90.00"` and `"4.50"` only
- [ ] C) `"90.00"` only
- [ ] D) `"90.0"` and `"90"` only

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `"90.00"` and `"4.50"` only

**Explanation:** It needs one or more digits, a dot, and exactly two digits. It also rejects any number type.
- **Why others are wrong:**
  - A) `"90.0"` has one decimal digit; `"90"` has none.
  - C) `"4.50"` also matches.
  - D) These are exactly the ones rejected.
</details>

---

### 42. The mock is started with the `boundary` mutant and the plan runs. Which test case fails?
```python
minimum_ok = (Decimal(CARTS[cart_id]) > Decimal("50.00") if "boundary" in bugs
              else Decimal(CARTS[cart_id]) >= Decimal("50.00"))
```
- [ ] A) TC-205-01 ($100.00)
- [ ] B) TC-205-02 ($50.00)
- [ ] C) TC-205-03 ($49.99)
- [ ] D) All of them

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) TC-205-02 ($50.00)

**Explanation:** With `>`, exactly $50.00 no longer qualifies, so only the boundary case fails, with exactly the predicted problems.
- **Why others are wrong:**
  - A) $100.00 > $50.00 still qualifies.
  - C) $49.99 is refused either way.
  - D) Only the value *on* the boundary is affected.
</details>

---

### 43. What does this contract rule return for `"90.00"`, `90.0` and `"90.0"`?
```python
"money": lambda v: isinstance(v, str) and re.fullmatch(r"\d+\.\d{2}", v) is not None
```
- [ ] A) True, True, True
- [ ] B) True, False, False
- [ ] C) True, True, False
- [ ] D) False, False, False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) True, False, False

**Explanation:** `90.0` isn't a string, so `isinstance` fails. `"90.0"` is a string but has only one decimal digit.
- **Why others are wrong:**
  - A) / C) A float fails the `isinstance(v, str)` test.
  - D) `"90.00"` matches the rule.
</details>

---

### 44. `verify_all.py` ends with this line. A provider change breaks email-receipt but not checkout-ui. What exit code does it return?
```python
sys.exit(1 if broken else 0)
```
- [ ] A) 0
- [ ] B) 1
- [ ] C) 2
- [ ] D) It depends on checkout-ui

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 1

**Explanation:** Exit 1 means at least one consumer would break. A pipeline can stop on that, as Integrating Agents into CI/CD uses.
- **Why others are wrong:**
  - A) 0 means every consumer is safe.
  - C) Only 0 and 1 are used.
  - D) One broken consumer is enough.
</details>

---

## Part 4: Fill-in-the-Blank

### 45. In `/carts/{cart_id}/coupon`, `{cart_id}` is a _____ parameter.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** path

**Explanation:** It is a placeholder replaced by a real value, such as C100, giving `/carts/C100/coupon`.
</details>

---

### 46. A small, deliberate change made to a system to see whether the tests notice it is called a _____.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** mutant

**Explanation:** The mock's bug modes (`boundary`, `round_down`, `flaky_500`, …) are hand-made mutants, each a one-line, realistic mistake.
</details>

---

### 47. `schema_check.py` uses `Draft7Validator._____` to report every problem in one run instead of stopping at the first.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `iter_errors`

**Explanation:** Seeing everything wrong at once saves fixing one problem and rerunning to find the next.
</details>

---

### 48. In a contract, the setup requests for a **provider state** (e.g. "a cart that already has a coupon") are listed under the key _____.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `given`

**Explanation:** `verify_contract.py` runs `given` setup first on a fresh provider. Under `flaky_500`, a failed setup produced a misleading "200, expects 409", because setup wasn't checked.
</details>

---

### 49. The question of how you know the expected result independently of the system under test is called the test _____ problem.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** oracle

**Explanation:** Here, the story is the oracle, encoded by a person in `oracle.py` and in the story's quoted messages.
</details>

---

### 50. Breaking API changes should follow three steps: add, _____, remove.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** migrate

**Explanation:** Add the new field, let every consumer move over, then remove the old one. Consumers own contracts; providers run them on every change.
</details>
