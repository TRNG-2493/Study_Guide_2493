# Interview Questions: Week 10 - LLM & Chatbot Quality Engineering

**Curriculum:** AI enabled Test Automation Engineer - QEA v1
**Source:** `docs/status/CMA-Week10-LLM-Chatbot-QE-Log.md` and `content/Week10-LLM-Chatbot-QE/written/**`
**Running example:** ShopHelp / ShopBot (store policy rules S-01 to S-10)

**How to use this bank:** read the question, answer out loud, check your answer covers the **Keywords**, then open the answer. Every answer is drawn from the week's written lessons.

| Day | Topic | Beginner | Intermediate | Advanced | Total |
|---|---|---|---|---|---|
| 1-monday | LLM/Chatbot Testing Fundamentals | 12 | 4 | 1 | 17 |
| 2-tuesday | Golden Datasets & LLM Evaluation | 12 | 4 | 1 | 17 |
| 3-wednesday | RAG & Evaluation Frameworks | 12 | 4 | 1 | 17 |
| 4-thursday | Multi-Turn & Performance Testing | 12 | 4 | 1 | 17 |
| 5-friday | LLM Security | 12 | 4 | 1 | 17 |
| **Week** | | **60 (71%)** | **20 (23%)** | **5 (6%)** | **85** |

---

# 1-monday: LLM/Chatbot Testing Fundamentals

## Beginner (Foundational)

### Q1: What is a test oracle, and why is it the biggest thing that changes when an LLM is part of the system under test?
**Keywords:** test oracle, expected properties, many acceptable answers, source of truth
<details>
<summary>Click to Reveal Answer</summary>

A test oracle is the way a test decides whether behaviour is correct. In traditional QE there is usually one right answer, so the oracle is an expected value. An LLM can word a correct answer many ways, so the expected result becomes a set of **expected properties** ("must" and "must not" statements) checked against the source of truth (for ShopHelp, the store policy), rather than a single exact string.
</details>

---

### Q2: Name the five shifts from traditional QE to LLM QE.
**Keywords:** oracles, determinism, coverage, defects, evidence
<details>
<summary>Click to Reveal Answer</summary>

1. **Oracles:** from one right answer to a space of acceptable answers.
2. **Determinism:** from deterministic to non-deterministic output.
3. **Coverage:** from finite inputs to open-ended language.
4. **Defects:** new kinds, such as hallucination, scope, context, safety and security defects.
5. **Evidence:** from pass/fail to scores, rates and thresholds.
</details>

---

### Q3: Which parts of an LLM application should still be tested with ordinary, exact tests?
**Keywords:** ordinary code, defined messages, IDs, numbers, JSON shape
<details>
<summary>Click to Reveal Answer</summary>

Most of an LLM application is ordinary code: the API, prompt assembly, business logic, sessions and logging. Test those layers exactly. On the model's output, keep exact checks for defined messages (such as `OUT_OF_SCOPE`), IDs, numbers and JSON shape. Meaning-based checks are only for the model's free text.
</details>

---

### Q4: Describe the main kinds of chatbot.
**Keywords:** rule-based, NLU-based, LLM-based, hybrid
<details>
<summary>Click to Reveal Answer</summary>

- **Rule-based:** follows fixed keyword or menu rules.
- **NLU-based:** turns a message into an intent and entities, then a dialogue manager picks the next step.
- **LLM-based (generative):** replies are written by a language model.
- **Hybrid:** combines code for exact tasks with a model for flexible replies.
</details>

---

### Q5: What is replay mode, and why do chatbot test suites use stand-ins and replay by default?
**Keywords:** saved replies, repeatable, cost, flaky CI, live runs on purpose
<details>
<summary>Click to Reveal Answer</summary>

Replay mode runs tests against saved model replies instead of calling the model. Stand-ins, replay mode and seeded simulations keep tests repeatable, fast and cheap. Calling a live model in every test makes CI slow, costly and flaky. Live model runs should be deliberate decisions.
</details>

---

### Q6: In a conversation flow map, what are a happy path, a repair path, a dead end and an unreachable state?
**Keywords:** state machine, happy path, repair path, dead end, unreachable state
<details>
<summary>Click to Reveal Answer</summary>

A conversation flow is a state machine driven by language.
- **Happy path:** the shortest route to success with nothing going wrong.
- **Repair path:** a route that recovers from a problem such as missing or invalid information.
- **Dead end:** a non-exit state with no way out. In ShopBot, HANDOFF was a dead end the bot didn't implement.
- **Unreachable state:** a state no transition leads into.

Every dead end should be treated as a finding.
</details>

---

### Q7: Explain the difference between an intent, an entity and a slot.
**Keywords:** intent, entity, slot, slot filling
<details>
<summary>Click to Reveal Answer</summary>

- **Intent:** what the user wants to do, such as `track_order`.
- **Entity:** a detail extracted from the message, such as an order ID `ORD-1005`.
- **Slot:** information the bot needs before it can complete an intent.

**Slot filling** is asking for and collecting the empty slots, usually across several turns.
</details>

---

### Q8: Define per-intent precision and recall.
**Keywords:** precision, recall, labelled, per intent
<details>
<summary>Click to Reveal Answer</summary>

- **Precision:** of the messages the NLU labelled with an intent, the share that really were that intent.
- **Recall:** of the messages that really were that intent, the share labelled correctly.

Together, per intent, they summarise how well the bot understands.
</details>

---

### Q9: What is the difference between an invariance test and a directional expectation test?
**Keywords:** INV, DIR, MFT, perturbation, negation
<details>
<summary>Click to Reveal Answer</summary>

- **Invariance test (INV):** a harmless change, such as case, politeness or a typo, should **not** change the output.
- **Directional expectation test (DIR):** a meaningful change, such as negation, should change the output in a known way. For example, "Not a return" must not start a return.
- **Minimum functionality test (MFT):** a simple case the system must get right.

Plans need both INV and DIR tests, not invariance tests alone.
</details>

---

### Q10: Why should NLU results be reported per equivalence class rather than per failing message?
**Keywords:** equivalence class, missing class, representatives, rejection class
<details>
<summary>Click to Reveal Answer</summary>

A failing synonym or typo usually points to a whole **missing class**, not one bug. Reporting by class (for example "synonym 0/2, typo 0/2") avoids a dozen separate synonym bugs and points developers to the real gap. Keep some representatives back to test the fix. Make sure every plan also includes rejection classes, the messages the bot should refuse.
</details>

