# Weekly Knowledge Check: [Week10-LLM-Chatbot-QE]
## Day 2 (Tuesday): Golden Datasets & LLM Evaluation

**Topics covered:** Golden dataset construction · Prompt-based test design · Exact assertions · Semantic assertions · LLM-as-Judge · Faithfulness and relevance · Answer correctness

**Format:** 50 questions · Part 1 MCQ (1–20) · Part 2 True/False (21–30) · Part 3 Code Prediction (31–38) · Part 4 Fill-in-the-Blank (39–45) · Part 5 Scenario & Matching (46–50)

---

## Part 1: Multiple Choice

### 1. What best describes a golden dataset for LLM evaluation?
- [ ] A) Any production log file
- [ ] B) A curated, reviewed set of inputs with reference answers or pass criteria, used as a stable benchmark
- [ ] C) The model's training data
- [ ] D) A list of the most expensive prompts

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A golden set is the trusted yardstick. Every model, prompt or retrieval change is measured against the same reviewed examples.
- **Why others are wrong:**
  - A) Raw logs are unreviewed and have no reference answers.
  - C) Training data overstates performance and isn't a test set.
  - D) Cost doesn't define test value.
</details>

---

### 2. Who is the best source for the reference answers in a golden dataset for a medical-insurance bot?
- [ ] A) The LLM under test
- [ ] B) Subject-matter experts (SMEs) who review and approve each reference
- [ ] C) Random internet forums
- [ ] D) The UI designer

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Reference answers must be correct by definition. Domain experts provide and validate that ground truth.
- **Why others are wrong:**
  - A) Using the system under test as its own oracle is circular.
  - C) Forums are unreliable.
  - D) Designers own UX, not domain truth.
</details>

---

### 3. Why should golden datasets be version-controlled?
- [ ] A) To make the files larger
- [ ] B) So results from different model or prompt versions can be compared reproducibly against a known dataset version
- [ ] C) Because Git requires it
- [ ] D) To hide changes from reviewers

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** If the dataset changes silently, a score change can't be attributed to the model. Versioning keeps comparisons fair and auditable.
- **Why others are wrong:**
  - A) Size isn't a goal.
  - C) No tool mandates it; it's a practice.
  - D) Versioning makes changes *visible*.
</details>

---

### 4. Which golden dataset composition gives the best coverage?
- [ ] A) Only common, happy-path questions
- [ ] B) Happy-path, edge cases, adversarial inputs, out-of-scope questions and cases where the correct behaviour is to refuse or say "I don't know"
- [ ] C) Only adversarial prompts
- [ ] D) Only the questions the model already answers well

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Coverage should mirror real traffic *and* risk. Refusal and "I don't know" cases catch hallucinations.
- **Why others are wrong:**
  - A) Misses the failure modes.
  - C) Ignores everyday functionality.
  - D) Gives inflated, meaningless scores.
</details>

---

### 5. A team tunes its prompt repeatedly until it scores 100% on the golden set, then sees worse results in production. What is the most likely cause?
- [ ] A) The golden set was too small and overfit; there was no held-out split
- [ ] B) The model got tired
- [ ] C) Production servers are slower
- [ ] D) The golden set used Markdown

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Optimizing against the same examples tailors the prompt to them. A held-out test split shows whether the gains generalize.
- **Why others are wrong:**
  - B) Models don't fatigue.
  - C) Speed doesn't change answer quality.
  - D) File format is irrelevant.
</details>

---

### 6. In prompt-based test design, what is the advantage of a parameterized prompt template such as `"Translate {text} into {language}"`?
- [ ] A) It removes the need for assertions
- [ ] B) Varying the variables generates a systematic test matrix
- [ ] C) It makes the model deterministic
- [ ] D) It reduces the context window

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Templates with variables let you cover combinations (languages × text types × edge cases) systematically instead of writing ad hoc prompts.
- **Why others are wrong:**
  - A) Each case still needs assertions.
  - C) Templates don't change sampling.
  - D) No effect on window size.
</details>

---

