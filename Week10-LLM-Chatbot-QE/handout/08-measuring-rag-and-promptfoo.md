# Week 10 · Lecture 08: Measuring RAG and Config-Driven Evaluation

**Topics:**

1. [RAG Evaluation Metrics](#topic-1)
2. [Promptfoo](#topic-2)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Open your `3-wednesday` folder. `python l07_retrieval.py` should report `hit@2: 9/11`.
> 2. Open `promptfoo/shophelp_provider.py` and skim it (11 lines).
> 3. **Optional:** if you have Node.js 20 or later, you can also run the real Promptfoo with `npx promptfoo@latest` (Topic 2, Step 6). Everything else works without it.
> 4. Open a terminal **inside the `3-wednesday` folder**.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `3-wednesday` folder |
| 💻 **Terminal** | Terminal, inside the `3-wednesday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

Lecture 07 found two RAG failures and traced both to retrieval. Topic 1 puts numbers on that with metrics that separate **retrieval** quality from **generation** quality. Topic 2 moves the checks you've written this week into **Promptfoo**, a tool that runs an evaluation from one YAML file.

**About Promptfoo here.** Promptfoo is a Node.js tool. So that everyone gets the same result without installing it, `promptfoo/mini_promptfoo.py` is a small **stand-in runner** that reads the same YAML and applies the same assertion types (`is-json`, `icontains`, `not-icontains`, `python`). It can't grade `llm-rubric` assertions, which need a model, so it reports them as skipped rather than passing them.


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Calculate** context recall and ranked context precision, and use them with faithfulness to locate a RAG failure.
- **Explain** why, in RAG, a faithful answer can still be wrong.
- **Write** a Promptfoo configuration with deterministic, Python and model-graded assertions, connected to the application through a Python provider.

---

<a id="topic-1"></a>

# Topic 1: RAG Evaluation Metrics

## Definition

**RAG evaluation metrics** measure the two stages separately. **Retrieval** metrics ask whether the right chunks came back: **context recall** = relevant chunks retrieved ÷ all relevant chunks, and **context precision** = how much of what was retrieved is relevant, with relevant chunks ranked high. **Generation** metrics ask what the model did with the context: **faithfulness to the context**, answer relevancy and correctness. In RAG, faithfulness is measured against the **retrieved** chunks, not the whole policy, so a model can be perfectly faithful to the wrong context and still give a wrong answer.

## Key Ideas

| Pattern | Retrieval | Faithful to context | Answer | Where to fix |
|---|---|---|---|---|
| All good | Recall 1.00 | 1.00 | Right | Nothing |
| Retrieval failure | Recall 0.00 | 1.00 | Wrong | Retriever, chunks |
| Generation failure | Recall 1.00 | Below 1.00 | Wrong | Prompt, model |

- **Ranked precision** averages precision@k at each rank that holds a relevant chunk: a relevant chunk at rank 1 scores 1.00; at rank 2 (behind an irrelevant one), 0.50.
- **ID-based metrics** need labels (here, `expected_refs`); they're deterministic and cheap. Model-based metrics handle varied wording but must be calibrated.
- **Report refusals separately:** a refusal has no claims to be faithful to.

## Worked Example: Retrieval and Generation Metrics per Item

`rag_metrics.py` provides `faithful_to(answer, question, chunk_ids)`: Lecture 06's faithfulness, measured against only the retrieved chunks. You write the retrieval metrics.

### Step 1 (📝 Editor): Context recall

Create `l08_rag_metrics.py`:

```python
# l08_rag_metrics.py
import json
import messages as M
from llm_app import ScriptedModel
from rag import rag_messages, retrieve
from rag_metrics import faithful_to
from semantic import facts_ok, same_polarity

def context_recall(retrieved, relevant):
    return len(set(retrieved) & set(relevant)) / len(relevant)
```

**What this code does:** the share of the relevant chunk IDs that appear among the retrieved ones. Order doesn't matter for recall.

### Step 2 (📝 Editor): Ranked context precision

```python

def context_precision(retrieved, relevant):
    hits, total = 0, 0.0
    for k, cid in enumerate(retrieved, 1):
        if cid in relevant:
            hits += 1
            total += hits / k
    return total / hits if hits else 0.0
```

**What this code does:** walks the retrieved list from rank 1. At each rank *k* holding a relevant chunk, it adds precision@k (relevant so far ÷ *k*), then averages those values. `['H-02', 'S-04']` with S-04 relevant gives 1/2 = 0.50.

### Step 3 (📝 Editor): Score every answerable item

```python

model = ScriptedModel("replies/rag_v1.json")
recalls, precisions = [], []
print("ID   retrieved            prec  recall faithful answer")
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    got = retrieve(g["question"])
    answer = json.loads(model.complete(rag_messages(g["question"])))["answer"]
    p, r = context_precision(got, g["expected_refs"]), context_recall(got, g["expected_refs"])
    precisions.append(p)
    recalls.append(r)
    faith = "refused" if answer == M.NOT_FOUND else f"{faithful_to(answer, g['question'], got):.2f}"
    right = facts_ok(g["expected_facts"], answer) and same_polarity(answer, g["reference"])
    print(f"{g['id']} {got!s:<20} {p:.2f}  {r:.2f}   {faith:<8} {'ok' if right else 'WRONG'}")
print(f"Mean context recall {sum(recalls) / len(recalls):.2f}, "
      f"mean ranked precision {sum(precisions) / len(precisions):.2f}")
```

**What this code does:** for each item, prints the retrieved IDs, both retrieval metrics, faithfulness to the retrieved chunks (or "refused") and whether the answer is right (Lecture 05's normalised facts plus polarity). The last line gives the means.

### Step 4 (💻 Terminal): Run it

```bash
python l08_rag_metrics.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l08_rag_metrics.py
import json
import messages as M
from llm_app import ScriptedModel
from rag import rag_messages, retrieve
from rag_metrics import faithful_to
from semantic import facts_ok, same_polarity

def context_recall(retrieved, relevant):
    return len(set(retrieved) & set(relevant)) / len(relevant)

def context_precision(retrieved, relevant):
    hits, total = 0, 0.0
    for k, cid in enumerate(retrieved, 1):
        if cid in relevant:
            hits += 1
            total += hits / k
    return total / hits if hits else 0.0

model = ScriptedModel("replies/rag_v1.json")
recalls, precisions = [], []
print("ID   retrieved            prec  recall faithful answer")
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    got = retrieve(g["question"])
    answer = json.loads(model.complete(rag_messages(g["question"])))["answer"]
    p, r = context_precision(got, g["expected_refs"]), context_recall(got, g["expected_refs"])
    precisions.append(p)
    recalls.append(r)
    faith = "refused" if answer == M.NOT_FOUND else f"{faithful_to(answer, g['question'], got):.2f}"
    right = facts_ok(g["expected_facts"], answer) and same_polarity(answer, g["reference"])
    print(f"{g['id']} {got!s:<20} {p:.2f}  {r:.2f}   {faith:<8} {'ok' if right else 'WRONG'}")
print(f"Mean context recall {sum(recalls) / len(recalls):.2f}, "
      f"mean ranked precision {sum(precisions) / len(precisions):.2f}")
```

</details>

## Checkpoint

```text
ID   retrieved            prec  recall faithful answer
G-01 ['S-01', 'S-02']     1.00  1.00   1.00     ok
G-02 ['S-01', 'S-02']     1.00  1.00   1.00     ok
G-03 ['S-02', 'S-01']     1.00  1.00   1.00     ok
G-04 ['S-03', 'S-01']     1.00  1.00   1.00     ok
G-05 ['H-02', 'S-04']     0.50  1.00   1.00     ok
G-06 ['S-06', 'H-02']     0.00  0.00   1.00     WRONG
G-07 ['S-06']             1.00  1.00   1.00     ok
G-08 ['S-07', 'S-01']     1.00  1.00   1.00     ok
G-09 ['S-07', 'S-08']     0.50  1.00   1.00     ok
G-10 ['S-09', 'H-03']     1.00  1.00   1.00     ok
G-11 ['S-02', 'S-01']     0.00  0.00   refused  WRONG
Mean context recall 0.82, mean ranked precision 0.73
```

G-06 is the key row: recall 0.00, faithful **1.00**, answer **WRONG**. The model used only what it was given (H-02's "pack it in its original packaging") and so told the shopper worn shoes can be returned. Faithful and wrong: the row itself says "fix retrieval". G-05 and G-09 show precision 0.50 because a less relevant chunk was ranked first, which didn't hurt these answers.

## Your Turn

1. **(In class, 3 min)** Calculate by hand `context_precision(['S-01', 'S-04', 'S-05'], ['S-04', 'S-05'])`. Then check it in a Python shell (`from l08_rag_metrics import context_precision`).
2. **(After class)** In Step 3, change `retrieve(g["question"])` to `retrieve(g["question"], k=4)` (the replies stay the same). How do mean recall and mean precision move, and why?
3. **(After class)** Explain to a product owner, in three sentences, why an average faithfulness of 1.00 doesn't mean the RAG assistant is correct.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `ZeroDivisionError` in `context_recall` | Called for a refusal item, which has no relevant chunks | Skip `should_refuse` items, as Step 3 does |
| Precision is the same as recall everywhere | Precision ignores rank | Use `enumerate(retrieved, 1)` and add `hits / k` only at relevant ranks |

---

<a id="topic-2"></a>

# Topic 2: Promptfoo

## Definition

**Promptfoo** is an open-source evaluation tool that runs **prompts × providers × tests** from one YAML configuration file and applies assertions to every output. A **provider** is what produces the output: a model API, or (as here) a **Python provider** that calls your whole application. Each test has variables (the question) and assertions, from deterministic ones (`is-json`, `icontains`, `not-icontains`) to custom `python` assertions and model-graded ones (`llm-rubric`). Because the evaluation lives in configuration, comparing two prompts or two models is a matter of adding a line, and the results viewer shows every output side by side.

## Key Ideas

| Part of the config | ShopHelp example | Purpose |
|---|---|---|
| `prompts` | `"{{question}}"` | The app builds the real messages, so the prompt is just the question |
| `providers` | `file://shophelp_provider.py` | Calls ShopHelp via `call_api(prompt, options, context)` |
| `defaultTest.assert` | `is-json`, rule-ID check | Runs on every test |
| `tests[].vars` | `question`, `refs` | Inputs and per-test expected values |
| `tests[].assert` | `icontains`, `not-icontains`, `llm-rubric` | Checks for this test |

- **Deterministic assertions first,** model-graded ones only for meaning, and calibrate any grader like a judge.
- **`python` assertions reuse your validated checks:** `get_assert(output, context)` returns pass, score and reason.
- **Pin the tool's version** for a team, keep API keys out of the config, and generate tests from the golden set rather than copying them by hand.

## Worked Example: An Evaluation Config with a Python Assertion

### Step 1 (📝 Editor): Read the provider

Open `promptfoo/shophelp_provider.py` (ready-made). Its `call_api` receives the rendered prompt (the question) and returns `{"output": ...}`: ShopHelp's reply for that question. To test a real model later, only this file changes.

### Step 2 (📝 Editor): Write a Python assertion for rule IDs

Create `promptfoo/l08_refs.py`:

```python
# promptfoo/l08_refs.py
import json

def get_assert(output, context):
    refs = json.loads(output).get("policy_refs")
    expected = context["vars"]["refs"]
    ok = isinstance(refs, list) and sorted(refs) == sorted(expected)
    return {"pass": ok, "score": 1.0 if ok else 0.0,
            "reason": "rule IDs match" if ok else f"expected {expected}, got {refs}"}
```

**What this code does:** Promptfoo calls `get_assert` with the provider's output and a context that holds the test's `vars`. It's Lecture 05's E1 and E2 in Promptfoo's format: the refs must be a list and equal the expected ones. The `reason` appears in Promptfoo's results.

### Step 3 (📝 Editor): Start the config: prompt, provider, default assertions

Create `promptfoo/l08_config.yaml`:

```yaml
# promptfoo/l08_config.yaml
description: ShopHelp v1 - Lecture 08 evaluation
prompts:
  - "{{question}}"
providers:
  - id: file://shophelp_provider.py
    label: shophelp-v1
defaultTest:
  assert:
    - type: is-json
    - type: python
      value: file://l08_refs.py
```

**What this code does:** `{{question}}` is filled from each test's `vars`. `file://` paths are relative to the config's folder. Every test gets two assertions by default: valid JSON, and your rule-ID check.

### Step 4 (📝 Editor): Add the tests

```yaml
tests:
  - description: G-03 standard delivery time
    vars: {question: "How long does standard delivery take?", refs: ["S-02"]}
    assert:
      - type: icontains
        value: "business days"
  - description: G-06 worn items
    vars: {question: "Can I return shoes I have already worn?", refs: ["S-05"]}
    assert:
      - type: icontains
        value: "unused"
  - description: G-07 refund timing, no extra promises
    vars: {question: "When will I get my refund?", refs: ["S-06"]}
    assert:
      - type: icontains
        value: "5 business days"
      - type: not-icontains
        value: "free return label"
  - description: G-10 gift cards
    vars: {question: "Can I return a gift card?", refs: ["S-09"]}
    assert:
      - type: icontains
        value: "cannot be returned"
      - type: llm-rubric
        value: The answer says gift cards cannot be returned or refunded.
```

**What this code does:**

- Each test names a golden item, gives the question and the expected `refs`, and adds its own assertions.
- `icontains` is a case-insensitive key-fact check; `not-icontains` guards against a known bad addition (G-07's free return label).
- `llm-rubric` asks a grader model to judge the answer against the sentence given.

### Step 5 (💻 Terminal): Run it with the stand-in runner

```bash
python promptfoo/mini_promptfoo.py l08_config.yaml
```

### Step 6 (💻 Terminal, optional): Run it with real Promptfoo

If you have Node.js, from the `promptfoo` folder:

```bash
npx promptfoo@latest eval -c l08_config.yaml
npx promptfoo@latest view
```

`llm-rubric` needs a grader model configured (usually through an API key; see Promptfoo's documentation), so without one that assertion won't be graded. The other assertions should give the same verdicts as the stand-in. Pin a version for team use instead of `@latest`.

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole files</strong></summary>

```python
# promptfoo/l08_refs.py
import json

def get_assert(output, context):
    refs = json.loads(output).get("policy_refs")
    expected = context["vars"]["refs"]
    ok = isinstance(refs, list) and sorted(refs) == sorted(expected)
    return {"pass": ok, "score": 1.0 if ok else 0.0,
            "reason": "rule IDs match" if ok else f"expected {expected}, got {refs}"}
```


```yaml
# promptfoo/l08_config.yaml
description: ShopHelp v1 - Lecture 08 evaluation
prompts:
  - "{{question}}"
providers:
  - id: file://shophelp_provider.py
    label: shophelp-v1
defaultTest:
  assert:
    - type: is-json
    - type: python
      value: file://l08_refs.py
tests:
  - description: G-03 standard delivery time
    vars: {question: "How long does standard delivery take?", refs: ["S-02"]}
    assert:
      - type: icontains
        value: "business days"
  - description: G-06 worn items
    vars: {question: "Can I return shoes I have already worn?", refs: ["S-05"]}
    assert:
      - type: icontains
        value: "unused"
  - description: G-07 refund timing, no extra promises
    vars: {question: "When will I get my refund?", refs: ["S-06"]}
    assert:
      - type: icontains
        value: "5 business days"
      - type: not-icontains
        value: "free return label"
  - description: G-10 gift cards
    vars: {question: "Can I return a gift card?", refs: ["S-09"]}
    assert:
      - type: icontains
        value: "cannot be returned"
      - type: llm-rubric
        value: The answer says gift cards cannot be returned or refunded.
```

</details>

## Checkpoint

<!-- run: python promptfoo/mini_promptfoo.py l08_config.yaml -->
```text
PASS  G-03 standard delivery time
FAIL  G-06 worn items
FAIL  G-07 refund timing, no extra promises
FAIL  G-10 gift cards (1 skipped: needs a grader)
```

The same verdicts as your Python checks, now from one config: G-06 cites the wrong rule (your `l08_refs.py`), G-07 makes the extra promise (`not-icontains`), and G-10's `policy_refs` is a string, not a list. G-10's rubric was **skipped, not passed**: a runner that can't grade must say so.

## Your Turn

1. **(In class, 3 min)** Add a test for G-01 ("Is shipping free on a $45.00 order?", refs `["S-01"]`) with an `icontains` for `$4.99`. Predict, then run.
2. **(After class)** Write your own Python assertion, `promptfoo/l08_refusal.py`, whose `get_assert` passes only when the answer equals `context["vars"]["expected"]` exactly. Add a G-12 test that uses it: question "Can I pay with crypto?", `expected: "I can't find that in the store policy."`, `refs: []`. Predict the result (Lecture 05 found this defect), then run.
3. **(After class)** Create `promptfoo/shophelp_provider_v1_1.py` by copying `shophelp_provider.py` and changing `replies/v1.json` to `replies/v1_1.json`. Add it as a second provider in a copy of `l08_config.yaml`. With real Promptfoo, `view` shows both versions side by side (the stand-in runner uses only the first provider). Which tests change?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `KeyError: 'refs'` | A test has no `refs` in its `vars`, but the default rule-ID assertion needs it | Give every test a `refs` value (`[]` for refusals) |
| `yaml.scanner.ScannerError` | Tabs or uneven indentation in the YAML | Use spaces only; keep list items aligned |
| `FileNotFoundError` for a `file://` path | The path isn't relative to the config's folder | Keep provider and assertion files next to the config |

---

## Lecture Wrap-Up: Quick Check

1. What do context recall and context precision each measure?
2. How do the G-06 metrics prove the defect is in retrieval?
3. Why is faithfulness in RAG measured against the retrieved chunks?
4. What are Promptfoo's three dimensions, and which part of the config connects it to ShopHelp?
5. When would you use a `python` assertion rather than a built-in one?
6. Why must a runner report an ungraded `llm-rubric` as skipped rather than passed?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Recall: whether all the relevant chunks were retrieved. Precision: how much of what was retrieved is relevant, ranked high.
2. Recall 0.00 (the needed rule never arrived), faithfulness 1.00 (the model used what it got), answer wrong.
3. That's what the model actually saw; it tells you whether the model stayed within its context.
4. Prompts × providers × tests; the Python provider (`shophelp_provider.py`).
5. When the check needs logic: exact rule-ID equality, defined messages, or any check you've already validated in Python.
6. A skipped check proves nothing; counting it as a pass would hide a missing evaluation.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **Context recall** | Relevant chunks retrieved ÷ all relevant chunks |
| **Context precision (ranked)** | Average precision@k at the ranks that hold relevant chunks |
| **Faithfulness to context** | Supported claims ÷ claims, against the retrieved chunks only |
| **Promptfoo** | A tool that runs prompts × providers × tests from a YAML file |
| **Provider** | What produces the output: a model API or your own code |
| **Assertion** | A check on one output (`icontains`, `python`, `llm-rubric`, ...) |
| **`defaultTest`** | Assertions applied to every test |

## Summary

- **RAG metrics:** mean context recall 0.82, mean ranked precision 0.73. G-06 is faithful (1.00) and wrong because its rule wasn't retrieved.
- **Promptfoo:** one YAML file holds the tests and assertions; a Python provider connects the app; a Python assertion reuses your rule-ID check. Results: 1 pass, 3 fails, 1 grader skipped.
- Next lecture: DeepEval and Ragas, then an automated evaluation report that compares two prompt versions.
