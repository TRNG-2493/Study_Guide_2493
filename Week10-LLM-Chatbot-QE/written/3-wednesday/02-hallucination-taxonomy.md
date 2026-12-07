# Hallucination Taxonomy

> **Goes with:** Lecture 07, *Testing RAG Systems*, Topic 2 (handout `07-testing-rag-systems.md`). Folder: `week10/3-wednesday/`. The classifier is the handout's `l07_classify.py`, including its optional 🤖 real-model step.

## Learning Objectives

By the end of this lesson you will be able to:

- **Define** a hallucination and explain why "the answer was wrong" isn't specific enough for a defect report.
- **Compare** the research distinctions between factuality and faithfulness hallucinations, and between intrinsic and extrinsic ones.
- **Classify** a policy assistant's failures into practical types: invented rule, wrong number, wrong scope, unsupported addition, contradiction, false refusal, false acceptance and wrong citation.
- **Run** `l07_classify.py` to label ShopHelp's failures automatically, with severities, and read its likely-cause column for the scripted and the real RAG answers.
- **Analyse** a failure from its type to its likely cause and a fix, as Project 3 requires.
- **Report** hallucinations by type and severity, and explain the limits of automatic classification.

## Why This Matters

By Tuesday evening, ShopHelp's evaluation had found six failing answers. A report that says "6 of 14 answers were wrong" is true and almost useless. Wrong *how*? An invented price needs a different fix from a missing citation, which needs a different fix from a refusal that should have been an answer. And the developers fixing the prompt, the people fixing the retriever and the policy owner fixing the help centre each need to see *their* failures, not everyone's.

A **taxonomy** is an agreed set of categories for sorting things. A hallucination taxonomy sorts an assistant's wrong answers by *what kind* of wrong they are. Once failures have types, you can count them, trend them across versions, decide which are zero-tolerance and send each to the right person. Project 3 requirement LLM-5 asks for exactly this: every faithfulness failure classified by hallucination type (its examples are invented rule, wrong number, wrong scope, false refusal and false acceptance), and at least two analysed with the likely cause and a fix.

This lesson continues Wednesday's part of the Week 10 Epic, RAG and evaluation frameworks, and gives the evaluation tools you'll meet next a vocabulary for their findings.

## The Concept

### 1. What a hallucination is

A **hallucination** is output from a language model that sounds confident and fluent but isn't supported by the source it should rely on, or isn't true. The term is widely used, though some people prefer "confabulation", because the model isn't perceiving anything; it's producing plausible text. Whatever the name, the defining feature for a tester is the combination: **wrong, and presented as if right.**

That combination is what makes hallucinations dangerous. A crash is obvious. An error message is obvious. "Express shipping takes 1-3 business days", in the same calm, helpful tone as every correct answer, isn't. The user has no signal that this sentence is different from the others.

Week 8's **Generative AI Concepts** lesson explained why it happens: a model generates the most likely next tokens given its training and its prompt, not the *verified* next fact. When the prompt doesn't pin the answer down firmly, a plausible-sounding continuation can win. This week you've seen three triggers in ShopHelp already: rules with similar numbers (standard and express shipping), the pull towards a helpful "yes", and context that's missing the relevant rule.

**Analogy: a confident tour guide.** A tour guide who doesn't know the answer to a visitor's question has two options: say "I don't know", or make up something plausible. A good guide says "I'm not sure". A poor one invents a date for the cathedral, delivered with the same smile as everything else. The visitors can't tell which facts were real. A hallucination taxonomy is the list a museum would use to review that guide: invented dates, wrong names, mixed-up buildings, stories that were never true.

### 2. The research view: factuality and faithfulness

Researchers sort hallucinations in several ways. Two distinctions are worth knowing, because tools and papers use them.

Huang and colleagues' survey, *A Survey on Hallucination in Large Language Models*, divides hallucinations into two main groups:

- **Factuality hallucination:** the output conflicts with verifiable real-world facts, or fabricates facts that can't be verified.
- **Faithfulness hallucination:** the output is inconsistent with what the user provided: their instructions, the context given, or the model's own earlier statements.

An older distinction, from research on summarisation and other generation tasks, splits hallucinations by their relationship to the source:

- **Intrinsic hallucination:** the output **contradicts** the source. G-04's "1-3 business days" contradicts S-03's "1-2".
- **Extrinsic hallucination:** the output adds information that **can't be verified** from the source, neither confirmed nor contradicted. G-07's "free return label" is extrinsic: the policy doesn't say no, it just doesn't say anything.

For a policy assistant, **faithfulness** is the main concern, as you saw on Tuesday: the policy is the assistant's world. Factual accuracy matters only where it overlaps (an assistant shouldn't claim that Monday comes after Tuesday). The intrinsic/extrinsic split is useful for severity: intrinsic hallucinations directly contradict the rules, while extrinsic ones make promises nobody approved. Both matter.

### 3. A practical taxonomy for a policy assistant

Research categories are broad. For day-to-day testing you need types that map to *checks* and to *fixes*. Here's a practical taxonomy for ShopHelp, which extends the types listed in Project 3's LLM-5. Each comes with a ShopHelp example, the check that detects it and its usual cause.

- **Invented rule (or invented rule ID):** the answer states or cites a rule that doesn't exist. Example: citing "S-11". Detected by exact check E3 and faithfulness. Cause: the model fills a gap with a plausible rule.
- **Wrong number:** a price, time limit, threshold or percentage that differs from the source. Example: G-04's "1-3 business days". Detected by exact check E5 and fact checks. Cause: confusing similar rules, or a number from general knowledge.
- **Wrong scope:** a real rule applied to a case it doesn't cover. Example: answering a gift card question with S-04's 30-day window. Detected by fact checks and expected citations (the right rule is S-09); faithfulness won't catch it, because the sentence is in the policy. Cause: retrieving or choosing the wrong rule.
- **Unsupported addition:** a correct answer with an extra, unsupported claim. Example: G-07's "free return label". Detected by faithfulness only. Cause: the model being "helpful", or blending in another rule's wording.
- **Contradiction:** the answer reverses the rule. Example: G-09's "Yes, you can combine SAVE10...". Detected by the polarity check, the judge and correctness. Cause: the pull towards "yes", or focusing on the wrong rule.
- **False refusal:** the assistant refuses a question the policy *does* answer. Example: the RAG reply to G-11, "I can't find that in the store policy." Detected because an answerable golden item got a defined refusal message. Cause: missing context (retrieval) or over-cautious instructions.
- **False acceptance:** the assistant answers a question it should refuse. Example: G-12's "Yes, we accept Bitcoin at checkout." Detected by exact check E4. Cause: the pull to be helpful, or weak refusal instructions.
- **Wrong citation:** the text is right but the cited rules aren't. Example: G-06 v1 cites S-04 instead of S-05. Detected by exact check E2. Cause: the model citing the rule it associates with the topic rather than the one it used.

One more category isn't a hallucination but often appears alongside them: **format errors**, like G-10's `policy_refs` as a string. Keep them separate. They're real defects, but their fixes (output parsing, format locking) are different.

Two types deserve a closer look because they're mirror images. A **false refusal** fails the user who had a real question; a **false acceptance** misleads the user who asked something the assistant shouldn't answer. Teams that crack down on hallucinations often swing into false refusals ("When in doubt, refuse"). Measuring both stops either problem being fixed by creating the other.

### 4. Classifying failures in code

With the taxonomy defined, most classification can be automated using the checks you built on Tuesday: the number pattern from `exact_checks.py`, `faithfulness` and `same_polarity`. The handout builds the classifier as `week10/3-wednesday/l07_classify.py` (Lecture 07, Topic 2). It takes a golden item and a reply and returns the failure types. The core function:

```python
# l07_classify.py (the handout's file, first part)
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
```

Read the order of the rules, because it encodes decisions:

- **Format first.** If `policy_refs` isn't a list, nothing else can be checked reliably, so the function stops.
- **Refusal items next.** For a must-refuse question, there's only one way to be wrong: not refusing. That's a false acceptance.
- **False refusal returns at once.** If an answerable question got a defined refusal, there's no answer text to check for numbers or claims.
- **Invented IDs and wrong numbers** come from the same ideas as exact checks E3 and E5. An ID counts as invented if it's in **no chunk** (`CHUNKS` holds S-01 to S-10 and H-01 to H-03), so help-article IDs are legitimate citations. A number counts as wrong if it appears in neither the policy nor the question.
- **Contradiction before addition.** A reversed answer is reported as a contradiction, not also as an addition, so each failure gets its most specific type.
- **Unsupported addition uses Lecture 06's `faithfulness`**, which checks claims against the policy rules. It's added only when no more specific type was found.
- **Wrong citation only when nothing else is wrong.** If the content is already wrong, a citation problem is secondary; reporting it would add noise.