### 7. When is an exact assertion the right choice?
- [ ] A) Checking a free-form essay
- [ ] B) Checking structured output such as a classification label, a JSON field value or a tool-call function name
- [ ] C) Checking the tone of a greeting
- [ ] D) Checking a creative story

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** When the output space is constrained and machine-readable, exact checks are cheap, fast and fully reliable.
- **Why others are wrong:**
  - A), C) & D) Free-form or subjective outputs have many valid forms, so exact match is too brittle.
</details>

---

### 8. What is the main weakness of exact assertions on LLM text?
- [ ] A) They are too slow
- [ ] B) They are brittle; valid paraphrases fail
- [ ] C) They need GPUs
- [ ] D) They always pass

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** "30 days" and "thirty days" mean the same thing but fail a string comparison, producing false negatives.
- **Why others are wrong:**
  - A) Exact checks are the fastest kind.
  - C) No GPU is needed.
  - D) They fail too often, if anything.
</details>

---

### 9. How does a typical semantic assertion work?
- [ ] A) Counts matching words
- [ ] B) Converts the actual and expected text to embeddings and checks that cosine similarity is at or above a threshold
- [ ] C) Checks string length
- [ ] D) Uses a regex

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Embeddings capture meaning, so paraphrases score high even when the wording differs.
- **Why others are wrong:**
  - A) Word overlap (like BLEU) misses synonyms.
  - C) Length says nothing about meaning.
  - D) Regex is a pattern-based, exact-style check.
</details>

---

### 10. Cosine similarity of 1.0 between two embeddings means:
- [ ] A) The vectors point in exactly the same direction (maximally similar)
- [ ] B) The vectors are unrelated
- [ ] C) The vectors are opposite
- [ ] D) One vector is empty

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Cosine similarity ranges from −1 to 1. A value of 1 means identical direction, 0 means orthogonal (unrelated), and −1 means opposite.
- **Why others are wrong:**
  - B) Unrelated ≈ 0.
  - C) Opposite = −1.
  - D) A zero vector makes cosine undefined.
</details>

---

### 11. Which pair shows a known blind spot of embedding-based semantic similarity?
- [ ] A) "Hello" vs "Hi"
- [ ] B) "The refund is allowed" vs "The refund is not allowed"
- [ ] C) "Car" vs "Automobile"
- [ ] D) "Buy" vs "Purchase"

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Negations often score highly similar because most of the words and the topic are shared, even though the meaning is reversed. Pair semantic checks with fact or negation checks.
- **Why others are wrong:**
  - A), C) & D) These are true synonyms, where high similarity is *correct*.
</details>

---

### 12. What is "LLM-as-a-Judge"?
- [ ] A) An LLM that writes laws
- [ ] B) Using an LLM, guided by a rubric, to score or classify another model's output
- [ ] C) A human reviewing LLM output
- [ ] D) A legal-domain chatbot

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Judges scale evaluation of subjective qualities (helpfulness, tone, correctness) that string or embedding checks can't capture.
- **Why others are wrong:**
  - A) & D) Literal or domain misreadings.
  - C) That is human evaluation.
</details>

---

### 13. In pairwise LLM judging, the judge tends to favour whichever answer appears first. What is this bias, and how is it mitigated?
- [ ] A) Verbosity bias; shorten answers
- [ ] B) Position bias; run both orderings (A/B and B/A) and only accept consistent verdicts
- [ ] C) Self-enhancement bias; use a bigger model
- [ ] D) Recency bias; delete older answers

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Swapping the order exposes position bias. Inconsistent verdicts are treated as ties or flagged.
- **Why others are wrong:**
  - A) Verbosity bias is about length.
  - C) Self-enhancement bias is about the judge favouring its own model family.
  - D) Not the bias described.
</details>

---

### 14. A judge consistently rates longer answers higher even when they add no value. This is:
- [ ] A) Position bias
- [ ] B) Verbosity bias
- [ ] C) Confirmation bias
- [ ] D) Sampling bias

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Verbosity bias

