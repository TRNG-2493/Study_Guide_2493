# RAG Evaluation Metrics

> **Goes with:** Lecture 08, *Measuring RAG and Config-Driven Evaluation*, Topic 1 (handout `08-measuring-rag-and-promptfoo.md`). Folder: `week10/3-wednesday/`. The handout builds `l08_rag_metrics.py` on the starter's `rag_metrics.py`; this lesson uses it and adds one extra script, `k_sweep_extra.py`.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why RAG systems need separate metrics for retrieval and for generation.
- **Calculate** context recall, ranked context precision and ID-based precision by hand for a retrieved list.
- **Run** `l08_rag_metrics.py` and read its per-item table to locate each failure in the retriever or the generator.
- **Distinguish** faithfulness to the retrieved context from faithfulness to the policy, and explain when each matters.
- **Compare** reference-based and reference-free metrics, and say which can run on live traffic.
- **Measure** the effect of the number of retrieved chunks, k, with `k_sweep_extra.py`, and interpret the trade-off.

## Why This Matters

In **RAG Testing Fundamentals** you tested ShopHelp's retriever with a simple hit-or-miss check and found two misses. In **Hallucination Taxonomy** you labelled the resulting failures and traced them to retrieval. Both were done item by item, by reading. That works for 14 questions. It doesn't work for 500 questions after every change to the retriever, the documents or the prompt.

**RAG evaluation metrics** turn those judgements into numbers. They answer four separate questions: did the retriever find the relevant chunks, did it rank them well, did the generator stay within what it was given, and did the answer address the question? Each question has a metric, and together they tell you not just *that* the system got worse but *which part* got worse.

These are the metrics that Wednesday's evaluation frameworks (Promptfoo, DeepEval and Ragas) compute for you. Learning them by hand first means you'll understand those tools' numbers instead of just reporting them. This is the core of the Week 10 Epic's "RAG evaluation" area, and Project 3's stretch goal SG-3 (context precision and recall over a sectioned policy) uses exactly these metrics.

## The Concept

### 1. Two halves, two sets of metrics

A RAG system has two halves, and each can fail on its own:

- **Retrieval:** did the system put the right information in front of the model?
- **Generation:** given what it was shown, did the model answer well?

Metrics follow the same split:

- **Retrieval metrics** look at the list of retrieved chunks: **context recall** (were the relevant chunks found?) and **context precision** (were they ranked near the top, without too much irrelevant material?).
- **Generation metrics** look at the answer: **faithfulness** (is every claim supported by the retrieved context?), **answer relevancy** (does it address the question?) and **answer correctness** (does it agree with the reference?). You learned faithfulness, relevance and correctness on Tuesday; in RAG they're measured against the *retrieved context*, which changes what they mean (Section 5).

**Analogy: a restaurant kitchen.** If a dish is bad, the cause might be the ingredients the porter brought from the store room, or the chef's cooking. Measuring only "customer liked the dish" can't tell you which. A good kitchen manager checks the ingredients on the counter (retrieval metrics) and the cooking given those ingredients (generation metrics). If the right ingredients were never brought, it's not the chef's fault.

### 2. Context recall

**Context recall** asks: of the chunks the answer *needed*, what share did the retriever return?

Context recall = relevant chunks retrieved ÷ relevant chunks in total

The relevant chunks come from the golden dataset's `expected_refs`, which is why Tuesday's careful labelling pays off again here.

**By hand:**

- G-03 needs S-02; retrieved `['S-02', 'S-01']`. 1 of 1 found: **1.00**.
- G-11 needs S-10; retrieved `['S-02', 'S-01']`. 0 of 1: **0.00**.
- A question that needed S-07 and S-08, with retrieved `['S-07', 'S-01']`, would score 1 of 2: **0.50**.

Recall is the most important retrieval metric for a policy assistant. If a relevant rule isn't retrieved, the generator *can't* use it; the best possible outcome is an honest refusal, and the likely outcome is a wrong answer. Precision problems, by contrast, usually cost tokens and attention rather than correctness, at least until an irrelevant chunk starts crowding out a relevant one.

### 3. Context precision, ranked

Recall says nothing about the irrelevant chunks that came along, or about where the relevant ones were placed. **Context precision** measures that. There are two common versions.

