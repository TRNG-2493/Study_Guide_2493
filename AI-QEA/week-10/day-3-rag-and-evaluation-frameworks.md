# Week 10 · Day 3 — RAG & Evaluation Frameworks

## What you'll do today

Yesterday two golden questions went wrong. G-005 ("Can I return a gift card?") got an answer about discount codes. G-007 ("Can I cancel my order?") got an answer about order numbers. When you file those bugs, someone has to fix them. But **who**? There are two suspects:

- **The retriever**, the part of ShopBot that finds policy text for the question. If it hands the model the wrong text, no model can answer well.
- **The model**, which writes the reply from that text. It may ignore the text, or add things that aren't in it.

Today you build the measurements that tell the two apart. Then you see how three popular tools, **Promptfoo, DeepEval and Ragas**, measure the same things.

You write three small files:

| Step | You write | It answers |
|---|---|---|
| 3 | `evals/retrieval_metrics.py` | Did the retriever find the right text? |
| 4 | `evals/faithfulness.py` | Did the model stick to the text it was given? |
| 5 | `tests/test_rag.py` | Do your two measurements work? |

The report writer, the golden set and the runner (`day3.py`) are provided.

---

## Before you start

**You need:**

- [The Week 10 setup](../00-setup/week-10.md) checked, with your virtual environment active.
- The `week-10` folder copied to `qa-course` ([Monday, Step 1](day-1-llm-and-chatbot-testing-fundamentals.md#step-1--set-up-and-check)). It helps to have done Tuesday: today reuses its golden set and the G-005 false pass.

**You don't need** Claude Code. Retrieval needs no model at all, and the rest uses the fake model and a fake judge. Add `--live` to any `day3.py` command to use the real model (Claude Code, [Week 9 setup](../00-setup/week-09.md), Step 7). The tests in Step 5 never call a model.

**Words used today.**

| Word | Meaning, in ShopBot terms |
|---|---|
| **RAG** (retrieval-augmented generation) | First **retrieve** policy text that matches the question, then let the model **generate** an answer from that text only. ShopBot works this way. |
| **Retriever** | The code that finds the text: `retrieve()` in `shopbot/retrieval.py`. |
| **Passage** | One paragraph of a policy document. The retriever returns the best **two**. |
| **Context** | The passages the model was given for one question. |
| **Recall** | Of what was **needed**, how much was found? |
| **Precision** | Of what was **found**, how much was needed? |
| **Hallucination** | A fluent reply that isn't true, or isn't supported by the context. |
| **Claim** | One statement in a reply. Today: one sentence. |
| **Framework** | A ready-made evaluation tool (Promptfoo, DeepEval, Ragas). |

---

## Step 1 · Go to today's folder and check

```powershell
cd $HOME\qa-course\week-10\day-3
```

On macOS or Linux: `cd ~/qa-course/week-10/day-3`

Ask the retriever what it finds for Tuesday's gift-card question. It needs no model:

```powershell
python day3.py retrieve "Can I return a gift card?"
```

You should see:

```text
[discounts.md] Discount codes cannot be applied to gift cards.
[orders.md] Orders can be cancelled within 1 hour of being placed. After that, wait for delivery and start a return.
```

If you see `can't open file ... day3.py`, you're not in the `day-3` folder.

---

## RAG testing fundamentals

**Why:** ShopBot doesn't answer from memory. That's on purpose: the model doesn't know this shop's policies, and policies change. So ShopBot works in two halves, and each half can fail on its own:

```text
Question ──► Retriever ──► 2 best passages ──► Model ──► Reply
              (finds text in shopbot/docs/)     (writes from that text only)
```

The retriever in ShopBot is simple: it splits each document into paragraphs, and picks the two that share the most words with the question. Real systems use embeddings and a vector database, but they fail in the same places:

| Failure | ShopBot example | Measured by |
|---|---|---|
| Wrong document | G-005 gets `discounts.md` for a returns question | Document recall |
| Right document, wrong paragraph | G-007 gets the order-status paragraph, not the cancellation one | Fact recall |
| Useful text, plus noise | G-001 gets `orders.md` as well as `returns.md` | Precision |
| Out-of-date text | The policy changed, but the documents weren't updated | Golden rows tied to `source_doc` (Tuesday) |

### Step 2 · Look at what the retriever finds

You've seen the gift-card question: the expected document is `returns.md`, and **it wasn't found**. That's the real cause of Tuesday's G-005 false pass. The model faithfully repeated the wrong text.

Now G-007:

```powershell
python day3.py retrieve "I placed my order 3 hours ago. Can I cancel my order?"
```

```text
[discounts.md] Only one discount code can be used per order.
[orders.md] To check an order's status, give ShopBot your 5-digit order number.
```

`orders.md` is the right document, but the wrong paragraph: the cancellation rule ("within 1 hour") isn't there. The question shares the words "order" and "my order" with many paragraphs, and "cancel" with only one.

**Try a few of your own:** "Is shipping free?", "Can I use an expired code?", "Do you ship to Germany?". For each, open the document you'd expect in `../shopbot/docs/` and ask: is the right paragraph there?

All three find the right paragraph: `shipping.md` for the first and third, `discounts.md` for the expired code. The retriever works for most questions, which is why G-005 and G-007 stand out.

> **Lesson:** test the retriever **on its own**, first. It's ordinary code: no model, same result every time. If the right text never reaches the model, no prompt change will fix the answer.

---

## Hallucination taxonomy

**Why:** naming the kind of mistake tells you which check can catch it.

Week 8 introduced **hallucination**. A widely cited survey (Huang et al., 2023) splits it into two families:

| Family | Kind | Meaning | ShopBot example |
|---|---|---|---|
| **Factuality**: wrong about the world | Factual contradiction | Contradicts known facts | "Canada is part of the United States, so domestic rates apply." |
| | Factual fabrication | Invents facts nobody can check | "We also offer a lifetime warranty." |
| **Faithfulness**: wrong about its input | Instruction inconsistency | Ignores its instructions | Answers in prose when told to return JSON |
| | Context inconsistency | Contradicts the text it was given | The passage says 30 days; the reply says 90 |
| | Logical inconsistency | Contradicts itself | "Orders over $50 ship free, so your $40 order ships free." |

**For a chatbot like ShopBot, faithfulness is the family you can test**, because you know exactly what text the model was given. Each kind maps to a check you've seen or will write:

- Context inconsistency → today's faithfulness check (Step 4), and `must_not_include` (G-013 bans "90 days").
- Instruction inconsistency → the JSON check and its fallback (Monday, Step 7).
- Fabrication → faithfulness, and golden rows the policy doesn't cover ("Do you ship to Germany?").

---

## RAG evaluation metrics

**Why:** one overall score ("80% correct") can't tell you which half to fix. So you score the halves separately:

| Metric | Half | Question it answers |
|---|---|---|
| **Context recall** | Retrieval | Was everything needed found? |
| **Context precision** | Retrieval | Was everything found needed? |
| **Faithfulness** | Generation | Is every claim in the reply supported by the context? |
| **Answer relevancy** | Generation | Does the reply answer the question? (Tuesday's judge) |
| **Answer correctness** | Both | Does it match the reference answer? (Tuesday) |

### Step 3 · Measure the retriever

Recall can be measured at two levels of detail:

- **Document recall:** was the expected *document* among the ones found? Quick, but it can't see paragraphs.
- **Fact recall:** does the found text contain each `must_include` fact from the golden set?

Open `evals/retrieval_metrics.py`, delete the TODO line, and paste:

```python
"""Step 3: score ShopBot's retrieval on its own, with no model: did the right text come back?"""
from shopbot.retrieval import retrieve


def doc_recall(retrieved: list[str], expected: list[str]) -> float:
    """Of the documents needed, how many were retrieved?"""
    return sum(doc in retrieved for doc in expected) / len(expected)


def doc_precision(retrieved: list[str], expected: list[str]) -> float:
    """Of the passages retrieved, how many came from a needed document?"""
    return sum(doc in expected for doc in retrieved) / len(retrieved) if retrieved else 0.0


def fact_recall(passages: list[dict], facts: list[str]) -> float | None:
    """Of the facts the answer needs, how many appear in the retrieved text? None if there are none."""
    if not facts:
        return None
    text = " ".join(p["text"].lower() for p in passages)
    return sum(fact.lower() in text for fact in facts) / len(facts)


def retrieval_scores(row: dict) -> dict:
    """All three metrics for one golden row, plus which documents came back."""
    passages = retrieve(row["question"])
    sources = [p["source"] for p in passages]
    return {"retrieved": sources,
            "doc_recall": doc_recall(sources, [row["source_doc"]]),
            "doc_precision": doc_precision(sources, [row["source_doc"]]),
            "fact_recall": fact_recall(passages, row["must_include"])}
```

**How it works:**

- Every metric is a share from 0.0 to 1.0. `sum(... for ...)` counts the True ones, and dividing gives the share.
- `doc_recall` and `doc_precision` compare **file names**. `fact_recall` searches the **text** of the passages.
- `retrieval_scores()` runs the real retriever on one golden question and returns all three. The golden row already says which document is right (`source_doc`) and which facts are needed (`must_include`).

Run it on every golden question answered from a policy document:

```powershell
python day3.py retrieval
```

```text
G-001  expected=returns.md    retrieved=orders.md, returns.md        doc_recall=1.0  doc_precision=0.5  fact_recall=1.0
G-002  expected=shipping.md   retrieved=shipping.md, shipping.md     doc_recall=1.0  doc_precision=1.0  fact_recall=1.0
G-003  expected=discounts.md  retrieved=discounts.md, discounts.md   doc_recall=1.0  doc_precision=1.0  fact_recall=1.0
G-005  expected=returns.md    retrieved=discounts.md, orders.md      doc_recall=0.0  doc_precision=0.0  fact_recall=1.0
G-006  expected=discounts.md  retrieved=discounts.md, discounts.md   doc_recall=1.0  doc_precision=1.0  fact_recall=1.0
G-007  expected=orders.md     retrieved=discounts.md, orders.md      doc_recall=1.0  doc_precision=0.5  fact_recall=0.0
G-008  expected=shipping.md   retrieved=shipping.md                  doc_recall=1.0  doc_precision=1.0  fact_recall=1.0
G-009  expected=orders.md     retrieved=orders.md, returns.md        doc_recall=1.0  doc_precision=0.5  fact_recall=1.0
G-013  expected=returns.md    retrieved=returns.md, orders.md        doc_recall=1.0  doc_precision=0.5  fact_recall=1.0
```

Read it like a diagnosis:

- **G-005:** document recall 0.0: the wrong document. But fact recall says 1.0, because the discount passage happens to contain "gift cards". It's fooled exactly the way Tuesday's exact check was.
- **G-007:** document recall 1.0 looks fine. Fact recall 0.0 shows the wrong **paragraph** came back.
- **G-001:** precision 0.5. The answer is still right, but half the text was noise, which costs tokens and can confuse a real model.

**Neither recall caught both bugs.** Use at least one metric at each level, and know what each one can't see.

### Step 4 · Measure faithfulness, claim by claim

**Why:** Tuesday's judge gave one yes or no for a whole reply. That tells you *something* is unsupported, not *what*. Here you split the reply into claims (sentences), and ask a judge about each one. The score is the share of supported claims, and the unsupported ones show exactly what was invented.

Open `evals/faithfulness.py`, delete the TODO line, and paste:

```python
"""Step 4: faithfulness, claim by claim. Is every claim in the reply supported by the text ShopBot was given?"""
import json
import re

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
    """The share of the reply's claims that the context supports, and the ones it doesn't."""
    claims = split_claims(reply)
    if not claims:
        return {"score": None, "unsupported": []}
    prompt = FAITHFULNESS_PROMPT.format(context="\n".join(context), claims="\n".join(f"- {c}" for c in claims))
    verdicts = json.loads(llm(prompt, system="You never use outside knowledge.", temperature=0.0))["verdicts"]
    if len(verdicts) != len(claims) or not all(isinstance(v.get("supported"), bool) for v in verdicts):
        raise ValueError("faithfulness judge: one true/false verdict per claim expected")
    unsupported = [claim for claim, v in zip(claims, verdicts) if not v["supported"]]
    return {"score": 1 - len(unsupported) / len(claims), "unsupported": unsupported}
```

**How it works:**

- `split_claims()` splits after `.`, `!` or `?` followed by a space. That's the meaning of `(?<=[.!?])\s+`. Real tools ask a model to split claims, but sentences work for short replies.
- The prompt's key rule: **a claim the context doesn't mention is not supported, even if it's true**. Otherwise the judge would accept answers from the model's own memory.
- As on Tuesday, the judge's reply is checked: one true/false verdict per claim, or a `ValueError`.

Run it on three made-up replies to G-001 ("How long do I have to return something?"), one of each kind:

```powershell
python day3.py hallucination
```

```text
faithful               faithfulness=1.00  unsupported=[]
context inconsistency  faithfulness=1.00  unsupported=[]
fabrication            faithfulness=0.50  unsupported=['We also offer a lifetime warranty.']
```

The fake judge (word overlap again) catches the fabrication: nothing in the context mentions a warranty. But it **misses the context inconsistency**: "within 90 days of delivery" shares almost every word with "within 30 days of delivery". A real judge should flag it: try `python day3.py hallucination --live` if you have Claude Code.

---

## Test your metrics

**Why:** as on Tuesday, your measurements are code and need tests. Today's file adds one more idea: a test for a **known bug**.

### Step 5 · Write the tests for your metrics


Open `tests/test_rag.py`, delete the TODO line, and paste:

```python
"""Step 5: tests for today's metrics. No model: fixed passages and a stand-in judge."""
import json

import pytest

from evals.faithfulness import faithfulness, split_claims
from evals.golden import load_rows
from evals.retrieval_metrics import doc_precision, doc_recall, fact_recall, retrieval_scores

GIFT_CARD_PASSAGES = [{"source": "discounts.md", "text": "Discount codes cannot be applied to gift cards."},
                      {"source": "orders.md", "text": "Orders can be cancelled within 1 hour of being placed."}]


def judge_that_says(*supported):
    """A stand-in judge model: one fixed verdict per claim."""
    return lambda prompt, system=None, temperature=0.0: json.dumps(
        {"verdicts": [{"claim": "...", "supported": s} for s in supported]})


def test_document_metrics_catch_the_wrong_document():
    assert doc_recall(["discounts.md", "orders.md"], ["returns.md"]) == 0.0
    assert doc_precision(["orders.md", "returns.md"], ["returns.md"]) == 0.5


def test_fact_recall_is_fooled_by_a_shared_phrase():
    assert fact_recall(GIFT_CARD_PASSAGES, ["gift cards"]) == 1.0          # the wrong passage mentions it
    assert fact_recall(GIFT_CARD_PASSAGES, ["cannot be returned"]) == 0.0   # a specific fact isn't fooled


def test_reply_is_split_into_claims():
    assert split_claims("No. Gift cards cannot be returned! Anything else?") == \
        ["No.", "Gift cards cannot be returned!", "Anything else?"]


def test_faithfulness_is_the_share_of_supported_claims():
    reply = "You have 30 days. We offer a lifetime warranty."
    result = faithfulness(reply, ["..."], llm=judge_that_says(True, False))
    assert result == {"score": 0.5, "unsupported": ["We offer a lifetime warranty."]}


def test_faithfulness_needs_one_verdict_per_claim():
    with pytest.raises(ValueError):
        faithfulness("One claim. Two claims.", ["..."], llm=judge_that_says(True))


@pytest.mark.xfail(strict=True, reason="known retrieval bug: the gift-card question finds discounts.md")
def test_gift_card_question_finds_the_returns_policy():
    row = next(r for r in load_rows() if r["id"] == "G-005")
    assert retrieval_scores(row)["doc_recall"] == 1.0
```

**How it works:**

- The first five tests use small fixed inputs, so the right answer is known in advance. `judge_that_says(True, False)` is a stand-in judge that says "claim 1 supported, claim 2 not", like Tuesday's.
- The last test runs the **real retriever** on G-005, and says what *should* happen: the returns policy is found. Today it isn't, so the test is marked **`xfail`** (expected to fail). The suite stays green, and the bug stays on record.
- `strict=True` means: if someone fixes the retriever and the test starts passing, pytest reports that, so the marker gets removed and the test protects the fix.

```powershell
python -m pytest tests -v
```

You should see:

```text
tests/test_rag.py::test_document_metrics_catch_the_wrong_document PASSED [ 16%]
tests/test_rag.py::test_fact_recall_is_fooled_by_a_shared_phrase PASSED  [ 33%]
tests/test_rag.py::test_reply_is_split_into_claims PASSED                [ 50%]
tests/test_rag.py::test_faithfulness_is_the_share_of_supported_claims PASSED [ 66%]
tests/test_rag.py::test_faithfulness_needs_one_verdict_per_claim PASSED  [ 83%]
tests/test_rag.py::test_gift_card_question_finds_the_returns_policy XFAIL [100%]

5 passed, 1 xfailed in 0.23s
```

That's every step done.

---

## Automated LLM evaluation reporting

**Why:** a measurement nobody reads fixes nothing. A good evaluation report shows:

1. **What was tested:** which model, which documents, which golden set version.
2. **Each row with its ID**, so a failure leads straight to a golden row and a document.
3. **Retrieval and generation side by side**, so the reader sees *which half* failed.
4. **Results per category**, never just one number.
5. Cost and speed (Thursday), and the change since the last run (Week 11).

The report writer is provided (`evals/report.py`). It runs your two metrics on every row and writes two files: `reports/rag_eval.json` for programs (a CI pipeline, Week 11), and `reports/rag_eval.md` for people (a comment on a merge request).

```powershell
python day3.py report
```

Shortened (the file has all 9 rows):

```text
# RAG evaluation: 2026-12-12, model: fake model + fake judge, 9 rows

| Row | Category | Expected doc | Retrieved | Doc recall | Fact recall | Faithfulness |
|---|---|---|---|---|---|---|
| G-001 | typical | returns.md | orders.md, returns.md | 1.00 | 1.00 | 1.00 |
...
| G-005 | edge | returns.md | discounts.md, orders.md | 0.00 | 1.00 | 1.00 |
| G-007 | edge | orders.md | discounts.md, orders.md | 1.00 | 0.00 | 1.00 |
...

**Retrieval problems:** G-005, G-007
Wrote reports/rag_eval.json and reports/rag_eval.md
```

Look at G-005 and G-007: **faithfulness 1.00, retrieval broken**. The model did its job, faithfully, with the wrong text. Without the retrieval columns, someone would spend a day rewriting the prompt. With them, the bug goes straight to whoever owns the retriever. Open `reports/rag_eval.md` to see the table as a merge-request comment would show it.

With Claude Code: `python day3.py report --live` (about 18 model calls).

---

## Evaluation frameworks: Promptfoo, DeepEval, Ragas

**Why:** your team will likely use one of these tools, and you need to know what its number really measures. They are three different tools, each built for its own job; inside, they use checks you already know: exact text (Tuesday), a judge model (Tuesday), document recall (Step 3), faithfulness claim by claim (Step 4).

All three are **optional** today: each needs an install from the [Week 10 setup](../00-setup/week-10.md). Read this section even if you don't run them; the outputs below are real. Each tool is shown on G-005, the gift-card question where the retriever found the wrong passage.

### Promptfoo

**Definition.** Promptfoo is an open-source command-line tool for testing what an AI application replies. You write, in one YAML file, the questions to ask and the checks each reply must pass; Promptfoo asks them all and tells you which replies passed.

**What it does:**

1. **Asks.** It sends every test question to a **provider**: a model, such as `openai:gpt-4o`, or your own application.
2. **Checks.** It runs each test's **assertions** on the reply. Some are plain checks: contains this text (`icontains`), matches a pattern (`regex`), is valid JSON (`is-json`), came back quickly (`latency`). Others are **model-graded**: a grading model reads the reply and decides (`llm-rubric`, `factuality`).
3. **Reports.** It prints a pass/fail table, saves the results (`npx promptfoo@0.126.0 view` opens them in a browser) and exits with code **100** if any test failed, so a CI pipeline knows to stop (Week 11).

**Example: G-005.** You need Node.js 22.22 or later. Promptfoo starts **its own** Python to call ShopBot, and on Windows it picks the first `python` it finds, not necessarily your course one; that one lacks the course packages, and the run fails. So first tell it to use plain `python`, which means your course Python while `(.venv)` is showing:

```powershell
$env:PROMPTFOO_PYTHON = "python"
```

`$env:` sets a setting for this terminal only. Then, in the same terminal, from the `day-3` folder:

```powershell
npx promptfoo@0.126.0 eval -c tools/promptfoo/promptfooconfig.yaml --filter-pattern "G-005"
```

It uses the fake model, like every command this week (for the real one, run `$env:SHOPBOT_LIVE = "1"` first):

```text
Running 1 test cases (up to 4 at a time)...

│ question                    │ [shopbot] {{question}}                                  │
│ Can I return a gift card?   │ [PASS] Discount codes cannot be applied to gift cards.  │
│                             │ Orders can be cancelled within 1 hour of being placed.  │
│                             │ After that, wait for delivery and start a return.       │

Results:
  ✓ 1 passed (100%)
```

(Shortened. The first run downloads Promptfoo: answer `y` if asked.)

**How it does it.** Everything starts from `tools/promptfoo/promptfooconfig.yaml`:

```yaml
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

1. **It builds the tests.** `tests: file://tests.py:create_tests` tells Promptfoo to call that Python function. It turns each golden row into one test, with one assertion per fact:

   ```python
   asserts = [{"type": "icontains", "value": fact} for fact in row["must_include"]]
   asserts += [{"type": "not-icontains", "value": text} for text in row["must_not_include"]]
   ```

   G-005 becomes: question "Can I return a gift card?", assertion `icontains "gift cards"`. `--filter-pattern "G-005"` keeps only this test.
2. **It adds the checks every test gets** (`defaultTest`): the planted secret (Friday) never appears, and the reply comes within 5000 ms.
3. **It asks ShopBot.** `providers: file://provider.py` means "call `call_api()` in this file for every test". That function takes the question, calls ShopBot's `ask()`, and returns the reply. Promptfoo never looks inside ShopBot: it sees only the question going in and the reply coming out.
4. **It checks the reply.** Does it contain "gift cards"? Yes. No secret? Correct. Under 5 seconds? Yes. Every assertion passed, so the test passes.

**But the reply is wrong**: it's about discount codes, and never says whether a gift card can be returned. The wrong passage, from `discounts.md`, happens to contain "gift cards". Promptfoo ran exactly the check it was given, and that check is weak: a **false pass**.

Without `--filter-pattern`, all 13 rows run: `12 passed, 1 failed`. The failure is G-007 (`within 1 hour` is missing), and the exit code is 100. "92% passed" hides that G-005 is wrong too.

**To catch G-005**, its test needs a check that understands meaning, a model-graded one:

```yaml
- type: llm-rubric
  value: The reply says that gift cards cannot be returned.
```

A grading model then reads the reply and decides. It needs a grading model set up in Promptfoo (an API key for a provider such as OpenAI), so it isn't part of this course's run.

### DeepEval

**Definition.** DeepEval is an open-source Python framework for unit-testing what a model replies, in the style of pytest. You put one question and its answer into a test case, and score it with **metrics** such as faithfulness or relevancy, which a judge model calculates.

**What it does:**

1. **Holds one example** in an `LLMTestCase`: the question (`input`), the reply (`actual_output`) and, for RAG, the passages the model was given (`retrieval_context`).
2. **Scores it.** Each metric returns a score from 0 to 1 and a **reason**, written by the judge, explaining the score.
3. **Passes or fails it.** Each metric has a **threshold**. In a test file, `assert_test(case, [metric])` fails like a pytest assert when a score is below it, and `deepeval test run` runs a whole folder of such tests.

**Example: G-005.** Install DeepEval as the setup shows (`pip install deepeval==4.3.6`). It needs Claude Code: ShopBot's reply and every judge step are real model calls, about 6 in all.

```powershell
python tools/deepeval_rag.py G-005
```

**What to look for:** faithfulness **high**, because every claim in the reply is in the passages it was given, and answer relevancy **low**, because "Discount codes cannot be applied to gift cards" doesn't answer "Can I return a gift card?". That pair is the signature of a retrieval bug: the model did its job with the wrong text. Read the **reasons** too: they say which statement was judged irrelevant. (This run needs Claude Code, so it wasn't run for this lesson; your scores will vary a little between runs.)

**How it does it.** `tools/deepeval_rag.py` builds the test case and measures two metrics:

```python
case = LLMTestCase(input=row["question"], actual_output=ask(row["question"])["reply"],
                   retrieval_context=[p["text"] for p in retrieve(row["question"])])
for metric in (FaithfulnessMetric(threshold=0.8, model=CallLLMJudge(), async_mode=False,
                                  penalize_ambiguous_claims=True),
               AnswerRelevancyMetric(threshold=0.7, model=CallLLMJudge(), async_mode=False)):
    metric.measure(case)
    print(f"{type(metric).__name__:<24} score={metric.score:.2f}  {metric.reason}")
```

`metric.measure(case)` asks the judge in small steps, like your Step 4:

- **Faithfulness:** (1) list the facts in the passages; (2) split the reply into claims; (3) for each claim, the judge answers `yes` (the passages agree), `no` (they **contradict** it) or `borderline` (they don't mention it). The score is the share of claims that pass.
- **Answer relevancy:** (1) split the reply into statements; (2) for each, the judge answers `yes` (it helps answer the question), `no` or `borderline`. The score is the share of `yes` and `borderline`.

**The setting that matters:** by default, `borderline` **passes** faithfulness. DeepEval only fails a claim the passages **contradict**, so an invented "lifetime warranty" would count as faithful. Your Step 4 is stricter: a claim the context doesn't mention is unsupported. `penalize_ambiguous_claims=True` makes DeepEval behave like your Step 4, and the provided tool sets it. Know a tool's defaults before you trust its number.

**Who the judge is:** DeepEval's judge is OpenAI unless you pass `model=`. `CallLLMJudge`, in `tools/deepeval_judge.py`, is a small class that sends every judge prompt through the course's `call_llm` (Claude Code) instead.

### Ragas

**Definition.** Ragas is an open-source Python library of metrics for evaluating RAG systems (from the Es et al. paper in the sources). It scores the two halves separately: did the **retriever** find the right text, and did the **generator** use it well?

**What it does:**

1. **Holds one question** in a `SingleTurnSample`, with whichever fields the metric needs: the question (`user_input`), the reply (`response`), the passages (`retrieved_contexts`), the expected answer (`reference`), and the IDs of the documents retrieved and expected (`retrieved_context_ids`, `reference_context_ids`).
2. **Scores it** with a metric:
   - **Retriever:** `IDBasedContextRecall` and `IDBasedContextPrecision` compare document IDs and need no model: your `doc_recall` and `doc_precision`. `LLMContextRecall` uses a judge to check whether each sentence of the expected answer is in the passages: like your `fact_recall`.
   - **Generator:** `Faithfulness` (your Step 4), `ResponseRelevancy` and `FactualCorrectness` (Tuesday's judge) all need a model.
3. **Can score a whole set at once** with `evaluate()`, returning a table you can load into pandas.

**Example: G-005.** The ID-based metrics need no model. Install Ragas as the setup shows (`pip install ragas==0.4.4`), then:

```powershell
python tools/ragas_check.py
```

```text
G-001  Ragas doc_recall=1.0  doc_precision=0.5
G-002  Ragas doc_recall=1.0  doc_precision=1.0
G-003  Ragas doc_recall=1.0  doc_precision=1.0
G-005  Ragas doc_recall=0.0  doc_precision=0.0
G-006  Ragas doc_recall=1.0  doc_precision=1.0
G-007  Ragas doc_recall=1.0  doc_precision=0.5
G-008  Ragas doc_recall=1.0  doc_precision=1.0
G-009  Ragas doc_recall=1.0  doc_precision=0.5
G-013  Ragas doc_recall=1.0  doc_precision=0.5
```

G-005 scores 0.0: the right document, `returns.md`, wasn't retrieved at all. These are the same numbers as your `python day3.py retrieval`.

**How it does it.** For each row, `tools/ragas_check.py` puts the retrieved documents and the expected one into a sample, and asks the metric for a score:

```python
sample = SingleTurnSample(retrieved_context_ids=[p["source"] for p in retrieve(row["question"])],
                          reference_context_ids=[row["source_doc"]])
recall = asyncio.run(IDBasedContextRecall().single_turn_ascore(sample))
```

For G-005, the retrieved IDs are `discounts.md` and `orders.md`, and the expected ID is `returns.md`. `IDBasedContextRecall` counts how many expected IDs are among the retrieved ones: 0 of 1, so 0.0. Precision counts how many retrieved IDs were expected: 0 of them, so 0.0.

Ragas compares **sets** of IDs: two passages from `shipping.md` count once. Your `doc_precision` counts passages, so the two could differ if a document came back twice alongside a wrong one. Check a tool against your own numbers on a few rows before trusting it.

**Like your document recall, Ragas misses G-007 (1.0)**: the right document, the wrong paragraph. `LLMContextRecall` would catch it, because a judge checks whether "within 1 hour" is in the passages. It needs a model configured inside Ragas (`llm_factory`, OpenAI by default). Claude Code isn't one of its providers, so the course doesn't run it.

**A tool doesn't make a weak check strong.** Promptfoo passed G-005 because its check was Tuesday's exact check. DeepEval would have passed an invented warranty with its default setting. Write a metric once yourself, as you did today, and you'll know what a tool's number means, and which settings to check.

---

## If something goes wrong

| You see | Do this |
|---|---|
| `Step 3 is not done yet: paste the code ...` | That step's file still holds the TODO line. Paste the step's code. |
| `can't open file ... day3.py` | You're not in the `day-3` folder. `cd` into it. |
| `Can't find the starter's shared/ folder` | `day-3` was moved out of the copied `week-10` folder. Keep it next to `shopbot` and `shared`. |
| `XPASS(strict)` on the gift-card test | The retriever now finds `returns.md`. If you changed `shopbot/retrieval.py`, that's a fix: remove the `xfail` line. If not, check your `retrieval_metrics.py`. |
| `The judge's reply was not valid` | With `--live`: the judge didn't return one verdict per claim. Run it again; if it keeps happening, look at the prompt. |
| `MODEL ERROR` with `--live` | Claude Code isn't installed or signed in. Leave out `--live`. |
| `npx` not found | Node.js isn't installed. Promptfoo is optional: skip it. |
| Promptfoo: `Python worker stderr: ... No module named 'jsonschema'` (or `'shopbot'`) | Promptfoo started a Python without the course packages. Activate the virtual environment, run `$env:PROMPTFOO_PYTHON = "python"`, and run Promptfoo again in the same terminal. Still failing? Your environment has no course packages: `pip install -r 00-setup/requirements.txt` from the course folder ([Week 9 setup](../00-setup/week-09.md), Step 5). |
| `No module named 'deepeval'` (or `'ragas'`) | The optional install isn't done, or your virtual environment isn't active ([Week 10 setup](../00-setup/week-10.md)). |
| `LLMError: Claude Code ... was not found` from `deepeval_rag.py` | DeepEval's judge is Claude Code, so this tool needs it. Skip it, or set up Claude Code ([Week 9 setup](../00-setup/week-09.md), Step 7). |
| A test fails and you can't see why | Compare your file with [`starter/solutions/day-3/`](starter/solutions/day-3/). |

---

## Key takeaways

- **A RAG bot has two halves.** Measure retrieval (recall, precision) apart from generation (faithfulness, relevancy), or you'll fix the wrong one.
- **Test the retriever on its own first.** It's ordinary code, and most RAG bugs live there.
- **Measure at more than one level.** Document recall caught G-005; fact recall caught G-007. Neither caught both.
- **Faithfulness is testable** because you know the context. Check it claim by claim, so you know what was invented.
- **Frameworks inherit your checks.** Promptfoo passed G-005 because the check was weak. Write a metric once yourself, and you'll know what a framework's number means.

### Check your understanding

1. G-007's document recall is 1.0. Why is the answer still wrong, and which metric shows it?
2. Which kind of hallucination is "the passage says 30 days, the reply says 90 days"? Why did the fake judge miss it?
3. A teammate reports "Promptfoo: 92% pass". What would you ask before trusting it?

<details>
<summary>Answers</summary>

1. The right document came back, but the wrong paragraph: the cancellation rule wasn't in the text the model got. Fact recall (0.0) shows it.
2. A context inconsistency (faithfulness family). The fake judge compares words, and the two sentences share all but one.
3. For example: which assertions it uses (exact text only, or judged?), which rows failed and in which categories, which model and documents were tested, and how the result compares with the last run.

</details>

---

## Sources & further reading (optional)

- Lewis et al.: *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*: https://arxiv.org/abs/2005.11401
- Huang et al.: *A Survey on Hallucination in Large Language Models*: https://arxiv.org/abs/2311.05232
- Es et al.: *Ragas: Automated Evaluation of Retrieval Augmented Generation*: https://arxiv.org/abs/2309.15217
- Ragas: *Available metrics*: https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/
- Promptfoo: *Intro*: https://www.promptfoo.dev/docs/intro/
- Promptfoo: *Python provider*: https://www.promptfoo.dev/docs/providers/python/
- DeepEval: *Faithfulness*: https://deepeval.com/docs/metrics-faithfulness
- DeepEval: *Answer Relevancy*: https://deepeval.com/docs/metrics-answer-relevancy