**Explanation:** Mitigate it with rubrics that reward conciseness and penalize padding, and by checking scores against human labels.
- **Why others are wrong:**
  - A) Position bias is about order.
  - C) A general cognitive term, not the standard judge bias here.
  - D) Sampling bias concerns how a dataset was drawn.
</details>

---

### 15. What is self-enhancement (self-preference) bias in LLM judging?
- [ ] A) The judge prefers outputs generated by itself or its own model family
- [ ] B) The judge always gives itself a perfect score
- [ ] C) The judge refuses to grade
- [ ] D) The judge improves over time

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Using a judge from a different model family, or several judges, reduces this effect.
- **Why others are wrong:**
  - B) Judges grade outputs, not themselves.
  - C) Refusal is a different failure.
  - D) Judges don't learn during evaluation.
</details>

---

### 16. What is the best way to establish that an LLM judge is trustworthy?
- [ ] A) Ask the judge if it is accurate
- [ ] B) Compare its verdicts to a human-labelled sample and measure agreement (e.g. Cohen's kappa)
- [ ] C) Use the largest available model
- [ ] D) Set temperature to 2.0

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A judge is itself a measurement instrument and needs calibration against human ground truth.
- **Why others are wrong:**
  - A) Self-report is not evidence.
  - C) Size doesn't guarantee alignment with your rubric.
  - D) Higher temperature makes the judge less consistent.
</details>

---

### 17. What does a faithfulness metric measure?
- [ ] A) Whether the answer addresses the question
- [ ] B) Whether every claim in the answer is supported by the provided context
- [ ] C) Whether the user is satisfied
- [ ] D) Response latency

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Faithfulness (groundedness) detects answers that go beyond the source material, which is a key hallucination signal.
- **Why others are wrong:**
  - A) That is answer relevance.
  - C) That is user satisfaction, measured separately.
  - D) A performance metric.
</details>

---

### 18. What does answer relevance measure?
- [ ] A) Whether the answer directly addresses the user's question
- [ ] B) Whether claims are grounded in context
- [ ] C) Whether the answer matches the reference word for word
- [ ] D) Token count

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** An answer can be accurate but off-topic. Relevance penalizes answers that don't respond to what was asked.
- **Why others are wrong:**
  - B) That is faithfulness.
  - C) That is exact match.
  - D) A cost metric.
</details>

---

### 19. In which situation can an answer be *faithful* yet *incorrect*?
- [ ] A) Never; faithful always means correct
- [ ] B) When the retrieved context itself is outdated or wrong, and the answer accurately repeats it
- [ ] C) When the answer is too long
- [ ] D) When the model uses temperature 0

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Faithfulness is measured against the *context*; correctness is measured against the *ground truth*. A stale knowledge base produces faithful but wrong answers.
- **Why others are wrong:**
  - A) These are separate dimensions.
  - C) Length doesn't determine correctness.
  - D) Temperature doesn't link the two.
</details>

---

### 20. How is "answer correctness" typically computed in frameworks such as Ragas?
- [ ] A) By the length of the answer
- [ ] B) As a weighted combination of factual overlap with the ground truth (claim-level F1) and semantic similarity
- [ ] C) Only by exact match
- [ ] D) By response latency

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Factual overlap counts true-positive, false-positive and false-negative claims against the reference. Semantic similarity adds tolerance for wording.
- **Why others are wrong:**
  - A) & D) Unrelated to correctness.
  - C) Too brittle for free text.
</details>

---

## Part 2: True / False

### 21. True or False: Once created, a golden dataset should never change.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Golden sets evolve with new features, production failures and policy changes, but every change is versioned and reviewed.
</details>

---

### 22. True or False: Exact match is appropriate for asserting the function name in a JSON tool call.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Function names are a fixed, machine-readable vocabulary. `"get_order_status"` either matches or it doesn't.
</details>

---

### 23. True or False: A high cosine similarity score guarantees the answer is factually correct.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Similarity measures closeness in meaning, not truth. Negations and wrong numbers can still score highly.
</details>

---

