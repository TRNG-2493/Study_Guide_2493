# Weekly Knowledge Check: [Week9-Agentic-Quality-Engineering] — Tuesday: Test Design & Automation Agents

**Covers:** Requirements analysis agent · Requirements enhancement agent · Test case design agent · Test data generation agent · Playwright script generation agent · Mapping agent output to executable tests

**Questions:** 50 · **Formats:** Multiple Choice, True/False, Code Prediction, Fill-in-the-Blank

---

## Part 1: Multiple Choice

### 1. What is the job of the RequirementsAnalyst?
- [ ] A) Rewrite unclear acceptance criteria into clear ones
- [ ] B) Find problems that would stop exact test design, and ask the PO a question for each
- [ ] C) Design test cases for every acceptance criterion
- [ ] D) Decide what the product should do when a story is unclear

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Find problems that would stop exact test design, and ask the PO a question for each

**Explanation:** The analyst **finds and asks**, like a proofreader with a red pen. It never rewrites, answers its own questions or invents criteria.
- **Why others are wrong:**
  - A) Rewording is the *enhancer's* job, and even then only as proposals.
  - C) Test design belongs to TestCaseDesigner.
  - D) Product decisions belong to the PO.
</details>

---

### 2. Which finding type describes "Search results should appear fast"?
- [ ] A) Ambiguous
- [ ] B) Missing
- [ ] C) Untestable
- [ ] D) Conflict

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Untestable

**Explanation:** "Fast" has no number, so no result can pass or fail. It is a failed *T* (Testable) in INVEST.
- **Why others are wrong:**
  - A) Ambiguous means two readings are possible, e.g. "10 items": units or products?
  - B) Missing means a case isn't covered, e.g. US-205's second coupon.
  - D) Conflict means two criteria disagree.
</details>

---

### 3. Which findings send a story to WAITING_FOR_PO in the analysis step?
- [ ] A) All findings
- [ ] B) Ambiguous and missing
- [ ] C) Untestable and conflict
- [ ] D) None; findings never block

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Untestable and conflict

**Explanation:** No test can be designed until those are answered. Ambiguous and missing findings travel with the story instead.
- **Why others are wrong:**
  - A) Blocking on everything would stop almost every story.
  - B) These are exactly the types that *continue*.
  - D) US-311's untestable finding does block it, before any design call.
</details>

---

### 4. Why does `lint_story.py` run **before** the analyst agent?
- [ ] A) Because the agent can't read stories without it
- [ ] B) Fixed-pattern problems (vague words, thresholds) are found by code for free, and rule A6 makes the agent cover them
- [ ] C) Because the linter replaces the agent for most stories
- [ ] D) To reformat the CSV

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Fixed-pattern problems (vague words, thresholds) are found by code for free, and rule A6 makes the agent cover them

**Explanation:** "Code first": code finds the certain problems instantly and reliably; its notes go into the prompt as evidence.
- **Why others are wrong:**
  - A) The agent reads the story directly; the notes are extra input.
  - C) The linter can't find *gaps*, which is the agent's real value.
  - D) Reformatting is ingestion's job.
</details>

---

### 5. The linter finds nothing wrong with US-315, yet the analyst raises a finding. Why?
- [ ] A) The analyst is hallucinating
- [ ] B) The linter only matches known patterns; a gap (how long a saved cart is kept) is about what *isn't* written
- [ ] C) The linter crashed
- [ ] D) US-315 contains the word "should"

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The linter only matches known patterns; a gap (how long a saved cart is kept) is about what *isn't* written

**Explanation:** A word list can't find what's not there. Don't treat the linter's silence as "no problems".
- **Why others are wrong:**
  - A) The finding is a real gap.
  - C) The linter ran and correctly printed "no notes".
  - D) US-315 has no vague words or thresholds.
</details>

---

### 6. Why is the analysis handoff step named `0-analyse`?
- [ ] A) Because it has zero findings
- [ ] B) Because it runs before Monday's `1-design`, so saved files still sort in pipeline order
- [ ] C) Because it is optional
- [ ] D) Because it uses run-000

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Because it runs before Monday's `1-design`, so saved files still sort in pipeline order

