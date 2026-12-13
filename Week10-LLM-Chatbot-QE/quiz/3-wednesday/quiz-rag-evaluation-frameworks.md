# Weekly Knowledge Check: [Week10-LLM-Chatbot-QE]
## Day 3 (Wednesday): RAG & Evaluation Frameworks

**Topics covered:** RAG testing fundamentals · Hallucination taxonomy · RAG evaluation metrics · Promptfoo · DeepEval · Ragas · Automated LLM evaluation reporting

**Format:** 50 questions · Part 1 MCQ (1–20) · Part 2 True/False (21–30) · Part 3 Code Prediction (31–38) · Part 4 Fill-in-the-Blank (39–45) · Part 5 Scenario & Matching (46–50)

---

## Part 1: Multiple Choice

### 1. What are the three core stages of a RAG pipeline, in order?
- [ ] A) Generate → Retrieve → Augment
- [ ] B) Retrieve → Augment → Generate
- [ ] C) Augment → Generate → Retrieve
- [ ] D) Train → Fine-tune → Deploy

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Retrieve → Augment → Generate

**Explanation:** Relevant chunks are retrieved, added to the prompt as context, and the LLM generates an answer grounded in them.
- **Why others are wrong:**
  - A) & C) Wrong order; generation needs context first.
  - D) Describes model training, not RAG inference.
</details>

---

### 2. Why should RAG testing evaluate the retriever and the generator separately?
- [ ] A) It's faster to skip one
- [ ] B) To isolate where a failure comes from: bad retrieval (wrong chunks) or bad generation (ignored or misused chunks)
- [ ] C) Generators can't be tested
- [ ] D) Retrievers don't affect answers

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A wrong answer can come from either component. Component metrics (context precision/recall vs. faithfulness/relevance) show which one to fix.
- **Why others are wrong:**
  - A) Both components need testing.
  - C) Generators are tested with faithfulness and relevance.
  - D) Retrieval quality strongly drives answer quality.
</details>

---

### 3. Context says "The warranty is 12 months." The bot answers "The warranty is 24 months." What type of hallucination is this?
- [ ] A) Extrinsic
- [ ] B) Intrinsic
- [ ] C) Refusal
- [ ] D) Not a hallucination

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Intrinsic

**Explanation:** Intrinsic hallucinations directly *contradict* the provided source.
- **Why others are wrong:**
  - A) Extrinsic means adding info that can't be verified from the source, not contradicting it.
  - C) The bot answered.
  - D) It conflicts with the source, so it is a hallucination.
</details>

---

### 4. Context only covers the warranty period. The bot adds "and it also covers accidental water damage", which appears nowhere in the context. What type is this?
- [ ] A) Intrinsic
- [ ] B) Extrinsic
- [ ] C) Faithful
- [ ] D) Relevance error

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Extrinsic

**Explanation:** Extrinsic hallucinations add claims that can't be verified from the source. They might happen to be true, but they are ungrounded.
- **Why others are wrong:**
  - A) Nothing in the context is contradicted.
  - C) Ungrounded claims are unfaithful.
  - D) The added claim is on-topic.
</details>

---

### 5. A bot cites "Policy Doc v3, Section 9.2", but no such section exists. Which hallucination category is this?
- [ ] A) Fabricated citation / source hallucination
- [ ] B) Latency issue
- [ ] C) Context recall issue
- [ ] D) Correct grounding

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Invented references make answers look trustworthy when they aren't. Tests should check that citations map to real retrieved chunks.
- **Why others are wrong:**
  - B) Unrelated to speed.
  - C) Recall concerns what was retrieved, not invented citations.
  - D) Nothing real was cited.
</details>

---

### 6. What does context precision measure?
- [ ] A) Whether relevant chunks are ranked near the top of the retrieved results
- [ ] B) Whether the answer is correct
- [ ] C) The number of tokens in the context
- [ ] D) Whether the retriever returned anything

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** High context precision means the signal is concentrated at the top ranks, with little noise ahead of the relevant chunks.
- **Why others are wrong:**
  - B) That is answer correctness.
  - C) A size metric.
  - D) Too coarse to be a precision metric.