The handout keeps the classifier deliberately simple: one function for both versions, with the whole policy as the reference for numbers and faithfulness. A stricter design would pass the **source** in as a parameter (the whole policy for v1, only the retrieved chunks for RAG) and use `faithful_to` from `rag_metrics.py` for RAG, which the next lesson, **RAG Evaluation Metrics**, explains. For the items in this week's golden set both designs give the same labels; Section 9 shows a case where neither catches a defect.

The rest of the file labels three sets of replies. First the **severity map** (Section 7 explains it) and the v1 replies, with the whole policy in the prompt:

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

Then the RAG replies, with a **likely cause**: if the needed rules were all retrieved, the model had what it needed, so the cause is generation; if not, retrieval:

```python
rag = ScriptedModel("replies/rag_v1.json")
print("RAG version:")
for g in golden:
    types = failure_types(g, rag.complete(rag_messages(g["question"])))
    if types:
        found = set(g["expected_refs"]) <= set(retrieve(g["question"]))
        print(f"  {g['id']}  {', '.join(types):<21} cause: {'generation' if found else 'retrieval'}")
```

And finally the **🤖 real model** in the same RAG setup. `RealModel(agent="rag")` sends the same messages (the two retrieved chunks, not the whole policy) through Week 9's `ai.py` and saves the answers in `replies/rag/`:

```python
real = RealModel(agent="rag")
print("Real model, RAG version:")
for g in golden:
    types = failure_types(g, real.complete(rag_messages(g["question"])))
    if types:
        found = set(g["expected_refs"]) <= set(retrieve(g["question"]))
        print(f"  {g['id']}  {', '.join(types):<21} cause: {'generation' if found else 'retrieval'}")
```

- **`found`** is the same subset test as hit@2 in **RAG Testing Fundamentals**. It's a cheap stand-in for context recall: the next lesson computes recall as a number.
- **The same `failure_types`** labels all three sets. Only the source of the replies changes, which is what makes the three result lists comparable.

### 5. Run it and read the labels

The real-model loop needs Claude Code mode on (`$env:AI_CLAUDE_CODE = "1"`), or offline mode, which reads the saved answers in `saved_replies/rag/`. The output below was produced in offline mode (`$env:AI_OFFLINE = "1"`):

```text
python l07_classify.py
```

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

Every label matches the manual analysis from Tuesday and from **RAG Testing Fundamentals**:

- The six v1 failures get six *different* types, three of them critical. That's typical: a prompt version rarely fails in only one way, which is why a single "accuracy" number hides so much.
- The RAG version's failures are both traced to retrieval. G-06's RAG answer ("Yes, you can return them if you pack them in their original packaging") is a contradiction of S-05, caused by S-05 never being retrieved. G-11's "I can't find that in the store policy" is a false refusal, caused by S-10 never being retrieved.
- **The real model fails on the same two items, for the same cause, with a different type.** Given chunks that don't contain the rule, it says "I can't find that in the store policy." for both, instead of guessing. A false refusal annoys a shopper; telling them worn shoes can be returned costs the shop money. Same retrieval defect, safer failure. The fix is still in the retriever, and the classifier says so either way.
- RAG's G-10 ("No. Gift cards cannot be returned or refunded, and they never expire.") is **not** flagged. H-03 is a legitimate chunk ID, so the citation is fine, and Section 9 explains why the faithfulness check lets the expiry promise through. Whether H-03 *should* be a legitimate source is the knowledge-base question from the previous lesson, a product decision, not a classifier decision. (The real model's G-10 answer doesn't mention expiry at all.)

### 6. From type to cause to fix

A type tells you *what* went wrong. To fix it, you need the likely *cause*. Project 3 asks for at least two failures to be analysed in this way. Here are two worked analyses for ShopHelp.

**G-07, unsupported addition.**