### 24. True or False: LLM judges can be biased toward longer answers.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** This is verbosity bias, a well-documented effect that rubrics should counteract.
</details>

---

### 25. True or False: Binary pass/fail judgments with a clear rubric are often more consistent than a 1–10 score.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Fine-grained scales invite arbitrary distinctions such as 6 vs 7. Clear binary or low-cardinality criteria improve repeatability.
</details>

---

### 26. True or False: Faithfulness and answer correctness measure the same thing.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Faithfulness compares the answer to the *context*. Correctness compares it to the *ground truth*.
</details>

---

### 27. True or False: Golden datasets should include examples where the correct behaviour is to refuse or say "I don't know."
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Without them you can't detect a bot that confidently invents answers to unanswerable questions.
</details>

---

### 28. True or False: Using the same model as both generator and judge eliminates evaluation bias.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** It *introduces* self-enhancement bias. A different judge model or a judge panel is safer.
</details>

---

### 29. True or False: An answer can have high relevance but low faithfulness.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** The answer may address the question directly but include facts that aren't in the context, i.e. it hallucinates on-topic.
</details>

---

### 30. True or False: Semantic similarity thresholds should be calibrated on labelled examples rather than chosen arbitrarily.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** The right threshold depends on the embedding model and domain. Calibrate it on known good and bad pairs.
</details>

---

## Part 3: Code Prediction

### 31. What does this code print?
```python
import math
a = [1, 0]
b = [0, 1]
dot = sum(x * y for x, y in zip(a, b))
print(dot / (math.hypot(*a) * math.hypot(*b)))
```
- [ ] A) 1.0
- [ ] B) 0.0
- [ ] C) -1.0
- [ ] D) 0.5

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 0.0

**Explanation:** The dot product is 0 (orthogonal vectors) and both magnitudes are 1, so cosine similarity is 0.0, meaning unrelated.
- **Why others are wrong:**
  - A) Would need identical direction.
  - C) Would need opposite direction.
  - D) Would need a 60° angle.
</details>

---

### 32. What does this code print?
```python
import math
a = [1, 1]
b = [2, 2]
dot = sum(x * y for x, y in zip(a, b))
print(round(dot / (math.hypot(*a) * math.hypot(*b)), 2))
```
- [ ] A) 0.5
- [ ] B) 2.0
- [ ] C) 1.0
- [ ] D) 4.0

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 1.0

**Explanation:** `b` is a scaled copy of `a`, so the vectors point the same way. Cosine ignores magnitude, so the result is 1.0.
- **Why others are wrong:**
  - A) The vectors aren't at 60°.
  - B) & D) Cosine can't exceed 1. 4 is the raw dot product.
</details>

---

### 33. What does this code print?
```python
resp = "Your refund will arrive in 5-7 business days."
checks = ["refund", "5-7", "Refund"]
print([c in resp for c in checks])
```
- [ ] A) `[True, True, True]`
- [ ] B) `[True, True, False]`
- [ ] C) `[False, True, False]`
- [ ] D) `[True, False, False]`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `[True, True, False]`

**Explanation:** `in` is case-sensitive. "Refund" with a capital R isn't in the response. Use case-insensitive contains (`icontains` in many tools) when case doesn't matter.
- **Why others are wrong:**
  - A) Ignores case sensitivity.
  - C) "refund" (lowercase) does appear.
  - D) "5-7" does appear.
</details>

---

### 34. What does this code print?
```python
import re
resp = "Order ID: ORD-48213 confirmed"
m = re.search(r"ORD-\d{5}", resp)
print(bool(m), m.group() if m else None)
```
- [ ] A) `True ORD-48213`
- [ ] B) `False None`
- [ ] C) `True ORD-`
- [ ] D) `True 48213`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `True ORD-48213`

**Explanation:** `\d{5}` matches exactly five digits after "ORD-". Regex assertions validate format without needing the exact value.
- **Why others are wrong:**
  - B) The pattern does match.
  - C) `group()` returns the full match, digits included.
  - D) The "ORD-" prefix is part of the pattern.
</details>

---