The **ranked** version, used by Ragas's LLM-based context precision, rewards putting relevant chunks near the top. Ragas's documentation gives it as the sum, over each rank k, of precision@k multiplied by whether the chunk at rank k is relevant, divided by the number of relevant chunks in the top K. In plain steps:

1. Walk down the retrieved list, rank by rank.
2. At each rank holding a relevant chunk, compute **precision@k**: relevant chunks so far ÷ k.
3. Average those precision values over the relevant ranks.

This is the classic **average precision** from search evaluation.

**By hand:**

- G-03, `['S-02', 'S-01']`, relevant S-02. Rank 1 is relevant: precision@1 = 1/1 = 1.0. Average over one relevant rank: **1.00**.
- G-05, `['H-02', 'S-04']`, relevant S-04. Rank 1 isn't relevant. Rank 2 is: precision@2 = 1/2 = 0.5. Average: **0.50**. The relevant rule was found, but ranked below a help article.
- An example with three chunks `['A', 'B', 'C']` where A and C are relevant: rank 1, precision 1/1 = 1.0; rank 3, precision 2/3 = 0.67. Average (1.0 + 0.67) ÷ 2 = **0.83**.
- Reorder it to `['B', 'A', 'C']`: rank 2, precision 1/2 = 0.5; rank 3, precision 2/3 = 0.67. Average **0.58**. Same chunks, worse ranking, lower score.

Why does ranking matter if all the chunks go into the prompt? Two reasons. First, with a fixed k, a highly ranked irrelevant chunk can push a relevant one out of the list altogether. Second, a model doesn't necessarily use every part of a long context equally well; Thursday's **Context-Window Limits** lesson looks at why position inside a long prompt matters.

### 4. Context precision, ID-based

The simpler **ID-based** version ignores order:

ID-based precision = retrieved chunks that are relevant ÷ chunks retrieved

Ragas offers this as `IDBasedContextPrecision`: the number of retrieved context IDs found in the reference IDs, divided by the number of retrieved IDs. For G-05: 1 relevant of 2 retrieved = **0.50**. For G-03: also **0.50**, because S-01 came along although only S-02 was needed.

Notice the consequence: when a question has one relevant chunk and the retriever always returns two, ID-based precision can never exceed 0.50. That's not a defect in the retriever; it's a property of k. Always read precision alongside k, and alongside recall.

Which version should you use? Ranked precision when order matters to your generator (long contexts, many chunks). ID-based precision when you simply want to know how much irrelevant material is in the prompt. Both are cheap when you have chunk IDs and relevance labels.

### 5. Faithfulness to the context

On Tuesday, faithfulness meant "every claim is supported by the policy". In RAG, the generator only sees the **retrieved chunks**, so the usual RAG faithfulness asks: is every claim supported by the *retrieved context*?

That difference has real consequences:

- **An answer can be faithful to its context and still wrong.** G-06's RAG answer, "Yes, you can return them if you pack them in their original packaging", is supported by H-02 ("Pack it in its original packaging"). Faithfulness to context: 1.00. But S-05 says returns must be unused, and S-05 was never retrieved. The model faithfully used incomplete information.
- **An answer can be faithful to its context and outside the policy.** G-10's RAG answer adds "and they never expire", from H-03. Faithful to context; not in the policy.
- **An answer can be unfaithful to its context and still correct.** If the model knew a policy fact that the retriever missed and stated it correctly, context faithfulness would mark it as unsupported. That's still a problem: an answer from the model's memory may be right today and wrong after the policy changes.

So in RAG, faithfulness to context measures the **generator's discipline**: does it stay within what it was shown? Correctness against the reference measures the **system's result**. You need both.

### 6. The metrics in code

In the handout you write the two retrieval metrics yourself, at the top of `week10/3-wednesday/l08_rag_metrics.py` (Lecture 08, Topic 1). The starter's `rag_metrics.py` already contains the same two functions, plus `faithful_to` for context faithfulness, so other scripts (Lecture 09's, and this lesson's `k_sweep_extra.py`) can import them without running your file. Here are the metrics as you write them:

```python
# l08_rag_metrics.py (the handout's file, first part)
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
```