**Explanation:** The trail `runs/run-002/<story>/` reads 0-analyse, 1-design, 2-data in order.
- **Why others are wrong:**
  - A) US-205 has three findings in its `0-analyse` handoff.
  - C) It is a real step that can stop a story.
  - D) Tuesday's work uses `run-002`.
</details>

---

### 7. What is the core rule of the Requirements Enhancement lesson?
- [ ] A) Agents may change requirements if the change is small
- [ ] B) Agents may propose changes to requirements; only people may make them
- [ ] C) Enhancement replaces the need for a PO
- [ ] D) Proposals marked `needs_po: false` are applied automatically

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Agents may propose changes to requirements; only people may make them

**Explanation:** Like a lawyer's tracked changes: proposals show old and new wording, and the PO accepts or rejects each.
- **Why others are wrong:**
  - A) Even small rewordings can move a boundary ("over $100" → "$100 or more").
  - C) The PO's approval file is the human gate.
  - D) The workplace scenario shows why auto-applying "pure rewording" is dangerous.
</details>

---

### 8. Rule EN3 requires that a proposal's `original` field is…
- [ ] A) A short summary of the criterion
- [ ] B) The criterion's exact text, character for character
- [ ] C) The finding's question
- [ ] D) The PO's name

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The criterion's exact text, character for character

**Explanation:** It lets code confirm the proposal is about the real text, and lets `apply_proposals` refuse to overwrite a criterion that changed since the proposal was made.
- **Why others are wrong:**
  - A) A paraphrase fails EN3 on purpose.
  - C) The question belongs to the finding.
  - D) `approved_by` is in the approval file.
</details>

---

### 9. Code flagged PROP-2 on US-205 ("Codes are not case-sensitive, so "save10" works like "SAVE10""). Why was that partly luck?
- [ ] A) EN4 detects new behaviours written in words
- [ ] B) EN4 only flags new *numbers*; it found "10" in the example codes, not the invented rule
- [ ] C) PROP-2 had no `finding_id`
- [ ] D) PROP-2's `original` didn't match

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) EN4 only flags new *numbers*; it found "10" in the example codes, not the invented rule

**Explanation:** With the example removed ("Codes are not case-sensitive."), the check returned `[]`. Code catches new numbers; people catch new rules.
- **Why others are wrong:**
  - A) That is exactly what EN4 *can't* do.
  - C) PROP-2 linked FIND-2 correctly.
  - D) Its `original` matched AC3 exactly.
</details>

---

### 10. What is an **advisory gate**?
- [ ] A) A gate that blocks every reply
- [ ] B) A check whose result informs a human decision instead of blocking automatically
- [ ] C) A gate run only in CI
- [ ] D) A gate that an AI decides to apply

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) A check whose result informs a human decision instead of blocking automatically

**Explanation:** `check_proposals` is advisory: every proposal goes to the PO anyway, so its problems are shown to her as notes.
- **Why others are wrong:**
  - A) Blocking gates are what `check_reply` and `check_priorities` are.
  - C) Where a gate runs doesn't make it advisory.
  - D) Gates are code, not AI decisions.
</details>

---

### 11. What does `apply_proposals` do with a proposal that isn't mentioned in the PO's approval file?
- [ ] A) Applies it, because it wasn't rejected
- [ ] B) Skips it; silence means no
- [ ] C) Raises an error
- [ ] D) Sends it back to the enhancer

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Skips it; silence means no

**Explanation:** Only IDs in `approved` are applied. Rejected or undecided proposals are left out.
- **Why others are wrong:**
  - A) Treating silence as approval would bypass the human gate.
  - C) Errors are raised only for an approval for the wrong story.
  - D) There is no automatic loop back to the agent.
</details>

---