</details>

---

### 7. What does context recall measure, and what does it require?
- [ ] A) Whether the answer addresses the question; requires nothing
- [ ] B) Whether the retrieved context contains all the information needed for the ground-truth answer; requires a reference answer
- [ ] C) Response latency; requires timestamps
- [ ] D) Toxicity; requires a classifier

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Recall checks that nothing essential was missed. To know what's essential, you need the reference (ground truth).
- **Why others are wrong:**
  - A) That is answer relevance.
  - C) & D) Unrelated metrics.
</details>

---

### 8. How is the Ragas faithfulness score conceptually computed?
- [ ] A) Number of words in the answer ÷ number of words in the context
- [ ] B) Claims in the answer supported by the context ÷ total claims in the answer
- [ ] C) Cosine similarity of question and answer
- [ ] D) Number of retrieved chunks

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The answer is broken into individual claims, each is checked against the context, and the fraction supported is the score.
- **Why others are wrong:**
  - A) Word ratios say nothing about grounding.
  - C) Closer to answer relevancy.
  - D) A count, not a quality score.
</details>

---

### 9. For a query, the first relevant document appears at rank 3. What is the reciprocal rank?
- [ ] A) 3
- [ ] B) 0.5
- [ ] C) 0.333…
- [ ] D) 1

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 0.333…

**Explanation:** Reciprocal rank = 1 ÷ rank of the first relevant result = 1/3. MRR averages this over all queries.
- **Why others are wrong:**
  - A) That is the rank itself.
  - B) Would be rank 2.
  - D) Would be rank 1.
</details>

---

### 10. What is Promptfoo's default configuration file name?
- [ ] A) `deepeval.yaml`
- [ ] B) `promptfooconfig.yaml`
- [ ] C) `ragas.json`
- [ ] D) `pytest.ini`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `promptfooconfig.yaml`

**Explanation:** Promptfoo is configuration-first. Prompts, providers, tests and assertions are declared in YAML.
- **Why others are wrong:**
  - A) & C) Not the default config for any of these tools.
  - D) A pytest config file.
</details>

---

### 11. Which command runs a Promptfoo evaluation?
- [ ] A) `deepeval test run`
- [ ] B) `npx promptfoo eval` (or `promptfoo eval`)
- [ ] C) `ragas evaluate`
- [ ] D) `pytest promptfoo`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** `promptfoo eval` runs the test matrix and `promptfoo view` opens the web results viewer.
- **Why others are wrong:**
  - A) The DeepEval CLI.
  - C) Ragas is used as a Python library (`evaluate()`).
  - D) Not a Promptfoo command.
</details>

---

### 12. Which Promptfoo assertion type uses an LLM to grade output against a natural-language rubric?
- [ ] A) `equals`
- [ ] B) `contains`
- [ ] C) `llm-rubric`
- [ ] D) `is-json`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `llm-rubric`

**Explanation:** `llm-rubric` is Promptfoo's model-graded assertion, its LLM-as-judge mechanism.
- **Why others are wrong:**
  - A) Exact match.
  - B) Substring check.
  - D) Validates that the output parses as JSON.
</details>

---

### 13. In DeepEval, which class represents a single evaluation case with `input`, `actual_output`, `expected_output` and `retrieval_context`?
- [ ] A) `TestSuite`
- [ ] B) `LLMTestCase`
- [ ] C) `EvalDataset`
- [ ] D) `PromptCase`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `LLMTestCase`

**Explanation:** Metrics such as `FaithfulnessMetric` are measured against an `LLMTestCase`.
- **Why others are wrong:**
  - A), C) & D) Not the DeepEval class for a single case. (DeepEval groups cases with `EvaluationDataset`.)
</details>

---

### 14. Which command runs DeepEval tests from a Python test file?
- [ ] A) `deepeval test run test_chatbot.py`
- [ ] B) `promptfoo eval`
- [ ] C) `python -m ragas`
- [ ] D) `deepeval start`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** DeepEval integrates with pytest-style tests, and its CLI runs them with LLM-specific reporting.
- **Why others are wrong:**
  - B) The Promptfoo CLI.
  - C) & D) Not valid commands for this purpose.