- **`enumerate(retrieved, 1)`** numbers the chunks from rank 1. At each relevant chunk, `hits / k` is precision@k, added to `total`.
- **`total / hits`** averages over the relevant ranks. If nothing relevant was retrieved, precision is 0.0.
- **`context_recall`** is a set intersection divided by the number of relevant chunks, exactly the formula in Section 2. It divides by `len(relevant)`, so calling it for a refusal item (no relevant chunks) raises `ZeroDivisionError`; the scoring loop skips those items.

A quick check against the hand calculations, in a Python session. Import from the starter's `rag_metrics` (same functions): importing `l08_rag_metrics` would also run its whole scoring loop.

```text
>>> from rag_metrics import context_precision
>>> context_precision(['H-02', 'S-04'], ['S-04']), context_precision(['A', 'B', 'C'], ['A', 'C'])
(0.5, 0.8333333333333333)
>>> context_precision(['B', 'A', 'C'], ['A', 'C'])
0.5833333333333333
```

Faithfulness to context is ready-made in the starter's `rag_metrics.py`. It reuses Tuesday's claim splitting and word matching, but compares claims with the retrieved chunks instead of all ten rules:

```python
# rag_metrics.py (starter, ready-made)
def faithful_to(answer, question, chunk_ids):
    texts = [CHUNKS[c] for c in chunk_ids]
    def ok(c):
        w = words(c) - words(question)
        nums = re.findall(r"\d+(?:\.\d\d)?(?:-\d+)?", c)
        best = max((len(w & words(t)) / len(w) for t in texts), default=0.0) if w else 1.0
        return best >= 0.5 and all(any(n in t for t in texts) or n in question for n in nums)
    cs = claims(answer)
    return sum(ok(c) for c in cs) / len(cs) if cs else 1.0
```

- **`texts`** is only the retrieved chunks' text. A claim supported by a rule that *wasn't* retrieved counts as unsupported here.
- **`ok`** is Tuesday's `supported` rule (half the claim's words in one chunk, every number present), with the chunk list passed in.
- **`default=0.0`** handles an empty context: with nothing retrieved, no claim can be supported.

The rest of `l08_rag_metrics.py` scores every answerable golden item against the saved RAG replies and prints one row per item: the retrieved IDs, precision, recall, context faithfulness (or "refused") and whether the answer passes Tuesday's fact and polarity checks. The last line gives the means:

