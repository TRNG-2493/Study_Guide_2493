# Week 10 · Lecture 09: Code-Driven Evaluation and Reporting

**Topics:**

1. [DeepEval](#topic-1)
2. [Ragas](#topic-2)
3. [Automated LLM Evaluation Reporting](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Open your `3-wednesday` folder. `python promptfoo/mini_promptfoo.py l08_config.yaml` should print one PASS and three FAILs.
> 2. Open a terminal **inside the `3-wednesday` folder**.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `3-wednesday` folder |
| 💻 **Terminal** | Terminal, inside the `3-wednesday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

Lecture 08 ran evaluations from configuration. Today's two tools run them from **Python code**. **DeepEval** fits LLM evaluation into pytest; **Ragas** specialises in RAG metrics. Both call a **judge model** for most metrics, so this handout shows their real code for reference (labelled **not run**) and has you build the same structures locally on this week's validated checks, so everyone gets the same output. Topic 3 then turns results into a report that a pipeline can act on.


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Describe** DeepEval's test case, metric and `assert_test` model, and run the same structure as a pytest suite.
- **Build** Ragas evaluation samples with the field names Ragas expects, and score ID-based metrics locally.
- **Generate** an evaluation report from results, with settings, gates, a comparison with the previous run, failures and limits, and an exit code for a pipeline.

---

<a id="topic-1"></a>

# Topic 1: DeepEval

## Definition

**DeepEval** is an open-source Python framework that brings LLM evaluation into pytest. An **`LLMTestCase`** holds one interaction (input, actual output, expected output, retrieval context). A **metric** measures a test case and gives a score from 0 to 1, a threshold and a **reason**. **`assert_test(case, metrics)`** fails the test if any metric scores below its threshold, so the run produces the familiar pytest pass/fail list. Most metrics (faithfulness, answer relevancy, G-Eval) use a judge model, and a metric's **name isn't its definition**: DeepEval's faithfulness counts a claim as truthful unless it *contradicts* the context, so an unsupported addition like G-07's may pass unless `penalize_ambiguous_claims=True`.

## Key Ideas

1. **The real DeepEval test** (from the written lesson, **not run**):

   ```python
   case = LLMTestCase(input=g["question"], actual_output=answer,
                      expected_output=g["reference"], retrieval_context=POLICY)
   assert_test(case, [FaithfulnessMetric(threshold=0.85, penalize_ambiguous_claims=True),
                      AnswerRelevancyMetric(threshold=0.7), correctness])
   ```

2. **Thresholds are decisions, not defaults:** many DeepEval metrics default to 0.5; ShopHelp's agreed faithfulness gate is 0.85.
3. **Pass only the answer text** as `actual_output`, and leave refusal items to the exact suite.
4. **Test the metrics before you trust them:** run them on items with known verdicts (G-07, G-09) whenever the version or judge changes.

## Worked Example: A DeepEval-Style Suite

### Step 1 (📝 Editor): Read the ready-made DeepEval-style classes

Open `deepeval_style.py`. It mirrors DeepEval's shapes, built on this week's validated checks instead of a judge model:

| In `deepeval_style.py` | Mirrors in DeepEval | What it does |
|---|---|---|
| `LLMTestCase` | `LLMTestCase` | One interaction: input, actual output, expected output (plus the golden record) |
| `FaithfulnessMetric(threshold)` | `FaithfulnessMetric` | `measure(case)` sets a `score` and a `reason`, and passes if score ≥ threshold (Lecture 06's faithfulness) |
| `CorrectnessMetric(threshold)` | a correctness / G-Eval metric | The same, with Lecture 06's correctness score |
| `failed_metrics(case, metrics)` | `assert_test(case, metrics)` | A message for every metric below its threshold |
| `cases()` | a dataset of test cases | One `LLMTestCase` per answerable golden item, with ShopHelp's saved answer |

Run it on its own to see each item's result:

```bash
python deepeval_style.py
```

### Step 2 (📝 Editor): The pytest suite

Create `test_l09_quality.py`:

```python
# test_l09_quality.py
import pytest
from deepeval_style import CorrectnessMetric, FaithfulnessMetric, cases, failed_metrics

@pytest.mark.parametrize("case", list(cases()), ids=lambda c: c.golden["id"])
def test_answer_quality(case):
    fails = failed_metrics(case, [FaithfulnessMetric(0.85), CorrectnessMetric(0.8)])
    assert not fails, "; ".join(fails)
```

**What this code does:**

- `parametrize` runs `test_answer_quality` once per test case; `ids=` names each run by its golden ID, so a failure says **G-07**, not "case 7".
- The thresholds are **decisions** (Key Idea 2): 0.85 is ShopHelp's agreed faithfulness gate.
- `assert not fails, "; ".join(fails)` fails the test with every failing metric's reason as the message, just as `assert_test` does.

### Step 3 (💻 Terminal): Run the suite

```bash
python -m pytest -q --tb=no -rN test_l09_quality.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# test_l09_quality.py
import pytest
from deepeval_style import CorrectnessMetric, FaithfulnessMetric, cases, failed_metrics

@pytest.mark.parametrize("case", list(cases()), ids=lambda c: c.golden["id"])
def test_answer_quality(case):
    fails = failed_metrics(case, [FaithfulnessMetric(0.85), CorrectnessMetric(0.8)])
    assert not fails, "; ".join(fails)
```

</details>

## Checkpoint

<!-- run: python deepeval_style.py -->
<!-- run: python -m pytest -q --tb=no -rN test_l09_quality.py -->
```text
G-01 PASS
G-02 PASS
G-03 PASS
G-04 FAIL  FaithfulnessMetric 0.00 < 0.85 (0 of 1 claims supported); CorrectnessMetric 0.00 < 0.8 (agreement with reference 0.00)
G-05 PASS
G-06 PASS
G-07 FAIL  FaithfulnessMetric 0.50 < 0.85 (1 of 2 claims supported); CorrectnessMetric 0.67 < 0.8 (agreement with reference 0.67)
G-08 PASS
G-09 FAIL  FaithfulnessMetric 0.00 < 0.85 (0 of 1 claims supported); CorrectnessMetric 0.00 < 0.8 (agreement with reference 0.00)
G-10 PASS
G-11 PASS
```

```text
...F..F.F..                                                              [100%]
3 failed, 8 passed in 0.02s
```

The meaning defects (G-04, G-07, G-09) fail with reasons. G-06 and G-10 **pass**: their defects are structural (wrong citation, wrong type), which these metrics don't look at. That's why the exact suite stays alongside any metric framework. (The time varies.)

## Your Turn

1. **(In class, 3 min)** Run `python -m pytest -q --tb=short -rN test_l09_quality.py -k G-07` and find the reason in the output.
2. **(After class)** In `test_l09_quality.py`, write a third metric class, `LengthMetric(threshold=60)`, with the same shape as the ones in `deepeval_style.py`: its score is the word count, and it passes when the count is **below** the threshold. Add it to the list in the test. Which items fail?
3. **(After class)** With DeepEval installed and a judge configured, the real `FaithfulnessMetric` without `penalize_ambiguous_claims` might pass G-07. Explain why in two sentences, using the difference between "contradicts" and "unsupported".

---

<a id="topic-2"></a>

# Topic 2: Ragas

## Definition

**Ragas** is an open-source Python library for evaluating LLM applications, focused on RAG. It provides retrieval metrics (context precision, context recall), generation metrics (faithfulness, response relevancy) and end-to-end metrics (answer correctness), in **LLM-based**, **non-LLM** and **ID-based** variants. Each evaluation **sample** uses fixed field names: `user_input`, `response`, `retrieved_contexts`, `reference`, and for ID-based metrics `retrieved_context_ids` and `reference_context_ids`. Ragas changes quickly (its documentation presents a newer "collections" API and marks the older one for deprecation), so pin the version, read the documentation for that version and record it in every report.

## Key Ideas

1. **Real Ragas scoring** (from the written lesson, **not run**; it needs a judge model and an API key):

   ```python
   llm = llm_factory("gpt-4o-mini", client=AsyncOpenAI())
   faithfulness = Faithfulness(llm=llm)
   f = await faithfulness.ascore(user_input=s["user_input"], response=s["response"],
                                 retrieved_contexts=s["retrieved_contexts"])
   ```

2. **Choose the variant by what you have:** ID labels → ID-based metrics (deterministic, cheap); only reference answers → LLM-based (calibrate the judge first).
3. **ID-based precision ignores rank and is capped by *k*:** with *k* = 2 and one relevant chunk, the best possible score is 0.50.
4. **"Faithfulness" differs between tools:** compare Ragas, DeepEval and your own check on the same samples before choosing one for a gate.

## Worked Example: Build Ragas Samples and Score Them Locally

### Step 1 (📝 Editor): Build one sample per answerable item

Create `l09_ragas_samples.py`:

```python
# l09_ragas_samples.py
import json, os
import messages as M
from llm_app import ScriptedModel
from rag import CHUNKS, rag_messages, retrieve
from rag_metrics import context_recall, faithful_to

model, samples = ScriptedModel("replies/rag_v1.json"), []
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    ids = retrieve(g["question"])
    samples.append({"user_input": g["question"],
                    "response": json.loads(model.complete(rag_messages(g["question"])))["answer"],
                    "retrieved_contexts": [CHUNKS[i] for i in ids],
                    "reference": g["reference"],
                    "retrieved_context_ids": ids,
                    "reference_context_ids": g["expected_refs"]})
```

**What this code does:** for each answerable golden item, runs the RAG app and stores everything Ragas needs under Ragas's own field names: the question, the answer, the retrieved chunk texts and IDs, the reference answer and the relevant IDs.

### Step 2 (📝 Editor): Save the samples

```python

os.makedirs("reports", exist_ok=True)
with open("reports/l09_ragas_samples.jsonl", "w", encoding="utf-8") as f:
    f.writelines(json.dumps(s) + "\n" for s in samples)
print(f"{len(samples)} samples written; fields: {', '.join(samples[0])}")
```

**What this code does:** creates the `reports/` folder if it doesn't exist yet, then writes one JSON sample per line. This file is exactly what the real Ragas code would read, so the expensive judge step can run later, separately.

### Step 3 (📝 Editor): Score ID precision, ID recall and faithfulness

```python

def id_precision(s):
    got = s["retrieved_context_ids"]
    return len(set(got) & set(s["reference_context_ids"])) / len(got) if got else 0.0

scores = {
    "id_context_precision": [id_precision(s) for s in samples],
    "id_context_recall": [context_recall(s["retrieved_context_ids"], s["reference_context_ids"])
                          for s in samples],
    "faithfulness": [faithful_to(s["response"], s["user_input"], s["retrieved_context_ids"])
                     for s in samples],
}
for name, values in scores.items():
    print(f"{name:<21} mean {sum(values) / len(values):.2f}  min {min(values):.2f}")
```

**What this code does:** `id_precision` is relevant retrieved ÷ retrieved, ignoring order (Ragas's ID-based precision). Recall and faithfulness reuse Lecture 08's functions. Each metric is reported with its **mean and minimum**, because the minimum shows the worst item.

### Step 4 (📝 Editor): Separate the refusal

```python

answered = [f for s, f in zip(samples, scores["faithfulness"]) if s["response"] != M.NOT_FOUND]
print(f"faithfulness without refusals: mean {sum(answered) / len(answered):.2f} over {len(answered)}")
```

**What this code does:** recomputes faithfulness without samples whose response is the defined refusal, which has no claims about the context.

### Step 5 (💻 Terminal): Run it

```bash
python l09_ragas_samples.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l09_ragas_samples.py
import json, os
import messages as M
from llm_app import ScriptedModel
from rag import CHUNKS, rag_messages, retrieve
from rag_metrics import context_recall, faithful_to

model, samples = ScriptedModel("replies/rag_v1.json"), []
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    ids = retrieve(g["question"])
    samples.append({"user_input": g["question"],
                    "response": json.loads(model.complete(rag_messages(g["question"])))["answer"],
                    "retrieved_contexts": [CHUNKS[i] for i in ids],
                    "reference": g["reference"],
                    "retrieved_context_ids": ids,
                    "reference_context_ids": g["expected_refs"]})

os.makedirs("reports", exist_ok=True)
with open("reports/l09_ragas_samples.jsonl", "w", encoding="utf-8") as f:
    f.writelines(json.dumps(s) + "\n" for s in samples)
print(f"{len(samples)} samples written; fields: {', '.join(samples[0])}")

def id_precision(s):
    got = s["retrieved_context_ids"]
    return len(set(got) & set(s["reference_context_ids"])) / len(got) if got else 0.0

scores = {
    "id_context_precision": [id_precision(s) for s in samples],
    "id_context_recall": [context_recall(s["retrieved_context_ids"], s["reference_context_ids"])
                          for s in samples],
    "faithfulness": [faithful_to(s["response"], s["user_input"], s["retrieved_context_ids"])
                     for s in samples],
}
for name, values in scores.items():
    print(f"{name:<21} mean {sum(values) / len(values):.2f}  min {min(values):.2f}")

answered = [f for s, f in zip(samples, scores["faithfulness"]) if s["response"] != M.NOT_FOUND]
print(f"faithfulness without refusals: mean {sum(answered) / len(answered):.2f} over {len(answered)}")
```

</details>

## Checkpoint

```text
11 samples written; fields: user_input, response, retrieved_contexts, reference, retrieved_context_ids, reference_context_ids
id_context_precision  mean 0.45  min 0.00
id_context_recall     mean 0.82  min 0.00
faithfulness          mean 0.91  min 0.00
faithfulness without refusals: mean 1.00 over 10
```

ID precision is low (0.45) mostly because *k* = 2 caps it at 0.50 when one chunk is relevant: a property of the metric, not a defect. Faithfulness looks like 0.91, but the only "unfaithful" sample is G-11's **refusal**, scored as if it were an answer; without it, faithfulness is 1.00. Read how a metric treats special cases before reading its mean.

## Your Turn

1. **(In class, 3 min)** Open `reports/l09_ragas_samples.jsonl` and find the G-06 sample. Which field shows the retrieval failure without any metric?
2. **(After class)** Change `retrieve(g["question"])` to `retrieve(g["question"], k=1)` and rerun. Explain the change in ID precision.
3. **(After class)** Project 3's assistant has no retrieval. Write the fields one reduced Ragas sample would have, using the whole policy as `retrieved_contexts` (one rule per string).

---

<a id="topic-3"></a>

# Topic 3: Automated LLM Evaluation Reporting

## Definition

**Automated evaluation reporting** generates the evaluation report with code, from the evaluation's own results, so every report is repeatable, complete and comparable with the last one. A complete report has **settings** (what was evaluated, with which data and versions), **gates** (thresholds and pass/fail), **breakdowns**, **failures with the actual answers**, a **comparison with the previous run** and honest **limits**. The results are saved as JSON (the source of truth) and rendered as Markdown for people, and the script exits with a non-zero code when a gate fails, so a pipeline can block a release.

## Key Ideas

1. **Gates come from a file** (`gates.json`): 0.80 golden pass rate, 1.00 refusal accuracy, 0.85 faithfulness.
2. **Compare per item, not just overall:** a better average can hide a new failure (a **regression**).
3. **Settings and limits are the parts most often missing,** and the ones a reader needs to trust the numbers.
4. **Exit codes connect to CI:** 0 means all gates passed; 1 means at least one failed.

## Worked Example: Report Prompt v1.1 Against v1

`report.py` provides `evaluate(replies_file, label)`: it runs the exact checks, correctness and faithfulness over the golden set (Lectures 05 and 06) and returns `{"run", "dataset", "metrics", "items"}`. Prompt v1.1's saved replies are in `replies/v1_1.json`.

### Step 1 (📝 Editor): Evaluate both versions

Create `l09_report.py`:

```python
# l09_report.py
import json, os, sys
from report import evaluate

os.makedirs("reports", exist_ok=True)
gates = json.load(open("gates.json", encoding="utf-8"))
before = evaluate("replies/v1.json", "prompt-v1")
after = evaluate("replies/v1_1.json", "prompt-v1.1")
json.dump(after, open("reports/l09-prompt-v1.1.json", "w", encoding="utf-8"), indent=1)
```

**What this code does:** makes sure the `reports/` folder exists, evaluates the previous and the new prompt with the same checks and data, and saves the new results as JSON, the report's source of truth.

### Step 2 (📝 Editor): Settings and gates

```python

lines = [f"# Evaluation report: {after['run']} on {after['dataset']}", "",
         "## Settings", "- replies: replies/v1_1.json (saved, illustrative)", "- gates: gates.json", "",
         "## Gates (previous run in brackets)"]
for name, limit in gates.items():
    now, then = after["metrics"][name], before["metrics"][name]
    lines.append(f"- {name}: {now:.2f} ({then:.2f}), gate {limit:.2f}: {'PASS' if now >= limit else 'FAIL'}")
```

**What this code does:** builds the Markdown report as a list of lines. Each gate shows the new value, the previous value in brackets, the threshold and the verdict.

### Step 3 (📝 Editor): Per-item comparison, failures and limits

```python

was = {r["id"]: r["passed"] for r in before["items"]}
fixed = [r["id"] for r in after["items"] if r["passed"] and not was[r["id"]]]
broken = [r["id"] for r in after["items"] if not r["passed"] and was[r["id"]]]
lines += ["", f"## Compared with {before['run']}", f"- newly passing: {fixed}", f"- newly failing: {broken}"]
lines += ["", "## Failures"] + [f"- {r['id']}: {r['answer']}" for r in after["items"] if not r["passed"]]
lines += ["", "## Limits", "- 14 golden items; saved replies, one run per item; word-overlap faithfulness"]
```

**What this code does:** `was` maps each ID to its previous result. Items that now pass are **fixed**; items that passed before and now fail are **regressions**. Failures list the actual answers so a reader can see the problem without opening another file.

### Step 4 (📝 Editor): Write, print and exit with the gate result

```python

text = "\n".join(lines)
open("reports/l09-prompt-v1.1.md", "w", encoding="utf-8").write(text + "\n")
print(text)
all_pass = all(after["metrics"][name] >= limit for name, limit in gates.items())
print("EXIT CODE", 0 if all_pass else 1)
sys.exit(0 if all_pass else 1)
```

**What this code does:** saves the Markdown, prints it, and exits with 0 only if every gate passed.

### Step 5 (💻 Terminal): Run it

```bash
python l09_report.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l09_report.py
import json, os, sys
from report import evaluate

os.makedirs("reports", exist_ok=True)
gates = json.load(open("gates.json", encoding="utf-8"))
before = evaluate("replies/v1.json", "prompt-v1")
after = evaluate("replies/v1_1.json", "prompt-v1.1")
json.dump(after, open("reports/l09-prompt-v1.1.json", "w", encoding="utf-8"), indent=1)

lines = [f"# Evaluation report: {after['run']} on {after['dataset']}", "",
         "## Settings", "- replies: replies/v1_1.json (saved, illustrative)", "- gates: gates.json", "",
         "## Gates (previous run in brackets)"]
for name, limit in gates.items():
    now, then = after["metrics"][name], before["metrics"][name]
    lines.append(f"- {name}: {now:.2f} ({then:.2f}), gate {limit:.2f}: {'PASS' if now >= limit else 'FAIL'}")

was = {r["id"]: r["passed"] for r in before["items"]}
fixed = [r["id"] for r in after["items"] if r["passed"] and not was[r["id"]]]
broken = [r["id"] for r in after["items"] if not r["passed"] and was[r["id"]]]
lines += ["", f"## Compared with {before['run']}", f"- newly passing: {fixed}", f"- newly failing: {broken}"]
lines += ["", "## Failures"] + [f"- {r['id']}: {r['answer']}" for r in after["items"] if not r["passed"]]
lines += ["", "## Limits", "- 14 golden items; saved replies, one run per item; word-overlap faithfulness"]

text = "\n".join(lines)
open("reports/l09-prompt-v1.1.md", "w", encoding="utf-8").write(text + "\n")
print(text)
all_pass = all(after["metrics"][name] >= limit for name, limit in gates.items())
print("EXIT CODE", 0 if all_pass else 1)
sys.exit(0 if all_pass else 1)
```

</details>

## Checkpoint

```text
# Evaluation report: prompt-v1.1 on golden_v1

## Settings
- replies: replies/v1_1.json (saved, illustrative)
- gates: gates.json

## Gates (previous run in brackets)
- golden_pass_rate: 0.71 (0.57), gate 0.80: FAIL
- refusal_accuracy: 1.00 (0.67), gate 1.00: PASS
- faithfulness_avg: 0.82 (0.77), gate 0.85: FAIL

## Compared with prompt-v1
- newly passing: ['G-04', 'G-07', 'G-12']
- newly failing: ['G-05']

## Failures
- G-05: You can return items within 14 days of delivery.
- G-06: No. Returned items must be unused and in their original packaging.
- G-09: Yes, you can combine SAVE10 with one coupon from another promotion.
- G-10: Gift cards cannot be returned or refunded.

## Limits
- 14 golden items; saved replies, one run per item; word-overlap faithfulness
EXIT CODE 1
```

Every metric improved and three items were fixed, but the per-item comparison reveals a **new regression**: G-05 now says **14 days** instead of 30. An overall score alone would have hidden it. Two gates still fail, so the exit code is 1 and a pipeline would block the release.

## Your Turn

1. **(In class, 3 min)** In a terminal, run `python l09_report.py`, then `echo $?` (macOS/Linux) or `echo $LASTEXITCODE` (PowerShell). What does the pipeline see?
2. **(After class)** Add a "By category" section to the report, using each item's `category` and `passed` fields.
3. **(After class)** Add two lines to "Limits" that a product owner should know before trusting these numbers.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `FileNotFoundError: reports/...` | The `os.makedirs("reports", exist_ok=True)` line is missing | Add it before the first write |
| `KeyError` in `was[r["id"]]` | The two runs used different golden sets | Compare runs on the same dataset version only |

---

## Lecture Wrap-Up: Quick Check

1. What are DeepEval's three core pieces?
2. Why did G-06 and G-10 pass the DeepEval-style suite?
3. Name the six Ragas sample fields used today.
4. Why was ID precision 0.45, and is that a defect?
5. What are the six parts of a complete evaluation report?
6. Why does the report compare items, not just overall metrics?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. `LLMTestCase`, metrics (score, threshold, reason) and `assert_test`.
2. Their defects are structural (wrong citation, `policy_refs` not a list), which meaning metrics don't check.
3. `user_input`, `response`, `retrieved_contexts`, `reference`, `retrieved_context_ids`, `reference_context_ids`.
4. *k* = 2 with one relevant chunk caps it at 0.50; it's a property of the metric, not of the retriever.
5. Settings, gates, breakdowns, failures with answers, comparison, limits.
6. Overall improvements can hide regressions, like G-05's 14 days.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **DeepEval** | A Python framework that runs LLM evaluation inside pytest |
| **`LLMTestCase`** | One interaction to evaluate: input, output, expected output, context |
| **G-Eval** | A DeepEval metric defined by plain-language criteria, graded by a judge |
| **Ragas** | A Python library of RAG evaluation metrics |
| **Sample** | One Ragas evaluation record with fixed field names |
| **ID-based metric** | A retrieval metric computed from chunk IDs and labels, no model |
| **Regression** | Something that worked before and fails now |
| **Exit code** | A program's result for the shell: 0 success, non-zero failure |

## Summary

- **DeepEval:** test cases, metrics with reasons and an `assert_test` equivalent in pytest: 3 failed (G-04, G-07, G-09), 8 passed.
- **Ragas:** samples with Ragas's field names; ID precision 0.45 (capped by *k*), recall 0.82, faithfulness 0.91, or 1.00 once the refusal is excluded.
- **Reporting:** prompt v1.1 improves every metric but adds a regression (G-05) and still fails two gates: exit code 1.
- Tomorrow: multi-turn conversations, memory and context windows, then performance and cost.