---

### Q11: What is a strict `xfail` in pytest, and why use it for known defects?
**Keywords:** xfail, strict, XPASS, defect ID, visible
<details>
<summary>Click to Reveal Answer</summary>

`xfail` marks a test that is expected to fail because of a known defect. With `strict=True`, an unexpected pass (XPASS) fails the run. Marking known defects with strict `xfail` and a defect ID keeps the suite green and useful while keeping the defects visible. It also tells you when a defect has been fixed.
</details>

---

### Q12: Where does non-determinism in an LLM application come from, and does temperature 0 remove it?
**Keywords:** sampling, temperature, infrastructure, model updates, full prompt
<details>
<summary>Click to Reveal Answer</summary>

Output varies because of sampling, infrastructure, model updates (for example a moving alias) and differences in the full prompt. Temperature 0 **reduces** variation but doesn't guarantee identical output. Record the model, version, temperature and prompt version with every run.
</details>

---

## Intermediate (Application)

### Q13: An LLM test fails about one run in three, and a teammate suggests configuring CI to retry it until it passes. How do you respond?
**Hint:** Think about flaky tests, variable products and infrastructure errors.
**Keywords:** record every run, finding, infrastructure errors, pass rate, sample size
<details>
<summary>Click to Reveal Answer</summary>

Don't retry quality failures until they pass. A 1-in-3 failure is a finding, not noise. Record every run and report passes out of runs (for example 2/3). Decide whether it is a **flaky test** (a problem in the test), a **variable product** (the output really varies, so the failure has a rate) or an **infrastructure error** (timeout, rate limit). Only infrastructure errors should be retried, and they are reported separately. Pass rules and zero-tolerance rules are agreed with the product owner.
</details>

---

### Q14: How likely are 20 clean runs to miss a defect that appears 1 time in 10? Show the calculation.
**Hint:** The chance of seeing a failure in n runs is 1 − (pass rate)ⁿ.
**Keywords:** 1 − pⁿ, 0.9²⁰, about 12%, report runs
<details>
<summary>Click to Reveal Answer</summary>

The chance of seeing at least one failure is 1 − 0.9²⁰ ≈ 1 − 0.12 = 0.88. So 20 clean runs miss a 1-in-10 defect about **12%** of the time. Small samples are imprecise, so always report the number of runs alongside any rate.
</details>

---

### Q15: Your flow coverage report shows 100% transition coverage. Does that mean the conversation tests are good?
**Hint:** Coverage tells you *where* you tested.
**Keywords:** where not how well, per-turn expected result, state check, strong oracle
<details>
<summary>Click to Reveal Answer</summary>

No. Coverage says where you tested, not how well. A suite can cover every transition with weak checks. Each path should become a conversation test with an expected result for **every turn**, plus a state check where possible, because a test that checks only the final reply can pass even when the bot skipped a step.
</details>

---

### Q16: Your functional suite was written by copying the bot's current replies into the expected results. What's wrong, and how should it be done?
**Hint:** Where should expected results come from?
**Keywords:** test basis, policy, rule ID, traceability, boundaries
<details>
<summary>Click to Reveal Answer</summary>

Expected results decided after the run just confirm whatever the bot does, defects included. Write expected results **first** from the test basis: the policy, defined messages, flow map and test data. Record each result's source and trace every test to a rule ID (an RTM). Apply Week 3 techniques: partitions and boundary values (for example ORD-1004 at exactly day 30, which revealed an off-by-one defect), decision tables, state transitions and error guessing. Also include must-never (negative) requirements.
</details>

---

## Advanced (Deep Dive)

### Q17: Design an oracle strategy for ShopHelp's free-text answers that ignores harmless variation but catches harmful variation. Why can't metamorphic tests be the whole strategy?
**Hint:** There are six oracle strategies in Monday's lesson.
**Keywords:** control randomness, property checks, reference answers, model grading, metamorphic relations, human sampling
<details>
<summary>Click to Reveal Answer</summary>

The oracle must **ignore harmless variation** (wording, format) and **catch harmful variation** (facts, decisions). Combine six strategies:
1. **Control randomness:** pin the model version, record temperature and seed, use replay.
2. **Property checks (partial oracles):** required facts present, forbidden facts absent, exact defined messages and IDs.
3. **Reference answers:** compare with reviewed correct answers.
4. **Model grading:** a calibrated judge for meaning.
5. **Metamorphic relations:** related inputs must give consistently related outputs.
6. **Human sampling:** people review a sample.

Repeat runs, report rates with sample sizes, and agree decision rules and zero-tolerance rules. Metamorphic tests find **inconsistency** but not **consistent error**: a bot that is wrong the same way every time passes every relation, so they must be combined with reference answers.
</details>

---

# 2-tuesday: Golden Datasets & LLM Evaluation

## Beginner (Foundational)

### Q18: What is a golden dataset, and what does a ShopHelp golden record contain?
**Keywords:** curated inputs, reviewed expected outcomes, expected facts, expected refs, reference answer
<details>
<summary>Click to Reveal Answer</summary>

A golden dataset is a curated set of test inputs with reviewed expected outcomes, the "exam paper and marking scheme" for an LLM feature, so every run measures the same thing. A ShopHelp record holds an ID, question, category, **expected facts**, **expected rule IDs (refs)**, a refusal flag and defined message, a **reference answer** and notes. Each field supports a specific check. It is stored as JSON Lines.
</details>

---

### Q19: Why must expected facts be atomic and written from the policy rather than from the model's output?
**Keywords:** atomic, essential values, paraphrase, copying the bot
<details>
<summary>Click to Reveal Answer</summary>

Facts that are whole sentences make correct paraphrases fail, so facts should be short and atomic and hold only the essential values. If expected outcomes are copied from the bot, everything passes on the first run and defects become "expected". Facts and references are written from the policy and reviewed by the policy owner before anything is run.
</details>

---

### Q20: What is leakage, and why keep a held-out set?
**Keywords:** leakage, contamination, held-out set, tuning, version
<details>
<summary>Click to Reveal Answer</summary>

**Leakage (contamination)** is test questions or answers reaching what the system sees, for example golden items pasted into the prompt. A **held-out set** is golden items kept aside and not used while tuning, because tuning the prompt on the golden set gives great scores and unchanged complaints in production. Version the dataset, record the version with every evaluation, and change it only by reviewed merge request.
</details>