```python
# l08_rag_metrics.py (the handout's file, second part)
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

- **`faith = "refused" if ...`** keeps the refusal out of the faithfulness column: a refusal has no claims to be faithful to (Section 8).
- **`right`** is Lecture 05's normalised facts plus the yes/no polarity check, a cheap version of correctness.

### 7. Run it and diagnose

```text
python l08_rag_metrics.py
```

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

(The starter's `rag_metrics.py` has a similar table in its own `__main__` block, with labelled columns and no means: `python rag_metrics.py`.)

Read the rows as a diagnosis, not just numbers:

- **G-06: recall 0.00, faithful 1.00, answer WRONG.** The generator stayed faithful to what it was given, and what it was given was missing S-05. This is the signature of a **retrieval failure**.
- **G-11: recall 0.00, refused, answer WRONG.** The generator refused because nothing relevant was in its context. Also a retrieval failure, showing up as a false refusal.
- **G-05 and G-09: precision 0.50, recall 1.00, answer ok.** The relevant chunk was found, but not first. No harm this time, but worth watching: these are the items most at risk if k drops or a new document outranks the rule.
- **Every answered item is faithful (1.00) to its context.** In this saved set, the RAG generator never added claims beyond its context. (Tuesday's v1 replies, with the whole policy in context, had three unsupported claims. These RAG replies are a separate illustrative set, so don't compare the two as if one model improved.)

**🤖 The same table for the real model.** The handout has no real-model step in this lecture, but the metrics don't care where the answers come from. Copy `l08_rag_metrics.py` to `l08_rag_metrics_real_extra.py` (an extra script; the handout's file stays as it is) and change two lines: `from llm_app import ScriptedModel` becomes `from real_model import RealModel`, and `ScriptedModel("replies/rag_v1.json")` becomes `RealModel(agent="rag")`. In offline mode (`$env:AI_OFFLINE = "1"`), it reads the real model's saved RAG answers from Lecture 07:

```text
python l08_rag_metrics_real_extra.py
```

```text
ID   retrieved            prec  recall faithful answer
G-01 ['S-01', 'S-02']     1.00  1.00   1.00     ok
G-02 ['S-01', 'S-02']     1.00  1.00   1.00     ok
G-03 ['S-02', 'S-01']     1.00  1.00   1.00     ok
G-04 ['S-03', 'S-01']     1.00  1.00   1.00     ok
G-05 ['H-02', 'S-04']     0.50  1.00   1.00     ok
G-06 ['S-06', 'H-02']     0.00  0.00   refused  WRONG
G-07 ['S-06']             1.00  1.00   1.00     ok
G-08 ['S-07', 'S-01']     1.00  1.00   1.00     ok
G-09 ['S-07', 'S-08']     0.50  1.00   1.00     ok
G-10 ['S-09', 'H-03']     1.00  1.00   1.00     ok
G-11 ['S-02', 'S-01']     0.00  0.00   refused  WRONG
Mean context recall 0.82, mean ranked precision 0.73
```

The retrieval columns are identical, as they must be: the retriever didn't change. Only G-06's faithfulness cell differs: "refused" instead of 1.00. Both versions fail G-06 for the same reason (recall 0.00), but the real model's row reads "recall low, refused" rather than "recall low, faithful high, wrong": the safer failure from **Hallucination Taxonomy**, now visible in the metrics.

From these rows you can build a simple **diagnostic grid**, the numerical version of the one in **RAG Testing Fundamentals**:

- **Recall high, faithful high, answer right:** working.
- **Recall low, faithful high, answer wrong or refused:** retrieval failure (G-06, G-11).
- **Recall high, faithful low:** generation failure: the model added claims beyond the context (a hallucination).
- **Recall high, refused:** over-cautious generation: the answer was in the context and the model still refused.
- **Recall low, faithful low:** both: the model filled a retrieval gap with invention.

### 8. Averages, and what they hide

The script's last line gives the first two means. Check them by hand over the 11 answerable items:

- **Mean context recall:** 9 items at 1.00, 2 at 0.00: 9 ÷ 11 = **0.82**.
- **Mean ranked context precision:** 7 items at 1.00, 2 at 0.50, 2 at 0.00: (7 + 1) ÷ 11 = **0.73**.
- **Mean context faithfulness:** 10 answered items, all 1.00; G-11 refused.

Notice the last line: how to treat G-11 is a decision. If a tool scores a refusal as "0 of 0 claims supported" it might report 0.00, or 1.00, or skip it, depending on its implementation, and the average moves accordingly. A false refusal isn't a faithfulness problem at all; it's a recall problem. Report refusals separately rather than letting them distort a faithfulness average. You'll see this exact issue in the Ragas lesson later today, where a locally computed faithfulness gives the refused G-11 a score of 0.00 and drags the minimum down.

Small datasets make averages fragile, too. With 11 items, one item changing from 0.00 to 1.00 moves mean recall by 0.09. Before reporting that "recall improved from 0.82 to 0.91", check whether it's one item or many, and say so; the same caution about sample sizes you learned on Monday applies to every metric here.

The averages also hide *which* items failed. "Mean recall 0.82" could be two complete misses (as here) or many partial ones; the fixes differ. Always keep the per-item table, and list the items below a threshold.

### 9. How many chunks? Measuring k

The number of chunks retrieved, k, is one of the most important settings in a RAG system, and it should be chosen by measurement. This lesson's extra script measures it. It imports the starter's `rag.py` and `rag_metrics.py`, so it doesn't run your `l08_rag_metrics.py`. Save it as `week10/3-wednesday/k_sweep.py` (a new file):

```python
# k_sweep_extra.py - mean recall, ranked precision and chunks per question for several k
import json
from rag import retrieve
from rag_metrics import context_precision, context_recall

golden = [json.loads(l) for l in open("golden/golden_v1.jsonl", encoding="utf-8")]
answerable = [g for g in golden if not g["should_refuse"]]
for k in (1, 2, 3, 5):
    got = {g["id"]: retrieve(g["question"], k) for g in answerable}
    recall = sum(context_recall(got[g["id"]], g["expected_refs"]) for g in answerable) / len(answerable)
    precision = sum(context_precision(got[g["id"]], g["expected_refs"]) for g in answerable) / len(answerable)
    chunks = sum(len(v) for v in got.values()) / len(answerable)
    print(f"k={k}  mean recall {recall:.2f}  mean context precision {precision:.2f}  chunks per question {chunks:.1f}")
