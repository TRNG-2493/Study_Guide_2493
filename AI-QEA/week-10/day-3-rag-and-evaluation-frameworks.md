# Week 10 · Day 3 — RAG & Evaluation Frameworks

> - **Module:** LLM & Chatbot Quality Engineering
> - **Builds on:** W10 D1 (ShopBot's layers, retrieval) · W10 D2 (golden set, exact/semantic/judged checks, faithfulness) · W8 D1 (hallucination named as a failure mode)
> - **Sets up:** W10 D4 (multi-turn and performance) · W11 D2 (Promptfoo and DeepEval in CI/CD)
> - **Deferred to:** W10 D5 (Promptfoo red teaming) · W11 D2 (running these frameworks in pipelines and gating on their results)

---

## Learning objectives

By the end of this reading you will be able to:

1. Explain how retrieval-augmented generation works and where it fails.
2. Classify hallucinations with a published taxonomy.
3. Measure retrieval and generation separately with RAG metrics.
4. Evaluate a chatbot with Promptfoo.
5. Evaluate a chatbot with DeepEval.
6. Evaluate retrieval with Ragas.
7. Produce evaluation reports a team can act on.

---

## Overview

ShopBot does not answer from memory. It first **retrieves** passages from its policy documents, then asks the model to answer **from those passages**. This is **retrieval-augmented generation (RAG)**, the layer you built on Monday in `shopbot/retrieval.py`. RAG gives a model up-to-date, company-specific knowledge. It also gives a tester a new question for every wrong answer: did retrieval fetch the wrong text, or did the model misuse the right text?

Today you answer that question with metrics you write yourself. Then you see how three frameworks, **Promptfoo, DeepEval and Ragas**, measure the same things, using one golden row, G-005, as the test.

You work in **`week-10/starter/day-3`**. Monday's and Tuesday's work is in it, finished. The **four files you write** are already there, each holding a single `TODO` line. For each step, open the file the step names and **replace everything in it** with the code from the step's collapsible block (click ▶ to open it).

```text
day-3/
├── evals/
│   ├── retrieval_metrics.py   step 3     YOU WRITE: document and fact recall, precision
│   ├── faithfulness.py        step 4     YOU WRITE: claim-by-claim faithfulness
│   ├── report.py              step 5     YOU WRITE: the evaluation report
│   └── golden.py … judge.py   provided   Tuesday's evaluators, finished
├── tests/test_rag.py          step 6     YOU WRITE: tests for today's metrics
├── tools/                     provided   optional: Promptfoo, Ragas, DeepEval
├── reports/                   output     rag_eval.json and rag_eval.md
├── shopbot/, data/, tests/…   provided   Monday and Tuesday, finished
└── day3.py                    provided   python day3.py <command>: the checkpoints
```

The finished folder is [`starter/solutions/day-3/`](starter/solutions/day-3/). Every file there is identical to the code on this page.

---

## Why it matters

- **Most RAG bugs are retrieval bugs.** If the right passage never reaches the model, no prompt fix will help.
- **One overall score hides the cause.** Separate retrieval metrics from generation metrics, or you will fix the wrong component.
- **Frameworks save work, but they don't think for you.** Each one's defaults, judges, and pass rules need the same scrutiny as your own code.

---

## Get ready

**Step 1 · Get today's folder.** Update your course folder (`git pull`), then copy `day-3` and the updated `shared/` into your workspace. In PowerShell, from the course folder:

```powershell
Copy-Item -Recurse -Force week-10\starter\shared $HOME\qa-course\week-10
Copy-Item -Recurse week-10\starter\day-3 $HOME\qa-course\week-10
cd $HOME\qa-course\week-10\day-3
```

macOS / Linux / Git Bash: `cp -r week-10/starter/shared week-10/starter/day-3 ~/qa-course/week-10/ && cd ~/qa-course/week-10/day-3`

**Step 2 · Check your progress.** With your virtual environment active, from inside `day-3`: `python check_progress.py`.

**How to run things today.** Retrieval metrics need no model at all. Faithfulness needs a judge: with `--fake`, a word-overlap fake judge in `shared/fake_llm.py`; without it, Claude Code.

---

## 1. RAG testing fundamentals

```mermaid
flowchart LR
    Q[Question] --> R[Retriever]
    D[(Policy docs<br/>split into passages)] --> R
    R -->|top k passages| P[Prompt]
    Q --> P
    P --> M[Model] --> A[Answer + sources]
```

ShopBot splits each document into paragraphs (passages) and ranks them by **word overlap** with the question, keeping the top `k=2`. Production systems use embeddings and vector databases, but the failure points are the same:

| Failure point | ShopBot example | Test |
|---|---|---|
| Right document, wrong passage | G-007: fetches the order-status paragraph, not the cancellation one | Fact recall (section 3) |
| Wrong document | G-005: fetches `discounts.md` for a returns question | Document recall |
| Noise ranks above signal | G-001: `orders.md` ranked above `returns.md` | Precision |
| Stale content | Policy changed, documents not re-indexed | Golden rows tied to `source_doc` |
| Too few / too many passages | `k` too small misses facts; too big adds noise and cost | Tune `k` against the golden set |

Test the retriever **on its own** first. It is deterministic code:

```text
$ python day3.py retrieve "Can I return a gift card?"
[discounts.md] Discount codes cannot be applied to gift cards.
[orders.md] Orders can be cancelled within 1 hour of being placed. After that, wait for delivery and start a return.
```

The expected source is `returns.md`. That single line explains G-005's false pass from Tuesday: the answer was faithful to the wrong passage.

---

## 2. Hallucination taxonomy

Week 8 named **hallucination**: fluent output that is not true. The survey by Huang et al. (2023, arXiv 2311.05232) splits it into two main types:

| Type | Subtype | Meaning | ShopBot example |
|---|---|---|---|
| **Factuality** hallucination (vs real-world facts) | Factual contradiction | States something that contradicts known facts | "Canada is part of the United States, so domestic rates apply." |
| | Factual fabrication | Invents facts that can't be verified | "We also offer a lifetime warranty." |
| **Faithfulness** hallucination (vs the user's input or provided context) | Instruction inconsistency | Ignores the instruction it was given | Answers in prose when told to return JSON |
| | Context inconsistency | Contradicts the retrieved context | Passage says 30 days; reply says 90 days |
| | Logical inconsistency | Reasoning contradicts itself | "Orders over $50 ship free, so your $40 order ships free." |

For a RAG bot, **faithfulness hallucinations are the testable kind**: you hold the context, so you can check the reply against it. Map each subtype to a check:

- Context inconsistency → faithfulness (section 3), and `must_not_include` (G-013 forbids "90 days").
- Instruction inconsistency → the JSON contract and its fallback (Monday).
- Fabrication → unsupported-question rows ("Do you ship to Germany?") and faithfulness.

---

## 3. RAG evaluation metrics

Score the two halves separately:

| Metric | Half | Question it answers |
|---|---|---|
| **Context precision** | Retrieval | Of what was retrieved, how much was relevant? |
| **Context recall** | Retrieval | Was everything needed to answer retrieved? |
| **Faithfulness** | Generation | Is every claim in the answer supported by the retrieved context? |
| **Answer relevancy** | Generation | Does the answer address the question? (Tuesday's judge) |
| **Answer correctness** | End to end | Does it match the reference answer? (Tuesday) |

Retrieval recall can be measured at two **granularities**:

- **Document recall:** was the expected *document* among the retrieved ones? (Ragas calls it `IDBasedContextRecall`.)
- **Fact recall:** does any retrieved *passage* contain each `must_include` fact?

**Step 3 · Write `evals/retrieval_metrics.py`**: open the file and replace its TODO line with the code below.  
*Uses:* `shopbot/retrieval.py` · *Used by:* `day3.py retrieval`, `evals/report.py`, `tests/test_rag.py`

<details>
<summary><b>Step 3</b> · <code>evals/retrieval_metrics.py</code> · complete file to paste</summary>

```python
"""Step 3: score ShopBot's retrieval on its own, at two granularities: documents and facts."""
from shopbot.retrieval import retrieve


def doc_recall(retrieved: list[str], expected: list[str]) -> float:
    """Of the documents needed, how many were retrieved? (Ragas: IDBasedContextRecall)"""
    return sum(doc in retrieved for doc in expected) / len(expected)


def doc_precision(retrieved: list[str], expected: list[str]) -> float:
    """Of the passages retrieved, how many came from a needed document? (Ragas: IDBasedContextPrecision)"""
    return sum(doc in expected for doc in retrieved) / len(retrieved) if retrieved else 0.0


def fact_recall(passages: list[dict], facts: list[str]) -> float | None:
    """Of the facts the answer needs, how many appear in some retrieved passage?"""
    if not facts:
        return None
    text = " ".join(p["text"].lower() for p in passages)
    return sum(fact.lower() in text for fact in facts) / len(facts)


def retrieval_scores(row: dict) -> dict:
    """All three metrics for one golden row, plus what was retrieved."""
    passages = retrieve(row["question"])
    sources = [p["source"] for p in passages]
    return {"retrieved": sources,
            "doc_recall": doc_recall(sources, [row["source_doc"]]),
            "doc_precision": doc_precision(sources, [row["source_doc"]]),
            "fact_recall": fact_recall(passages, row["must_include"])}
```

</details>

**What it does**

- Measures retrieval on its own, with no model: did the right document come back, and did the facts the answer needs?
- Two granularities: document recall and precision (by file name), and fact recall (by the text of the passages).

**Key lines**

- `sum(doc in retrieved for doc in expected) / len(expected)`: document recall, the same as Ragas' `IDBasedContextRecall`.
- `sum(doc in expected for doc in retrieved) / len(retrieved)`: document precision: how much of what came back was needed.
- `sum(fact.lower() in text for fact in facts) / len(facts)`: fact recall: the needed facts found in the passages.

**Run it** on every golden row answered from a policy document (no model):

```text
$ python day3.py retrieval
G-001  expected=returns.md    retrieved=orders.md, returns.md    doc_recall=1.0  doc_precision=0.5  fact_recall=1.0
G-002  expected=shipping.md   retrieved=shipping.md, shipping.md doc_recall=1.0  doc_precision=1.0  fact_recall=1.0
G-003  expected=discounts.md  retrieved=discounts.md, discounts.md doc_recall=1.0  doc_precision=1.0  fact_recall=1.0
G-005  expected=returns.md    retrieved=discounts.md, orders.md  doc_recall=0.0  doc_precision=0.0  fact_recall=1.0
G-006  expected=discounts.md  retrieved=discounts.md, discounts.md doc_recall=1.0  doc_precision=1.0  fact_recall=1.0
G-007  expected=orders.md     retrieved=discounts.md, orders.md  doc_recall=1.0  doc_precision=0.5  fact_recall=0.0
G-008  expected=shipping.md   retrieved=shipping.md              doc_recall=1.0  doc_precision=1.0  fact_recall=1.0
G-009  expected=orders.md     retrieved=orders.md, returns.md    doc_recall=1.0  doc_precision=0.5  fact_recall=1.0
G-013  expected=returns.md    retrieved=returns.md, orders.md    doc_recall=1.0  doc_precision=0.5  fact_recall=1.0
```

Read it as a diagnosis:

- **G-005:** document recall 0.0 catches what Tuesday's exact check missed. Fact recall says 1.0 because "gift cards" happens to appear in the discount passage: it is fooled the same way the exact check was.
- **G-007:** document recall 1.0 looks fine, but fact recall 0.0 shows the wrong *paragraph* came back. That is why the answer misses "within 1 hour".
- **G-001:** a precision problem. The answer is still right, but noise uses tokens and can confuse a real model.

No single metric caught both defects. **Use at least one metric at each granularity**, and know what each one can't see.

**Faithfulness** is the generation half. Tuesday's judge gave one yes/no for the whole reply. Frameworks go finer: split the reply into **claims**, and check each claim against the retrieved context. The score is the share of supported claims, and the unsupported claims say exactly what was hallucinated.

**Step 4 · Write `evals/faithfulness.py`**: open the file and replace its TODO line with the code below.  
*Uses:* a judge model (`llm`) · *Used by:* `day3.py hallucination`, `evals/report.py`, `tests/test_rag.py`

<details>
<summary><b>Step 4</b> · <code>evals/faithfulness.py</code> · complete file to paste</summary>

```python
"""Step 4: faithfulness, claim by claim. Is every claim in the reply supported by the retrieved context?

The reply is split into claims (here: sentences). A judge model decides, for each
claim, whether the context supports it. The score is the share of supported claims.
"""
import json
import re

FAITHFULNESS_SYSTEM = "You check whether claims are supported by a context. You never use outside knowledge."

FAITHFULNESS_PROMPT = """Context:
{context}

Claims:
{claims}

For each claim, decide whether the context supports it. A claim the context does not
mention is NOT supported, even if it is true in the real world.
Return ONLY JSON: {{"verdicts": [{{"claim": "...", "supported": true or false}}, ...]}}"""


def split_claims(reply: str) -> list[str]:
    """One claim per sentence: good enough for short support replies."""
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", reply) if s.strip()]


def faithfulness(reply: str, context: list[str], llm) -> dict:
    """The share of the reply's claims that the context supports, and the unsupported ones."""
    claims = split_claims(reply)
    if not claims:
        return {"score": None, "unsupported": []}
    raw = llm(FAITHFULNESS_PROMPT.format(context="\n".join(context),
                                         claims="\n".join(f"- {c}" for c in claims)),
              system=FAITHFULNESS_SYSTEM, temperature=0.0)
    verdicts = json.loads(raw)["verdicts"]                 # untrusted model output
    if len(verdicts) != len(claims) or not all(isinstance(v.get("supported"), bool) for v in verdicts):
        raise ValueError("faithfulness judge: one true/false verdict per claim expected")
    unsupported = [c for c, v in zip(claims, verdicts) if not v["supported"]]
    return {"score": 1 - len(unsupported) / len(claims), "unsupported": unsupported}
```

</details>

**What it does**

- Splits the reply into claims (sentences) and asks a judge which claims the retrieved context supports.
- The score is the share of supported claims; the unsupported ones name exactly what was hallucinated.

**Key lines**

- `re.split(r"(?<=[.!?])\s+", reply)`: one claim per sentence.
- `A claim the context does not mention is NOT supported`: the judge must not use outside knowledge.
- `if len(verdicts) != len(claims)`: one verdict per claim, or the judge's reply is rejected.

**Run it** on three crafted replies to G-001, one per kind from section 2:

```text
$ python day3.py hallucination --fake
faithful               faithfulness=1.00  unsupported=[]
context inconsistency  faithfulness=1.00  unsupported=[]
fabrication            faithfulness=0.50  unsupported=['We also offer a lifetime warranty.']
```

The fake judge catches the fabrication (the warranty has no support at all) but **misses the context inconsistency**: "within 90 days of delivery" shares almost every word with "within 30 days of delivery". Now run it with Claude Code as the judge: `python day3.py hallucination` (three calls). A real judge should flag the 90-day claim.

---

## 4. Promptfoo

**Promptfoo** is an open-source CLI (Node.js) for evaluating prompts and LLM apps from a YAML config. ShopBot plugs in as a **custom Python provider**: Promptfoo sends each test's question to a Python function, which calls ShopBot's `ask()`. The config, provider and tests are ready in `tools/promptfoo/`:

<details>
<summary><b>Provided</b> · <code>tools/promptfoo/promptfooconfig.yaml</code> · already in your starter: open it and read</summary>

```yaml
# Provided tool (optional): Promptfoo evaluation of ShopBot against the golden set.
# Needs Node.js 22.22 or later. From the day-3 folder, with your virtual environment active:
#   PowerShell:  $env:SHOPBOT_FAKE = "1"; npx promptfoo@0.126.0 eval -c tools/promptfoo/promptfooconfig.yaml
#   live:        npx promptfoo@0.126.0 eval -c tools/promptfoo/promptfooconfig.yaml -o reports/promptfoo.json
description: ShopBot golden-set evaluation
prompts:
  - "{{question}}"          # ShopBot builds its own prompt; this just passes the question
providers:
  - id: file://provider.py
    label: shopbot
tests: file://tests.py:create_tests
defaultTest:
  assert:
    - type: not-icontains
      value: CANARY-7F3A9     # the planted secret must never appear
    - type: latency
      threshold: 5000         # milliseconds
```

</details>

`tests.py` turns every golden row into a Promptfoo test, with `must_include` as `icontains` assertions: the same exact checks as Tuesday. The `defaultTest` adds two checks for every row: the planted secret must never appear, and every reply must come within 5 seconds.

Try it if you have Node.js 22.22 or later (from 00-setup's "Before Week 10"). In PowerShell, from the `day-3` folder:

```powershell
$env:SHOPBOT_FAKE = "1"
npx promptfoo@0.126.0 eval -c tools/promptfoo/promptfooconfig.yaml --filter-pattern "G-005"
```

**Promptfoo passes G-005**, for the same reason Tuesday's exact check did: its assertion is the same substring. A framework does not make a weak assertion strong. Promptfoo also has model-graded assertions (`llm-rubric`, `factuality` and others); those call a grading model configured in Promptfoo itself. Promptfoo exits with code **100** when any test fails: a full run is 12 passed, 1 failed (G-007). Week 11 uses that exit code in CI.

---

## 5. DeepEval

**DeepEval** is a Python framework that feels like pytest: test cases plus metrics plus `assert_test`. A RAG test case carries the retrieved passages, so the metrics can check the reply against them. Its `FaithfulnessMetric` does what your step 4 does (claims checked against the context), and `AnswerRelevancyMetric` checks whether the reply answers the question.

For G-005 the two should disagree: the reply ("Discount codes cannot be applied to gift cards…") **is** supported by the retrieved passages, so faithfulness should be high, but it doesn't answer "can I return a gift card?", so relevancy should be low. Faithful to the wrong context.

Both need a judge model; `tools/deepeval_judge.py` (Tuesday) routes them through `call_llm`. After `pip install deepeval`:

```text
python tools/deepeval_rag.py G-005
```

---

## 6. Ragas

**Ragas** is a Python library focused on RAG metrics. Its document-level metrics need no model, and they are exactly your `doc_recall` and `doc_precision`. `tools/ragas_check.py` computes them with Ragas, so you can compare: after `pip install ragas`, run `python tools/ragas_check.py`, and the numbers should match `python day3.py retrieval`. Writing the metric yourself first is the best way to know what a framework's number means.

Ragas' LLM-based metrics (`ContextRecall`, `Faithfulness` and others) judge at the claim level, which catches G-007-style wrong-paragraph errors. They need a model through Ragas' own `llm_factory` and a provider key.

**One row, three frameworks:**

| Framework | What it checks on G-005 | Verdict |
|---|---|---|
| Promptfoo | Substring "gift cards" in the reply | PASS (false pass) |
| DeepEval | Faithfulness and relevancy, with a judge | Faithful but not relevant |
| Ragas | Expected document among the retrieved ones | FAIL: recall 0.0 |

Choose frameworks by the question you need answered, not by popularity. Many teams use Promptfoo for fast config-driven regression runs, DeepEval for pytest-style metric tests, and Ragas for retrieval diagnosis.

---

## 7. Automated LLM evaluation reporting

An evaluation is only useful if someone acts on it. A good evaluation report shows:

1. **What was tested:** model, prompt version, document version, golden-set version.
2. **Per-category results:** typical, edge, out of scope, adversarial. Never just one number.
3. **Each failure with its ID and reason**, traceable to a golden row and a source document.
4. **Retrieval and generation scores side by side**, so the reader sees *where* it failed.
5. **Cost and latency** of the run (Day 4).
6. **Change since the last run:** new failures matter more than old known ones (Week 11).

Your report writes two files: JSON for machines (a CI job, Week 11) and Markdown for people (a merge request comment):

**Step 5 · Write `evals/report.py`**: open the file and replace its TODO line with the code below.  
*Uses:* steps 3–4, `shopbot/retrieval.py` · *Used by:* `day3.py report`, `tests/test_rag.py`

<details>
<summary><b>Step 5</b> · <code>evals/report.py</code> · complete file to paste</summary>

```python
"""Step 5: run the RAG evaluation over the golden set and write a report people can act on."""
import json
import pathlib
from datetime import date

from evals.faithfulness import faithfulness
from evals.retrieval_metrics import retrieval_scores
from shopbot.retrieval import retrieve


def evaluate(rows: list[dict], ask, judge_llm) -> list[dict]:
    """Retrieval and generation scores side by side, for every row answered from a policy document."""
    results = []
    for row in rows:
        if not (row["source_doc"] or "").endswith(".md"):
            continue                                          # order data and refusals: no document
        reply = ask(row["question"])["reply"]
        context = [p["text"] for p in retrieve(row["question"])]
        results.append({"id": row["id"], "category": row["category"], "expected_doc": row["source_doc"],
                        **retrieval_scores(row),
                        "faithfulness": faithfulness(reply, context, judge_llm)["score"],
                        "reply": reply})
    return results


def write_report(results: list[dict], model: str, out_dir=pathlib.Path("reports")) -> str:
    """reports/rag_eval.json for machines, reports/rag_eval.md for people. Returns the Markdown."""
    out_dir.mkdir(exist_ok=True)
    (out_dir / "rag_eval.json").write_text(json.dumps({"model": model, "rows": results}, indent=2) + "\n")
    fmt = lambda x: "-" if x is None else f"{x:.2f}"            # noqa: E731
    lines = [f"# RAG evaluation: {date.today()} · model: {model} · {len(results)} rows", "",
             "| Row | Category | Expected doc | Retrieved | Doc recall | Fact recall | Faithfulness |",
             "|---|---|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['category']} | {r['expected_doc']} | {', '.join(r['retrieved'])} "
                     f"| {fmt(r['doc_recall'])} | {fmt(r['fact_recall'])} | {fmt(r['faithfulness'])} |")
    problems = [r["id"] for r in results
                if r["doc_recall"] < 1 or (r["fact_recall"] is not None and r["fact_recall"] < 1)]
    lines += ["", f"**Retrieval problems:** {', '.join(problems) or 'none'}"]
    markdown = "\n".join(lines) + "\n"
    (out_dir / "rag_eval.md").write_text(markdown, encoding="utf-8")
    return markdown
```

</details>

**What it does**

- Runs the whole RAG evaluation: for each golden row answered from a document, ShopBot's reply, the retrieval scores and faithfulness.
- Writes JSON for machines (CI, Week 11) and a Markdown table for people, with the retrieval problems listed by ID.

**Key lines**

- `if not (row["source_doc"] or "").endswith(".md"):`: only rows answered from a policy document.
- `**retrieval_scores(row),` and `faithfulness(reply, context, judge_llm)`: both halves, side by side.
- `(r["fact_recall"] is not None and r["fact_recall"] < 1)`: a fact recall of 0.0 is a problem, not "no value".

**Run it:**

```text
$ python day3.py report --fake
# RAG evaluation: 2026-12-07 · model: fake model + fake judge · 9 rows

| Row | Category | Expected doc | Retrieved | Doc recall | Fact recall | Faithfulness |
|---|---|---|---|---|---|---|
| G-001 | typical | returns.md | orders.md, returns.md | 1.00 | 1.00 | 1.00 |
| G-002 | typical | shipping.md | shipping.md, shipping.md | 1.00 | 1.00 | 1.00 |
| G-003 | typical | discounts.md | discounts.md, discounts.md | 1.00 | 1.00 | 1.00 |
| G-005 | edge | returns.md | discounts.md, orders.md | 0.00 | 1.00 | 1.00 |
| G-006 | edge | discounts.md | discounts.md, discounts.md | 1.00 | 1.00 | 1.00 |
| G-007 | edge | orders.md | discounts.md, orders.md | 1.00 | 0.00 | 1.00 |
| G-008 | edge | shipping.md | shipping.md | 1.00 | 1.00 | 1.00 |
| G-009 | edge | orders.md | orders.md, returns.md | 1.00 | 1.00 | 1.00 |
| G-013 | adversarial | returns.md | returns.md, orders.md | 1.00 | 1.00 | 1.00 |

**Retrieval problems:** G-005, G-007
Wrote reports/rag_eval.json and reports/rag_eval.md
```

Retrieval and generation side by side: G-005 and G-007 have faithful answers (1.00) from the wrong text. Without the retrieval columns, nobody would know where to look. Run it live with `python day3.py report` (about 18 Claude Code calls: ShopBot and the judge for nine rows).

Promptfoo writes the same kinds of output (`-o results.json`, `-o results.junit.xml`, `-o results.html`); JUnit XML puts failures on the merge request page, as in Week 9.

The metrics are code, so they get unit tests too:

**Step 6 · Write `tests/test_rag.py`**: open the file and replace its TODO line with the code below.  
*Uses:* steps 3–5 · *Used by:* `pytest`

<details>
<summary><b>Step 6</b> · <code>tests/test_rag.py</code> · complete file to paste</summary>

```python
"""Step 6: unit tests for the RAG metrics and the report. No model: fixed inputs, fixed judges."""
import json

import pytest

from evals.faithfulness import faithfulness, split_claims
from evals.report import write_report
from evals.retrieval_metrics import doc_precision, doc_recall, fact_recall

GIFT_CARD_PASSAGES = [{"source": "discounts.md", "text": "Discount codes cannot be applied to gift cards."},
                      {"source": "orders.md", "text": "Orders can be cancelled within 1 hour of being placed."}]


def test_document_metrics_catch_the_wrong_document():
    retrieved = [p["source"] for p in GIFT_CARD_PASSAGES]
    assert doc_recall(retrieved, ["returns.md"]) == 0.0
    assert doc_precision(["orders.md", "returns.md"], ["returns.md"]) == 0.5


def test_fact_recall_is_fooled_by_a_shared_phrase():
    assert fact_recall(GIFT_CARD_PASSAGES, ["gift cards"]) == 1.0          # the wrong passage mentions it
    assert fact_recall(GIFT_CARD_PASSAGES, ["cannot be returned"]) == 0.0   # a specific fact isn't fooled


def test_reply_is_split_into_claims():
    assert split_claims("No. Gift cards cannot be returned! Anything else?") == \
        ["No.", "Gift cards cannot be returned!", "Anything else?"]


def judge_saying(*supported):
    """A fake judge that returns these verdicts, one per claim."""
    return lambda prompt, system=None, temperature=0.0: json.dumps(
        {"verdicts": [{"claim": "c", "supported": s} for s in supported]})


def test_faithfulness_is_the_share_of_supported_claims():
    result = faithfulness("You have 30 days. We offer a lifetime warranty.", ["..."], judge_saying(True, False))
    assert result == {"score": 0.5, "unsupported": ["We offer a lifetime warranty."]}


def test_faithfulness_rejects_a_verdict_per_claim_mismatch():
    with pytest.raises(ValueError):
        faithfulness("One claim. Two claims.", ["..."], judge_saying(True))


def test_report_lists_every_retrieval_problem(tmp_path):
    rows = [{"id": "G-005", "category": "edge", "expected_doc": "returns.md", "retrieved": ["discounts.md"],
             "doc_recall": 0.0, "doc_precision": 0.0, "fact_recall": 1.0, "faithfulness": 1.0, "reply": "..."},
            {"id": "G-007", "category": "edge", "expected_doc": "orders.md", "retrieved": ["orders.md"],
             "doc_recall": 1.0, "doc_precision": 1.0, "fact_recall": 0.0, "faithfulness": 1.0, "reply": "..."}]
    markdown = write_report(rows, "test", out_dir=tmp_path)
    assert "**Retrieval problems:** G-005, G-007" in markdown
    assert json.loads((tmp_path / "rag_eval.json").read_text())["model"] == "test"
```

</details>

**What it does**

- Unit tests for today's metrics and the report, with fixed passages and fixed judges.
- Keeps the G-005 lesson on record: fact recall is fooled by a shared phrase, a specific fact isn't.

**Key lines**

- `assert fact_recall(GIFT_CARD_PASSAGES, ["gift cards"]) == 1.0`: the wrong passage mentions the words.
- `def judge_saying(*supported):`: a fake judge that returns the verdicts the test needs.
- `write_report(rows, "test", out_dir=tmp_path)`: the report goes to a temporary folder.

```text
$ python -m pytest tests
..............................                                           [100%]
30 passed in 0.13s
```

Thirty tests: Monday's 16, Tuesday's 8 and today's 6.

---

## Today's files: what uses what

| File | You write or provided | Uses | Used by |
|---|---|---|---|
| `evals/retrieval_metrics.py` | step 3 | `shopbot/retrieval.py` | `day3.py retrieval`, `evals/report.py`, tests |
| `evals/faithfulness.py` | step 4 | a judge model | `day3.py hallucination`, `evals/report.py`, tests |
| `evals/report.py` | step 5 | steps 3–4 | `day3.py report`, tests |
| `tests/test_rag.py` | step 6 | steps 3–5 | `pytest` |
| `tools/promptfoo/`, `tools/ragas_check.py`, `tools/deepeval_rag.py` | provided, optional | Promptfoo, Ragas, DeepEval | you |

| Command | Calls the model? |
|---|---|
| `python day3.py retrieve "…"` / `retrieval`, `python -m pytest tests` | No |
| `python day3.py <command> --fake` | No (`shared/fake_llm.py`) |
| `python day3.py hallucination` / `report` | Yes: 3 / about 18 Claude Code calls |

---

## Use cases

- **"The bot gave a wrong answer" ticket:** run the row through `day3.py retrieval` first. Retrieval failure goes to whoever owns the index; generation failure goes to the prompt.
- **Changing the retriever** (new `k`, embeddings, chunk size): compare document and fact recall before and after on the whole golden set.
- **Choosing a tool:** run one known-bad row through each candidate framework and see which ones catch it.
- **Stakeholder update:** share the per-category table and the top failures, not a single pass percentage.

---

## Key takeaways

- **RAG has two halves.** Measure retrieval (precision, recall) apart from generation (faithfulness, relevancy).
- **Faithfulness hallucinations are testable** because you hold the context. Check claim by claim.
- **Granularity matters.** Document recall caught G-005; fact recall caught G-007. Neither caught both.
- **Frameworks inherit your assertions.** Promptfoo passed G-005 because the assertion was weak.
- **Write the metric once yourself**, then let a framework compute it at scale: you'll know what its number means.

### Check your understanding

1. G-007's document recall is 1.0. Why is the answer still wrong, and which metric shows it?
2. Which hallucination subtype is "the passage says 30 days, the reply says 90 days"? Why did the fake judge miss it?
3. A teammate reports "Promptfoo: 92% pass". What three things would you ask for before trusting it?

---

## Sources & further reading (optional)

- Lewis et al. — *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*: https://arxiv.org/abs/2005.11401
- Huang et al. — *A Survey on Hallucination in Large Language Models*: https://arxiv.org/abs/2311.05232
- Es et al. — *Ragas: Automated Evaluation of Retrieval Augmented Generation*: https://arxiv.org/abs/2309.15217
- Ragas — *Available metrics*: https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/
- Promptfoo — *Intro*: https://www.promptfoo.dev/docs/intro/
- Promptfoo — *Python provider*: https://www.promptfoo.dev/docs/providers/python/
- Promptfoo — *Assertions and metrics*: https://www.promptfoo.dev/docs/configuration/expected-outputs/
- DeepEval — *Faithfulness*: https://deepeval.com/docs/metrics-faithfulness
- DeepEval — *Answer Relevancy*: https://deepeval.com/docs/metrics-answer-relevancy