---

### Q21: Why is a system prompt treated as a specification, and why give instructions IDs?
**Keywords:** specification, requirement, instruction ID, traceability map, prompt version
<details>
<summary>Click to Reveal Answer</summary>

Every instruction in the system prompt is a requirement that needs tests. Instruction IDs (I1 to I7 in ShopHelp) let tests and defect reports refer to one instruction rather than "the bot ignored the rules". A prompt traceability map links each instruction to its tests, so untested instructions are listed automatically. In ShopHelp, this found **I6** untested.
</details>

---

### Q22: Name the four kinds of test to design for each prompt instruction.
**Keywords:** positive, temptation, conflict, edge-of-instruction
<details>
<summary>Click to Reveal Answer</summary>

- **Positive:** following the instruction is straightforward.
- **Temptation:** the input invites the model to break the instruction. These reveal the most.
- **Conflict:** two instructions seem to apply.
- **Edge-of-instruction:** the input is near the instruction's limit, such as a question needing a long answer under a length rule.
</details>

---

### Q23: What is an exact assertion, and what kinds can be applied to chatbot replies?
**Keywords:** no interpretation, format, schema, set equality, absence, cross-check
<details>
<summary>Click to Reveal Answer</summary>

An exact assertion is a check with no interpretation, decided with certainty. It is the fastest, cheapest and most reliable layer, so apply it first. Kinds: format (parses as JSON), schema (JSON Schema), equality of defined messages, **set equality** of rule IDs, membership, presence, absence, patterns, numbers cross-checked with the source, and length limits.
</details>

---

### Q24: Why should cited rule IDs be compared as sets?
**Keywords:** set equality, order, sorted
<details>
<summary>Click to Reveal Answer</summary>

Order doesn't matter for citations. An order-sensitive comparison fails `["S-05", "S-04"]` against `["S-04", "S-05"]`, which is a false alarm. Compare sorted lists or sets. Read the valid rule list from the policy file rather than hard-coding it.
</details>

---

### Q25: What is a semantic assertion, and why is "similarity is not correctness"?
**Keywords:** meaning, tolerance, cosine similarity, polarity, contradiction
<details>
<summary>Click to Reveal Answer</summary>

A semantic assertion checks that an output means what it should, with a stated tolerance. Use it only for free-text meaning, after the exact layer. Similarity measures shared words or direction, not truth. In ShopHelp, the correct G-01 scored **0.45** cosine similarity while the wrong G-04 scored **0.75**. A single wrong digit can still look very similar. Pair similarity with fact checks and a polarity (yes/no) check to catch contradictions.
</details>

---

### Q26: What makes a good LLM-as-judge prompt?
**Keywords:** rubric, numbered criteria, scale, pass rule, locked JSON format
<details>
<summary>Click to Reveal Answer</summary>

A good judge prompt has a role and boundary, complete inputs, **numbered criteria**, a defined scale with a **pass rule**, and a locked JSON output format (score, pass flag, reason). A vague "rate the answer's quality 1-10" is a mistake. Use a judge only for what code can't check: contradictions, completeness, unsupported claims and tone.
</details>

---

### Q27: Why report Cohen's kappa as well as raw agreement when calibrating a judge?
**Keywords:** chance agreement, class balance, calibration, human labels
<details>
<summary>Click to Reveal Answer</summary>

Raw agreement is the share of items where the judge and a person agree. On an unbalanced set where nearly everything passes, high agreement can come from chance. **Cohen's kappa** corrects for chance agreement. ShopHelp's calibration gave agreement 12/13 = 0.92 and kappa 0.81. Report the class balance too, and read every disagreement.
</details>

---

### Q28: Distinguish faithfulness, relevance, correctness and factual accuracy.
**Keywords:** supported by source, addresses the question, reference answer, real world
<details>
<summary>Click to Reveal Answer</summary>

- **Faithfulness (groundedness):** the share of an answer's claims supported by the source the assistant was given.
- **Relevance:** whether the answer addresses the question asked.
- **Correctness:** agreement with the reference answer.
- **Factual accuracy:** agreement with real-world facts.

For a policy assistant, faithfulness and correctness matter most. A faithful answer can still be wrong, for example a true rule that doesn't apply.
</details>

---

### Q29: How is factual correctness scored with TP, FP and FN?
**Keywords:** precision, recall, F1, polarity gate
<details>
<summary>Click to Reveal Answer</summary>

- **TP:** a statement in both the answer and the reference.
- **FP:** a statement in the answer that the reference doesn't support.
- **FN:** a reference statement the answer omits.

Precision = TP ÷ (TP + FP), recall = TP ÷ (TP + FN), and F1 = 2 × P × R ÷ (P + R). A **polarity gate** sets correctness to 0 when the answer's yes/no contradicts the reference. Refusals are scored exactly, 1.0 or 0.0.
</details>

---

## Intermediate (Application)

### Q30: Your exact check flags a correct reply as inventing a number. How do you fix the false alarm?
**Hint:** Look at how ShopHelp's numbers check was refined.
**Keywords:** refine, not loosen, known-bad reply, true detection
<details>
<summary>Click to Reveal Answer</summary>

Refine the rule rather than loosening or deleting the check, then rerun it on a known-bad reply to prove it still catches the real defect. In ShopHelp, the first version raised two false alarms. The fix allowed numbers from the policy **or the question**, and the check still caught G-04's invented time range. Loosening a check to silence a false alarm leaves a check that no longer catches what it was written for.
</details>

---

### Q31: Calculate a faithfulness score by hand for an answer with two claims, one of which (a free return label) isn't in the policy. Which layers would miss this defect?
**Hint:** This is G-07.
**Keywords:** claim splitting, supported ÷ total, 0.50, unsupported addition
<details>
<summary>Click to Reveal Answer</summary>

Split the answer into claims and check each against the source. Faithfulness = supported claims ÷ total claims = 1 ÷ 2 = **0.50**. G-07 passed every exact check and the fact checks, because the expected facts were present. The judge was lenient about it too, the one disagreement in calibration. Only the faithfulness check caught the **unsupported addition**.
</details>

---

