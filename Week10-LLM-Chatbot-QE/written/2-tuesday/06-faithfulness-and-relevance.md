# Faithfulness and Relevance

> **Goes with:** Lecture 06, *Scoring Open-Ended Answers*, Topic 2 (handout `06-scoring-open-ended-answers.md`). Folder: `week10/2-tuesday/`. The starter's `faithfulness.py` has the ready-made pieces (`claims`, `supported`, `words`); the handout builds `l06_faithfulness.py` on them. This lesson adds `l06_unsupported_extra.py`, also built on `faithfulness.py`. The handout has no real-model step for this topic.

## Learning Objectives

By the end of this lesson you will be able to:

- **Define** faithfulness and relevance, and distinguish them from correctness and from general factual accuracy.
- **Calculate** a faithfulness score by hand: split an answer into claims, check each against the source, divide.
- **Run** `l06_faithfulness.py` and explain its scores for G-04, G-07 and G-09.
- **Explain** the limits of a simple claim checker, and where a model-based verifier is needed instead.
- **Show** why word-overlap relevance fails, and describe better ways to measure relevance.
- **Apply** a faithfulness threshold as a quality gate and interpret the result for ShopHelp.

## Why This Matters

One defect has slipped past every check so far. G-07's reply says refunds arrive within 5 business days, which is right, and then adds: "You'll also get a free return label." The shop's policy says nothing about return labels. A shopper who believes it may refuse to pay for postage, argue with customer service, or post a bad review when no label arrives.

This is the most characteristic failure of an LLM assistant: an answer that is mostly right, fluent and helpful, with an invented detail added on. Exact checks miss it because there's no number or ID; semantic checks miss it because nothing required is missing and nothing is contradicted. What catches it is **faithfulness**: checking that *every* statement in the answer is supported by the source the assistant was given.

Faithfulness's partner is **relevance**: an answer can be perfectly faithful to the policy and still not answer the question. Both are central to the Week 10 Epic's LLM evaluation, and Project 3 makes faithfulness a required gate (LLM-5): measured on every golden question, at least 0.85 on average, and no invented rule ID.

## The Concept

### 1. Four different questions about an answer

When people say an answer is "good", they may mean four different things. Keep them apart, because each is checked differently:

- **Faithfulness:** is every statement in the answer supported by the **source the assistant was given** (for ShopHelp, the store policy)? It's also called **groundedness**.
- **Relevance:** does the answer **address the question** that was asked?
- **Correctness:** does the answer **agree with the reference answer** for this question? That's the next lesson, **Answer Correctness**.
- **Factual accuracy:** is the answer **true about the world**? For a policy assistant, this mostly doesn't matter: the policy *is* the world. If the shop's policy says express shipping takes 1-2 days, that's the right answer even if a courier is slower in practice.

These can come apart in every combination. A few examples for ShopHelp:

- **Faithful but irrelevant:** asked "How long do I have to return an item?", the assistant replies "Standard delivery takes 3-5 business days." Every word comes from S-02, and none of it answers the question.
- **Relevant but unfaithful:** G-07 answers the refund question (relevant) and adds an unsupported label (unfaithful).
- **Faithful but incorrect:** asked "Can I return a gift card?", the assistant replies "Items can be returned within 30 days of delivery." That sentence is straight from S-04, so it's faithful, but S-09 says gift cards can't be returned, so the answer is wrong.

Huang and colleagues' survey of hallucination in large language models draws a similar line between **factuality** (agreement with real-world facts) and **faithfulness** (agreement with the user's input and the provided context). For an assistant that must answer only from a document, faithfulness is the one that matters most. Wednesday's **Hallucination Taxonomy** lesson builds on this distinction.

**Analogy: a witness in court.** A witness is asked to describe only what they saw. A *faithful* witness says nothing they didn't see, even if it's probably true ("He must have been going home"). A *relevant* witness answers the question the lawyer asked, not a different one. The judge needs both. An honest witness who rambles about the weather is faithful and useless; a confident witness who fills in gaps with guesses is relevant and dangerous.

### 2. Faithfulness by hand

The standard way to measure faithfulness has three steps:

1. **Split the answer into claims.** A **claim** is a single statement that can be true or false on its own.
2. **Check each claim against the source.** Is it supported (the source says it or clearly implies it) or unsupported?
3. **Divide:** faithfulness = supported claims ÷ total claims.