</details>

---

### 15. Which DeepEval metric lets you define custom evaluation criteria in natural language, scored by an LLM?
- [ ] A) `GEval`
- [ ] B) `ExactMatch`
- [ ] C) `LatencyMetric`
- [ ] D) `BLEU`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `GEval`

**Explanation:** G-Eval uses an LLM with your criteria (and generated evaluation steps) to score outputs, which makes it a flexible custom judge.
- **Why others are wrong:**
  - B) A deterministic check, not criteria-based.
  - C) Performance, not quality.
  - D) An n-gram overlap metric, not custom criteria.
</details>

---

### 16. Which Ragas metric can be computed *without* a ground-truth reference answer?
- [ ] A) Context recall
- [ ] B) Answer correctness
- [ ] C) Faithfulness
- [ ] D) All of them require references

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Faithfulness

**Explanation:** Faithfulness only needs the question, the answer and the retrieved contexts, so it works on unlabelled production traffic.
- **Why others are wrong:**
  - A) Recall needs a reference to know what should have been retrieved.
  - B) Correctness compares the answer to a reference.
  - D) Faithfulness is reference-free.
</details>

---

### 17. Which tool is best described as "YAML-config-first, CLI-driven, compares prompts and providers side by side, with a web viewer and built-in red-teaming"?
- [ ] A) Ragas
- [ ] B) DeepEval
- [ ] C) Promptfoo
- [ ] D) Locust

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Promptfoo

**Explanation:** Promptfoo's strengths are declarative configs, matrix comparisons and the `view` UI. It also ships a `redteam` feature.
- **Why others are wrong:**
  - A) A Python library focused on RAG metrics.
  - B) Python and pytest-centric.
  - D) A load-testing tool.
</details>

---

### 18. Which framework is best known for pytest-style unit testing of LLM outputs in Python?
- [ ] A) Promptfoo
- [ ] B) DeepEval
- [ ] C) Ragas
- [ ] D) k6

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) DeepEval

**Explanation:** DeepEval positions itself as "pytest for LLMs", with metrics used as assertions inside test functions.
- **Why others are wrong:**
  - A) Configuration-driven, not pytest-native.
  - C) A metrics library, not a test runner.
  - D) A load-testing tool.
</details>

---

### 19. What is the most valuable role of automated LLM evaluation reporting in CI/CD?
- [ ] A) Producing colourful charts only
- [ ] B) Gating builds on metric thresholds and tracking metric trends across commits
- [ ] C) Replacing the golden dataset
- [ ] D) Speeding up the model

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Reports turn evaluation into a quality gate: fail when faithfulness drops below a threshold, and show trends to catch slow regressions.
- **Why others are wrong:**
  - A) Visuals without gates don't prevent regressions.
  - C) Reports *use* the dataset.
  - D) Reporting doesn't affect model speed.
</details>

---

### 20. For reproducibility, what is most important to record in every evaluation report?
- [ ] A) The tester's favourite colour
- [ ] B) The model version, prompt version, dataset version and evaluator/judge configuration
- [ ] C) Only the overall pass percentage
- [ ] D) The time of day

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Without these, a score change can't be explained or reproduced. Each is a variable that affects results.
- **Why others are wrong:**
  - A) & D) Irrelevant.
  - C) An aggregate alone hides *which* cases failed and *why*.
</details>

---

## Part 2: True / False

### 21. True or False: A RAG answer can be fully faithful to its context and still factually wrong.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** If the knowledge base is outdated or incorrect, a faithful answer repeats the error. Faithfulness ≠ correctness.
</details>

---

### 22. True or False: High context recall guarantees high faithfulness.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** The right information can be retrieved and the generator can still ignore it or add ungrounded claims.
</details>

---

### 23. True or False: Promptfoo can compare multiple prompts and providers side by side in a single evaluation.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Its matrix view (prompts × providers × tests) is a core feature.
</details>

---

### 24. True or False: DeepEval metrics use a threshold to decide whether a test case passes.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** For example, `FaithfulnessMetric(threshold=0.7)` passes when the score is at or above 0.7.
</details>