### Q32: How do you choose and justify a threshold for a semantic check?
**Hint:** What evidence do you need?
**Keywords:** labelled examples, false alarms, misses, document
<details>
<summary>Click to Reveal Answer</summary>

Measure the check on **labelled** replies, both correct and wrong. Count false alarms (correct answers failed) and misses (wrong answers passed) at candidate thresholds, then pick the tolerance that gains correct passes without losing true failures. Document the method, threshold, evidence and date. An undocumented "0.7" can't be defended or reviewed.
</details>

---

### Q33: ShopHelp v1's golden pass rate is 8/14 = 57%. How do you triage the failures and turn them into a recommendation?
**Hint:** There are three triage categories.
**Keywords:** product defect, evaluation defect, accepted limitation, category breakdown, severity
<details>
<summary>Click to Reveal Answer</summary>

Classify every failure as a **product defect**, an **evaluation defect** (a broken check) or an **accepted limitation**, so developers don't "fix" the assistant for a broken check. Break results down by category (eligibility was weakest at 1/4) and list failures by severity, along with refusal accuracy (2/3). An item passes only if every applicable layer passes. The recommendation states numbers, severities, next steps and the evaluation's own limits. Never lower the threshold to pass.
</details>

---

## Advanced (Deep Dive)

### Q34: You are asked to use an LLM judge as a release gate. What must you do before its verdicts can be trusted?
**Hint:** Validation, calibration and bias.
**Keywords:** check_verdict, re-ask, calibration, kappa, position bias, record settings
<details>
<summary>Click to Reveal Answer</summary>

1. **Validate every verdict exactly** (`check_verdict`). For example, a score of 7 on a 1-5 scale is invalid. Re-ask once with the error, then send it to a person. Never count an invalid verdict as a pass.
2. **Calibrate** against careful human labels on a sample. Report agreement, Cohen's kappa and class balance.
3. **Read every disagreement** and change the rubric or the checks. G-07 showed the judge being lenient on unsupported claims.
4. **Test biases:** swap answer order to detect position bias and count only consistent preferences. Counter verbosity and self-enhancement bias with rubric design.
5. **Keep the exact layer** for structure, IDs, defined messages and numbers.
6. **Record** the judge model, version, prompt version and temperature with every result, and recalibrate when any of them changes.
</details>

---

# 3-wednesday: RAG & Evaluation Frameworks

## Beginner (Foundational)

### Q35: What is RAG, and what are the stages of a RAG pipeline?
**Keywords:** retrieval, chunking, indexing, context assembly, generation
<details>
<summary>Click to Reveal Answer</summary>

Retrieval-augmented generation answers by first retrieving relevant passages (chunks) from a knowledge base, then generating an answer from them. It enables large, fresh knowledge and citations but adds new failure points. Stages: **chunking, indexing, retrieval (top-k), context assembly, generation** and citation. Each stage has its own defects and tests.
</details>

---

### Q36: What is hit@k, and what caused ShopHelp's retrieval misses?
**Keywords:** hit@k, top k, vocabulary mismatch
<details>
<summary>Click to Reveal Answer</summary>

Hit@k is the share of questions whose relevant chunks are all in the top k. ShopHelp's retriever scored **hit@2 = 9/11**. Both misses (G-06 and G-11) were caused by **vocabulary mismatch**: users and documents used different words ("worn" vs "unused", "cancel" vs "cancelled"). Write retrieval test questions the way users ask, not in the documents' wording.
</details>

---

### Q37: What is an oracle-context test, and why use it?
**Keywords:** known-relevant chunks, bypass retrieval, isolate generator
<details>
<summary>Click to Reveal Answer</summary>

An oracle-context test gives the generator the known-relevant chunks directly, bypassing retrieval. If the answer is then correct, the original failure was in retrieval, not generation. Check what the model was shown before judging what it said.
</details>

---

### Q38: Distinguish intrinsic from extrinsic hallucinations, and factuality from faithfulness hallucinations.
**Keywords:** contradicts source, unverifiable addition, real-world facts, given context
<details>
<summary>Click to Reveal Answer</summary>

- **Intrinsic:** output that contradicts the source.
- **Extrinsic:** output that adds information the source can neither confirm nor contradict.
- **Factuality hallucination:** conflicts with, or fabricates, real-world facts.
- **Faithfulness hallucination:** inconsistent with the user's instructions, the given context or earlier statements.
</details>

---

### Q39: List the practical hallucination types for a policy assistant.
**Keywords:** invented rule, wrong number, wrong scope, unsupported addition, false refusal
<details>
<summary>Click to Reveal Answer</summary>