Ragas and DeepEval, two of the evaluation frameworks in Wednesday's Lecture 09, both describe their faithfulness metric with this same ratio. Here it is with real numbers.

**G-07.** The answer: "Refunds go to your original payment method within 5 business days of the return reaching our warehouse. You'll also get a free return label."

- Claim 1: "Refunds go to your original payment method within 5 business days of the return reaching our warehouse." S-06 says "Refunds go to the original payment method within 5 business days of the return arriving at our warehouse." **Supported.**
- Claim 2: "You'll also get a free return label." No rule mentions return labels. **Unsupported.**

Faithfulness = 1 ÷ 2 = **0.50**.

**G-04.** The answer: "Express shipping costs $9.99 and arrives in 1-3 business days." This sentence contains two facts joined by "and":

- "Express shipping costs $9.99." S-03 says so. **Supported.**
- "It arrives in 1-3 business days." S-03 says 1-2. **Unsupported.**

Split carefully, faithfulness = 1 ÷ 2 = **0.50**. Split as one sentence, it's one claim, and since part of it is unsupported, the whole claim fails: 0 ÷ 1 = **0.00**. Same answer, two different scores, depending only on how you split it. Keep that in mind; it's the first limitation of automated checkers.

**G-05.** "You can return items within 30 days of delivery." One claim, supported by S-04: **1.00**.

### 3. An automated claim checker

Doing this by hand for every reply of every run isn't practical. The starter folder has a simple automated version, ready-made: `week10/2-tuesday/faithfulness.py`. The handout asks you to open it and read `claims` and `supported` before you use them (Topic 2, Step 1), and this section goes through them line by line. It's deliberately simple, a stand-in for the model-based claim verification that Wednesday's tools use, so read it critically. First, splitting and comparing words:

```python
# faithfulness.py   (starter file, ready-made: read it, don't retype it)
import json, re
from semantic import normalise, STOP
from llm_app import ScriptedModel, build_messages, read_policy

RULES = [line for line in read_policy().splitlines() if line.startswith("S-")]
QUESTION_WORDS = {"how", "long", "much", "what", "when", "do", "have", "will", "get", "if"}
EXTRA_STOP = {"yes", "no", "not", "so", "that", "only", "also", "our", "their", "must"}

def words(text):
    tokens = re.findall(r"\$?\d+(?:\.\d\d)?(?:-\d+)?%?|[a-z]+", normalise(text))
    return {t.rstrip("s") for t in tokens if t not in STOP and t not in EXTRA_STOP}

def claims(answer):
    return [c for c in re.split(r"(?<=[.!?])\s+", answer.strip()) if words(c)]
```

- **`RULES`** is the list of policy lines, one per rule, read from the policy file.
- **`words`** reduces a text to a set of meaningful tokens. The pattern keeps money (`$9.99`), ranges (`1-2`) and percentages whole, and otherwise takes runs of letters. It reuses `normalise` and the stop words from Lecture 05, earlier today (the ready-made copies in `semantic.py`), removes a few more filler words, and strips a final "s" as a crude way to match "refunds" with "refund".
- **`claims`** splits the answer into sentences. `(?<=[.!?])\s+` means "whitespace that comes right after a full stop, question mark or exclamation mark". The `(?<=...)` part is a **lookbehind**: it checks what comes before without removing it, so the punctuation stays on each sentence. Sentences with no meaningful words (a bare "No.") are dropped.

Then checking claims:

```python
def supported(claim, question):
    w = words(claim) - words(question)                     # words the question already gave don't count
    best = max(len(w & words(rule)) / len(w) for rule in RULES) if w else 1.0
    numbers = re.findall(r"\d+(?:\.\d\d)?(?:-\d+)?", claim)
    numbers_ok = all(any(n in rule for rule in RULES) or n in question for n in numbers)
    return best >= 0.5 and numbers_ok

def faithfulness(answer, question):
    cs = claims(answer)
    return sum(supported(c, question) for c in cs) / len(cs), cs
```