### 12. The PO edits AC4 in the tracker after the enhancer ran. What does `apply_proposals` do with PROP-3 (which targets AC4)?
- [ ] A) Overwrites the PO's newer edit
- [ ] B) Records "PROP-3 NOT applied: AC4 has changed since the proposal"
- [ ] C) Merges both texts
- [ ] D) Deletes AC4

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Records "PROP-3 NOT applied: AC4 has changed since the proposal"

**Explanation:** A proposal is applied only if the criterion's text still equals `original`, so the PO's newer edit is safe.
- **Why others are wrong:**
  - A) That is exactly the stale-text risk the guard prevents.
  - C) / D) The function never merges or deletes criteria.
</details>

---

### 13. Why does `apply_proposals` use `copy.deepcopy(story)`?
- [ ] A) To make the code faster
- [ ] B) So the original story (v1) is never changed; v2 is a separate version
- [ ] C) To remove the change record
- [ ] D) Because JSON can't be edited in place

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) So the original story (v1) is never changed; v2 is a separate version

**Explanation:** "Never edit v1; make v2." Keeping v1 lets you diff versions with `difflib`.
- **Why others are wrong:**
  - A) Copying adds work.
  - C) The change record is added, not removed.
  - D) Python dicts loaded from JSON are editable; the copy is a design choice.
</details>

---

### 14. Using **2-value** boundary value analysis, which values must be tested for "$50.00 or more"?
- [ ] A) $49.00 and $51.00
- [ ] B) $49.99 and $50.00
- [ ] C) $50.00 and $50.01
- [ ] D) $0.00 and $50.00

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) $49.99 and $50.00

**Explanation:** The boundary value is $50.00; its closest neighbour in the adjacent partition is one cent less, $49.99. 3-value BVA adds $50.01.
- **Why others are wrong:**
  - A) These are near the edge but not the edge; they can miss an off-by-one-cent bug.
  - C) $50.01 is in the *same* partition; it is the 3-value addition.
  - D) $0.00 isn't a neighbour of the boundary.
</details>

---

### 15. For US-312's "10 or more items", what is the closest neighbour of the boundary?
- [ ] A) 9.99 items
- [ ] B) 9 items
- [ ] C) 11 items
- [ ] D) 0 items

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 9 items

**Explanation:** Counts are whole numbers, so the neighbour is one item less. The unit of "closest neighbour" is one cent for money and one item for counts.
- **Why others are wrong:**
  - A) You can't have fractional items.
  - C) 11 is on the same side of the boundary.
  - D) 0 isn't adjacent to the boundary.
</details>

---

### 16. Why does the coverage matrix take its rows from the **story**, not the design?
- [ ] A) Stories are shorter
- [ ] B) An AC the design forgot would never appear if rows came from the design
- [ ] C) The design has no AC ids
- [ ] D) The PO requires it

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) An AC the design forgot would never appear if rows came from the design

**Explanation:** Starting from the story means every AC appears, so "NOT COVERED" can be shown.
- **Why others are wrong:**
  - A) Length isn't the reason.
  - C) Test cases do have `ac_ids`.
  - D) It is a design choice for completeness.
</details>

---

### 17. Monday's US-205 design passes `check_reply` against v2. Why is it still wrong?
- [ ] A) It has invented ACs
- [ ] B) It is stale: made for v1, it keeps an AC4 question v2 has answered and has no test for the PO's decision
- [ ] C) It has too many test cases
- [ ] D) Its JSON is invalid

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) It is stale: made for v1, it keeps an AC4 question v2 has answered and has no test for the PO's decision

**Explanation:** Rule checks can't see staleness. The fix is to record `story_version` in the design handoff and check it before later steps use it.
- **Why others are wrong:**
  - A) / C) / D) It passes R1–R4, so none of these apply.
</details>

---

### 18. When the `max_cases` budget is tight, what should be kept first?
- [ ] A) Positive cases at round numbers
- [ ] B) Boundary cases, because they find the most bugs per test
- [ ] C) Cases for cosmetic issues
- [ ] D) Duplicate cases for safety

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Boundary cases, because they find the most bugs per test