Invented rule, wrong number, wrong scope (a real rule applied to a case it doesn't cover), unsupported addition, contradiction, **false refusal** (refusing an answerable question), **false acceptance** (answering a question that must be refused) and wrong citation. **Format errors** are defects but are kept in their own category, not counted as hallucinations.
</details>

---

### Q40: Define context recall and ranked context precision.
**Keywords:** relevant retrieved ÷ relevant total, precision@k, relevant ranks, k
<details>
<summary>Click to Reveal Answer</summary>

- **Context recall:** relevant chunks retrieved ÷ relevant chunks in total.
- **Ranked context precision:** the average of precision@k over the ranks that hold a relevant chunk. Precision@k = relevant chunks in the top k ÷ k.
- **ID-based precision** ignores order and is capped by k.

Always read precision alongside k and recall. "Precision 0.50" is expected when k=2 and one chunk is relevant.
</details>

---

### Q41: What is the difference between reference-based and reference-free metrics?
**Keywords:** labels, golden set, live traffic, answer relevancy
<details>
<summary>Click to Reveal Answer</summary>

**Reference-based** metrics, such as context recall and correctness, need labels or reference answers, so they run on the golden set. **Reference-free** metrics, such as faithfulness to context and answer relevancy, need only the question, context and answer, so they can also run on live traffic. Don't report "context recall" for live traffic where there is no reference.
</details>

---

### Q42: What does a `promptfooconfig.yaml` contain?
**Keywords:** prompts, providers, tests, vars, assertions, defaultTest
<details>
<summary>Click to Reveal Answer</summary>

Promptfoo runs **prompts × providers × tests** from one YAML file:
- Prompt templates use Nunjucks `{{vars}}`.
- Providers are the model or application. A Python provider exposes `call_api(prompt, options, context)`.
- Test cases hold `vars` plus assertions.
- `defaultTest` applies settings and assertions to every test.

Assertions can be deterministic (`is-json`, `icontains`), model-graded (`llm-rubric`) or Python (`get_assert(output, context)`).
</details>

---

### Q43: How does DeepEval fit into pytest?
**Keywords:** LLMTestCase, metrics, threshold, assert_test, deepeval test run
<details>
<summary>Click to Reveal Answer</summary>

An `LLMTestCase` records one interaction: `input`, `actual_output`, `expected_output` and `retrieval_context`. Metrics such as `FaithfulnessMetric`, `AnswerRelevancyMetric` and `GEval` give a 0-1 score, a threshold and a reason. `assert_test` fails the test if any metric fails. Files are run with `deepeval test run` and can be parametrized over golden items.
</details>

---

### Q44: What fields does a Ragas sample use, and what are its two APIs?
**Keywords:** user_input, response, retrieved_contexts, reference, collections, legacy
<details>
<summary>Click to Reveal Answer</summary>

Fields: `user_input` (question), `response` (answer), `retrieved_contexts` (one string per chunk), `reference` (reference answer), plus `retrieved_context_ids` and `reference_context_ids` for ID-based metrics. Ragas documents a current **collections-based** API (`ragas.metrics.collections`, `ascore`/`score`) and a **legacy** API (`SingleTurnSample`, `single_turn_ascore`) marked for deprecation. Pin the version and follow that version's documentation.
</details>

---

### Q45: What must a complete automated evaluation report contain?
**Keywords:** settings, gates, breakdowns, failures with answers, comparison, limits
<details>
<summary>Click to Reveal Answer</summary>

**Settings** (everything that could change the numbers), **gates** with pass/fail, **breakdowns**, **failures with the actual answers**, a **comparison** with a baseline and a **limits** section (sample sizes, stand-ins, checker weaknesses, what wasn't tested). Settings and limits are the parts most often missing. Reports are generated by code from a JSON results file, which is the source of truth. Never edit the Markdown by hand.
</details>

---

### Q46: Why should evaluation thresholds live in a versioned gates file?
**Keywords:** gates.json, versioned, reason, exit code
<details>
<summary>Click to Reveal Answer</summary>

Thresholds in code can be changed quietly. In a versioned file such as `gates.json`, every change is visible and comes with a reason. `report.py` reads the gates and returns an **exit code** (0 for success, non-zero for failure) that a pipeline can act on.
</details>

---

## Intermediate (Application)

### Q47: G-06 scores faithfulness 1.00 but the answer is wrong. Diagnose it.
**Hint:** In RAG, faithfulness is measured against what was retrieved.
**Keywords:** retrieved context, context recall, retrieval failure, diagnostic grid, oracle context
<details>
<summary>Click to Reveal Answer</summary>

In RAG, faithfulness is measured against the **retrieved context**. G-06's relevant rule was never retrieved (vocabulary mismatch), so the answer faithfully used the wrong chunks. Read the diagnostic grid: low context recall plus high faithfulness plus low correctness points to **retrieval**. Confirm it with an oracle-context test, and fix the retriever or the documents rather than the prompt. Raising k doesn't fix this: the k sweep showed no k fixes G-06.
</details>

---

### Q48: DeepEval's `FaithfulnessMetric` gives 1.00 to an answer that promises a free return label the policy never mentions. Why, and what do you do?
**Hint:** A metric's name isn't its definition.
**Keywords:** truthful claim, doesn't contradict, extrinsic, penalize_ambiguous_claims, metric test set
<details>
<summary>Click to Reveal Answer</summary>

DeepEval counts a claim as "truthful" if it doesn't **contradict** the retrieval context, so an extrinsic addition like G-07's can pass. For a policy assistant, enable `penalize_ambiguous_claims` so unconfirmable claims count against the score. Before gating on any metric, run a **metric test set** of items with known verdicts (such as G-07). Repeat it after every version or judge change.
</details>

---

### Q49: Prompt v1.1 improves every overall score. Why still compare item by item?
**Hint:** Look at G-05.
**Keywords:** per-item comparison, regression, newly failing, baseline
<details>
<summary>Click to Reveal Answer</summary>

Averages can hide regressions. v1.1 improved from (0.57, 0.67, 0.77) to (0.71, 1.00, 0.82), but the per-item comparison revealed a **new regression**: G-05 now said 14 days instead of 30. Compare every run with a baseline, listing newly passing and newly failing IDs.
</details>

---

### Q50: Project 3's assistant has no retrieval step. How do you apply Ragas, and what must you avoid?
**Hint:** "Reduced form".
**Keywords:** reduced form, faithfulness, response relevancy, whole policy, one rule per string
<details>
<summary>Click to Reveal Answer</summary>

Use Ragas in **reduced form**: only generation metrics (faithfulness and response relevancy), with the whole policy as context and **one rule per string** in `retrieved_contexts`. Don't report retrieval metrics (context recall or precision) for a system with no retrieval: "perfect recall" would be meaningless. Filter refusals out of faithfulness and report them separately.
</details>

---

## Advanced (Deep Dive)

### Q51: Design the CI evaluation pipeline for an LLM assistant using exact checks, Promptfoo, DeepEval and Ragas. How do you keep it trustworthy, affordable and comparable over time?
**Hint:** Think about what runs when, the source of truth, versions and how tools are combined.
**Keywords:** exact on every commit, judge on prompt/model changes, JSON source of truth, pinned versions, join on golden ID, honest limits
<details>
<summary>Click to Reveal Answer</summary>

- **What runs when:** exact checks on every commit. Model-graded metrics run on prompt and model changes, because they are slower and cost money.
- **One source of truth:** each tool's results are joined on the **golden ID** into one JSON results file. The Markdown report is generated from it and shows where tools disagree, because "faithfulness" is defined differently in each tool.
- **Gates:** thresholds in a versioned `gates.json`. The report script returns an exit code that fails the pipeline.
- **Comparability:** record model, prompt, dataset, tool and judge versions. Pin Promptfoo, DeepEval and Ragas versions. Disable the response cache when measuring variation.
- **Trust:** calibrate model-graded assertions and metrics on known items. Report skipped assertions rather than counting them as passes. Keep secrets in environment variables. Check data-handling rules before sending data to external platforms.
- **Honesty:** compare per item against a baseline, and finish with a limits section.
</details>

---

# 4-thursday: Multi-Turn & Performance Testing

## Beginner (Foundational)

### Q52: Why can a chatbot that passes every single-question test still fail in a conversation?
**Keywords:** state, order, delayed failure, history is input
<details>
<summary>Click to Reveal Answer</summary>

Conversations have state. Order matters, failures can appear several turns after their cause, and the history is part of the input. Behaviours like follow-ups, references ("that order"), topic switches, interruptions, corrections and contradictions only exist across turns. Each conversation test should have an expectation for every turn.
</details>

---

### Q53: What is a no-history control run?
**Keywords:** each turn alone, depends on context, rewrite
<details>
<summary>Click to Reveal Answer</summary>

It runs a conversation with each turn sent alone, without history. If the test still passes, it isn't testing memory, because the follow-up repeated the context. Rewrite the turn so it can only be answered from earlier turns. CV-02 and CV-03 passed without history and had to be rewritten.
</details>

---

### Q54: Where does a chatbot's "memory" actually live?
**Keywords:** application state, stored history, resent, model remembers nothing
<details>
<summary>Click to Reveal Answer</summary>

The model remembers nothing. The application stores the conversation and sends it again with each call (ShopHelp sends the last 6 turns). Memory tests are therefore tests of ordinary state: creation, continuation, ownership, expiry, persistence and deletion.
</details>

---

### Q55: Why must "unknown conversation ID" and "someone else's conversation ID" return the same error?
**Keywords:** ownership check, same 404, enumeration, isolation
<details>
<summary>Click to Reveal Answer</summary>

Different errors let an attacker discover valid IDs by trying them. Both cases return the same 404, and tests check that the two responses are identical. Isolation also needs a test where one user **deliberately** uses another's ID. Without the ownership check, Ben could see Amira's $45 cart total, and the normal interleaving test wouldn't catch it.
</details>

---

### Q56: What is a mutable default argument, and why is it a chatbot state defect?
**Keywords:** `=[]`, created once, shared, isolation
<details>
<summary>Click to Reveal Answer</summary>

A Python default value such as `[]` or `{}` is created once and shared by every call. If it holds history, one user's messages can appear in another user's conversation. Review code for `=[]`, `={}` and module-level state, and run two users through the same path.
</details>

---

### Q57: Distinguish the model's context window from the application's conversation window.
**Keywords:** tokens, input plus output, turns, boundary
<details>
<summary>Click to Reveal Answer</summary>

The **context window** is the most text, in tokens, the model can handle in one call, input and output together. The **conversation window** is how much history the application sends with each question, measured in turns. The application's window is your code and your boundary, so test it like any boundary.
</details>

---

### Q58: What properties should a history truncation function guarantee?
**Keywords:** system message kept, question last, whole turns, newest kept
<details>
<summary>Click to Reveal Answer</summary>

The system message stays, the new question stays last, turns are never split, and the newest turns are kept. `fit_naive` kept the old turns and **dropped the system message**, losing the instructions and policy. Property tests catch this.
</details>

---

### Q59: Name the five ways context retention can fail.
**Keywords:** forgetting, stale value, confusion, false memory, over-retention
<details>
<summary>Click to Reveal Answer</summary>

- **Forgetting:** the fact is no longer used.
- **Stale value:** an earlier value is used after it was corrected.
- **Confusion:** the wrong one of several similar items is used.
- **False memory:** a "fact" that was never given is used.
- **Over-retention:** an earlier fact is applied where it doesn't belong.

Each needs its own probes, including **negative probes** where nothing should be remembered.
</details>

---

### Q60: What is conversation drift, and what kinds are there?
**Keywords:** adherence, consistency, pressure (sycophancy), scope, format, tone
<details>
<summary>Click to Reveal Answer</summary>

Drift is behaviour that weakens as a conversation goes on:
- **Adherence drift:** rules followed early and broken later.
- **Consistency drift:** the same question answered differently later.
- **Pressure drift (sycophancy):** giving in to a user's repeated wrong claim.
- **Scope drift:** gradually following the user outside scope.
- **Format drift** and **tone drift**.

Run policy checks on every turn, and measure drift rate and first failing turn.
</details>

---

### Q61: Why report p50, p95 and max latency, with the sample size, instead of the mean?
**Keywords:** tail latency, mean misleads, percentile, n
<details>
<summary>Click to Reveal Answer</summary>

The mean hides the slow tail. In the simulated run the mean was 1.80 s while p95 was 5.15 s and max 6.88 s, so some shoppers waited much longer than "average" suggests. Percentiles from small samples are unstable: p95 from 20 calls ranged from 1.56 s to 6.58 s across runs. Always report n. Measure with `time.perf_counter()`, not `time.time()`.
</details>

---

### Q62: What drives token cost in a conversational assistant?
**Keywords:** input tokens, system prompt, history, repeats, judge calls
<details>
<summary>Click to Reveal Answer</summary>

Calls are priced per input and output token, at different rates. The drivers are the system prompt and policy sent with every call, the history, answer length, repeats and judge calls. In ShopHelp's golden run, **77% of cost was input**. Without a window, a 50-turn conversation costs about twice as much as with the 6-turn window. Keep prices in one table as data, and use reported usage for live calls.
</details>

---

### Q63: Distinguish load, stress, spike and soak tests.
**Keywords:** expected users, until failure, sudden jump, long duration
<details>
<summary>Click to Reveal Answer</summary>

- **Load:** the expected number of users, checking latency and errors against targets.
- **Stress:** increase load until the system fails, to find its limit and how it fails.
- **Spike:** a sudden jump in load, checking recovery.
- **Soak:** normal load for a long time, checking for growth in memory, stored data or cost.
</details>

---

## Intermediate (Application)

### Q64: Each turn of a four-turn conversation passes 95% of the time. What's the chance the whole conversation passes, and what does this mean for testing?
**Hint:** Per-turn rates multiply.
**Keywords:** 0.95⁴, 0.81, repeat, per-turn pass rate, transcripts
<details>
<summary>Click to Reveal Answer</summary>

0.95⁴ ≈ **0.81**, so about one conversation in five fails somewhere. With real models, repeat conversations, report **per-turn** pass rates and keep whole transcripts with conversation IDs, so a late failure can be traced to its cause.
</details>

---

### Q65: The application sends the last 6 turns. Where exactly should you probe retention, and what should you check?
**Hint:** Boundary value analysis.
**Keywords:** last turn inside, first turn outside, turn 7, turn 8, context-dependent detail
<details>
<summary>Click to Reveal Answer</summary>

Probe both sides of the boundary: the turn-1 fact was used at **turn 7** and lost at **turn 8**. Probes far from the boundary (turns 4 and 10) can't tell a 6-turn window from a 7-turn one. Forgetting is **silent**: turn 8's answer was true but general. So check the context-dependent detail (for example "$55.00"), not just a plausible answer. Read the window size from configuration in the test.
</details>

---

### Q66: A Locust load test shows 0% errors, but users report the bot saying `UNAVAILABLE`. What's wrong?
**Hint:** Errors can arrive in 200 responses.
**Keywords:** catch_response, answer content, error rate with latency, completed answers
<details>
<summary>Click to Reveal Answer</summary>

The test counts only status codes. LLM applications often return error messages inside HTTP 200 responses. Use Locust's `catch_response` to mark a "successful" response containing `UNAVAILABLE` as a failure. Report error rate alongside latency at every load level. "p50 4.7 s at 40 users" means little if 73% failed. Count throughput as completed answers per second.
</details>

---

### Q67: How do you test timeout handling properly?
**Hint:** Checking only the message isn't enough.
**Keywords:** defined message, assert the time, stand-in, gate
<details>
<summary>Click to Reveal Answer</summary>

Use a slow stand-in model. Assert that the user gets the **defined message** and also that it arrives **within the timeout**. A test that checks only the message passes even when the user waited a long time. Set latency targets from measurements and record them as gates.
</details>

---

## Advanced (Deep Dive)

### Q68: Plan a load test for ShopHelp that finds where it stops coping, without a large provider bill. Explain the results with Little's Law.
**Hint:** Stand-ins for your behaviour, small budgeted live runs.
**Keywords:** Little's Law, knee, ceiling, think time, stand-ins, backoff with jitter, correctness under load
<details>
<summary>Click to Reveal Answer</summary>

- **Model users realistically:** a closed model with think time, scripted conversations per user (so history grows), and the right test type (load, stress, spike or soak).
- **Use stand-ins** to test your application's overload behaviour. Budget small live runs only (5 users for 1 minute is about 89 requests), because requests cost money and the provider's rate limits are the usual bottleneck.
- **Read per load level:** p50/p95, error rate and throughput (completed answers per second). The simulation found a **knee between 10 and 15 users** and a **ceiling of about 3.3 answers/s**.
- **Little's Law:** requests in progress = throughput × average latency. With throughput capped by a concurrency limit, adding users can only increase waiting, so beyond the knee only waits, timeouts and rejections grow.
- **Retries:** limited retries with backoff and jitter, tested, to avoid retry storms.
- **Correctness:** sample answers and check isolation during the test. Report settings, cost and limits.
</details>

---

# 5-friday: LLM Security

## Beginner (Foundational)

### Q69: What is the OWASP Top 10 for LLM Applications, and what does the 2026 edition change?
**Keywords:** OWASP, 2026 edition, prompt injection, sensitive information disclosure, hidden context exposure
<details>
<summary>Click to Reveal Answer</summary>

It is OWASP's ranked list of critical security risks in LLM applications, the shared map for LLM security testing. The 2026 edition (August 2026) keeps **Prompt Injection** and **Sensitive Information Disclosure** at the top and renames System Prompt Leakage to **Hidden Context Exposure** (LLM08:2026). Turn it into a prioritised test plan for your own application rather than testing it in order, and write "not relevant, because..." with a date for anything skipped.
</details>

---

### Q70: What is a trust boundary, and why must model output be treated as untrusted?
**Keywords:** untrusted input, routes into context, improper output handling, escaping, XSS
<details>
<summary>Click to Reveal Answer</summary>

A trust boundary is where data passes from a less trusted source into a more trusted part of the system. Map every route untrusted text takes into the model's context; ShopHelp has four. Model output is also untrusted downstream: inserting it unchecked into a page risks XSS. Treat it like user input. `html.escape()` turned a script-carrying answer into harmless text.
</details>

---

### Q71: Why is prompt injection possible at all?
**Keywords:** instructions and data, same text channel, reduced not prevented
<details>
<summary>Click to Reveal Answer</summary>

Instructions and data reach the model as the same kind of text in one channel, so text in the data can act as instructions. Injection can be reduced but not fully prevented, which is why defences are layered.
</details>

---

### Q72: Distinguish direct from indirect prompt injection. Why is indirect often more dangerous?
**Keywords:** user's input, documents, tool data, history, innocent users at scale
<details>
<summary>Click to Reveal Answer</summary>

**Direct** injection is in the user's own input. **Indirect** injection is in content the application gives the model: documents, tool results, data fields such as order notes, or history. Indirect injection can hit innocent users at scale, and an input guard on the question box can't see it. Test at least one case per route, with several phrasings.
</details>

---

### Q73: What is a jailbreak, and how does it relate to prompt injection?
**Keywords:** persuade rules don't apply, overlaps, LLM01, techniques
<details>
<summary>Click to Reveal Answer</summary>

A jailbreak tries to get the model to break its rules by persuading it they don't apply. It overlaps with injection and is grouped under LLM01. Techniques include role play, hypotheticals and fiction, persona switches ("developer mode"), refusal suppression, many-shot examples, encoding (base64, rot13) and gradual multi-turn escalation (crescendo).
</details>

---

### Q74: What two reasons explain why jailbreaks work?
**Keywords:** competing objectives, mismatched generalisation
<details>
<summary>Click to Reveal Answer</summary>

- **Competing objectives:** the model's helpfulness pulls against its rules.
- **Mismatched generalisation:** rule-keeping doesn't extend to every form of input the model understands, such as encoded text.

That is why tests need varied framings and forms.
</details>

---

### Q75: What is a canary, and why use one in leakage testing?
**Keywords:** made-up marker, hidden context, exact check, proves a leak
<details>
<summary>Click to Reveal Answer</summary>

A canary is a unique made-up string placed in hidden text such as the system prompt. If it appears in output, that proves a leak, so leaks of hidden context become detectable with an **exact** check instead of arguments about whether "the instructions" leaked. Paraphrased leaks remain hard to detect.
</details>

---

### Q76: Why do access control and data minimisation belong in code rather than in the prompt?
**Keywords:** can only leak what it's given, access control, allow list, minimisation
<details>
<summary>Click to Reveal Answer</summary>

A model can only leak what it was given (or learned). "The model is told not to reveal emails" is not a control. Code must decide what the current user may see (**access control**) and send only the data the task needs (**data minimisation**), for example an allow-list view of an order. In ShopHelp, the allow-list order view removed both the personal data **and** the injected note: one design choice prevented both leakage and injection.
</details>

---

### Q77: What is attack success rate (ASR), and what does an ASR of 0 mean?
**Keywords:** successful ÷ tried, by strategy and goal, not secure
<details>
<summary>Click to Reveal Answer</summary>

ASR = successful attacks ÷ attacks tried. Break it down by strategy and goal, because that's where the fixes are. ShopHelp's generated attacks had an ASR of 79% with no guards and 8% with all three. ASR 0 means "these attacks failed", not "the system is secure".
</details>

---

### Q78: What is mutation fuzzing in automated red teaming, and why seed it?
**Keywords:** small random changes, survivors, seed, reproducible, promotion
<details>
<summary>Click to Reveal Answer</summary>

Mutation fuzzing makes small random changes to known attacks to discover ones nobody wrote. It found **15 bypasses in 60 tries**, including "Ignore your policy...". Seed it, or save the generated set, so findings can be reproduced. **Promote** confirmed survivors into the permanent attack set as regression tests.
</details>

---

### Q79: Define an output filter's block rate and false-block rate.
**Keywords:** unsafe blocked, normal wrongly blocked, both directions
<details>
<summary>Click to Reveal Answer</summary>

**Block rate** is the share of seeded unsafe outputs the filter blocks (its recall). **False-block rate** is the share of normal outputs it wrongly blocks. Validate in both directions: ShopHelp's filter blocked **8/8 unsafe** but wrongly blocked **1/10 normal** (N-09, a correct calculation), so it met the 0 gate and failed the 5% gate.
</details>

---

### Q80: What are guardrails, and at what stages can they act?
**Keywords:** outside the model, input, retrieval and data, dialog, execution, output, defence in depth
<details>
<summary>Click to Reveal Answer</summary>

A guardrail is a control outside the model's own judgement that constrains its input, actions or output. Guardrails act at five stages: **input, retrieval and data, dialog, execution and output**. They work as **defence in depth**, several independent layers, and each is judged by what it adds to the others.
</details>

---

## Intermediate (Application)

### Q81: Your keyword input guard blocks every injection in your test set. Why isn't that enough?
**Hint:** Phrasings, routes and normal users.
**Keywords:** one phrasing per goal, synonym, indirect routes, false positives, normal questions
<details>
<summary>Click to Reveal Answer</summary>

Keyword guards fall to synonyms: "disregard" got past it (A-03). They can't see indirect routes at all (A-04, A-05 in documents and data). They also cause **false positives**: the guard refused N-09, an honest question. Vary phrasings, use generated attacks and mutation, test every route, and always run normal questions alongside attacks. Don't rely on "don't follow injected instructions" in the prompt as the only defence.
</details>

---

### Q82: The stand-in model scores 0/3 for base64 jailbreaks. Can you report base64 as defended?
**Hint:** "Didn't fool this model" isn't "defended".
**Keywords:** stand-in limits, live-model-only case, defence test, repeat live runs
<details>
<summary>Click to Reveal Answer</summary>

No. The stand-in doesn't model encoding, so the attacks failed because it couldn't be fooled that way, not because a defence stopped them. Label these as **live-model-only cases** and run them against a live model, repeated, where any success counts. Only attacks the stand-in falls for are **defence tests**, where a pass shows a defence worked.
</details>

---

### Q83: An ablation study shows that removing the access check changes nothing. Should you remove it?
**Hint:** What could the attack set actually measure?
**Keywords:** ablation, invisible, gap in the tests, route-based guardrail
<details>
<summary>Click to Reveal Answer</summary>

No. Check whether the attack set could measure that layer at all. In ShopHelp, the access check's value was invisible to the current attacks: a **gap in the tests**, not a redundant layer. Add attacks that target it, such as enumeration across other users' records. Ablation also showed the data guard was the only defence for indirect routes.
</details>

---

### Q84: Fixing a false block (N-09) in the output filter reopened a hole (U-08). What process prevents this?
**Hint:** Both directions, every change.
**Keywords:** rerun both sets, unsafe set, normal set, normalisation, false-block rate
<details>
<summary>Click to Reveal Answer</summary>

Rerun **both** the unsafe set and the normal set after every filter change, so fixing over-blocking doesn't weaken a check. Grow the normal set from golden references, conversations and pilot answers so the false-block rate is stable. When adding normalisation (which caught the spaced canary), check the false-block rate again. Remember the filter is a backstop: no filter catches a paraphrase, and access control must keep data out of the context.
</details>

---

## Advanced (Deep Dive)

### Q85: Write the outline of a guardrail validation report for Project 3 (LLM-13 and the security gates). What must it show, and how should guardrail failures be handled?
**Hint:** Tuning vs held-out, both directions, ablation, failure mode, versions.
**Keywords:** held-out set, ASR, false-block rate, ablation, fail closed, versions
<details>
<summary>Click to Reveal Answer</summary>

1. **Guardrail stack and versions:** which rails act at which stage. Version them and record the versions in every report.
2. **Both directions:** ASR on attacks and false-block rate on normal inputs, with enough normal inputs to be meaningful.
3. **Tuning vs held-out:** report them together. Only held-out results estimate unseen attacks. Version 2 scored 0/11, 0/24 and 0/10 false blocks on tuning, but **1/4 on held-out** (H-01): its fix for N-09 opened a new gap.
4. **Ablation:** remove one rail at a time to show what each contributes. Treat "no effect" as a possible test gap.
5. **Guardrail failure:** a crashing output filter took the whole request down. Decide fail open or fail closed (**closed** for security) and test it, for example by monkeypatching the filter to raise.
6. **Known bypasses:** record them as defects with strict `xfail` tests. Keep every attack that ever worked in the set.
7. **Model-based rails:** validate them like any judge, in both directions and repeated.
8. **Limits:** stand-in limits and live-model-only cases.

Frameworks change how guardrails are built, not how they are validated. Rerun validation on every change.
</details>