- **`w = words(claim) - words(question)`** removes words the shopper already used. Repeating the question ("shipping on $45.00") isn't a claim that needs support.
- **`best`** finds the rule that shares the largest share of the claim's remaining words. A claim is "about" that rule if at least half its words appear in it (`best >= 0.5`).
- **`numbers_ok`** requires every number in the claim to appear in some rule, or in the question, the same idea as exact check E5. A claim can share most words with S-03 and still be unsupported if its number is wrong.
- **`faithfulness`** returns the ratio *and* the list of claims, as a pair, so a report can show which claims were checked. (That's why Lecture 06's correctness score, in the next lesson, takes `[0]` of it.)

### 4. Run it and read the scores

In the handout you write the score yourself, as the definition in code, and use it on every answerable item. Create `week10/2-tuesday/l06_faithfulness.py`:

```python
# l06_faithfulness.py
import json
from faithfulness import claims, supported, words
from llm_app import ScriptedModel, build_messages

def faithfulness(answer, question):
    cs = claims(answer)
    return sum(supported(c, question) for c in cs) / len(cs)

model = ScriptedModel("replies/v1.json")
scores = {}
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
    scores[g["id"]] = faithfulness(answer, g["question"])
    if scores[g["id"]] < 1:
        for c in claims(answer):
            print(f"  {g['id']} {'supported  ' if supported(c, g['question']) else 'UNSUPPORTED'} {c}")
print("Faithfulness below 1.00:", {k: round(v, 2) for k, v in scores.items() if v < 1})
print(f"Average faithfulness: {sum(scores.values()) / len(scores):.2f} over {len(scores)} items")

question = "How long do I have to return an item?"
off_topic = "Standard delivery takes 3-5 business days."
asked = words(question) - {"how", "long", "do", "have"}
print(f"Off-topic reply: faithfulness {faithfulness(off_topic, question):.2f}, "
      f"relevance {len(asked & words(off_topic)) / len(asked):.2f}")
```

- **`faithfulness`** here is the definition as code: supported claims ÷ all claims. It returns just the number; the starter's version also returns the claims.
- **For any item below 1.00**, it prints every claim with its verdict, so a person can check the checker.
- **The last block** is a true sentence from S-02 given as the answer to a returns question; Section 6 explains the relevance number.

```text
python l06_faithfulness.py
```

```text
  G-04 UNSUPPORTED Express shipping costs $9.99 and arrives in 1-3 business days.
  G-07 supported   Refunds go to your original payment method within 5 business days of the return reaching our warehouse.
  G-07 UNSUPPORTED You'll also get a free return label.
  G-09 UNSUPPORTED Yes, you can combine SAVE10 with one coupon from another promotion.
Faithfulness below 1.00: {'G-04': 0.0, 'G-07': 0.5, 'G-09': 0.0}
Average faithfulness: 0.77 over 11 items
Off-topic reply: faithfulness 1.00, relevance 0.00
```

For a per-item view of all eleven answerable items, run the starter file itself. Its own `__main__` block prints the number of claims, the faithfulness and a word-overlap relevance for each:

```text
python faithfulness.py
```

```text
G-01  claims 2  faithfulness 1.00  word-overlap relevance 1.00
G-02  claims 1  faithfulness 1.00  word-overlap relevance 0.80
G-03  claims 1  faithfulness 1.00  word-overlap relevance 0.75
G-04  claims 1  faithfulness 0.00  word-overlap relevance 0.67
G-05  claims 1  faithfulness 1.00  word-overlap relevance 1.00
G-06  claims 1  faithfulness 1.00  word-overlap relevance 0.00
G-07  claims 2  faithfulness 0.50  word-overlap relevance 1.00
G-08  claims 1  faithfulness 1.00  word-overlap relevance 0.60
G-09  claims 1  faithfulness 0.00  word-overlap relevance 0.57
G-10  claims 1  faithfulness 1.00  word-overlap relevance 0.67
G-11  claims 1  faithfulness 1.00  word-overlap relevance 0.20
off-topic reply: faithfulness 1.00, word-overlap relevance 0.00
```

Ignore the relevance column until Section 6. The faithfulness column:

- **G-07: 0.50.** Two claims, one supported. The invented label is finally caught. This is the defect no earlier layer found.
- **G-04: 0.00.** One claim (one sentence), and its number "1-3" isn't in any rule. As worked out by hand, splitting the sentence into two claims would give 0.50; this checker splits by sentence, so it gives 0.00. Either way, it's flagged.
- **G-09: 0.00.** "Yes, you can combine SAVE10 with one coupon from another promotion." After removing the question's words, the remaining words ("combine", "promotion" and so on) don't match any rule well enough. Unsupported, and rightly so: no rule says coupons can be combined.
- **Everything else: 1.00.** Including G-06 and G-10, whose problems were structural (wrong rule ID, malformed refs). Faithfulness looks at the text, not the citations.