**Explanation:** Then merge overlapping positives, prefer an open question to a weak test, or ask the PO to raise the budget with a reason.
- **Why others are wrong:**
  - A) Positives can be merged; a boundary case can stand in for one.
  - C) Cosmetic cases are low priority.
  - D) Testing the same thing twice adds little.
</details>

---

### 19. Which test technique best suits "a second code is refused" (behaviour that depends on what happened before)?
- [ ] A) Boundary value analysis
- [ ] B) Equivalence partitioning
- [ ] C) Decision table testing
- [ ] D) State transition testing

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** D) State transition testing

**Explanation:** No coupon → one coupon applied → a second attempt is a sequence of states.
- **Why others are wrong:**
  - A) BVA suits thresholds.
  - B) EP suits lists of valid and invalid inputs.
  - C) Decision tables suit rules that combine conditions.
</details>

---

### 20. Why does the test data contract give each item a SKU and quantity but **no price**?
- [ ] A) Prices change too often to store
- [ ] B) So the agent chooses products but can't invent prices; the catalogue is the only source of prices
- [ ] C) Because JSON can't store decimals
- [ ] D) To keep replies short

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) So the agent chooses products but can't invent prices; the catalogue is the only source of prices

**Explanation:** The checker reads the same `products.csv`, so agent and checker share one source of truth.
- **Why others are wrong:**
  - A) Price changes are handled by re-running `check_data`, not by omitting prices.
  - C) JSON can store `"45.00"` as a string.
  - D) Brevity is a side effect, not the reason.
</details>

---

### 21. What is a **test oracle**, and why must it be independent of the data agent?
- [ ] A) An AI that predicts bugs; it must be a different model
- [ ] B) The source that decides whether a result is correct; if the agent produced both data and expected results, you'd be checking it against itself
- [ ] C) A database of past test runs
- [ ] D) The locator map

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The source that decides whether a result is correct; if the agent produced both data and expected results, you'd be checking it against itself

**Explanation:** `oracle.py` is a few lines written by a person from the story's rule and reviewed. It should be much simpler than the system it checks.
- **Why others are wrong:**
  - A) The oracle is plain, reviewed code.
  - C) Past runs aren't the oracle; the requirement is.
  - D) The locator map is a contract between page and tests.
</details>

---

### 22. In the bad data reply, TC-205-01 gets **both** D3 (items total $105.00) and D4 (rule gives $94.50, agent expects $90.00). What does that tell you?
- [ ] A) The oracle is wrong
- [ ] B) The agent's expected total was written for the cart it *meant* to choose, not the cart it actually chose
- [ ] C) The catalogue is missing a product
- [ ] D) The story changed

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The agent's expected total was written for the cart it *meant* to choose, not the cart it actually chose

**Explanation:** Its numbers agreed with its intention, not its data. The oracle, working from the real $105.00 cart, gives $94.50.
- **Why others are wrong:**
  - A) $105.00 × 0.9 = $94.50 is correct.
  - C) An unknown SKU would be D2.
  - D) The story didn't change.
</details>

---

### 23. When should test data come from **code** rather than an agent?
- [ ] A) When the data needs variety and realistic names
- [ ] B) When it must satisfy an exact rule (a precise sum, a boundary, a fixed format)
- [ ] C) Never; agents are always better
- [ ] D) Only for personal data

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) When it must satisfy an exact rule (a precise sum, a boundary, a fixed format)

**Explanation:** `make_cart` finds an exact $49.99 cart in milliseconds, for free, the same way every run. Use agents for judgement and variety, and check both.
- **Why others are wrong:**
  - A) That is what agents are good for.
  - C) `make_cart` found the same carts the agent chose, at no cost.
  - D) Personal data should never be used; rule D5.
</details>

---

### 24. US-312's "10 items" question (units or products?) is still open. Which data choice is correct under both readings?
- [ ] A) 10 units of one product
- [ ] B) 10 different products, one of each
- [ ] C) 5 units of 2 products
- [ ] D) Skip the test entirely

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 10 different products, one of each