### 35. What does this code print?
```python
import json
out = '{"intent": "refund", "amount": "50"}'
data = json.loads(out)
print(data["intent"] == "refund", data["amount"] == 50)
```
- [ ] A) `True True`
- [ ] B) `True False`
- [ ] C) `False False`
- [ ] D) `JSONDecodeError`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `True False`

**Explanation:** The model returned `"50"` (a string), not `50` (an integer). Exact structured assertions catch type mismatches like this, which would break downstream code.
- **Why others are wrong:**
  - A) `"50" == 50` is False in Python.
  - C) The intent matches.
  - D) The JSON is valid.
</details>

---

### 36. What does this code print?
```python
scores = {"q1": 0.91, "q2": 0.78, "q3": 0.80}
print([k for k, v in scores.items() if v >= 0.8])
```
- [ ] A) `['q1']`
- [ ] B) `['q1', 'q3']`
- [ ] C) `['q1', 'q2', 'q3']`
- [ ] D) `['q3']`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `['q1', 'q3']`

**Explanation:** 0.80 ≥ 0.8 passes; 0.78 fails. This is how a semantic-similarity threshold filters passing cases.
- **Why others are wrong:**
  - A) Misses that 0.80 meets `>=`.
  - C) 0.78 is below the threshold.
  - D) 0.91 also passes.
</details>

---

### 37. A factual-overlap calculation compares claims in the answer with the ground truth. What does this print?
```python
tp, fp, fn = 3, 1, 2
f1 = tp / (tp + 0.5 * (fp + fn))
print(round(f1, 2))
```
- [ ] A) 0.5
- [ ] B) 0.6
- [ ] C) 0.67
- [ ] D) 0.75

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 0.67

**Explanation:** 3 ÷ (3 + 0.5 × 3) = 3 ÷ 4.5 ≈ 0.67. This claim-level F1 is the factual part of answer-correctness scoring.
- **Why others are wrong:**
  - A) Would be 3 ÷ 6 (the 0.5 factor omitted).
  - B) & D) Arithmetic errors.
</details>

---

### 38. What does this code print, and what does it reveal?
```python
def judge(a, b):
    return "A"   # judge always prefers the first position

r1 = judge("ans_x", "ans_y")
r2 = judge("ans_y", "ans_x")
winner1 = "ans_x" if r1 == "A" else "ans_y"
winner2 = "ans_y" if r2 == "A" else "ans_x"
print(winner1 == winner2)
```
- [ ] A) `True`, so the judge is consistent
- [ ] B) `False`, so the judge shows position bias
- [ ] C) `True`, so the judge shows verbosity bias
- [ ] D) Error

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `False`, so the judge shows position bias

**Explanation:** winner1 = ans_x and winner2 = ans_y. Swapping the order flipped the verdict, which is the swap test for position bias.
- **Why others are wrong:**
  - A) & C) The winners differ.
  - D) The code is valid.
</details>

---

## Part 4: Fill-in-the-Blank

### 39. A curated, expert-reviewed set of inputs with reference answers is called a ______ dataset.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `golden`

**Explanation:** It is the trusted benchmark for regression and comparison.
</details>

---

### 40. Using one LLM with a rubric to grade another LLM's output is called LLM-as-a-______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `Judge`

**Explanation:** Judges scale evaluation of subjective qualities but must be calibrated against humans.
</details>

---

### 41. Semantic similarity assertions compare numerical vector representations of text called ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `embeddings`

**Explanation:** Embeddings place text with similar meaning close together in vector space.
</details>

---

### 42. A judge's tendency to prefer longer answers is called ______ bias.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `verbosity`

**Explanation:** Counter it with rubrics that reward concise, complete answers.
</details>

---

### 43. A common statistic for measuring agreement between an LLM judge and human labels, corrected for chance, is Cohen's ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `kappa`

**Explanation:** Kappa adjusts raw agreement for the agreement you'd expect by chance alone.
</details>

---

### 44. Faithfulness checks whether every claim in the answer is supported by the retrieved ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `context`