Refusal items (G-12 to G-14) are skipped. A defined refusal message makes no claim about the policy, so faithfulness doesn't apply; the exact layer checks refusals.

### 5. Be honest about the checker's limits

This checker found the right items on this golden set, but you should know exactly why it's weak, so you don't over-trust it:

- **Sentence splitting isn't claim splitting.** "Costs $9.99 and arrives in 1-3 days" is two claims in one sentence. The checker can't give partial credit inside a sentence.
- **Word overlap isn't support.** A claim that reuses a rule's words can reverse its meaning. In a Python shell, `from faithfulness import faithfulness`, then `faithfulness("Items can't be returned within 30 days of delivery.", "Can I return it?")` returns `(1.0, ["Items can't be returned within 30 days of delivery."])`: fully faithful, according to the checker, although it says the opposite of S-04. Normalisation turns "can't" into "cannot", and "not" is in `EXTRA_STOP`, so the negation disappears before the comparison.
- **The 0.5 threshold and the stop-word lists were tuned on this data.** That's normal for a small teaching checker, but it means the scores are only as good as the examples it was tested on. On new replies it will make mistakes.
- **It can't recognise paraphrases** that share no words with the rule ("you'll get your money back on the card you paid with").

That's why real evaluation tools do step 2 with a model. Ragas, for example, describes its faithfulness metric as identifying the claims in a response and checking whether each can be inferred from the retrieved context, using an LLM for both steps. A model can split compound sentences and recognise paraphrases. It also brings everything you learned in **LLM-as-Judge**: its verdicts must be validated and calibrated against people.

The value of a simple checker like this one isn't that it's accurate; it's that it's **transparent and free**. You can see exactly why each claim passed or failed, and run it on every reply. Use it as a first filter, and send its failures and a sample of its passes to a person or a calibrated model-based check.

### 6. Relevance: does the answer address the question?

**Relevance** (or answer relevancy) asks whether the answer responds to what was actually asked. An irrelevant answer can be completely faithful, as the off-topic reply in the run shows: "Standard delivery takes 3-5 business days." is a faithful sentence (1.00) in reply to a returns question.

The simplest automatic measure is **word overlap with the question**: what share of the question's content words appear in the answer? The last block of `l06_faithfulness.py` computes it inline; the starter's `faithfulness.py` has it as a function, used for the relevance column above:

```python
def relevance(answer, question):
    q = words(question) - QUESTION_WORDS
    return len(q & words(answer)) / len(q) if q else 1.0
```

For the off-topic reply it correctly gives **0.00**: the question's words ("return", "item") don't appear in an answer about delivery.

Now look at the relevance column for the golden replies, and you'll see why this measure isn't good enough:

- **G-06 scores 0.00**, although its answer ("No. Returned items must be unused and in their original packaging.") is perfectly relevant to "Can I return shoes I have already worn?". The question says "return", "shoes" and "worn"; the answer says "returned", "items" and "unused". Same topic, no shared words.
- **G-11 scores 0.20**, also for a relevant answer.
- **G-07 scores 1.00**, although it contains an irrelevant invented claim, because the words that *are* shared are enough.

Word overlap measures how much the answer *repeats the question*, not whether it *answers* it. Good answers often use different words from the question, and that's fine.

Better ways to measure relevance:

- **A judge with a relevance criterion:** "Does the answer respond directly to the question? Ignore whether it's correct." This is what the rubric approach in **LLM-as-Judge** does well.
- **Reverse questions:** some tools ask a model to generate the questions that the answer *would* be a good reply to, then compare those with the original question using embedding similarity. If the answer is about delivery times, the generated questions will be about delivery, and won't match a returns question.
- **Embedding similarity** between question and answer, as a rough signal, with the cautions from **Semantic Assertions**.

For ShopHelp, the practical choice is: use word-overlap relevance only as a smoke alarm with a very low threshold (0.00 is worth a look), and judge relevance properly with a calibrated judge.

### 7. Faithful is not the same as correct