**Explanation:** That is 10 units *and* 10 products, so the expected result (free gift wrap) is the same under both readings.
- **Why others are wrong:**
  - A) That is the case that depends on the PO's answer; leave it as a question.
  - C) That is 10 units but only 2 products, so the readings disagree.
  - D) The boundary can still be tested safely with B.
</details>

---

### 25. Why is `expect(locator).to_have_text("$45.00")` better than `time.sleep(2)` followed by a check?
- [ ] A) `expect` runs only once, so it's faster
- [ ] B) Web-first assertions retry until the condition is met (default 5 s timeout), so they wait exactly as long as needed
- [ ] C) `time.sleep` doesn't work in Playwright
- [ ] D) `expect` skips the check if the element is missing

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Web-first assertions retry until the condition is met (default 5 s timeout), so they wait exactly as long as needed

**Explanation:** A fixed sleep is too long when the page is fast and too short when it's slow, which makes tests slow and flaky.
- **Why others are wrong:**
  - A) `expect` retries; it doesn't check only once.
  - C) `time.sleep` works; it is just a bad idea.
  - D) A missing element fails the assertion after the timeout.
</details>

---

### 26. Why does `check_script.py` use Python's `ast` module instead of searching the text for "sleep"?
- [ ] A) `ast` runs the script safely
- [ ] B) `ast` reads the code's structure, so it finds real function definitions and method calls, not words in comments or strings
- [ ] C) Text search is not allowed in Python
- [ ] D) `ast` makes the script faster

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `ast` reads the code's structure, so it finds real function definitions and method calls, not words in comments or strings

**Explanation:** A comment mentioning `sleep` doesn't count as a call. The checker never runs the script, so it is safe on any agent-written code.
- **Why others are wrong:**
  - A) `ast` parses code; it never runs it.
  - C) `re` searches are used elsewhere in the same checker (PW4, PW7).
  - D) The script isn't changed.
</details>

---

### 27. What is the main advantage of **mapping** over generating scripts with an agent?
- [ ] A) Mapping can handle any step, however unusual
- [ ] B) The step library is reviewed once, and every test built from it inherits that review; mapping is also deterministic and free
- [ ] C) Mapping uses a larger model
- [ ] D) Mapping doesn't need test case IDs

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) The step library is reviewed once, and every test built from it inherits that review; mapping is also deterministic and free

**Explanation:** "Map what's regular; generate (and review) what isn't." Generated scripts need a call, a check, a run and a review each.
- **Why others are wrong:**
  - A) Mapping handles only steps the library knows; unusual steps are reported.
  - C) Mapping uses no model at all.
  - D) The mapper names functions from test case IDs.
</details>

---

### 28. What does the mapper do with a test case that has one step it can't map?
- [ ] A) Generates the test without that step
- [ ] B) Guesses the closest library entry
- [ ] C) Skips the whole test case and reports every unmapped step
- [ ] D) Sends the step to the ScriptWriter automatically

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Skips the whole test case and reports every unmapped step

**Explanation:** A test with a missing step would run and mean nothing. US-315's sign-in steps were listed as NOT GENERATED for people to decide on.
- **Why others are wrong:**
  - A) A partial test is worse than no test.
  - B) Guessing is exactly what the mapper must never do.
  - D) Using the ScriptWriter for gaps is a *human* decision.
</details>

---

## Part 2: True / False

### 29. True or False: The RequirementsAnalyst should answer its own questions when the answer seems obvious ("codes are probably case-sensitive").
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** A guess written into a finding becomes a "fact" for every agent downstream. The analyst finds and asks; the PO decides.
</details>

---

### 30. True or False: Rule A4 requires every finding's question to end with a question mark.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** It stops findings that only complain ("This is vague.") without asking anything the PO can answer.
</details>

---

### 31. True or False: An invented "2 seconds" in an acceptance criterion is easier to catch than the same invented number in a test case.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** It is *harder*: an enhanced story looks official, so an invented number there becomes the requirement, and every test treats it as real.
</details>