```

```text
python k_sweep_extra.py
```

```text
k=1  mean recall 0.64  mean context precision 0.64  chunks per question 1.0
k=2  mean recall 0.82  mean context precision 0.73  chunks per question 1.9
k=3  mean recall 0.82  mean context precision 0.73  chunks per question 2.6
k=5  mean recall 0.91  mean context precision 0.75  chunks per question 3.8
```

- **k=1 to k=2** is a big gain: recall rises from 0.64 to 0.82, because several relevant rules were ranked second.
- **k=2 to k=3** gains nothing in recall, but adds 0.7 chunks per question: more tokens, more cost, more irrelevant text for the model to ignore.
- **k=5** finally finds S-10 for G-11 (at rank 4: `['S-02', 'S-01', 'S-08', 'S-10', 'H-01']`) and raises recall to 0.91, at nearly four chunks per question.
- **G-06 is never fixed**: even at k=5, the retriever returns only `['S-06', 'H-02']`, because no other chunk shares a word with the question. No value of k fixes vocabulary mismatch.

("Chunks per question" is below k because the retriever drops chunks that share no words at all.)

The sweep turns a guess into a trade-off the team can discuss: k=2 is a reasonable default for this knowledge base, and the remaining misses need a better retriever, not a bigger k. Thursday's **Token Usage and Cost** lesson will let you put a price on each extra chunk.

### 10. Answer relevancy and correctness in RAG

Two generation metrics complete the picture.

**Answer relevancy** asks whether the answer addresses the question, as on Tuesday. In RAG it's reference-free, so it's popular for live traffic, and frameworks usually compute it with a model: Ragas, for example, has the model write the questions the answer would be a good reply to, and compares them with the original question using embeddings. For ShopHelp's RAG replies, relevancy wouldn't have flagged anything: G-06's wrong answer is entirely about returning shoes, and G-11's refusal is short but on topic. Relevancy catches answers about the wrong *subject*; it doesn't catch answers with the wrong *content*.

**Answer correctness** compares the answer with the golden reference, exactly as Tuesday's `correctness.py` did. It's the end-to-end result the shopper experiences, and in RAG it's the metric that ties the two halves together. The last column of `l08_rag_metrics.py` is a simplified correctness check (expected facts after normalisation, plus the yes/no polarity check): **9 of 11** answerable RAG replies pass, and the two failures are the two retrieval misses.

Put together, the four numbers tell a coherent story for the RAG version:

- **Recall 0.82**: two relevant rules not found.
- **Faithfulness to context 1.00 on answered items**: the generator stayed within its context.
- **Relevancy**: no off-topic answers.
- **Correctness 9/11**: the two retrieval misses became two wrong answers.

Conclusion: fix the retriever. No single metric would have said that on its own.

### 11. Reference-based and reference-free metrics

Metrics differ in what they need:

- **Reference-based** metrics need labelled data: context recall needs relevance labels (`expected_refs`), and answer correctness needs reference answers. They can run only on the golden dataset.
- **Reference-free** metrics need only the question, the retrieved context and the answer: faithfulness to context and answer relevancy. They can run on **any** question, including real users' questions where no reference exists.

That difference matters for how a RAG system is watched over time. Reference-based metrics run in your test suite and pipeline against the golden set. Reference-free metrics can also be computed on samples of live traffic, to see whether faithfulness drops after a change, even for questions you never anticipated. Monitoring production AI systems is a Week 11 topic (**Production LLM Monitoring**); for now, note that the choice of metric decides where it can run.

### 12. LLM-based or deterministic?

Every metric in this lesson can be computed two ways:

- **Deterministically**, as here: chunk IDs for retrieval metrics, word matching for faithfulness. Cheap, fast, repeatable and transparent, but limited to what IDs and words can capture.
- **With a model**, as most frameworks do by default: an LLM decides whether each chunk is relevant to the question (so no relevance labels are needed) or whether each claim is supported (handling paraphrases and compound sentences). More flexible, but slower, costlier, variable and in need of calibration, exactly like Tuesday's **LLM-as-Judge**.

A sensible approach for a team with good golden data: use ID-based retrieval metrics wherever chunk IDs exist (they're exact), and model-based faithfulness and relevancy where wording varies, calibrated against human labels on a sample. The next three lessons show how Promptfoo, DeepEval and Ragas offer both kinds.

### 13. Common mistakes and how to spot them

- **One end-to-end score only.** Symptom: "accuracy dropped" with no idea whether retrieval or generation changed. Fix: report retrieval and generation metrics separately.
- **Reading precision without k.** Symptom: worry about "precision 0.50" when k=2 and one chunk is relevant. Fix: interpret precision alongside k and recall.
- **Confusing context faithfulness with correctness.** Symptom: G-06's faithful but wrong answer counted as good. Fix: pair faithfulness with recall and correctness.
- **Letting refusals distort averages.** Symptom: a faithfulness average pulled down by false refusals. Fix: report refusals separately; treat them as recall or generation issues.
- **Choosing k by guesswork.** Symptom: "we use k=10 to be safe". Fix: sweep k and weigh recall against cost and noise.
- **Only averages.** Symptom: "mean recall 0.82" without the two items that failed. Fix: keep per-item tables and list items below threshold.
- **Using relevancy as a correctness check.** Symptom: wrong answers on the right subject score well. Fix: relevancy catches off-topic answers only; check content with recall, faithfulness and correctness.
- **Running reference-based metrics where there's no reference.** Symptom: "context recall" reported for live traffic. Fix: use reference-free metrics outside the golden set.

## Practice Exercises

**Exercise 1: Metrics by hand (easy).** For each retrieved list and relevant set, compute context recall, ranked context precision and ID-based precision by hand: (a) `['S-08', 'S-07']`, relevant {S-08}; (b) `['S-01', 'S-03', 'S-02']`, relevant {S-02, S-03}; (c) `['H-01']`, relevant {S-02}. Check your answers with `context_precision` and `context_recall` (`from rag_metrics import context_precision, context_recall`).

*Hint: in (b), the relevant chunks are at ranks 2 and 3.*

**Exercise 2: Diagnose with the grid (easy).** For each row, use the grid in Section 7 to name the likely failure: (a) recall 1.00, faithful 0.50, answer wrong; (b) recall 1.00, refused; (c) recall 0.00, faithful 0.00. Write one sentence on what you'd check next for each.

**Exercise 3: Add MRR (medium).** **Mean reciprocal rank (MRR)** averages, over questions, 1 ÷ (rank of the first relevant chunk), or 0 if none was retrieved. Copy `k_sweep_extra.py` to `l08_mrr.py` (leave the starter's `rag_metrics.py` unchanged), write an `mrr(retrieved, relevant)` function in the copy, compute mean MRR for k = 1, 2, 3 and 5, and explain in two sentences what MRR shows that recall doesn't.

**Exercise 4: Model-based relevance labels (medium, AI tool).**

1. **Prompt:** For G-05, G-06 and G-09, paste the question and its retrieved chunks into your AI tool:

   ```text
   For each chunk below, say RELEVANT or NOT RELEVANT to answering the question,
   with a one-sentence reason. Reply as JSON: {"labels": [{"id": "...", "label": "...", "reason": "..."}]}
   ```
2. **Review:** Validate the JSON shape, then compare each label with the golden `expected_refs`.
3. **Run:** Compute context precision from the AI's labels instead of the golden labels, using `context_precision` with the AI's relevant set.
4. **Record:** Note where the AI disagreed with the golden labels (H-02 for G-05 is a likely candidate), and decide who's right.

**Exercise 5: Metrics plan for Project 3 (harder).** For Project 3's stretch goal SG-3, split the expense policy (P-01 to P-10) into sections, write a keyword retriever for them by adapting `rag.py`, label the relevant sections for your golden questions and compute context recall and precision for k = 1, 2 and 3. Recommend a k with reasons, and list which metrics from this lesson could run on live traffic without a reference.

## Knowledge Check

**1. Why do RAG systems need separate retrieval and generation metrics?**

<details><summary>Answer</summary>

Because either half can fail on its own. An end-to-end score can't tell whether a wrong answer came from missing context or from the model misusing good context, so it can't direct the fix.
</details>

**2. Calculate ranked context precision for `['H-02', 'S-04']` with S-04 relevant.**

<details><summary>Answer</summary>

Rank 1 isn't relevant; rank 2 is, with precision@2 = 1/2 = 0.5. Averaged over one relevant rank: 0.50.
</details>

**3. Why can ID-based precision never exceed 0.50 for G-03 at k=2?**

<details><summary>Answer</summary>

G-03 has one relevant chunk and two are retrieved, so at best one of two retrieved chunks is relevant: 1 ÷ 2 = 0.50. It's a property of k, not a defect.
</details>

**4. G-06's RAG answer has faithfulness 1.00 to its context, yet it's wrong. Explain.**

<details><summary>Answer</summary>

It's supported by the retrieved chunks (H-02 mentions original packaging), but S-05, which requires items to be unused, was never retrieved. The generator was faithful to incomplete context; the failure is in retrieval (recall 0.00).
</details>

**5. What does the row "recall high, faithful low" indicate?**

<details><summary>Answer</summary>

A generation failure: the relevant chunks were retrieved, but the model added claims they don't support, a hallucination.
</details>

**6. What did `k_sweep_extra.py` show about increasing k from 2 to 3, and about G-06?**

<details><summary>Answer</summary>

From k=2 to k=3, recall didn't improve but chunks per question rose, adding cost and noise. G-06 was never fixed even at k=5, because no other chunk shares words with its question: vocabulary mismatch isn't solved by a bigger k.
</details>

**7. Which metrics can run on live user questions with no reference answer?**

<details><summary>Answer</summary>

Reference-free ones: faithfulness to the retrieved context and answer relevancy. Context recall and correctness need relevance labels or reference answers.
</details>

**8. Why wouldn't answer relevancy have flagged G-06's RAG answer?**

<details><summary>Answer</summary>

Because the answer is on the right subject (returning worn shoes); it just has the wrong content. Relevancy catches answers about the wrong subject, not wrong facts. Recall and correctness are the metrics that expose G-06.
</details>

## Glossary

- **Retrieval metrics:** measures of whether the right chunks were retrieved and ranked well.
- **Generation metrics:** measures of the answer given its context.
- **Context recall:** relevant chunks retrieved ÷ relevant chunks in total.
- **Context precision (ranked):** the average of precision@k over the ranks that hold a relevant chunk.
- **Precision@k:** relevant chunks in the top k ÷ k.
- **Average precision:** the ranked precision measure used in search evaluation.
- **ID-based context precision:** retrieved chunks that are relevant ÷ chunks retrieved, ignoring order.
- **Faithfulness to context:** the share of an answer's claims supported by the retrieved chunks.
- **Diagnostic grid:** a combination of recall, faithfulness and correctness that points to the failing half.
- **k:** the number of chunks the retriever returns.
- **k sweep:** measuring metrics across several values of k to choose one.
- **Reference-based metric:** a metric that needs labels or reference answers.
- **Reference-free metric:** a metric that needs only the question, context and answer.
- **Answer relevancy:** whether an answer addresses the question; reference-free, often computed with a model.
- **End-to-end correctness:** agreement of the final answer with the golden reference, the result the user experiences.
- **Mean reciprocal rank (MRR):** the average of 1 ÷ the rank of the first relevant chunk.

## Summary

- RAG needs separate metrics for **retrieval** (context recall, context precision) and **generation** (faithfulness to context, answer relevancy, correctness).
- **Context recall** = relevant retrieved ÷ relevant total; **ranked precision** averages precision@k over relevant ranks; **ID-based precision** ignores order and is capped by k.
- In RAG, faithfulness is measured against the **retrieved context**: G-06 was faithful (1.00) and wrong, because its relevant rule was never retrieved.
- `l08_rag_metrics.py` gave mean recall **0.82** and mean ranked precision **0.73**; its rows locate both failures in retrieval. Report refusals separately from faithfulness.
- `k_sweep_extra.py` showed k=2 as a sensible default and that no k fixes G-06's vocabulary mismatch.
- Reference-based metrics run on the golden set; reference-free metrics can also run on live traffic. Use deterministic metrics where IDs exist and calibrated model-based metrics where wording varies.

## Additional Resources

- [Ragas: Context Precision](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/context_precision/): the ranked context precision formula, and LLM-based, non-LLM and ID-based variants.
- [Ragas: Faithfulness](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/faithfulness/): faithfulness measured as the share of claims supported by the retrieved context.
- [DeepEval: Faithfulness](https://deepeval.com/docs/metrics-faithfulness): another framework's definition of faithfulness against retrieval context, with its parameters and threshold.