---

### 25. True or False: Ragas metrics are computed entirely without LLM calls.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Core Ragas metrics such as faithfulness use an LLM to extract and verify claims, and some also use embeddings. That adds cost and some variance to evaluation runs.
</details>

---

### 26. True or False: Hallucinations only occur when the retriever returns no documents.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Models also hallucinate when given relevant context: they contradict it, embellish it or blend in prior knowledge.
</details>

---

### 27. True or False: Context precision is concerned with *where* relevant chunks are ranked.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** It rewards retrievers that put relevant chunks at the top ranks.
</details>

---

### 28. True or False: Evaluation reports should be saved as CI artifacts so trends can be analysed over time.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Historical reports reveal gradual drift that single-run gates may miss.
</details>

---

### 29. True or False: `promptfoo view` opens a local web UI to browse evaluation results.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** The viewer shows per-test outputs, pass/fail and comparisons across prompts and providers.
</details>

---

### 30. True or False: Increasing retrieval top-k always improves answer quality.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** More chunks can add noise, push key facts into the middle of a long context, and raise cost and latency. Recall may rise while precision and answer quality fall.
</details>

---

## Part 3: Code Prediction

### 31. What does this code print?
```python
claims = {
    "refund in 30 days": True,
    "free shipping": False,
    "store credit option": True,
    "no receipt needed": False,
}  # True = supported by context
print(sum(claims.values()) / len(claims))
```
- [ ] A) 0.25
- [ ] B) 0.5
- [ ] C) 0.75
- [ ] D) 2

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 0.5

**Explanation:** Two of the four claims are supported, so the faithfulness score is 0.5.
- **Why others are wrong:**
  - A) & C) Miscounted supported claims.
  - D) That is the raw count, not the ratio.
</details>

---

### 32. What does this code print?
```python
ranks = [1, 3, None, 2]   # rank of first relevant doc per query (None = not found)
rr = [1 / r if r else 0 for r in ranks]
print(round(sum(rr) / len(rr), 3))
```
- [ ] A) 0.611
- [ ] B) 0.458
- [ ] C) 0.5
- [ ] D) 1.833

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 0.458

**Explanation:** Reciprocal ranks are 1 + 0.333 + 0 + 0.5 = 1.833, and 1.833 ÷ 4 ≈ 0.458 (MRR). A missed query contributes 0.
- **Why others are wrong:**
  - A) Divides by 3, ignoring the missed query.
  - C) Approximation error.
  - D) The sum, not the mean.
</details>

---

### 33. Using the same `ranks`, what does this print?
```python
print(sum(1 for r in ranks if r and r <= 2) / len(ranks))
```
- [ ] A) 0.25
- [ ] B) 0.5
- [ ] C) 0.75
- [ ] D) 1.0

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 0.5

**Explanation:** Hit rate@2: only the queries with rank 1 and rank 2 count, so 2 ÷ 4 = 0.5.
- **Why others are wrong:**
  - A) Counts only rank 1.
  - C) Wrongly includes rank 3.
  - D) The None query and the rank-3 query are misses.
</details>

---

### 34. What does this code print?
```python
retrieved = ["d1", "d7", "d3", "d9"]
relevant = {"d1", "d3"}
k = 3
print(len([d for d in retrieved[:k] if d in relevant]) / k)
```
- [ ] A) 0.5
- [ ] B) 0.6666666666666666
- [ ] C) 1.0
- [ ] D) 0.3333333333333333

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 0.6666666666666666

**Explanation:** The top 3 are d1, d7, d3, and two of them are relevant, so precision@3 = 2/3.
- **Why others are wrong:**
  - A) Would be precision@4 (2/4).
  - C) d7 is irrelevant.
  - D) Counts only one relevant document.
</details>

---

### 35. What does this code print?
```python
gt_claims = ["30-day window", "original receipt", "store credit"]
ctx = "Returns accepted within a 30-day window. Store credit is offered."
covered = [c for c in gt_claims if c.lower() in ctx.lower()]
print(len(covered), "/", len(gt_claims))
```
- [ ] A) `3 / 3`
- [ ] B) `2 / 3`
- [ ] C) `1 / 3`
- [ ] D) `0 / 3`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `2 / 3`

