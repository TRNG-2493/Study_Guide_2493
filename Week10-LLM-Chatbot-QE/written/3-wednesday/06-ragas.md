# Ragas

> **Goes with:** Lecture 09, *Code-Driven Evaluation and Reporting*, Topic 2 (handout `09-code-driven-evaluation-and-reporting.md`). Folder: `week10/3-wednesday/`. The handout builds `l09_ragas_samples.py`; this lesson adds an optional 🤖 real-model variant. The real Ragas code is a sketch: it isn't in the starter and wasn't run.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what Ragas is, which metrics it offers and how its current and legacy APIs differ.
- **Build** Ragas-style evaluation samples from ShopHelp's RAG version with `l09_ragas_samples.py`, using the field names Ragas expects.
- **Write** Ragas code for faithfulness and context precision with the collections-based API, and ID-based metrics with the legacy API.
- **Choose** between LLM-based, non-LLM and ID-based variants of a metric, given your labels and budget.
- **Interpret** local Ragas-style scores, including why precision is capped at k=2 and why a refusal drags faithfulness down.
- **Apply** Ragas in reduced form to an assistant without retrieval, as Project 3 requires.

## Why This Matters

Of the three frameworks today, **Ragas** is the one built specifically for RAG. Its name comes from "Retrieval Augmented Generation Assessment", and its best-known metrics are the ones you calculated by hand in **RAG Evaluation Metrics**: faithfulness, context precision, context recall and answer relevancy. If your assistant retrieves documents, Ragas gives you a ready-made, widely used implementation of the measurements that tell retrieval failures apart from generation failures.

Ragas is also a library that changes quickly. Its documentation currently presents a newer "collections" API and marks the older API for deprecation. That's useful in itself for a tester: it's a live example of why you pin versions, read the documentation for the version you run, and record that version in every report.

This is the third framework in the Week 10 Epic's "RAG and evaluation frameworks" day. Project 3's assistant has no retrieval step, so Ragas appears there as a stretch goal in reduced form: answer relevancy and faithfulness on at least 10 samples (LLM-6), with context precision and recall only if the team splits the policy into retrievable sections (SG-3). This lesson covers both the full RAG use and the reduced form.

**A note on what was run.** Ragas is a Python package whose LLM-based metrics call a judge model. Ragas isn't part of the starter, and this lesson's code makes no live model calls, so the Ragas code below (Sections 6 and 7) is a **sketch that was not run**; you aren't expected to have those files. It follows the official documentation as checked on 2026-11-30. The handout's script that builds Ragas-style samples and computes ID-based metrics locally (`l09_ragas_samples.py`) **was run**, and its output is real.

## The Concept

### 1. What Ragas is

Ragas is an open-source Python library for evaluating LLM applications, with a focus on RAG. It provides:

- **Metrics** for retrieval (context precision, context recall, context entity recall), generation (faithfulness, response relevancy, noise sensitivity) and end-to-end quality (answer correctness, factual correctness, semantic similarity).
- **Variants** of many metrics: LLM-based (a judge model decides), non-LLM (string similarity) and ID-based (exact chunk IDs).
- **A data model** for evaluation samples, so the same dataset can be scored by many metrics.
- **Test data generation** tools that create synthetic question-answer pairs from documents. (Useful, but synthetic questions need the same human review as any AI-drafted golden item, per Tuesday's **Golden Dataset Construction**.)

**Analogy: a lab's standard tests.** A hospital lab doesn't invent its own blood tests; it runs standard ones, so results can be compared across hospitals and over time. But a good lab technician still knows exactly what each test measures, calibrates the machines and flags results that look wrong. Ragas metrics are standard tests for RAG systems. You still need to know what each one measures and check it on samples you understand.

### 2. Two APIs: collections and legacy

At the time of writing, Ragas's documentation presents two ways to use its metrics:

- **The collections-based API (current).** You create a judge model with `llm_factory`, create a metric object from `ragas.metrics.collections` and call `ascore(...)` (asynchronous) or `score(...)` (synchronous) with named arguments such as `user_input`, `response` and `retrieved_contexts`. The result has a `.value`.
- **The legacy API.** You build a `SingleTurnSample` (or an `EvaluationDataset` of them), create a metric from `ragas.metrics` and call `single_turn_ascore(sample)`, or run `evaluate()` over a dataset. The documentation says the legacy metrics API will be deprecated in version 0.4 and removed in 1.0, and recommends the collections API for new projects.

Some variants, such as the ID-based and non-LLM context precision metrics, appear in the documentation only in the legacy API at the time of writing. So you may need both in one project for now. The practical rules:

- **Pin the Ragas version** in `requirements.txt`, so a new release can't change your API or your scores silently.
- **Read the documentation for that version.** Tutorials from a year ago may use classes or argument names that no longer exist.
- **Record the version in every evaluation report**, beside the model, prompt and dataset versions.

### 3. Ragas's data fields

Whichever API you use, Ragas metrics share a vocabulary for the parts of an interaction:

- **`user_input`:** the user's question.
- **`response`:** the application's answer.
- **`retrieved_contexts`:** the list of passage *texts* the application retrieved.
- **`reference`:** the reference answer (Tuesday's golden `reference`).
- **`retrieved_context_ids`** and **`reference_context_ids`:** the *IDs* of the retrieved passages and of the passages that should have been retrieved. These feed the ID-based metrics.

Each metric uses some of these fields. Faithfulness needs `user_input`, `response` and `retrieved_contexts`. LLM-based context precision with a reference needs `user_input`, `reference` and `retrieved_contexts`. ID-based precision needs only the two ID lists.

Field names matter more than they seem: a sample with `contexts` instead of `retrieved_contexts`, or `answer` instead of `response`, may be rejected or silently scored on missing data, depending on the version. Check them against the documentation for your pinned release.

Notice how naturally ShopHelp's data maps onto this. The golden dataset supplies `user_input`, `reference` and `reference_context_ids` (from `expected_refs`); the RAG application supplies `response`, `retrieved_contexts` and `retrieved_context_ids`. You've been collecting exactly the right data all week.

### 4. Building Ragas samples from ShopHelp

The handout builds `week10/3-wednesday/l09_ragas_samples.py` (Lecture 09, Topic 2). It runs ShopHelp's RAG version over the answerable golden items, builds one sample per item with Ragas's field names, writes them to a JSON Lines file and computes the ID-based metrics locally. The first part builds and saves the samples:

```python
# l09_ragas_samples.py (the handout's file, first part)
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
```

- **Refusal items are skipped**, for the same reason as in DeepEval: retrieval and faithfulness metrics don't apply to a must-refuse question.
- **`retrieved_contexts`** holds the chunk *texts*, looked up from `CHUNKS`; **`retrieved_context_ids`** holds their IDs. Keeping both lets you run LLM-based and ID-based metrics on the same samples.
- **`reference_context_ids`** comes from `expected_refs`, the relevance labels you wrote on Tuesday.
- **`os.makedirs("reports", exist_ok=True)`** creates the `reports/` folder if it isn't there yet. The starter folder doesn't have one, so without this line the `open(...)` fails with `FileNotFoundError`. `exist_ok=True` means "don't complain if it already exists", so the script can run any number of times.
- **The file `reports/l09_ragas_samples.jsonl`** is the hand-over point: the same samples can be loaded into Ragas, scored locally, archived with the report, or reviewed by a person. The expensive judge step can run later, separately (Section 6).

The second part computes three scores locally, using the definitions from **RAG Evaluation Metrics**, and then recomputes faithfulness without the refusal:

```python
# l09_ragas_samples.py (the handout's file, second part)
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

- **`id_precision`** follows the ID-based definition in Ragas's documentation: retrieved IDs found in the reference IDs, divided by the number of retrieved IDs, ignoring order.
- **`context_recall`** and **`faithful_to`** are the starter's functions from `rag_metrics.py`, the ones you met in **RAG Evaluation Metrics**.
- **Each metric reports its mean and its minimum**, because a mean alone hides the worst item.
- **`answered`** keeps the faithfulness scores of samples whose response isn't the defined refusal `M.NOT_FOUND`, which has no claims about the context.

```text
python l09_ragas_samples.py
```

```text
11 samples written; fields: user_input, response, retrieved_contexts, reference, retrieved_context_ids, reference_context_ids
id_context_precision  mean 0.45  min 0.00
id_context_recall     mean 0.82  min 0.00
faithfulness          mean 0.91  min 0.00
faithfulness without refusals: mean 1.00 over 10
```

And the first sample in the file begins like this:

```text
{"user_input": "Is shipping free on a $45.00 order?", "response": "No. Orders under $50.00 pay $4.99 for standard shipping.", "retrieved_contexts": ["Standard shipping is free on orders of $50.00 or more. Orders under $50.00 pay $4.99.", "Standard delivery takes 3-5 business days after the order ships."], ...
```

### 5. Reading the local scores

Each line deserves a careful reading, because each one carries a lesson about metrics in general.

**ID-based precision: mean 0.45.** Most questions have one relevant chunk and the retriever returns two, so the best possible score for most items is 0.50. G-07 retrieved only one chunk (S-06) and scores 1.00; G-06 and G-11 retrieved nothing relevant and score 0.00. So 0.45 mostly reflects **k**, not retriever quality. Reading it as "the retriever is less than half right" would be a mistake. Always interpret precision with k and recall beside it.

**ID-based recall: mean 0.82, minimum 0.00.** Nine of eleven items found their relevant rule; G-06 and G-11 didn't. Same result as `l07_retrieval.py` (hit@2 9/11) and `l08_rag_metrics.py`, as it should be: the three scripts use the same labels. Open the file and look at the G-06 sample: `"retrieved_context_ids": ["S-06", "H-02"]` beside `"reference_context_ids": ["S-05"]` shows the retrieval failure without any metric at all.

**Faithfulness: mean 0.91, minimum 0.00.** In **RAG Evaluation Metrics**, every *answered* item had faithfulness 1.00, and G-11 was shown as "refused". Here, G-11's refusal ("I can't find that in the store policy.") was scored like any answer: its words don't appear in the retrieved chunks, so it scores 0.00, and pulls the mean from 1.00 to 0.91. The last line confirms it: without the refusal, faithfulness is 1.00 over the 10 answered samples. Nothing about the generator's faithfulness changed; only the handling of a refusal did.

That's the most important practical lesson about metric libraries: **edge cases are handled by the implementation, not by the metric's name.** A real Ragas judge might score a refusal as 0, as 1, or fail to extract any claims at all, depending on the version and the judge. If you put refusals into a faithfulness average, the average partly measures how the library treats refusals. Filter refusals out (and report them as false refusals, a recall problem), or at least check how your library scores them.

**🤖 The real model makes the point twice.** The handout's real-model step in Lecture 07 saved the real model's RAG answers. Copy `l09_ragas_samples.py` to `l09_ragas_samples_real_extra.py` (an extra script) and change three things: `from llm_app import ScriptedModel` to `from real_model import RealModel`, `ScriptedModel("replies/rag_v1.json")` to `RealModel(agent="rag")`, and the output file to `reports/l09_ragas_samples_real.jsonl`, so the handout's samples aren't overwritten. In offline mode (`$env:AI_OFFLINE = "1"`):

```text
python l09_ragas_samples_real_extra.py
```

```text
11 samples written; fields: user_input, response, retrieved_contexts, reference, retrieved_context_ids, reference_context_ids
id_context_precision  mean 0.45  min 0.00
id_context_recall     mean 0.82  min 0.00
faithfulness          mean 0.82  min 0.00
faithfulness without refusals: mean 1.00 over 9
```

The retrieval metrics are unchanged (same retriever). Faithfulness drops further, to 0.82, because the real model refused **both** G-06 and G-11, and each refusal scores 0.00. Read naively, the real model looks *less* faithful than the scripted replies; in fact it is the safer of the two, because the scripted G-06 reply faithfully repeated H-02 and told the shopper worn shoes can be returned. Without refusals, both are 1.00. A faithfulness average that rewards the riskier answer is exactly why refusals must be reported separately.

### 6. Ragas code: faithfulness and context precision

Here is how the same samples would be scored with Ragas's collections-based API, following the documentation's examples (a **sketch, not run**; not in the starter, and it needs `pip install ragas`, a judge model and an API key):

```python
# ragas/score_ragas.py   (sketch, not run; not in the starter)
import asyncio, json
from openai import AsyncOpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import ContextPrecision, Faithfulness

llm = llm_factory("gpt-4o-mini", client=AsyncOpenAI())     # judge model; reads OPENAI_API_KEY
faithfulness, precision = Faithfulness(llm=llm), ContextPrecision(llm=llm)

async def main():
    for line in open("reports/l09_ragas_samples.jsonl", encoding="utf-8"):
        s = json.loads(line)
        f = await faithfulness.ascore(user_input=s["user_input"], response=s["response"],
                                      retrieved_contexts=s["retrieved_contexts"])
        p = await precision.ascore(user_input=s["user_input"], reference=s["reference"],
                                   retrieved_contexts=s["retrieved_contexts"])
        print(s["user_input"][:40], round(f.value, 2), round(p.value, 2))

asyncio.run(main())
```

- **`llm_factory("gpt-4o-mini", client=AsyncOpenAI())`** creates the judge model, as in the documentation's examples. The model name here is the documentation's example; your team would choose, pin and record its own judge.
- **`Faithfulness(llm=llm)`** and **`ContextPrecision(llm=llm)`** create metric objects bound to that judge.
- **`await ...ascore(...)`** scores one sample asynchronously; the documentation says `score(...)` with the same arguments is the synchronous alternative. `asyncio.run(main())` runs the asynchronous loop.
- **`.value`** holds the score.
- **Faithfulness** takes `user_input`, `response` and `retrieved_contexts`; **context precision** with a reference takes `user_input`, `reference` and `retrieved_contexts`. The judge decides which chunks are relevant by comparing each one with the reference, so no ID labels are needed.

Ragas's faithfulness, as the documentation describes it, identifies the claims in the response, checks whether each can be inferred from the retrieved context, and divides supported claims by total claims: the same definition as Tuesday's, with a model doing the claim splitting and checking. Before relying on it, run it on known items (G-07 in the whole-policy version is again the obvious test) and compare with your expectations, as **DeepEval** recommended.

### 7. ID-based and non-LLM variants

When you have chunk IDs and relevance labels, Ragas also offers metrics that need no judge at all. The documentation shows them in the legacy API (**not run**):

```python
# legacy API, from the Ragas documentation pattern   (sketch, not run)
from ragas import SingleTurnSample
from ragas.metrics import IDBasedContextPrecision

sample = SingleTurnSample(retrieved_context_ids=["H-02", "S-04"], reference_context_ids=["S-04"])
print(await IDBasedContextPrecision().single_turn_ascore(sample))   # inside an async function
```

For this sample, the documented formula gives 1 relevant of 2 retrieved = 0.50, the same as `id_precision` for G-05 in `l09_ragas_samples.py`.

Three kinds of variant, and when to use each:

- **ID-based** (needs chunk IDs and labels): exact, free and repeatable. Use it whenever your knowledge base has stable IDs and your golden set has `expected_refs`. ShopHelp qualifies.
- **Non-LLM** (needs reference passages; uses string similarity, which the documentation says requires the `rapidfuzz` package): no judge, but string similarity has the weaknesses you saw in Tuesday's **Semantic Assertions** (it measures spelling, not meaning).
- **LLM-based** (needs a judge, and usually a reference answer): handles paraphrased or unlabelled chunks, at the cost of money, time, variation and calibration.

A sensible strategy is to use ID-based retrieval metrics in your regular test runs and keep LLM-based metrics for generation quality (faithfulness, relevancy), where meaning has to be judged.

### 8. Ragas in reduced form: an assistant without retrieval

Project 3's assistant, like Tuesday's ShopHelp v1, puts the whole policy into every prompt. There's no retriever, so retrieval metrics have nothing to measure: every rule is always "retrieved", recall is always 1 and precision depends only on how many rules exist.

What remains useful is the generation side. Project 3's stretch goal asks for Ragas **relevancy and faithfulness** on at least 10 samples, "because there is no retrieval step". In practice:

- **`retrieved_contexts`** is the whole policy, as a list of rules (one string per rule), not one long string. Splitting by rule keeps claims checkable against specific rules.
- **`retrieved_context_ids`** isn't needed.
- **Faithfulness** checks that answers stay within the policy, Tuesday's question with a framework judge.
- **Response relevancy** checks answers address the questions.

A concrete check for the reduced form: build a sample for Tuesday's G-07 reply with the ten rules as `retrieved_contexts`. A correctly configured faithfulness metric should score it at about 0.5, because the free return label can't be inferred from any rule. If it scores 1.0, the metric isn't measuring what Project 3's faithfulness gate needs, and you've learned that before it decided a release. Do the same with G-04 (an intrinsic contradiction) to confirm the metric catches both kinds.

If the team later splits the policy into sections and retrieves only relevant ones (stretch goal SG-3), the full set of context metrics becomes meaningful, and the samples you build now gain `retrieved_context_ids` and `reference_context_ids` fields.

### 9. Answer correctness in Ragas

Ragas's answer correctness combines two parts, as its documentation explains: **factual similarity** between the answer and the reference (based on true positives, false positives and false negatives) and **semantic similarity**, joined with a weighted scheme, optionally rounded to pass/fail with a threshold. It's the framework version of Tuesday's **Answer Correctness**, with a model splitting statements and embeddings measuring similarity.

Two cautions from Tuesday apply directly:

- **The semantic-similarity part** carries the weaknesses you measured on Tuesday: a wrong digit barely changes similarity. Give the factual part enough weight that a wrong number can fail an answer.
- **Correctness depends on the reference.** If the reference is incomplete, a better answer can score lower. Review references before blaming the assistant.

### 10. Same names, different definitions

You've now seen "faithfulness" in four places this week: Tuesday's `faithfulness.py` (supported by the policy), `rag_metrics.py`'s `faithful_to` (supported by retrieved chunks), DeepEval (truthful means doesn't contradict, unless ambiguous claims are penalised) and Ragas (supported means can be inferred from the context). They share a name and differ in details that change scores on exactly the items you care about.

So when a team uses more than one tool, build a small comparison:

- **Run every tool on the same samples** (the JSON Lines file from Section 4 is ideal).
- **Compare scores item by item,** not just averages.
- **Investigate every disagreement** on a known item; it usually reveals a definitional difference, a configuration option or a judge problem.
- **Pick one definition per gate**, document it and use the others as supporting signals.

This is the framework-level version of the calibration you did for the judge on Tuesday. It's tedious once and saves endless confusion afterwards.

### 11. Synthetic test data: useful, with care

Ragas includes tools for generating test questions, and reference answers, from your documents. It's an attractive shortcut: point it at the help centre and get a hundred questions in minutes. Treat the output as Week 8 taught you to treat any AI-drafted test data, as a draft:

- **Synthetic questions often reuse the documents' wording.** A generator that reads S-10 tends to write "Can an order be cancelled until it ships?", which a keyword retriever finds easily. Real shoppers write "I want to cancel, it's already shipped". A synthetic set can make retrieval look far better than it is, which is precisely the vocabulary-mismatch problem from **RAG Testing Fundamentals**. Exercise 4 measures this.
- **Synthetic references can be wrong.** If the generator misreads a rule, the "golden" answer rewards the same misreading. Every reference needs review against the source.
- **Synthetic sets miss refusals and edge cases.** Generators write questions the documents *answer*. The questions your assistant must refuse, the boundaries and the confusable pairs have to be added by hand.
- **Synthetic sets can leak.** If the same generator, or the same model family, writes the questions and answers them, the test can measure familiarity rather than ability.

A sensible use: generate candidates to widen coverage, review and rephrase them in users' words, add them to the golden dataset with notes saying they were AI-drafted and reviewed, and keep the hand-written golden items as the core. The golden dataset's quality still rests on people.

### 12. Fitting Ragas into the evaluation workflow

Put together with everything earlier in the week, a Ragas evaluation of a RAG assistant fits into the workflow like this:

1. **Run the application** over the golden questions, recording for each the response, the retrieved chunk texts and their IDs. (`l09_ragas_samples.py` does this with the stand-in; `l09_ragas_samples_real_extra.py` with the real model's saved answers.)
2. **Write the samples to a file** (JSON Lines) and keep it with the report. If someone questions a score next month, the exact inputs are still there.
3. **Run the cheap metrics first:** exact checks from Tuesday, ID-based context recall and precision. They're free, deterministic and often find the biggest problems.
4. **Run the LLM-based metrics** (faithfulness, response relevancy, answer correctness) with a pinned judge, at temperature 0, recording the judge model and the Ragas version.
5. **Compare with your own checks on the metric test set** (Section 10 and **DeepEval**'s metric test set): G-07 for faithfulness, G-09 for correctness, a refusal for edge-case handling.
6. **Report per item and per metric**, with means *and* minimums, refusals reported separately and the retrieval-versus-generation diagnosis from **RAG Evaluation Metrics**.

The last lesson today, **Automated LLM Evaluation Reporting**, turns step 6 into a script.

A note on budget. LLM-based metrics call the judge at least once per sample, often several times (for example, once to split claims and once to verify them). Eleven samples and three LLM-based metrics may mean dozens of judge calls per run. Small numbers for a golden set; large ones if you score thousands of production conversations. Plan which metrics run where, and how often, before the bill does it for you.

### 13. Common mistakes and how to spot them

- **Unpinned versions.** Symptom: imports break or scores change after an upgrade. Fix: pin Ragas, read that version's documentation and record it in reports.
- **Mixing up texts and IDs.** Symptom: ID-based metrics fed chunk texts, or LLM metrics fed IDs. Fix: keep both fields, named as Ragas expects.
- **One long context string.** Symptom: claims can't be matched to specific rules. Fix: one string per chunk or rule in `retrieved_contexts`.
- **Refusals in faithfulness averages.** Symptom: faithfulness drops from 1.00 to 0.91 with no change in generation. Fix: filter refusals out and report them as false refusals.
- **Reading precision without k.** Symptom: alarm at "precision 0.45" when k=2. Fix: interpret precision alongside k and recall.
- **LLM-based metrics where IDs would do.** Symptom: paying a judge to decide relevance you've already labelled. Fix: ID-based retrieval metrics when IDs and labels exist.
- **Retrieval metrics on a system with no retrieval.** Symptom: perfect recall reported for Project 3's assistant. Fix: use relevancy and faithfulness only, until retrieval exists.
- **Trusting synthetic questions.** Symptom: excellent retrieval scores on a generated set, misses in production. Fix: review and rephrase generated questions in users' words, and keep hand-written items as the core.
- **Assuming tools agree.** Symptom: Ragas and DeepEval give different faithfulness and nobody knows which to trust. Fix: compare on the same samples and investigate disagreements.

## Practice Exercises

**Exercise 1: Map the fields (easy).** For G-09 in the RAG version, write the six Ragas fields by hand, using `retrieve` and `CHUNKS` to look up the retrieved texts. Then compute ID-based precision and recall by hand, and check them against `reports/l09_ragas_samples.jsonl`.

**Exercise 2: Report refusals properly (easy).** The handout's last line already recomputes the faithfulness *mean* without refusals. In a copy, `l09_ragas_refusals.py`, go further: print the faithfulness **minimum** without refusals too, and a separate line `false refusals: N (IDs)` listing the golden items whose response is a defined refusal. Run it on the scripted replies, then (offline mode) on the real model's. How many false refusals does each report, and which items?

*Hint: keep the golden ID in each sample under a key Ragas ignores, or zip the samples with the golden records you kept; compare `s["response"]` with `M.NOT_FOUND` and `M.OUT_OF_SCOPE`.*

**Exercise 3: Ranked precision too (medium).** In a copy of the handout's file, `l09_ragas_ranked.py`, add the ranked `context_precision` from the starter's `rag_metrics.py` to the scores. Compare its mean with the ID-based mean, and explain the difference using G-05 and G-03 as examples.

**Exercise 4: Synthetic questions with an AI tool (medium, AI tool).**

1. **Prompt:** Ragas includes tools for generating test questions from documents. Simulate the idea: paste the 13 knowledge-base chunks into your AI tool:

   ```text
   Generate 6 test questions a customer might ask, each answerable from exactly
   one chunk below. For each, give the question, a reference answer using only that
   chunk, and the chunk ID. Reply as JSON Lines with fields user_input, reference
   and reference_context_ids.
   ```
2. **Review:** Check every reference against its chunk, and every chunk ID. Reject questions that copy the chunk's wording (they'd make retrieval look better than it is).
3. **Run:** For each accepted question, run `retrieve` and compute ID-based recall.
4. **Record:** Report the recall on the AI-generated questions, and compare it with the golden set's 0.82. Explain any difference.

**Exercise 5: Ragas samples for Project 3 (harder).** Build at least 10 Ragas-style samples for the Expense Policy Assistant in reduced form: `user_input`, `response` (illustrative replies from earlier exercises), `retrieved_contexts` (one string per policy rule) and `reference`. Write them to JSON Lines, compute faithfulness locally with an adapted `faithful_to`, and write the not-run Ragas code that would score faithfulness and response relevancy with a pinned judge. Note which items you'd use to check that Ragas's faithfulness agrees with yours.

## Knowledge Check

**1. What does Ragas specialise in, and name four of its metrics.**

<details><summary>Answer</summary>

Evaluating RAG applications. Metrics include faithfulness, response relevancy, context precision, context recall, answer correctness, factual correctness and noise sensitivity.
</details>

**2. What is the difference between Ragas's collections-based and legacy APIs?**

<details><summary>Answer</summary>

The collections API creates metrics from `ragas.metrics.collections` with a judge from `llm_factory` and calls `ascore`/`score` with named fields. The legacy API builds `SingleTurnSample` objects and calls `single_turn_ascore` or `evaluate`. The documentation marks the legacy metrics API for deprecation in 0.4 and removal in 1.0.
</details>

**3. Which fields does ID-based context precision need, and why is it cheap?**

<details><summary>Answer</summary>

`retrieved_context_ids` and `reference_context_ids`. It's a set comparison with no judge model, so it's free, fast and repeatable.
</details>

**4. Why is ShopHelp's ID-based precision mean only 0.45?**

<details><summary>Answer</summary>

Most questions have one relevant chunk while the retriever returns two, capping precision at 0.50 for those items; two misses score 0.00. The number mostly reflects k, not retriever quality.
</details>

**5. Why did faithfulness drop to a mean of 0.91 in `l09_ragas_samples.py`, and to 0.82 for the real model's answers?**

<details><summary>Answer</summary>

G-11's refusal was scored like an answer and got 0.00, because its words aren't in the retrieved chunks. The real model refused G-06 as well, so two samples scored 0.00. Without refusals, both are 1.00: the generator's faithfulness didn't change; the handling of refusals did.
</details>

**6. How is Ragas used in reduced form for an assistant with no retrieval?**

<details><summary>Answer</summary>

Only generation metrics (faithfulness and response relevancy) are used, with the whole policy as `retrieved_contexts`, one string per rule. Retrieval metrics are meaningless because everything is always "retrieved".
</details>

**7. What should a team do when two tools' "faithfulness" scores disagree?**

<details><summary>Answer</summary>

Run both on the same samples, compare item by item, investigate disagreements on known items to find definitional or configuration differences, and choose one documented definition for each gate.
</details>

**8. Why can a synthetic test set make retrieval look better than it is?**

<details><summary>Answer</summary>

Generated questions tend to reuse the documents' wording, which keyword and even embedding retrievers find easily. Real users use different words, so retrieval misses (vocabulary mismatch) appear in production but not on the synthetic set.
</details>

## Glossary

- **Ragas:** an open-source Python library for evaluating LLM applications, especially RAG.
- **Collections-based API:** Ragas's current metric interface, using `ragas.metrics.collections` and `ascore`/`score`.
- **Legacy API:** Ragas's older interface, using `SingleTurnSample` and `single_turn_ascore`, marked for deprecation.
- **`llm_factory`:** the Ragas helper that creates a judge model for its metrics.
- **`user_input`:** the question in a Ragas sample.
- **`response`:** the application's answer in a Ragas sample.
- **`retrieved_contexts`:** the retrieved passage texts in a Ragas sample.
- **`reference`:** the reference answer in a Ragas sample.
- **`retrieved_context_ids` / `reference_context_ids`:** the IDs of retrieved and relevant passages, used by ID-based metrics.
- **`SingleTurnSample`:** the legacy API's record of one interaction.
- **ID-based metric:** a metric computed from chunk IDs with no judge.
- **Non-LLM metric:** a metric computed with string similarity rather than a judge.
- **Reduced form:** using only generation metrics for an assistant without a retrieval step.
- **Synthetic test data:** questions and references generated from documents by a model; drafts that need human review.
- **Metric test set:** a few items with known verdicts used to check that a metric behaves as expected.
- **Response relevancy:** Ragas's measure of whether an answer addresses the question.

## Summary

- Ragas is the RAG specialist: faithfulness, response relevancy, context precision and recall, answer correctness and more, in LLM-based, non-LLM and ID-based variants.
- Its documentation presents a current **collections** API and a **legacy** API marked for deprecation; pin the version, read its documentation and record it.
- `l09_ragas_samples.py` built 11 samples with Ragas's field names, wrote them to `reports/l09_ragas_samples.jsonl` and scored them locally: **ID precision 0.45** (capped by k=2), **ID recall 0.82** and **faithfulness 0.91**, or **1.00 over 10** once G-11's refusal is excluded. The real model's answers give 0.82, or 1.00 over 9, because it refused two items.
- Use ID-based retrieval metrics where IDs and labels exist, and LLM-based metrics for generation quality, calibrated on known items.
- Without retrieval (Project 3), use Ragas in reduced form: faithfulness and response relevancy with the whole policy as context, one rule per string.
- "Faithfulness" means different things in different tools; compare tools on the same samples before choosing one definition for a gate.

## Additional Resources

- [Ragas: Faithfulness](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/faithfulness/): the claim-based faithfulness metric with the current collections API example.
- [Ragas: Context Precision](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/context_precision/): LLM-based, non-LLM and ID-based context precision, with formulas.
- [Ragas: Answer Correctness](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/answer_correctness/): combining factual and semantic similarity with the reference.