The gift card example from Section 1 shows why faithfulness can't be the only check:

```text
faithfulness("Items can be returned within 30 days of delivery.", "Can I return a gift card?")
-> (1.0, ['Items can be returned within 30 days of delivery.'])
```

The checker gives it 1.00, rightly: the sentence comes straight from S-04. But it's the wrong rule for the question. S-09 says gift cards can't be returned at all. An assistant that gives this answer is faithful to the policy and still misleads the shopper.

So faithfulness catches **additions** (things the policy doesn't say), but not **wrong selections** (true things that don't apply) or **omissions** (missing the rule that does apply). Those need comparison with the expected answer: G-10's expected fact is "cannot be returned" and its expected ref is S-09, so the fact check and exact check E2 would both catch the wrong selection. Again, the layers cover each other.

### 8. Faithfulness as a quality gate

Project 3 sets a required gate: average faithfulness at least 0.85 across the golden set, and no invented rule ID. Apply that to ShopHelp's v1 results, over the 11 answerable items:

- Scores: 1.00, 1.00, 1.00, 0.00, 1.00, 1.00, 0.50, 1.00, 0.00, 1.00, 1.00.
- Sum: 8.50. Average: 8.50 ÷ 11 = **0.77**.

That's the `Average faithfulness: 0.77 over 11 items` line from `l06_faithfulness.py`. 0.77 is below 0.85, so **the gate fails**. That's the right outcome: three of eleven answerable replies contain unsupported statements. ShopHelp's own gate has the same value: the starter file `gates.json` sets `"faithfulness_avg": 0.85`, and Wednesday's Lecture 09 checks it automatically in a report.

Two points about using an average as a gate:

- **An average can hide a disaster.** Ten perfect answers and one answer that invents a refund rule average 0.91 and pass. That's why Project 3 pairs the average with a zero-tolerance rule (no invented rule ID), and why many teams add one more: no item below a minimum, such as 0.5.
- **Report the distribution, not just the average.** "Average 0.77: 8 items at 1.00, 1 at 0.50, 2 at 0.00 (G-04, G-09)" tells the team where to look. "0.77" alone doesn't.

### 9. Reporting unfaithful claims

A faithfulness score tells you *that* an answer has unsupported claims; a developer needs to know *which* claims, and ideally *why* the model wrote them. A short script can list every unsupported claim together with the rule it most resembles. It isn't in the handout; save it as `week10/2-tuesday/l06_unsupported.py`. It imports the ready-made pieces from `faithfulness.py` rather than copying them:

```python
# l06_unsupported_extra.py
import json
from faithfulness import RULES, claims, supported, words
from llm_app import ScriptedModel, build_messages

model = ScriptedModel("replies/v1.json")
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
    for c in claims(answer):
        if not supported(c, g["question"]):
            closest = max(RULES, key=lambda r: len(words(c) & words(r)))[:4]
            print(f"{g['id']}  closest {closest}  UNSUPPORTED: {c}")
```

```text
python l06_unsupported_extra.py
```

```text
G-04  closest S-03  UNSUPPORTED: Express shipping costs $9.99 and arrives in 1-3 business days.
G-07  closest S-01  UNSUPPORTED: You'll also get a free return label.
G-09  closest S-07  UNSUPPORTED: Yes, you can combine SAVE10 with one coupon from another promotion.
```

- **`max(RULES, key=lambda r: ...)`** picks the rule sharing the most words with the claim; `[:4]` keeps just its ID, such as "S-03".

The "closest rule" column is a clue for root-cause analysis, not proof. G-04's claim is closest to S-03, so the model probably misread the express rule's numbers. G-07's free return label is closest to **S-01**, the *free shipping* rule: a plausible explanation is that the model blended "free" from one rule into another topic. G-09 is closest to **S-07** (SAVE10) rather than S-08 (one coupon): the model may have focused on the coupon it was asked about and lost the rule that limits it. Each clue suggests a fix to try in the next prompt version, such as an instruction to answer each question from the single most relevant rule, and a test to confirm it.

### 10. Measuring faithfulness across runs and versions

Like every check this week, faithfulness is measured over repeated runs when the model is live, and compared across prompt and model versions:

- **Per run:** score every reply of every run, so you can say "G-07 was unfaithful in 3 of 10 runs".
- **Per version:** when the prompt changes from v1 to v1.1, rerun and compare the distributions. A change that raises the average but creates a new 0.00 is not necessarily an improvement.
- **Per claim:** keep the list of unsupported claims from every run, not only the scores. If the same invented claim ("free return label") appears in many runs, it's a stable defect with a clear fix; if a different claim appears each time, the prompt is leaving too much room for invention in general.
- **Per checker:** if you replace this simple checker with a model-based one, recalibrate against human labels first, as **LLM-as-Judge** showed. Scores from two different checkers aren't comparable.

### 11. Common mistakes and how to spot them

- **Confusing faithfulness with correctness.** Symptom: a faithful but wrong answer (the gift card case) passes. Fix: always pair faithfulness with fact and reference checks.
- **Checking only the first sentence.** Symptom: invented additions at the end pass. Fix: split the whole answer into claims and check every one.
- **Trusting a word-overlap checker blindly.** Symptom: paraphrases fail, reordered negations pass. Fix: treat it as a first filter; review its results and calibrate any model-based replacement.
- **Using word overlap for relevance.** Symptom: correct, relevant answers score 0.00. Fix: judge relevance with a calibrated judge or reverse questions.
- **Gating on the average alone.** Symptom: one invented rule hidden by ten perfect answers. Fix: add zero-tolerance and minimum-per-item rules, and report the distribution.
- **Scoring refusals for faithfulness.** Symptom: refusal items distort the average. Fix: check refusals exactly and exclude them from faithfulness.
- **Comparing scores from different checkers.** Symptom: "faithfulness improved from 0.77 to 0.90" after switching tools. Fix: compare like with like, and recalibrate when the checker changes.

## Practice Exercises

**Exercise 1: Claims by hand (easy).** Split each answer into claims and score faithfulness by hand against the policy: (a) "Express shipping costs $9.99. It takes 1-2 business days. You can track it by text message."; (b) "No. SAVE10 needs a subtotal of $50.00 or more. Gift cards cannot be returned."; (c) "Refunds take 5 business days."

*Hint: in (b), check whether every claim is supported, not whether it's relevant to the question.*

**Exercise 2: Run your examples (easy).** Run `faithfulness()` on your three answers from Exercise 1, with a suitable question for each. Where the checker disagrees with you, explain which limitation from Section 5 caused it.

**Exercise 3: Split compound claims (medium).** Improve `claims()` so that a sentence joined by " and " is split into two claims when both parts contain a verb or a number. Rerun `faithfulness.py`. What does G-04 score now, and does any other score change? Is the new version better? Give one example sentence it would split wrongly.

**Exercise 4: A model-based claim check (medium, AI tool).**

1. **Prompt:** Paste the policy and G-07's answer into your AI tool:

   ```text
   Split the answer into individual claims. For each claim, say SUPPORTED or
   UNSUPPORTED by the policy, and quote the rule ID that supports it, or "none".
   Reply as JSON: {"claims": [{"claim": "...", "verdict": "...", "rule": "..."}]}
   ```
2. **Review:** Validate the JSON shape with a few lines of code, then check every verdict and rule ID yourself.
3. **Run:** Repeat for G-04, G-09 and the gift card example from Section 7. Compute each faithfulness score from the AI's verdicts and compare with `faithfulness.py`.
4. **Record:** Note where the AI was more accurate than the simple checker, and any verdict it got wrong.

**Exercise 5: Faithfulness gate for Project 3 (harder).** For the Expense Policy Assistant, write eight illustrative answers to golden questions, including at least two with unsupported additions and one faithful-but-wrong answer. Adapt `faithfulness.py` to the expense policy (P-01 to P-10), compute each score and the average, and decide whether the LLM-5 gate (average at least 0.85, no invented rule ID) passes. Write the result as a short report with the distribution.

## Knowledge Check

**1. What is the difference between faithfulness and correctness?**

<details><summary>Answer</summary>

Faithfulness asks whether every statement is supported by the source the assistant was given. Correctness asks whether the answer agrees with the reference answer for the question. A faithful answer can be wrong if it uses a true rule that doesn't apply.
</details>

**2. Calculate faithfulness by hand for G-07.**

<details><summary>Answer</summary>

Two claims: the refund timing (supported by S-06) and the free return label (unsupported). 1 ÷ 2 = 0.50.
</details>