**Explanation:** "30-day window" and "store credit" (matched after lowercasing) are found, but "original receipt" isn't. Context recall ≈ 0.67, so the retriever missed part of the needed information.
- **Why others are wrong:**
  - A) "original receipt" is missing.
  - C) Forgets the case-insensitive match on "Store credit".
  - D) Two claims are present.
</details>

---

### 36. Given this Promptfoo test, will it pass if the model outputs `"The answer is 4."`?
```yaml
tests:
  - vars:
      question: "What is 2+2?"
    assert:
      - type: equals
        value: "4"
```
- [ ] A) Yes, because the output contains 4
- [ ] B) No, because `equals` requires the whole output to match exactly
- [ ] C) Yes, because Promptfoo ignores extra words
- [ ] D) The config is invalid

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** `equals` is an exact comparison. Use `contains`, `icontains` or `regex` for substring or pattern checks.
- **Why others are wrong:**
  - A) That describes `contains`, not `equals`.
  - C) Promptfoo does not loosen `equals`.
  - D) The YAML is valid.
</details>

---

### 37. A DeepEval metric is configured as below and `measure()` sets its score to 0.65. What does `metric.is_successful()` return?
```python
from deepeval.metrics import AnswerRelevancyMetric
metric = AnswerRelevancyMetric(threshold=0.7)
metric.measure(test_case)   # resulting metric.score == 0.65
print(metric.is_successful())
```
- [ ] A) `True`
- [ ] B) `False`
- [ ] C) `0.65`
- [ ] D) `None`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `False`

**Explanation:** 0.65 is below the 0.7 threshold, so the test case fails.
- **Why others are wrong:**
  - A) The score doesn't meet the threshold.
  - C) `is_successful()` returns a boolean; the score lives in `metric.score`.
  - D) It returns a definite boolean after measuring.
</details>

---

### 38. What does this CI gate print?
```python
metrics = {"faithfulness": 0.86, "answer_relevancy": 0.91, "context_recall": 0.72}
gates   = {"faithfulness": 0.85, "answer_relevancy": 0.85, "context_recall": 0.75}
failed = [m for m in gates if metrics[m] < gates[m]]
print("BUILD FAILED" if failed else "BUILD PASSED", failed)
```
- [ ] A) `BUILD PASSED []`
- [ ] B) `BUILD FAILED ['context_recall']`
- [ ] C) `BUILD FAILED ['faithfulness', 'context_recall']`
- [ ] D) `BUILD FAILED ['answer_relevancy']`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `BUILD FAILED ['context_recall']`

**Explanation:** Only context recall (0.72 < 0.75) misses its gate. The report names which metric failed, so the team knows to look at retrieval.
- **Why others are wrong:**
  - A) One gate fails.
  - C) 0.86 ≥ 0.85, so faithfulness passes.
  - D) 0.91 ≥ 0.85.
</details>

---

## Part 4: Fill-in-the-Blank

### 39. RAG stands for Retrieval-Augmented ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `Generation`

**Explanation:** The model generates answers augmented with retrieved knowledge.
</details>

---

### 40. A hallucination that directly contradicts the provided source context is called ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `intrinsic`

**Explanation:** Extrinsic hallucinations add unverifiable info; intrinsic ones contradict the source.
</details>

---

### 41. By default, Promptfoo reads its configuration from `______.yaml`.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `promptfooconfig`

**Explanation:** The file defines prompts, providers, tests and assertions.
</details>

---

### 42. To run DeepEval tests from the CLI: `deepeval test ______ test_chatbot.py`.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `run`

**Explanation:** `deepeval test run` executes pytest-style LLM tests with DeepEval's reporting.
</details>

---

### 43. The Ragas metric that measures whether the answer's claims are supported by the retrieved contexts is ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `faithfulness`

**Explanation:** It is reference-free and needs only the question, answer and contexts.
</details>

---

### 44. In DeepEval, a single evaluation case is created with the `LLM______` class.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `TestCase` (i.e. `LLMTestCase`)

