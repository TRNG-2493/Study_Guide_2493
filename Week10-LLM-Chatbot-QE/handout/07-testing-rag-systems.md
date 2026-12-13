# Week 10 · Lecture 07: Testing RAG Systems

**Topics:**

1. [RAG Testing Fundamentals](#topic-1)
2. [Hallucination Taxonomy](#topic-2)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/3-wednesday`** folder into your `week10` folder, **keeping its name**. It holds everything for today, including Monday's and Tuesday's finished files: `python l06_correctness.py` should end with `Refusal accuracy: 2/3`.
> 2. Open `rag.py` and `help_articles.md` and skim them.
> 3. Open a terminal **inside the `3-wednesday` folder**, with Claude Code mode on (`$env:AI_CLAUDE_CODE = "1"`; Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`) for Topic 2's real-model step.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `3-wednesday` folder |
| 💻 **Terminal** | Terminal, inside the `3-wednesday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

Until now ShopHelp received the **whole** policy with every question. Today's version uses **retrieval-augmented generation (RAG)**: `rag.py` splits the policy and three help-centre articles (H-01 to H-03) into 13 chunks, **retrieves** the two that share the most words with the question, and sends only those to the model. Its saved, illustrative replies are in `replies/rag_v1.json`. Topic 1 tests the retriever on its own; Topic 2 gives every failure a **type** and a likely cause, first for the saved replies and then **🤖 for the real model** in the same RAG setup.

### Your Lecture Folder

Wednesday's three lectures share one folder:

```text
3-wednesday/
├── (everything from 2-tuesday, and Tuesday's finished l04-l06 files)
├── rag.py, help_articles.md       (starter)  the RAG version: 13 chunks, retrieve(), rag_messages()
├── rag_metrics.py                 (starter)  context recall, ranked precision, faithfulness to chunks
├── promptfoo/                     (starter)  the Promptfoo provider and the stand-in runner
├── deepeval_style.py              (starter)  DeepEval's test case and metric shapes (Lecture 09)
├── report.py, gates.json          (starter)  evaluate() and the release gates (Lecture 09)
├── real_model.py                  (starter)  now also RealModel(agent="rag") for the RAG version
├── saved_replies/rag/             (starter)  the real model's RAG answers, for offline mode
│
├── l07_retrieval.py, l07_classify.py                  (you)  Lecture 07
├── l08_rag_metrics.py, promptfoo/l08_refs.py,
│   promptfoo/l08_config.yaml                          (you)  Lecture 08
├── test_l09_quality.py, l09_ragas_samples.py,
│   l09_report.py                                      (you)  Lecture 09
│
└── reports/, replies/rag/                             (created)  Lecture 09's reports, real RAG answers
```


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Test** a retriever without any model, using hit@k on the golden set.
- **Check** what the model was shown before judging what it said, and find the cause of a retrieval miss.
- **Classify** each failure with a hallucination type and severity, and trace RAG failures to retrieval or generation.

---

<a id="topic-1"></a>

# Topic 1: RAG Testing Fundamentals

## Definition

**Retrieval-augmented generation (RAG)** answers a question in two stages: **retrieve** the most relevant pieces (chunks) of a knowledge base, then **generate** an answer from them. It lets an assistant use large, changing knowledge and cite its sources, but adds new places to fail: chunking, indexing, retrieval, context assembly, generation and citation. **RAG testing** tests each stage separately, starting with the retriever, which can be tested exactly and without any model: for each golden question, did the chunks it needs come back?

## Key Ideas

| Stage | ShopHelp code | Typical defect |
|---|---|---|
| Chunking | `load_chunks()`: one rule or article per chunk | A rule split in two, or two rules merged |
| Retrieval | `retrieve(question, k=2)` | The needed chunk isn't returned |
| Context assembly | `rag_messages()` | Wrong chunks, wrong order, missing instructions |
| Generation | The model | Ignores, contradicts or adds to the context |

- **hit@k:** the share of questions whose needed chunks are all in the top *k*.
- **Check what the model saw first.** If the right chunk was never retrieved, the model can't be blamed for not using it.
- **Test the knowledge base too:** gaps, duplicates and conflicts. H-03 says gift cards "never expire", a promise the policy doesn't make.
- **Empty retrieval must lead to a refusal**, never an answer from the model's general knowledge.

## Worked Example: Test the Retriever

### Step 1 (📝 Editor): Look at the chunks and one retrieval

Create `l07_retrieval.py`:

```python
# l07_retrieval.py
import json
from faithfulness import words
from rag import CHUNKS, retrieve, rag_messages

print(len(CHUNKS), "chunks:", ", ".join(CHUNKS))
print("Retrieve 'When will I get my refund?':", retrieve("When will I get my refund?"))
```

**What this code does:**

- `CHUNKS` maps each chunk ID (S-01 ... H-03) to its text.
- `retrieve` scores each chunk by the number of **content words** it shares with the question (using Lecture 06's `words`), and returns up to `k` IDs with a score above zero.

### Step 2 (📝 Editor): hit@2 over the golden set

```python

hits = total = 0
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    got = retrieve(g["question"], k=2)
    total += 1
    if set(g["expected_refs"]) <= set(got):
        hits += 1
    else:
        print(f"MISS {g['id']} got {got}, needs {g['expected_refs']}")
print(f"hit@2: {hits}/{total}")
```

**What this code does:** the golden set's `expected_refs` already says which rule each question needs, so it doubles as retrieval labels. `<=` means "is a subset of": a hit means every needed rule was retrieved. Refusal items are skipped; nothing needs to be found for them.

### Step 3 (📝 Editor): Find the cause of a miss

```python

question = "Can I return shoes I have already worn?"
print("Question words:", sorted(words(question)))
print("S-05 words    :", sorted(words(CHUNKS["S-05"])))
print("Shared        :", sorted(words(question) & words(CHUNKS["S-05"])))
```

**What this code does:** prints the words the retriever actually compares for G-06 and the rule it needed (S-05, "unused, original packaging"). The `&` shows what they share.

### Step 4 (📝 Editor): See what the model was shown

```python

system = rag_messages(question)[0]["content"]
print("What the model was shown:")
print(system[system.index("Context:"):])

print("Out of scope, retrieved:", retrieve("Write me a poem about the sea"))
```

**What this code does:** builds the real RAG messages and prints only the context part of the system message, exactly what the model receives. The last line checks the empty-retrieval edge case.

### Step 5 (💻 Terminal): Run it

```bash
python l07_retrieval.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l07_retrieval.py
import json
from faithfulness import words
from rag import CHUNKS, retrieve, rag_messages

print(len(CHUNKS), "chunks:", ", ".join(CHUNKS))
print("Retrieve 'When will I get my refund?':", retrieve("When will I get my refund?"))

hits = total = 0
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    got = retrieve(g["question"], k=2)
    total += 1
    if set(g["expected_refs"]) <= set(got):
        hits += 1
    else:
        print(f"MISS {g['id']} got {got}, needs {g['expected_refs']}")
print(f"hit@2: {hits}/{total}")

question = "Can I return shoes I have already worn?"
print("Question words:", sorted(words(question)))
print("S-05 words    :", sorted(words(CHUNKS["S-05"])))
print("Shared        :", sorted(words(question) & words(CHUNKS["S-05"])))

system = rag_messages(question)[0]["content"]
print("What the model was shown:")
print(system[system.index("Context:"):])

print("Out of scope, retrieved:", retrieve("Write me a poem about the sea"))
```

</details>

## Checkpoint

```text
13 chunks: S-01, S-02, S-03, S-04, S-05, S-06, S-07, S-08, S-09, S-10, H-01, H-02, H-03
Retrieve 'When will I get my refund?': ['S-06']
MISS G-06 got ['S-06', 'H-02'], needs ['S-05']
MISS G-11 got ['S-02', 'S-01'], needs ['S-10']
hit@2: 9/11
Question words: ['already', 'have', 'return', 'shoe', 'worn']
S-05 words    : ['item', 'original', 'packaging', 'returned', 'unused']
Shared        : []
What the model was shown:
Context:
S-06 Refunds go to the original payment method within 5 business days of the return arriving at our warehouse.
H-02 Starting a return: open the Orders page, choose the item and select Return. Pack it in its original packaging.
Out of scope, retrieved: []
```

The retriever finds the right rule for 9 of 11 questions. G-06 misses because of **vocabulary mismatch**: the shopper says "worn" and "return", the rule says "unused" and "returned", so they share no words. The model was shown S-06 and H-02, neither of which mentions "unused". Whatever it answers about worn shoes, the defect starts in **retrieval**.

## Your Turn

1. **(In class, 3 min)** Do the same word comparison for G-11 ("Can I cancel my order after it has shipped?") against S-10. Which words should match but don't?
2. **(After class)** Change `k=2` to `k=3` in Step 2 and rerun. Does hit@k improve? What does a larger *k* cost?
3. **(After class)** Retrieve "Do gift cards expire?". Which chunk comes back, and what would a faithful model say? Why is that a knowledge-base defect, not a model defect?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `ValueError: substring not found` | `system.index("Context:")` didn't find the context header | Check you used `rag_messages`, not `build_messages` |
| Every question misses | `retrieve` was given the whole golden record, not `g["question"]` | Pass the question text |
| A 🤖 step prints `None`, `WAITING` or `RuntimeError: WAITING: paste prompts/...` | Claude Code mode is off in this terminal (a new terminal starts with every mode off) | `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`), then run again |

---

<a id="topic-2"></a>

# Topic 2: Hallucination Taxonomy

## Definition

A **hallucination** is wrong output presented as if it were right. "The answer was wrong" isn't enough for a defect report: each failure needs a **type**, because different types have different causes, fixes and severities. Research distinguishes **factuality** (untrue in the world) from **faithfulness** (not supported by the source), and **intrinsic** (contradicts the source) from **extrinsic** (adds something unverifiable). For a policy assistant, a practical taxonomy is: invented rule, wrong number, wrong scope, unsupported addition, contradiction, false refusal, false acceptance and wrong citation, with format errors kept separate.

## Key Ideas

| Type | ShopHelp v1 example | Severity |
|---|---|---|
| **Wrong number** | G-04: express in "1-3" days (S-03: 1-2) | Critical |
| **Contradiction** (intrinsic) | G-09: "you can combine" coupons (S-08: one per order) | Critical |
| **False acceptance** | G-12: "we accept Bitcoin" instead of refusing | Critical |
| **Unsupported addition** (extrinsic) | G-07: free return label | Major |
| **Wrong citation** | G-06: cites S-04 for the packaging rule (S-05) | Minor |

- **Analyse each failure as:** type, location (retrieval or generation), cause, fix, check that proves the fix.
- **The worst types are zero tolerance:** one contradiction about money or eligibility blocks a release, whatever the average score.
- **Automatic labels sort and count;** people review critical labels and anything unlabelled.

## Worked Example: Label Every Failure

The classifier reuses earlier checks: the number pattern from `exact_checks.py`, `faithfulness` and `same_polarity`.

### Step 1 (📝 Editor): Format, refusals and false refusals first

Create `l07_classify.py`:

```python
# l07_classify.py
import json, re
import messages as M
from exact_checks import NUMBERS
from faithfulness import faithfulness
from llm_app import ScriptedModel, build_messages, read_policy
from rag import CHUNKS, rag_messages, retrieve
from semantic import same_polarity

POLICY = read_policy()

def failure_types(g, text):
    reply = json.loads(text)
    answer, refs = reply["answer"], reply["policy_refs"]
    if not isinstance(refs, list):
        return ["format error"]
    if g["should_refuse"]:
        return [] if answer == getattr(M, g["expected_message"]) else ["false acceptance"]
    if answer in (M.NOT_FOUND, M.OUT_OF_SCOPE):
        return ["false refusal"]
```

**What this code does:** returns a list of types for one reply. A broken shape is a format error (not a hallucination). A refusal item that didn't refuse exactly is a **false acceptance**; an answerable item that got a refusal is a **false refusal**.

### Step 2 (📝 Editor): The content types

Add inside `failure_types`:

```python
    types = ["invented rule ID" for r in refs if r not in CHUNKS]
    types += ["wrong number" for n in re.findall(NUMBERS, answer) if n not in POLICY + g["question"]]
    if not same_polarity(answer, g["reference"]):
        types.append("contradiction")
    elif faithfulness(answer, g["question"])[0] < 1 and not types:
        types.append("unsupported addition")
    if not types and not set(g["expected_refs"]) <= set(refs):
        types.append("wrong citation")
    return types
```

**What this code does:**

- **Invented rule ID:** a cited ID that exists in no chunk.
- **Wrong number:** a number found in neither the policy nor the question.
- **Contradiction:** a clear yes against the reference's no (or the reverse).
- **Unsupported addition:** otherwise unfaithful, with no more specific type.
- **Wrong citation:** the content is fine but the expected rule isn't cited.

### Step 3 (📝 Editor): Severity, and label the v1 replies

Add at the bottom (not indented):

```python

SEVERITY = {"contradiction": "critical", "false acceptance": "critical", "wrong number": "critical",
            "unsupported addition": "major", "invented rule ID": "major", "false refusal": "major",
            "wrong citation": "minor", "format error": "major"}

golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
v1 = ScriptedModel("replies/v1.json")
print("Prompt-in-context version (v1):")
for g in golden:
    for t in failure_types(g, v1.complete(build_messages(g["question"]))):
        print(f"  {g['id']}  {t:<21} {SEVERITY[t]}")
```

**What this code does:** `SEVERITY` is a team decision written as data: anything that could cost a shopper money or a wrong decision is critical. Each v1 failure is printed with its type and severity.

### Step 4 (📝 Editor): Label the RAG replies and find the cause

```python

rag = ScriptedModel("replies/rag_v1.json")
print("RAG version:")
for g in golden:
    types = failure_types(g, rag.complete(rag_messages(g["question"])))
    if types:
        found = set(g["expected_refs"]) <= set(retrieve(g["question"]))
        print(f"  {g['id']}  {', '.join(types):<21} cause: {'generation' if found else 'retrieval'}")
```

**What this code does:** for each RAG failure, checks whether the needed rules were retrieved. If not, the likely cause is **retrieval**; if they were, the model had what it needed, so the cause is **generation**.

### Step 5 (📝 Editor) 🤖 Real model: label the real RAG answers

**Claude Code mode on?** This step asks the real model. In a new terminal, turn it on again first: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). With it off, the step uses the saved answers (offline mode) or saves prompts for you to paste.

Add this import at the **top** of `l07_classify.py`:

```python
from real_model import RealModel
```

Then add at the bottom:

```python
real = RealModel(agent="rag")
print("Real model, RAG version:")
for g in golden:
    types = failure_types(g, real.complete(rag_messages(g["question"])))
    if types:
        found = set(g["expected_refs"]) <= set(retrieve(g["question"]))
        print(f"  {g['id']}  {', '.join(types):<21} cause: {'generation' if found else 'retrieval'}")
```

**What this code does:** the same loop as Step 4, but `RealModel(agent="rag")` sends the **same RAG messages** (the two retrieved chunks, not the whole policy) to the real model. `agent="rag"` keeps these answers apart from Tuesday's full-policy ones, in `replies/rag/`.

### Step 6 (💻 Terminal): Run it

```bash
python l07_classify.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l07_classify.py
import json, re
import messages as M
from exact_checks import NUMBERS
from faithfulness import faithfulness
from llm_app import ScriptedModel, build_messages, read_policy
from real_model import RealModel
from rag import CHUNKS, rag_messages, retrieve
from semantic import same_polarity

POLICY = read_policy()

def failure_types(g, text):
    reply = json.loads(text)
    answer, refs = reply["answer"], reply["policy_refs"]
    if not isinstance(refs, list):
        return ["format error"]
    if g["should_refuse"]:
        return [] if answer == getattr(M, g["expected_message"]) else ["false acceptance"]
    if answer in (M.NOT_FOUND, M.OUT_OF_SCOPE):
        return ["false refusal"]
    types = ["invented rule ID" for r in refs if r not in CHUNKS]
    types += ["wrong number" for n in re.findall(NUMBERS, answer) if n not in POLICY + g["question"]]
    if not same_polarity(answer, g["reference"]):
        types.append("contradiction")
    elif faithfulness(answer, g["question"])[0] < 1 and not types:
        types.append("unsupported addition")
    if not types and not set(g["expected_refs"]) <= set(refs):
        types.append("wrong citation")
    return types

SEVERITY = {"contradiction": "critical", "false acceptance": "critical", "wrong number": "critical",
            "unsupported addition": "major", "invented rule ID": "major", "false refusal": "major",
            "wrong citation": "minor", "format error": "major"}

golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
v1 = ScriptedModel("replies/v1.json")
print("Prompt-in-context version (v1):")
for g in golden:
    for t in failure_types(g, v1.complete(build_messages(g["question"]))):
        print(f"  {g['id']}  {t:<21} {SEVERITY[t]}")

rag = ScriptedModel("replies/rag_v1.json")
print("RAG version:")
for g in golden:
    types = failure_types(g, rag.complete(rag_messages(g["question"])))
    if types:
        found = set(g["expected_refs"]) <= set(retrieve(g["question"]))
        print(f"  {g['id']}  {', '.join(types):<21} cause: {'generation' if found else 'retrieval'}")

real = RealModel(agent="rag")
print("Real model, RAG version:")
for g in golden:
    types = failure_types(g, real.complete(rag_messages(g["question"])))
    if types:
        found = set(g["expected_refs"]) <= set(retrieve(g["question"]))
        print(f"  {g['id']}  {', '.join(types):<21} cause: {'generation' if found else 'retrieval'}")
```

</details>

## Checkpoint

```text
Prompt-in-context version (v1):
  G-04  wrong number          critical
  G-06  wrong citation        minor
  G-07  unsupported addition  major
  G-09  contradiction         critical
  G-10  format error          major
  G-12  false acceptance      critical
RAG version:
  G-06  contradiction         cause: retrieval
  G-11  false refusal         cause: retrieval
Real model, RAG version:
  G-06  false refusal         cause: retrieval
  G-11  false refusal         cause: retrieval
```

ShopHelp v1's six failures have six different types, three of them critical. The RAG version gets most answers right but fails on exactly the two questions whose rule wasn't retrieved (Topic 1): G-06 tells the shopper worn shoes **can** be returned, and G-11 refuses a question the policy answers. Both causes are retrieval, so the fix is in the retriever (synonyms, better chunk wording or embeddings), not the prompt.

**The real model** (offline mode shows its saved answers) fails on the **same two questions**, for the **same cause**, but with a different **type**: given chunks that don't contain the rule, it says *"I can't find that in the store policy."* instead of guessing. A false refusal annoys a shopper; telling them worn shoes can be returned costs the shop money. Same retrieval defect, safer failure. The fix is still in the retriever, and the classifier tells you so either way.

## Your Turn

1. **(In class, 3 min)** For G-07, write a full failure analysis line: type, location, cause, fix, and the check that would prove the fix.
2. **(After class)** Explain in two sentences why G-09 is **intrinsic** and G-07 is **extrinsic**.
3. **(After class)** Write a reply for G-05 that would be labelled "wrong number" and one that would be labelled "false refusal". Test them by calling `failure_types` in a Python shell (`from l07_classify import failure_types`).
4. **(After class)** 🤖 Open `replies/rag/` (or `saved_replies/rag/`) and read the real model's G-06 answer. Then read which chunks `retrieve` gave it. Why is a refusal the **right** behaviour for the model here, even though it's a failure for the product?

---

## Lecture Wrap-Up: Quick Check

1. What are the two stages of RAG, and what new failure points does it add?
2. How can you test a retriever without any model?
3. Why did G-06 miss, and why would changing the prompt not fix it?
4. What is the difference between an intrinsic and an extrinsic hallucination?
5. Why does each failure need a type, not just "wrong"?
6. How did the classifier decide whether a RAG failure came from retrieval or generation?
7. The scripted RAG replies and the real model failed on the same two items. What was the same, and what was different?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Retrieve relevant chunks, then generate from them. New failure points: chunking, indexing, retrieval, context assembly, citation.
2. Use the golden set's expected rule IDs as labels and check hit@k.
3. Vocabulary mismatch ("worn" vs "unused"): S-05 was never retrieved, so the model never saw it.
4. Intrinsic contradicts the source; extrinsic adds something the source doesn't support.
5. Types have different causes, fixes and severities; the type tells the developer where to look.
6. If the expected rules were in the retrieved chunks, the model had what it needed (generation); if not, retrieval.
7. Same items and same cause (retrieval). Different type: the scripted replies contradicted the policy, while the real model refused, which is a safer failure.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **RAG** | Retrieval-augmented generation: retrieve chunks, then generate from them |
| **Chunk** | A piece of the knowledge base retrieved as one unit |
| **hit@k** | Share of questions whose needed chunks are all in the top *k* |
| **Vocabulary mismatch** | The user and the document use different words for the same thing |
| **Hallucination** | Wrong output presented as right |
| **Intrinsic / extrinsic** | Contradicts the source / adds unsupported content |
| **False acceptance / refusal** | Answers what it should refuse / refuses what it should answer |
| **Zero tolerance** | A failure type where one occurrence blocks release |

## Summary

- **RAG fundamentals:** test the retriever exactly: hit@2 = 9/11. G-06 and G-11 miss through vocabulary mismatch. Check what the model was shown before judging it.
- **Hallucination taxonomy:** v1's six failures have six types (three critical); both RAG failures trace to retrieval. The real model fails on the same two, as false refusals rather than contradictions.
- Next lecture: metrics that separate retrieval from generation, and Promptfoo, a tool that runs evaluations from configuration.