---

### 32. True or False: When TestCaseDesigner needs to do more in a chain, the first move is to edit its instructions.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** It is a tested, versioned agent (v1.1). Add gates around it first; only if the gates show a pattern of failures do you make v1.2 with a changelog.
</details>

---

### 33. True or False: In Python, `17.49 + 25.00 + 7.50 == 49.99` evaluates to `True`.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Floats are binary fractions, so the sum is `49.989999999999995`. Use `Decimal("...")` built from strings for money.
</details>

---

### 34. True or False: Test data checked once, when first planned, stays valid until the story changes.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** A mug price change from $12.50 to $13.00 made three of five carts wrong without touching the data file. Run `check_data` on every pipeline run.
</details>

---

### 35. True or False: Generated Playwright scripts should be treated as untrusted code: checked before running and run only against test environments.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** Running a script lets it do whatever it contains. A static check can also reject unneeded imports such as `os`, `subprocess` or `requests` in a UI test.
</details>

---

### 36. True or False: When the shop renames its Apply button, you should hand-edit each of the 50 generated tests.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** Change the source (the locator map) once and regenerate. Hand-edits are overwritten or left inconsistent.
</details>

---

### 37. True or False: A test that passes the static gate and passes its run is proven to catch the bug it was written for.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** False

**Explanation:** You must make it fail on purpose. Changing `cents < 5000` to `cents <= 5000` made TC-205-02 fail with "expected $45.00, actual $50.00", proving it catches the off-by-one.
</details>

---

### 38. True or False: Running the mapper twice on the same design produces a byte-for-byte identical test file.
- [ ] True
- [ ] False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** True

**Explanation:** The mapper is deterministic; `md5sum` gave the same fingerprint both times. That makes golden generated files and clean Git diffs possible.
</details>

---

## Part 3: Code Prediction

### 39. What does this print?
```python
from decimal import Decimal
print(Decimal("17.49") + Decimal("25.00") + Decimal("7.50"))
```
- [ ] A) `49.989999999999995`
- [ ] B) `49.99`
- [ ] C) `50.0`
- [ ] D) `TypeError`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `49.99`

**Explanation:** `Decimal` built from strings represents decimal amounts exactly.
- **Why others are wrong:**
  - A) That is the *float* result.
  - C) The sum isn't $50.00.
  - D) Adding `Decimal` values is valid.
</details>

---

### 40. What does `Decimal(17.49)` (built from a float, not a string) produce?
- [ ] A) `17.49`
- [ ] B) `17.5`
- [ ] C) `17.489999999999998436805981327779591083526611328125`
- [ ] D) An error

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `17.489999999999998436805981327779591083526611328125`

**Explanation:** It faithfully copies the float's binary error. Always build decimals from strings.
- **Why others are wrong:**
  - A) Only `Decimal("17.49")` gives exactly 17.49.
  - B) No rounding happens.
  - D) It is valid, just wrong for money.
</details>

---

### 41. Using the oracle (SAVE10 at ≥ $50.00 gives 10% off, rounded with `ROUND_HALF_UP` to cents), what are `expected_total(Decimal("50.01"), "SAVE10")` and `expected_total(Decimal("49.99"), "SAVE10")`?
- [ ] A) `45.00` and `44.99`
- [ ] B) `45.01` and `49.99`
- [ ] C) `45.009` and `49.99`
- [ ] D) `45.01` and `44.99`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `45.01` and `49.99`

**Explanation:** $50.01 × 0.9 = $45.009, rounded half-up to $45.01. $49.99 is below the threshold, so it is unchanged.
- **Why others are wrong:**
  - A) / D) Discounting $49.99 is the classic "applied below the threshold" mistake.
  - C) `quantize` rounds to whole cents.
</details>

---