**Explanation:** It holds `input`, `actual_output`, `expected_output` and `retrieval_context`.
</details>

---

### 45. MRR stands for Mean ______ Rank.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `Reciprocal`

**Explanation:** The average of 1 ÷ (rank of first relevant result) across queries.
</details>

---

## Part 5: Scenario & Matching

### 46. Match each tool to the description that fits it best.

| Tool | Description |
|---|---|
| 1. Promptfoo | a. Python library specialized in RAG metrics (faithfulness, context precision/recall) |
| 2. DeepEval | b. YAML-driven CLI for prompt/provider comparison and red-teaming |
| 3. Ragas | c. pytest-style LLM unit testing with metrics such as GEval |

- [ ] A) 1-b, 2-c, 3-a
- [ ] B) 1-a, 2-b, 3-c
- [ ] C) 1-c, 2-a, 3-b
- [ ] D) 1-b, 2-a, 3-c

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) 1-b, 2-c, 3-a

**Explanation:** Each tool's centre of gravity: Promptfoo is configuration and comparison, DeepEval is test-runner integration, Ragas is RAG-specific metrics.
- **Why others are wrong:**
  - B) Promptfoo isn't primarily a RAG-metrics library.
  - C) DeepEval isn't the RAG-specialist library here.
  - D) Swaps DeepEval and Ragas.
</details>

---

### 47. Your RAG bot scores faithfulness 0.95 but answer correctness only 0.40. What is the most likely root cause?
- [ ] A) The generator is hallucinating heavily
- [ ] B) The retrieved content (or the knowledge base) is wrong, outdated or off-target, and the bot is faithfully repeating it
- [ ] C) The judge model is too large
- [ ] D) Latency is too high

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** High faithfulness shows the generator sticks to the context. Low correctness means the context itself leads to wrong answers. Inspect the retrieved chunks and the knowledge-base freshness.
- **Why others are wrong:**
  - A) Heavy hallucination would lower faithfulness.
  - C) Judge size doesn't explain this pattern.
  - D) Latency doesn't affect correctness scores.
</details>

---

### 48. Context recall is 0.45 while faithfulness is 0.92. Where should the team focus?
- [ ] A) Rewriting the generation prompt
- [ ] B) Improving retrieval: chunking strategy, embedding model, top-k or hybrid search
- [ ] C) Switching to a larger LLM for generation
- [ ] D) Lowering the faithfulness threshold

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The generator uses what it gets (high faithfulness), but the retriever misses needed information (low recall).
- **Why others are wrong:**
  - A) & C) Generation is already behaving well.
  - D) Changing thresholds hides the problem.
</details>

---

### 49. Match each hallucination type to its example.

| Type | Example |
|---|---|
| 1. Intrinsic | a. "According to Section 14 of the manual…" (no such section exists) |
| 2. Extrinsic | b. Context says 5% interest; the bot says 7% |
| 3. Fabricated citation | c. The bot adds a claim about a loyalty programme that isn't in the context |

- [ ] A) 1-b, 2-c, 3-a
- [ ] B) 1-c, 2-b, 3-a
- [ ] C) 1-a, 2-c, 3-b
- [ ] D) 1-b, 2-a, 3-c

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) 1-b, 2-c, 3-a

**Explanation:** Intrinsic contradicts the source, extrinsic adds unverifiable content, and a fabricated citation invents a source.
- **Why others are wrong:**
  - B) Swaps intrinsic and extrinsic.
  - C) & D) Misplace the citation example.
</details>

---

### 50. A stakeholder asks: "Is prompt v2 better than prompt v1?" Which report design answers this best?
- [ ] A) Run v2 on a new dataset and report its average score
- [ ] B) Run v1 and v2 on the same versioned golden dataset with the same evaluators, and report per-metric deltas plus the specific cases that regressed
- [ ] C) Ask the team which prompt they prefer
- [ ] D) Report only v2's latency

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A fair comparison holds everything constant except the prompt. Regression examples keep the decision from being made on averages alone.
- **Why others are wrong:**
  - A) A different dataset makes the comparison invalid.
  - C) Opinion isn't evidence.
  - D) Latency alone ignores quality.
</details>

---