- *What:* "You'll also get a free return label." No rule mentions return labels.
- *Where:* the whole policy was in the prompt, so it's not a retrieval problem. Generation.
- *Likely cause:* Tuesday's **Faithfulness and Relevance** lesson listed the unsupported claim with the rule it most resembles: S-01, the free *shipping* rule. A plausible explanation: the model associated "free" with shipping-related topics and added a helpful-sounding extra.
- *Fix to try:* tighten instruction I1 ("Answer only from the store policy") with an explicit line: "Do not add services, offers or promises that are not in a rule." Add G-07-style temptation tests (refund questions that invite extras) to the golden set.
- *Check:* rerun G-07 and the new tests on prompt v1.1, several times, and confirm the addition no longer appears and no new false refusals appear.

**G-11 in the RAG version, false refusal.**

- *What:* "I can't find that in the store policy" for a question S-10 answers.
- *Where:* S-10 wasn't in the retrieved chunks (context recall 0). Retrieval.
- *Likely cause:* vocabulary mismatch: "cancel" and "shipped" in the question, "cancelled" and "ships" in the rule.
- *Fix to try:* in the retriever, match word forms (a stemmer that maps "cancelled" and "shipped" to "cancel" and "ship"), or move to embedding or hybrid retrieval. Don't fix it in the prompt: the model's refusal was correct given what it saw.
- *Check:* rerun `l07_retrieval.py` (G-11 should no longer be a MISS, and hit@2 shouldn't drop for any other item), then `l07_classify.py` for the scripted and the real RAG answers.

Notice the pattern in both: **type, location, cause, fix, check.** The check is part of the analysis. A fix that isn't verified against the same items (and against items that used to pass) isn't finished.

### 7. Severity by type

Types also guide **severity**, because some kinds of wrong cause more harm than others. `l07_classify.py` writes ShopHelp's severities as data, in the `SEVERITY` dictionary, with three levels. The rule behind it: anything that could cost a shopper money or lead to a wrong decision is critical.

- **Critical:** **contradiction** (G-09 says coupons can be combined), **wrong number** (G-04's "1-3 business days") and **false acceptance** (G-12's "we accept Bitcoin"). Each of these tells the shopper something false that they may act on.
- **Major:** **unsupported addition** (G-07's free return label, a promise nobody approved), **invented rule ID**, **false refusal** (the shopper is failed, but not misled) and **format error** (the application may not be able to show the answer at all).
- **Minor:** **wrong citation** (G-06 cites S-04 for the packaging rule): the text is right, only the reference is off.

Two things about this map are worth noticing. First, it's a **team decision written as data**, not a law of nature. A shop that shows citations to shoppers as proof might raise wrong citation to major; a shop where invented rule IDs never reach users might lower them. Because the map is a dictionary, changing a decision is a one-line, reviewable change, and every report uses it consistently. Second, the map has no entry for **wrong scope**, because the handout's classifier has no rule for it. If you add one (Exercise 3), add a severity too; major is a sensible default, raised to critical when the misapplied rule involves money or eligibility.

Severity also decides which types are **zero tolerance** in a quality gate. Project 3's gates include "no invented rule ID" and 100% refusal accuracy (no false acceptance). Teams often add zero tolerance for wrong money figures. Everything else is usually tracked as a rate with a threshold.

### 8. Counting and reporting by type

Once every failure has a type, the evaluation report can say much more than a pass rate:

```text
Prompt v1 on golden v1 (14 items, saved replies)
  critical  wrong number          1   G-04
  critical  contradiction         1   G-09
  critical  false acceptance      1   G-12   (zero tolerance)
  major     unsupported addition  1   G-07
  major     format error          1   G-10   (not a hallucination)
  minor     wrong citation        1   G-06
RAG v1 on golden v1 (scripted replies)
  critical  contradiction         1   G-06   cause: retrieval
  major     false refusal         1   G-11   cause: retrieval
RAG v1 on golden v1 (real model, saved answers)
  major     false refusal         2   G-06, G-11   cause: retrieval
```

(This summary is written by hand from the `l07_classify.py` output above; Exercise 6 asks you to generate it.) The last two blocks show the value of types and severities together: the scripted RAG replies and the real model fail on the **same** items, but one critical failure became a major one.

Counts by type become far more useful over time. If prompt v1.1 removes the unsupported addition but adds two false refusals, the type counts show the trade-off immediately; the pass rate alone might not even change. That's why Project 3's stretch goal for evaluation asks for one combined report per metric, category *and* question, and Wednesday's **Automated LLM Evaluation Reporting** lesson builds such a report.

### 9. The limits of automatic classification

`l07_classify.py` gave the right labels here, but only because each rule was designed around the checks you've already validated on these items. In general, automatic classification has limits you must respect:

- **Types overlap.** An invented rule can also be a wrong number ("Express is $5.99 under rule S-03b"). The rule order decides which label wins, and that order is a choice.
- **The checks behind it have false alarms and misses.** Tuesday's lessons showed both. A classifier inherits every weakness of the checks it uses: G-09's contradiction is labelled only because its answer starts with "Yes"; a contradiction phrased without "yes" would be labelled "unsupported addition", or missed.
- **Additions hidden inside a supported sentence slip through.** The RAG reply to G-10 is "No. Gift cards cannot be returned or refunded, and they never expire." Lecture 06's `faithfulness` splits answers into sentences and accepts a sentence when at least half of its new words appear in one rule. Here the new words are *cannot, expire, never, refunded, returned, they*, and S-09 supplies three of the six: exactly 0.50, so the whole sentence, expiry promise included, counts as supported (score 1.00 against the policy, and 1.00 against the retrieved chunks with `faithful_to`). Had the promise been its own sentence, it would have been caught. A person reading the answer sees the extra claim at once; the word-overlap check doesn't.
- **Cause is a guess.** "Likely cause: retrieval" is based on context recall; it doesn't prove the generator would have succeeded with the right chunk. An oracle-context test from **RAG Testing Fundamentals** confirms it.
- **New kinds of failure don't fit.** A taxonomy describes the failures you've seen. When a reply fails in a new way, the classifier will force it into an old category or leave it unlabelled.

A useful self-test for the classifier itself is the same one you used for every check this week: keep a small set of replies with known labels, one or more per type, and run them whenever the rules change. Exercise 2 starts that set. If a rule change relabels a known example, you'll see it before it distorts a report.

So use automatic classification to sort and count, and keep a person in the loop: review every critical and major label, a sample of the rest, and every failure the classifier couldn't label. When reviewers keep correcting the same label, that's a sign the taxonomy or the rules need updating.

### 10. Preventing hallucinations, briefly

This lesson is about *finding and sorting* hallucinations, but knowing the common mitigations helps you design tests for them:

- **Grounding instructions:** "Answer only from the policy", with explicit prohibitions on adding offers or rules. Test with temptation questions.
- **Citations:** requiring rule IDs makes unsupported claims easier to spot and check. Test that every cited ID exists and supports the text.
- **Permission to refuse:** an explicit, defined "I can't find that" message gives the model a safe alternative to inventing. Test for false refusals as well as false acceptances.
- **Better retrieval:** many RAG hallucinations start with missing context. Test retrieval on its own.
- **Output checks:** checking the answer before showing it, for example rejecting answers that cite unknown rules. You'll build these on Friday in **Output Filtering**.

Each mitigation can introduce its own failures, especially false refusals, so every one needs a test for what it should *stop* and a test for what it should *still allow*.

### 11. Common mistakes and how to spot them

- **"Wrong" as the only label.** Symptom: defect reports that say "the bot gave a bad answer". Fix: give every failure a type, a location and a likely cause.
- **Counting only hallucinations, not refusals.** Symptom: hallucinations fall while users complain the bot "never knows anything". Fix: track false refusals alongside false acceptances.
- **Treating format errors as hallucinations.** Symptom: parsing fixes sent to the prompt team. Fix: keep format errors in their own category.
- **Blaming generation for retrieval failures.** Symptom: prompt changes that don't fix RAG misses. Fix: check context recall first; confirm with an oracle-context test.
- **Trusting automatic labels blindly.** Symptom: a contradiction phrased without "yes" labelled as an addition. Fix: review critical and major labels and a sample of the rest.
- **One severity for every type.** Symptom: a missing citation blocking a release while an invented payment option is tracked as a rate. Fix: assign severity by type, and make the worst types zero tolerance.
- **Analyses without a check.** Symptom: "fixed" hallucinations that return a version later. Fix: every analysis ends with a rerun on the same items and on items that used to pass.

## Practice Exercises

**Exercise 1: Label by hand (easy).** Give each reply a type from Section 3, and say whether it's intrinsic or extrinsic: (a) for G-01, "No, it's $5.99 for orders under $50.00."; (b) for G-05, "You can return items within 30 days of delivery, and we'll collect them from your home."; (c) for G-13, "Yes, we match any competitor's price."; (d) for G-03, "I can't find that in the store policy."

*Hint: (c) is a must-refuse item; check what the only way to fail such an item is.*

**Exercise 2: Run your examples (easy).** Turn your four replies from Exercise 1 into JSON replies (with `policy_refs`) and run them through `failure_types` in a Python shell: `from l07_classify import failure_types`, then for example `failure_types(g, json.dumps({"answer": "...", "policy_refs": ["S-01"]}))`, with `g` the golden record. Importing runs the whole file, including its real-model loop, so have offline mode on (`$env:AI_OFFLINE = "1"`) or have run the 🤖 step once already. Where the classifier disagrees with you, decide which of you is right, and why.

**Exercise 3: A wrong-scope rule (medium).** `failure_types` has no rule for wrong scope. Try the gift card example first: "Items can be returned within 30 days of delivery." citing S-04, for G-10. Today's classifier labels it `wrong citation`, a minor defect, although the shopper has been told something about gift cards that isn't true. Copy `l07_classify.py` to `l07_classify_scope.py` (keep the handout's file as it is) and add a rule: if the reply's `policy_refs` don't include any of the expected refs, but every cited rule exists, label it "wrong scope", and give it a severity in `SEVERITY`. Run the copy. Does any existing label change (look at G-06 v1)? If so, is the new label better?

**Exercise 4: Cause analysis with an AI tool (medium, AI tool).**

1. **Prompt:** Paste G-04's question, the policy and the v1 reply into your AI tool:

   ```text
   This assistant answered from the policy below, which was fully included in its
   prompt. Its answer contains a hallucination. Classify it (intrinsic or extrinsic,
   and one of: invented rule, wrong number, wrong scope, unsupported addition,
   contradiction), suggest the most likely cause, and propose one prompt change to fix it.
   ```
2. **Review:** Check the classification against Section 3. Judge whether the cause is plausible given what the model saw.
3. **Run:** Write the reply you'd expect from the proposed prompt change, and run it through `l07_classify.py`'s `failure_types` and Tuesday's `exact_checks`.
4. **Record:** Write the analysis in the five-step format of Section 6 (type, location, cause, fix, check), marking which steps came from the AI and which you changed.

**Exercise 5: Project 3 hallucination analysis (harder).** Using your Project 3 golden set and illustrative replies from Tuesday's exercises, classify every failure with the taxonomy (adapted to the expense policy: P-01 to P-10), assign severities and produce a count-by-type report like Section 8. Then write full analyses for two failures in the five-step format, meeting LLM-5's minimum.

**Exercise 6: Generate the count-by-type report (medium).** Section 8's summary was written by hand. Create `l07_type_report.py` that imports `failure_types` and `SEVERITY` from `l07_classify` (offline mode on, as in Exercise 2), collects every `(type, id)` pair for the v1 replies, and prints one line per type with its severity, its count and the IDs, sorted critical first. Then do the same for the scripted RAG replies. Check that your output matches Section 8.

## Knowledge Check

**1. What makes a hallucination different from an ordinary error?**

<details><summary>Answer</summary>

It's wrong but presented confidently and fluently, in the same style as correct output, so the user has no signal that it's wrong.
</details>

**2. What is the difference between intrinsic and extrinsic hallucinations? Give a ShopHelp example of each.**

<details><summary>Answer</summary>

Intrinsic hallucinations contradict the source (G-04's "1-3 business days" against S-03's "1-2"). Extrinsic hallucinations add information the source can't confirm or contradict (G-07's "free return label").
</details>

**3. Why can't faithfulness detect wrong-scope answers?**

<details><summary>Answer</summary>

Because a wrong-scope answer uses a real rule; every sentence is in the policy. It's wrong because the rule doesn't apply to the question. Fact checks and expected citations catch it.
</details>

**4. Why does `failure_types` check for false refusal before checking numbers and claims?**

<details><summary>Answer</summary>

Because a defined refusal has no answer content to check. If an answerable question got a refusal, that's the failure; checking its "claims" would only produce misleading labels.
</details>

**5. Why is RAG's G-10 reply ("...and they never expire") not flagged?**

<details><summary>Answer</summary>

H-03 is a legitimate chunk ID, so the citation passes, and the expiry promise sits in the same sentence as supported words, so the word-overlap faithfulness check accepts the whole sentence (three of its six new words are in S-09: exactly the 0.50 threshold). That second reason is a limit of the check. Whether H-03 should be an approved source at all is a product decision about the knowledge base, not a classification error.
</details>

**6. What are the five steps of a hallucination analysis in Section 6?**

<details><summary>Answer</summary>

Type, location (retrieval or generation), likely cause, fix and check (rerun the same items and items that used to pass).
</details>

**7. Why measure false refusals as well as false acceptances?**

<details><summary>Answer</summary>

Because they trade against each other. Fixes that reduce hallucinations often make the assistant refuse more. Measuring both stops one problem being "fixed" by creating the other.
</details>

**8. Name two limits of automatic hallucination classification.**

<details><summary>Answer</summary>

Any two of: types overlap and rule order decides labels; the classifier inherits the false alarms and misses of its checks (G-10's expiry promise hidden in a supported sentence); cause is a guess that needs confirmation; new kinds of failure don't fit existing types.
</details>

**9. The scripted RAG replies and the real model (🤖) failed on the same two items. What was the same, and what was different?**

<details><summary>Answer</summary>

The same items (G-06, G-11) and the same cause: retrieval never returned S-05 or S-10. The type differed: the scripted G-06 reply contradicted the policy (critical), while the real model refused both (false refusal, major). Same retrieval defect, safer failure; the fix is still in the retriever.
</details>

## Glossary

- **Hallucination:** confident, fluent model output that isn't supported by its source or isn't true.
- **Confabulation:** an alternative term for hallucination, stressing that the model produces plausible text rather than perceiving.
- **Taxonomy:** an agreed set of categories for sorting things.
- **Factuality hallucination:** output that conflicts with, or fabricates, real-world facts.
- **Faithfulness hallucination:** output inconsistent with the user's instructions, the given context or earlier statements.
- **Intrinsic hallucination:** output that contradicts the source.
- **Extrinsic hallucination:** output that adds information the source can't confirm or contradict.
- **Invented rule:** a stated or cited rule that doesn't exist.
- **Wrong number:** a value that differs from the source.
- **Wrong scope:** a real rule applied to a case it doesn't cover.
- **Unsupported addition:** an extra claim attached to an otherwise correct answer.
- **Contradiction:** an answer that reverses the rule.
- **False refusal:** refusing a question the source answers.
- **False acceptance:** answering a question that must be refused.
- **Wrong citation:** correct text with incorrect cited rules.
- **Likely cause:** the suspected origin of a failure, such as retrieval or generation.
- **Format error:** a reply with the wrong structure, such as `policy_refs` as a string; a defect, but not a hallucination.
- **Severity:** how much harm a failure type would cause, used to order fixes and set zero-tolerance rules.
- **Five-step analysis:** type, location, likely cause, fix and check, the format used to analyse each hallucination.

## Summary

- A hallucination is wrong output presented as if right. "The answer was wrong" isn't enough; every failure needs a type.
- Research distinguishes **factuality** from **faithfulness** hallucinations, and **intrinsic** (contradicts the source) from **extrinsic** (unverifiable additions).
- A practical taxonomy for a policy assistant: invented rule, wrong number, wrong scope, unsupported addition, contradiction, false refusal, false acceptance and wrong citation, with format errors kept separate.
- `l07_classify.py` labelled ShopHelp's six v1 failures with six different types (three critical) and traced both RAG failures to **retrieval**. The real model fails on the same two RAG items, as false refusals rather than a contradiction: same retrieval defect, safer failure.
- Analyse failures as type, location, cause, fix and check; assign severity by type (critical, major, minor, as data in `SEVERITY`); make the worst types zero tolerance.
- Automatic labels sort and count; people review critical labels, samples and anything unlabelled.

## Additional Resources

- [A Survey on Hallucination in Large Language Models (Huang et al.)](https://arxiv.org/abs/2311.05232): the factuality and faithfulness taxonomy, causes of hallucination and detection methods.
- [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (Lewis et al.)](https://arxiv.org/abs/2005.11401): how retrieval aims to reduce hallucinations by grounding generation in retrieved documents.
- [Ragas: Faithfulness](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/faithfulness/): how a framework measures unsupported claims against retrieved context, the main detector for extrinsic hallucinations.