### 42. What does `translate` return for each step, given `re.fullmatch` and the pattern `Add items totalling \$(\d+\.\d{2})` / `Enter (\S+)`?
```text
1) "Add items totalling $49.99"
2) "Add items totalling $50"
3) "Enter SAVE10 now"
```
- [ ] A) code, code, code
- [ ] B) code, `None`, `None`
- [ ] C) code, code, `None`
- [ ] D) `None`, `None`, code

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) code, `None`, `None`

**Explanation:** Step 1 becomes `page.goto(shop_url + "?subtotal=49.99")`. Step 2 has no cents, so `\d{2}` fails. Step 3 has an extra word, and `fullmatch` requires the whole step to match.
- **Why others are wrong:**
  - A) / C) `re.search` might match those partially, but that would be a silent guess.
  - D) Step 1 matches exactly.
</details>

---

### 43. `check_script` runs on this agent reply. Which rule IDs fire?
```python
import time

def test_save10_on_50(page):
    page.goto("http://localhost:8000/cart.html?subtotal=50.00")
    page.locator("#coupon").fill("SAVE10")
    page.locator("text=Apply").click()
    time.sleep(2)
    assert "45" in page.content()
```
- [ ] A) PW1 only
- [ ] B) PW2, PW3 (sleep), PW3 (locator), PW5, PW7
- [ ] C) PW4 and PW6 only
- [ ] D) No problems

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) PW2, PW3 (sleep), PW3 (locator), PW5, PW7

**Explanation:** No TC id in the name (PW2), a fixed wait and raw locators (PW3 twice), a plain `assert` instead of `expect` (PW5), and a hard-coded URL (PW7).
- **Why others are wrong:**
  - A) The code is valid Python, so PW1 passes.
  - C) No `page.get_by_...` calls exist for PW4 to check, and PW6 runs only when `expect(` is present.
  - D) It breaks five rules.
</details>

---

### 44. The page's second-coupon rule is removed and `pytest -q tests/test_us_205.py` is run on the five mapped tests. What is the result?
- [ ] A) `5 passed`
- [ ] B) `1 failed, 4 passed`, with `test_tc_205_05` failing
- [ ] C) `5 failed`
- [ ] D) `1 failed, 4 passed`, with `test_tc_205_02` failing

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `1 failed, 4 passed`, with `test_tc_205_05` failing

**Explanation:** Only TC-205-05 tests a second coupon. The traceability table turns that into "AC4 of US-205 is broken."
- **Why others are wrong:**
  - A) The test was proven able to fail.
  - C) The other four tests don't touch AC4.
  - D) TC-205-02 tests the $50.00 boundary.
</details>

---

## Part 4: Fill-in-the-Blank

### 45. The INVEST checklist judges story quality; its letter **T** stands for _____.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** Testable

**Explanation:** An "untestable" finding, like US-311's "fast", is a failed T.
</details>

---

### 46. Python's _____ module compares two lists of lines and its `unified_diff` function produces the same format as `git diff`.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `difflib`

**Explanation:** It shows US-205 v1 against v2: lines starting with `-` were removed, `+` were added. Compare versions line by line before trusting them.
</details>

---

### 47. To round $45.009 up to $45.01, the oracle uses `.quantize(Decimal("0.01"), rounding=_____)`.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `ROUND_HALF_UP`

**Explanation:** It rounds a half-cent up, matching Week 8's TC-04 case.
</details>

---

### 48. A named list of the locators tests may use, acting as a contract between the page and the tests, is called a _____ _____.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** locator map

**Explanation:** `locators.json` uses user-facing locators (`get_by_label`, `get_by_role`) and test IDs. Rule PW4 checks the agent copied from it exactly.
</details>

---

### 49. Writing tests as plain-language keywords that a library maps to code is called _____-driven testing.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** keyword

**Explanation:** It is the same idea as Week 6's Cucumber step definitions. The difference today is that an agent writes the plain-language side.
</details>

---

### 50. In the mapper, `translate` uses `re._____` so that a partial match is never a silent guess.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `fullmatch`

**Explanation:** `re.search` would match "Enter SAVE10" inside "Enter SAVE10 now" and drop "now". The overlap test also proves each expected result matches exactly one pattern.
</details>