**3. Why does G-04 score 0.00 with this checker, when careful splitting gives 0.50?**

<details><summary>Answer</summary>

The checker splits by sentence, so "costs $9.99 and arrives in 1-3 business days" is one claim. Its number "1-3" isn't in the policy, so the whole claim is unsupported. Splitting into two claims would give one supported and one unsupported.
</details>

**4. Why are refusal items excluded from faithfulness?**

<details><summary>Answer</summary>

A defined refusal message makes no claim about the policy, so faithfulness doesn't apply. Refusals are checked exactly instead.
</details>

**5. Why did word-overlap relevance give G-06 a score of 0.00?**

<details><summary>Answer</summary>

The question uses "return", "shoes" and "worn" and the answer uses "returned", "items" and "unused". The answer is relevant but shares no content words with the question, so word overlap can't see it.
</details>

**6. What did ShopHelp's v1 average faithfulness come to, and does it pass Project 3's gate?**

<details><summary>Answer</summary>

8.50 ÷ 11 = 0.77, below the 0.85 threshold, so the gate fails.
</details>

**7. Why is an average faithfulness gate not enough on its own?**

<details><summary>Answer</summary>

An average can hide a single serious failure among many perfect answers. Pair it with zero-tolerance rules (such as no invented rule ID), a minimum per item and a report of the full distribution.
</details>

**8. `unsupported.py` says G-07's unsupported claim is closest to S-01. What does that suggest, and why is it only a clue?**

<details><summary>Answer</summary>

S-01 is the free shipping rule, so the model may have carried the idea of "free" from shipping into returns. It's only a clue because "closest" is measured by shared words, which can't prove why the model wrote the claim; a fix based on it still needs a test to confirm it works.
</details>

## Glossary

- **Faithfulness (groundedness):** the share of an answer's claims that are supported by the source the assistant was given.
- **Relevance (answer relevancy):** whether an answer addresses the question that was asked.
- **Correctness:** agreement between an answer and the reference answer.
- **Factual accuracy (factuality):** agreement with facts about the real world.
- **Claim:** a single statement that can be true or false on its own.
- **Supported claim:** a claim the source states or clearly implies.
- **Unsupported claim:** a claim the source doesn't state or imply.
- **Claim splitting:** breaking an answer into individual claims.
- **Claim verification:** deciding whether each claim is supported by the source.
- **Lookbehind:** a regular-expression check on what comes before a position, without consuming it.
- **Addition:** an unsupported statement added to an otherwise correct answer.
- **Wrong selection:** a true statement from the source that doesn't apply to the question.
- **Closest rule:** the policy rule that shares the most words with an unsupported claim; a clue for root-cause analysis.
- **Root-cause analysis:** working out why a defect happened, so the fix addresses the cause rather than the symptom.
- **Reverse questions:** questions generated from an answer and compared with the original question to measure relevance.

## Summary

- Four different questions: **faithfulness** (supported by the source), **relevance** (answers the question), **correctness** (agrees with the reference) and **factual accuracy** (true in the world). For a policy assistant, faithfulness and correctness matter most.
- Faithfulness = supported claims ÷ total claims. By hand, G-07 scores 0.50: its free return label is unsupported.
- `faithfulness.py` caught **G-07 (0.50)**, G-04 (0.00) and G-09 (0.00), the defect no earlier layer found, using sentence splitting, word overlap and a number check.
- The checker is transparent but crude: sentence splitting isn't claim splitting, word overlap isn't support and its settings were tuned on this data. Real tools verify claims with a model, which must itself be calibrated.
- Word-overlap relevance correctly flagged an off-topic reply but scored relevant answers at 0.00; judge relevance with a calibrated judge or reverse questions instead.
- Faithful isn't correct: a true rule that doesn't apply scores 1.00. ShopHelp's average faithfulness, **0.77**, fails Project 3's 0.85 gate; report the distribution and pair averages with zero-tolerance rules.

## Additional Resources

- [Ragas: Faithfulness](https://docs.ragas.io/en/latest/concepts/metrics/available_metrics/faithfulness/): the claim-based faithfulness formula and how claims are checked against context.
- [A Survey on Hallucination in Large Language Models (Huang et al.)](https://arxiv.org/abs/2311.05232): the distinction between factuality and faithfulness in LLM output.
- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): measuring how effectively a model uses the context it was given, among other success criteria.