**Explanation:** Ungrounded claims lower the faithfulness score.
</details>

---

### 45. An assertion that checks whether output matches a pattern such as `ORD-\d{5}` uses a regular ______ (regex).

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `expression`

**Explanation:** Regex validates format (IDs, dates, emails) without requiring an exact value.
</details>

---

## Part 5: Scenario & Matching

### 46. Match each assertion type to its best use case.

| Assertion | Use case |
|---|---|
| 1. Exact match | a. "Is the tone empathetic and does it apologize?" |
| 2. Regex | b. Intent label must be `cancel_order` |
| 3. Semantic similarity | c. Booking reference must look like `BK-` + 6 digits |
| 4. LLM-as-Judge | d. Paraphrased policy answer should mean the same as the reference |

- [ ] A) 1-b, 2-c, 3-d, 4-a
- [ ] B) 1-c, 2-b, 3-d, 4-a
- [ ] C) 1-b, 2-c, 3-a, 4-d
- [ ] D) 1-d, 2-c, 3-b, 4-a

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) 1-b, 2-c, 3-d, 4-a

**Explanation:** Exact match suits fixed labels, regex suits formats, embeddings suit meaning, and judges suit subjective qualities.
- **Why others are wrong:**
  - B) Swaps exact and regex use cases.
  - C) Embeddings can't judge empathy well; judges are overkill for paraphrase checks.
  - D) Exact match fails on paraphrases.
</details>

---

### 47. Your LLM judge gives scores between 4.6 and 5.0 out of 5 to every answer, including answers known to be wrong. What should you do?
- [ ] A) Celebrate, since the bot is excellent
- [ ] B) Tighten the rubric with explicit failure criteria, add scored examples (few-shot anchors) and validate against human labels
- [ ] C) Switch to temperature 1.5
- [ ] D) Remove the known-bad answers from the dataset

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A judge that can't tell bad from good has no discriminating power. It needs a clearer rubric, anchors and calibration.
- **Why others are wrong:**
  - A) The known-bad answers prove the judge is wrong.
  - C) Adds noise without fixing the rubric.
  - D) Hides the problem instead of fixing the instrument.
</details>

---

### 48. Question: "What is the return window?" Reference: "Returns are accepted within 30 days of purchase." Bot answer: "You can return items up to 30 days after buying them." Which evaluator should pass this answer?
- [ ] A) Exact match
- [ ] B) Semantic similarity with a calibrated threshold (or a fact check for "30 days")
- [ ] C) Regex for `^Returns`
- [ ] D) Length equality check

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The meaning matches and the key fact (30 days) is present. Semantic or fact-based evaluation correctly passes it.
- **Why others are wrong:**
  - A) The wording differs, so exact match wrongly fails it.
  - C) The answer starts with "You", so the regex wrongly fails it.
  - D) Length is irrelevant.
</details>

---

### 49. Question: "What is the late-payment fee?" The bot answers with an accurate quote from the context about branch opening hours. How would faithfulness and relevance score?
- [ ] A) Faithfulness high, relevance low
- [ ] B) Faithfulness low, relevance high
- [ ] C) Both high
- [ ] D) Both low

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Everything stated is supported by the context (faithful), but it doesn't answer the question about fees (irrelevant). That is why both metrics are needed.
- **Why others are wrong:**
  - B) The claims *are* grounded.
  - C) The answer is off-topic.
  - D) Faithfulness is high.
</details>

---

### 50. A golden dataset has 200 examples, all happy-path questions in polished English. Which addition improves its value the most?
- [ ] A) 200 more happy-path questions
- [ ] B) Edge cases, adversarial prompts, out-of-scope and unanswerable questions, and code-mixed or multilingual inputs
- [ ] C) Duplicates of the existing questions
- [ ] D) Only the questions the model fails

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Diversity matters more than volume. These categories reveal the failure modes users actually hit.
- **Why others are wrong:**
  - A) More of the same adds little.
  - C) Duplicates inflate the size without adding coverage.
  - D) Biases the set and stops it reflecting real traffic.
</details>

---
