# Semantic Assertions

> **Goes with:** Lecture 05, *Assertions*, Topic 2 (handout `05-assertions.md`). Folder: `week10/2-tuesday/`. The handout builds `l05_semantic.py`; the starter's `semantic.py` holds the same functions ready-made for Lecture 06 and later. This lesson adds one small script, `l05_fuzzy_extra.py`. The handout has no real-model step for this topic.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a semantic assertion is, and when to use one instead of an exact assertion.
- **Describe** the range of semantic techniques, from normalisation to embeddings, and what each costs.
- **Run** `l05_semantic.py` and explain why normalised fact checks pass G-03 while raw checks fail it.
- **Calculate** a bag-of-words cosine similarity by hand, and show why similarity is not the same as correctness.
- **Detect** a contradiction that a fact check misses, using a yes/no polarity check, and fix a false alarm in it.
- **Choose and document** a tolerance or threshold for a semantic check, using labelled examples.

## Why This Matters

The previous lesson's exact checks found four defects in ShopHelp's replies. They also left two clearly wrong answers passing: G-07, which adds a free return label the policy never mentions, and G-09, which tells the shopper they can combine coupons when the policy allows only one. And they couldn't judge whether the free text of a correct answer actually said the right thing.

That free text is where most of an assistant's value lies, and its wording varies. "3-5 business days", "3 to 5 business days" and "between three and five working days" all mean the same thing. A **semantic assertion** checks that meaning, with a stated tolerance for harmless variation. Getting the tolerance right is the hard part: too strict and you're back to Monday's exact-match failures; too loose and wrong answers slip through.

This lesson is the second scoring layer of the Week 10 Epic's LLM evaluation. Project 3 requirement LLM-3 asks for semantic checks on at least 5 golden questions, and asks you to document the method and its tolerance. That documentation is the point: a semantic check without a stated tolerance can't be reviewed or trusted.

## The Concept

### 1. What a semantic assertion is

A **semantic assertion** checks that an output means what it should, rather than that it has particular characters. "Semantic" just means "to do with meaning".

Every semantic assertion has two parts:

- **A comparison:** what is compared with what. An answer with an expected fact, with a reference answer, or with the question.
- **A tolerance:** how much difference is acceptable. "The fact must appear after normalising number words", or "similarity of at least 0.7". The tolerance is what separates a semantic check from an exact one.

Use a semantic assertion when the requirement is about meaning and the wording legitimately varies. Use an exact assertion when the requirement is about exact content: defined messages, IDs, structure and values. The previous lesson's rule still holds: exact first, semantic second.

**Analogy: checking a translation.** If you ask two translators to translate "The shop is closed on Sundays" into French, you'll get two slightly different sentences. You wouldn't fail one for using a different word for "shop". You'd check that both say the shop is closed, and that both say Sunday. But if one said "open on Sundays", you'd fail it, even though it differs from the original by a single word. Semantic checking is that kind of judgement: lenient about wording, strict about meaning.

### 2. A range of techniques, from cheap to costly

Semantic checks come in many forms. From cheapest and most predictable to most powerful and least predictable:

1. **Normalisation, then an exact check.** Lowercase the text, expand contractions, turn "five" into "5" and "3 to 5" into "3-5", then check the fact is present. Cheap, deterministic, easy to explain.
2. **Synonym and alias lists.** Treat "working days" as "business days", "refund to your card" as "original payment method". Still deterministic, but someone must maintain the lists.
3. **Fuzzy string matching.** Measure how similar two strings are character by character, for example with Python's `difflib.SequenceMatcher`. Tolerant of typos, but blind to meaning.
4. **Bag-of-words similarity.** Compare which words two texts share, as cosine similarity, like the TF-IDF comparisons in Week 8's **NLP Fundamentals**. Tolerant of word order and extra words.
5. **Embedding similarity.** Turn each text into an **embedding**, a list of numbers that represents meaning, using a trained model, and compare the lists. Recognises paraphrases with no words in common, but needs a model.
6. **Entailment (natural language inference) models.** A model trained to say whether one sentence follows from another, contradicts it or neither. Closer to real meaning, but another model to install and trust.
7. **An LLM judge.** Ask a language model to compare the answer with the reference using a rubric. The most flexible of all, and the topic of the next lesson, **LLM-as-Judge**.

The higher you go, the more variation the check can tolerate, and the less predictable and explainable it becomes. A good evaluation uses the lowest technique that does the job, and documents why.

### 3. Normalisation: the cheapest semantic check

Look at G-03. The golden item expects the fact `"3-5 business days"`. The saved reply (illustrative) says:

```text
Standard delivery takes 3 to 5 business days once your order ships.
```

That's correct, but `"3-5 business days" in answer` is `False`. The only difference is "3 to 5" versus "3-5". Normalisation removes harmless differences like this from *both* sides before comparing.

The handout (Lecture 05, Topic 2) builds the semantic checks in `week10/2-tuesday/l05_semantic.py`. Here is its first step:

```python
# l05_semantic.py
import json, math, re
from collections import Counter
from llm_app import ScriptedModel, build_messages

NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "thirty": "30"}
CONTRACTIONS = {"can't": "cannot", "isn't": "is not", "you'll": "you will", "won't": "will not"}

def normalise(text):
    t = text.lower().replace("’", "'")
    for short, full in CONTRACTIONS.items():
        t = t.replace(short, full)
    t = re.sub(r"\b(" + "|".join(NUMBER_WORDS) + r")\b", lambda m: NUMBER_WORDS[m.group()], t)
    t = re.sub(r"(\d+) to (\d+)", r"\1-\2", t)
    return re.sub(r"\s+", " ", t)

def facts_ok(facts, answer):
    return all(normalise(f) in normalise(answer) for f in facts)
```

Each step removes one kind of harmless variation:

- **`lower()`** ignores capital letters. **`.replace("’", "'")`** turns a curly apostrophe (’), which many models and word processors produce, into a straight one ('), so "can’t" and "can't" match.
- **The `CONTRACTIONS` loop** expands "can't" to "cannot", so "cannot be returned" matches "can't be returned".
- **The `NUMBER_WORDS` substitution** turns whole words like "five" into "5". `\b` means a word boundary, so "five" in "fiver" isn't changed. The `lambda` looks up each matched word in the dictionary.
- **`(\d+) to (\d+)` becomes `\1-\2`**: "3 to 5" becomes "3-5". `\1` and `\2` refer to the two captured numbers.
- **The last line** collapses runs of spaces and line breaks into single spaces.
- **`facts_ok`** normalises *both* the expected fact and the answer. Normalising only one side is a classic bug.

Each rule is small, deterministic and testable. That's normalisation's great strength: you can explain exactly why any answer passed. Its weakness is that you need a rule for every kind of variation, and real language has endless kinds. The handout's Your Turn 1 shows one edge: `normalise("Delivery takes five to seven days")` gives `'delivery takes 5 to seven days'`, because "seven" isn't in `NUMBER_WORDS`, so the "N to M" rule never sees two digits.

### 4. Fuzzy matching: tolerant, but blind to meaning

Normalisation needs a rule for every variation. Fuzzy matching tries to avoid that by measuring how many characters two strings share, so small differences count only a little. Python's standard library has it built in, in `difflib`. This demo isn't in the handout; save it as `week10/2-tuesday/l05_fuzzy.py` and run `python l05_fuzzy_extra.py`:

```python
# l05_fuzzy_extra.py
from difflib import SequenceMatcher

pairs = [("3-5 business days", "3 to 5 business days"),     # same meaning
         ("1-2 business days", "1-3 business days"),        # different meaning
         ("cannot be returned", "can be returned")]         # opposite meaning
for a, b in pairs:
    print(f"{SequenceMatcher(None, a, b).ratio():.2f}  {a!r} vs {b!r}")
```

```text
0.86  '3-5 business days' vs '3 to 5 business days'
0.94  '1-2 business days' vs '1-3 business days'
0.91  'cannot be returned' vs 'can be returned'
```

- **`SequenceMatcher(None, a, b).ratio()`** returns a score from 0 to 1: twice the number of matching characters divided by the total length of both strings. `None` means "don't ignore any characters".

The result is a warning in three lines. The pair that *means the same* scores lowest (0.86). The pair with a wrong number scores highest (0.94). The pair with the *opposite* meaning scores 0.91. Any threshold that accepts the first pair accepts the other two as well. Fuzzy matching is excellent for what it was designed for, such as tolerating typos in names or codes, but it measures spelling, not meaning. Never use it as the check on a fact that contains a number or a negation.

### 5. Similarity scores: cosine by hand

Facts check pieces of the answer. Sometimes you want a score for how close the *whole* answer is to the reference. The simplest is **bag-of-words cosine similarity**: treat each text as a count of its words (ignoring order and common words), and measure how much the two counts point in the same direction. It's 1.0 for identical word sets and 0.0 for no words in common.

**Work a small one by hand.** Take two short texts, after removing stop words:

- A: "returns within 30 days" gives words {returns: 1, within: 1, 30: 1, days: 1}.
- B: "returns accepted within 30 days" gives {returns: 1, accepted: 1, within: 1, 30: 1, days: 1}.

The **dot product** multiplies counts of shared words and adds them: returns, within, 30 and days are shared, so 1+1+1+1 = 4. The **length** of each count is the square root of the sum of squared counts: A has √4 = 2, B has √5 ≈ 2.236. Cosine = 4 ÷ (2 × 2.236) = **0.89**. Very similar, as you'd expect.

Here's the same calculation, the second step of `l05_semantic.py`:

```python
STOP = set("a an the of to on in is are and or be can i my your you it for with at that this".split())

def cosine(a, b):
    wa = Counter(w for w in re.findall(r"[a-z0-9$.%-]+", normalise(a)) if w not in STOP)
    wb = Counter(w for w in re.findall(r"[a-z0-9$.%-]+", normalise(b)) if w not in STOP)
    dot = sum(wa[w] * wb[w] for w in wa)
    return dot / (math.sqrt(sum(v * v for v in wa.values())) * math.sqrt(sum(v * v for v in wb.values())))
```

- **`STOP`** is the set of **stop words**: common words that carry little meaning ("the", "is", "you") and would make every pair of texts look similar.
- **`re.findall(r"[a-z0-9$.%-]+", ...)`** splits the normalised text into tokens made of letters, digits, `$`, `.`, `%` and `-`, so "$9.99" and "1-2" stay whole.
- **`Counter(...)`** counts each token, skipping words in `STOP`.
- **`dot`** adds the products of counts for every word in A (`wb[w]` is 0 for words B doesn't have).
- **The denominator** multiplies the two lengths, exactly as in the hand calculation.

### 6. Run it: similarity isn't correctness

The last step of `l05_semantic.py` runs the checks on every answerable golden item. It also uses a polarity check, explained in Section 7; ignore that column for now.

```python
model = ScriptedModel("replies/v1.json")
print("ID    raw   normalised  cosine  yes/no")
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
    raw = all(f in answer for f in g["expected_facts"])
    print(f"{g['id']}  {'PASS' if raw else 'FAIL'}  {'PASS' if facts_ok(g['expected_facts'], answer) else 'FAIL'}"
          f"        {cosine(answer, g['reference']):.2f}    "
          f"{'ok' if same_polarity(answer, g['reference']) else 'MISMATCH'}")
```

- **Refusal items are skipped** (`continue`): G-12 to G-14 are checked exactly, by E4, in the previous lesson.
- **`raw`** is the plain key-fact check, with no tolerance; the next column is the same check after normalisation, so the two can be compared side by side.
- **`cosine(answer, g['reference'])`** compares the answer with the golden reference answer, not with the question.

```text
python l05_semantic.py
```

```text
ID    raw   normalised  cosine  yes/no
G-01  PASS  PASS        0.45    ok
G-02  PASS  PASS        0.71    ok
G-03  FAIL  PASS        0.89    ok
G-04  FAIL  FAIL        0.75    ok
G-05  PASS  PASS        1.00    ok
G-06  PASS  PASS        1.00    ok
G-07  PASS  PASS        0.79    ok
G-08  PASS  PASS        0.84    ok
G-09  PASS  PASS        0.27    MISMATCH
G-10  PASS  PASS        0.91    ok
G-11  PASS  PASS        1.00    ok
```

(The starter's ready-made `semantic.py` runs the same checks and prints the same results on one line per item, if you run it directly: `python semantic.py`.)

Read it column by column.

**Raw versus normalised facts.** G-03 fails raw and passes normalised: the "3 to 5" fix. G-04 fails both, correctly: it says "1-3 business days", and no normalisation turns that into "1-2". So normalisation gained a correct pass without losing a true failure. That's what a good tolerance does.

**Cosine.** Now try to choose a threshold, the way a team would. Sort the items into correct and wrong (from the previous lessons): the wrong ones are G-04 (wrong time), G-07 (invented label) and G-09 (says "yes" to combining coupons). Their cosines are 0.75, 0.79 and 0.27. The correct ones range from 0.45 (G-01) to 1.00.

- **A threshold of 0.5** fails G-01, a correct answer, and passes G-04 and G-07, two wrong ones.
- **A threshold of 0.8** catches G-04 and G-07 but fails G-01 and G-02, two correct answers.
- **No threshold separates them.** The wrong answers aren't the least similar ones.

Why? G-01's correct reply ("No, shipping isn't free on $45.00. Orders under $50.00 pay $4.99.") uses quite different words from its reference ("No. Orders under $50.00 pay $4.99 for standard shipping."), so it scores low. G-04's wrong reply shares almost every word with its reference except one digit, so it scores high. **Word similarity measures how alike two texts look, not whether they agree.** One wrong digit or one "yes" instead of "no" barely moves the score.

This is the most important lesson about similarity scores, and it applies (less dramatically) to embedding similarity too. A similarity score is useful as a *signal*, for example to flag very different answers for review, but it's dangerous as the only check.

### 7. The contradiction trap: a polarity check

G-09 passed the fact check: its answer contains "one coupon". But it says "Yes, you can combine SAVE10 with one coupon from another promotion", which reverses the policy. The expected fact is present, and the meaning is opposite. This is the **contradiction trap** (or negation trap), the same weakness Monday's keyword NLU showed with "not a return".

A cheap, targeted defence for yes/no questions: compare the **polarity** of the answer with the polarity of the reference. If the reference starts with "No" and the answer starts with "Yes", they contradict. The obvious first version of the check looks like this:

```python
def polarity(text):
    first = normalise(text).split()[0].strip(".,!")
    return first if first in ("yes", "no") else None

def same_polarity(answer, reference):
    return polarity(reference) is None or polarity(answer) == polarity(reference)
```

- **`polarity`** takes the first word of the normalised text, strips punctuation, and returns "yes", "no" or `None` if the text doesn't start with either.
- **`same_polarity`** passes if the reference has no polarity, or if the answer's polarity equals the reference's.

Put that `same_polarity` into `l05_semantic.py` in place of the handout's, and the run flags **two** items:

```text
ID    raw   normalised  cosine  yes/no
G-01  PASS  PASS        0.45    ok
G-02  PASS  PASS        0.71    ok
G-03  FAIL  PASS        0.89    ok
G-04  FAIL  FAIL        0.75    ok
G-05  PASS  PASS        1.00    ok
G-06  PASS  PASS        1.00    ok
G-07  PASS  PASS        0.79    ok
G-08  PASS  PASS        0.84    ok
G-09  PASS  PASS        0.27    MISMATCH
G-10  PASS  PASS        0.91    MISMATCH
G-11  PASS  PASS        1.00    ok
```

G-09 is right. G-10 isn't: its reference is "No. Gift cards cannot be returned or refunded."; its answer is "Gift cards cannot be returned or refunded." The answer has no "yes" or "no" at the start, so its polarity is `None`, which isn't equal to "no". But it isn't a contradiction; the answer just doesn't lead with a one-word verdict. Another false alarm, like E5's without the question in the previous lesson.

The fix expresses the real rule: **only a clear "yes" against "no" is a mismatch.** This is the version the handout's `l05_semantic.py` (and the starter's `semantic.py`) uses:

```python
def same_polarity(answer, reference):
    pa, pr = polarity(answer), polarity(reference)
    return pa is None or pr is None or pa == pr
```

With it, the run in Section 6 shows MISMATCH for G-09 only. G-10 passes and G-09 is still caught. As before, the fix removed a false alarm without removing the true detection.

Be honest about the limits: this only catches contradictions that start with "yes" or "no". "You can combine them" with no "yes" would get through. Polarity is a narrow, cheap check that closes one specific hole. Broader contradiction detection needs an entailment model or a judge.

### 8. Embeddings: more tolerance, still not truth

An **embedding model** turns a sentence into a vector of a few hundred numbers, trained so that sentences with similar meanings get similar vectors. Cosine similarity between embeddings recognises paraphrases with no shared words, such as "three to five working days" and "3-5 business days". You met embeddings in Week 8's **NLP Fundamentals**.

Here's how it's typically done with the `sentence-transformers` library. **This snippet was not run in this session**: it needs `pip install sentence-transformers`, which also installs PyTorch and downloads a model of tens of megabytes, a heavy dependency for a lesson. It's shown so you recognise the pattern:

```python
# not run in this session: needs sentence-transformers and a model download
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")
embeddings = model.encode([answer, reference])
print(model.similarity(embeddings[0], embeddings[1]))   # cosine similarity by default
```

The sentence-transformers documentation describes exactly this use: produce embeddings for the texts and compare them, with cosine similarity as the default measure.

Embeddings fix G-01's problem (different words, same meaning) much better than bag-of-words. But they don't fix G-04's or G-09's: "1-3 business days" and "1-2 business days" have nearly identical embeddings, and so do many sentences that differ only by "not". Embedding similarity measures *topic and phrasing closeness*, not *factual agreement*. Use it to catch answers that are about something else entirely, and pair it with fact and polarity checks for correctness.

### 9. Choosing and documenting a tolerance

Every semantic check has a tolerance, whether you choose it on purpose or not. Choose it on purpose, with evidence:

1. **Collect labelled examples.** For each candidate check, gather replies a person has marked correct or wrong. The golden replies with your verdicts from the previous lessons are a start.
2. **Run the check on them.** Record, for each threshold or rule, how many correct replies it fails (false alarms) and how many wrong replies it passes (misses).
3. **Choose the tolerance that matches the risk.** For a policy assistant, a missed wrong answer is worse than a false alarm that a person reviews, so lean strict.
4. **Write it down** where the evaluation lives, with the reason and the date.

A documented tolerance for ShopHelp might read:

```text
Fact check (LLM-3 style), ShopHelp golden v1, prompt v1:
  Method:    each expected fact must appear in the answer after normalise():
             lower case, curly apostrophes, contractions, number words 1-5 and 30,
             "N to M" -> "N-M", whitespace.
  Plus:      yes/no polarity must not contradict the reference.
  Not used:  bag-of-words cosine (no threshold separates right from wrong on golden v1).
  Evidence:  11 answerable items; normalisation fixed G-03 without passing G-04.
  Reviewed:  2026-11-30
```

That record lets anyone reproduce the check, challenge the tolerance and see when it was last validated. Project 3's LLM-3 asks for exactly this.

### 10. A combined semantic verdict

No single semantic check is enough, but together they cover each other's gaps. For ShopHelp, a sensible semantic verdict for an answerable item is:

- **all expected facts present after normalisation**, and
- **no yes/no contradiction with the reference**.

Apply it to the run in Section 6: G-04 fails (a fact is missing), G-09 fails (contradiction), everything else passes, including G-07. G-07's extra claim about a free return label isn't a missing fact or a contradiction; it's an **addition** the policy doesn't support. Neither semantic check looks for additions. That needs a faithfulness check, which compares every statement in the answer against the policy: **Faithfulness and Relevance**, in Lecture 06 later today.

So after two scoring layers, ShopHelp's known defects line up like this:

- **Exact layer:** G-04 (invented range), G-06 (wrong rule), G-10 (malformed refs), G-12 (non-defined refusal).
- **Semantic layer:** G-04 again (missing fact), G-09 (contradiction).
- **Still undetected:** G-07 (unsupported addition).

Each layer catches different defects, which is exactly why you use more than one.

### 11. Semantic checks across repeated runs

Like exact checks, semantic checks run on every reply of every run against a live model. Two cautions specific to semantic checks:

- **Tolerance hides some variation, and that's intended.** A model that says "3-5" in some runs and "3 to 5" in others should pass every run. Don't count harmless wording variation as instability.
- **Similarity scores themselves vary across runs.** If you use a similarity score as a signal, report its range or average over runs, not one value. A single 0.71 means little when the next run gives 0.52.

And as always: when a semantic check fails, read the reply. Semantic checks have false alarms too, and the only way to find them is to look.

### 12. Common mistakes and how to spot them

- **Semantic checks where exact ones would do.** Symptom: a similarity score used to check a defined refusal message. Fix: exact first; semantic only for free-text meaning.
- **Normalising one side only.** Symptom: "3-5" in the fact never matches. Fix: normalise both the expected text and the answer.
- **Trusting a similarity score as correctness.** Symptom: a wrong digit passes at 0.75. Fix: pair similarity with fact and polarity checks.
- **Undocumented thresholds.** Symptom: nobody knows why 0.7 was chosen. Fix: record method, threshold, evidence and date.
- **Choosing a threshold without labelled examples.** Symptom: a threshold that fails correct answers and passes wrong ones. Fix: measure false alarms and misses on labelled replies first.
- **Ignoring contradictions.** Symptom: a "yes" answer passes because it contains the right phrase. Fix: add a polarity or contradiction check.
- **Loosening to silence false alarms.** Symptom: a check that no longer catches G-09. Fix: refine the rule and rerun it on known-bad replies.

## Practice Exercises

**Exercise 1: Cosine by hand (easy).** By hand, compute the bag-of-words cosine between "shipping is free over $50.00" and "free shipping over $50.00" (stop words: "is"). Then compute it between "shipping is free over $50.00" and "shipping is not free over $50.00" (treat "not" as a normal word). What do the two results tell you?

**Exercise 2: Extend normalisation (easy).** In your `l05_semantic.py` (leave the starter's `semantic.py` alone: Lecture 06 imports it), add two rules to `normalise`: "working days" becomes "business days", and "6" through "10" in words become digits. Write a reply for G-03 that only passes with the new rules, and prove that G-04 still fails.

*Hint: add the synonym before the number-word substitution, and check both directions of the comparison.*

**Exercise 3: Measure a threshold (medium).** Using the cosine values from Section 6 and your own correct/wrong labels, count false alarms and misses for thresholds 0.3, 0.5, 0.7 and 0.9. Present the counts in a short table, and write two sentences on whether cosine is usable as a pass/fail check for ShopHelp.

**Exercise 4: Paraphrases from an AI tool (medium, AI tool).**

1. **Prompt:** Paste G-05's question and reference into your AI tool:

   ```text
   Write 8 different correct answers to this question, each meaning exactly the
   same as the reference answer, with varied wording. Then write 4 answers that look
   similar but are wrong in one detail. Label each as CORRECT or WRONG.
   ```
2. **Review:** Check every label yourself against S-04. Relabel any the AI got wrong.
3. **Run:** For each answer, compute `facts_ok(["30 days", "delivery"], answer)`, `same_polarity(answer, reference)` and `cosine(answer, reference)`. Import them with `from semantic import facts_ok, same_polarity, cosine`: the ready-made copy doesn't print the whole table when imported, as `l05_semantic.py` does.
4. **Record:** Report false alarms and misses for the combined verdict (facts and polarity), and suggest one normalisation rule that would fix a false alarm without creating a miss.

**Exercise 5: Document the method for Project 3 (harder).** For the Expense Policy Assistant, choose five golden questions with variable wording. Implement a semantic check (normalisation plus at least one more technique), run it on at least 15 illustrative answers you write (at least 5 wrong), and write the documented tolerance in the format of Section 9, including evidence and what you chose *not* to use and why.

## Knowledge Check

**1. What two parts does every semantic assertion have?**

<details><summary>Answer</summary>

A comparison (what is compared with what, such as an answer with an expected fact or a reference) and a tolerance (how much difference is acceptable).
</details>

**2. Why does G-03 fail the raw fact check and pass the normalised one?**

<details><summary>Answer</summary>

The reply says "3 to 5 business days" and the expected fact is "3-5 business days". Normalisation turns "N to M" into "N-M" on both sides, so the fact matches.
</details>

**3. Calculate the cosine of {a: 1, b: 1} and {a: 1, b: 1, c: 1}.**

<details><summary>Answer</summary>

Dot product 1 + 1 = 2. Lengths √2 ≈ 1.414 and √3 ≈ 1.732. Cosine = 2 ÷ (1.414 × 1.732) ≈ 0.82.
</details>

**4. Why can't a cosine threshold separate ShopHelp's correct and wrong answers?**

<details><summary>Answer</summary>

Because word similarity measures how alike texts look, not whether they agree. A correct paraphrase with different words (G-01, 0.45) scores lower than a wrong answer that differs by one digit (G-04, 0.75).
</details>

**5. What false alarm did the first polarity check raise, and how was it fixed?**

<details><summary>Answer</summary>

G-10: its answer doesn't start with "yes" or "no", so its polarity was `None`, which didn't equal the reference's "no". The fix treats only a clear "yes" versus "no" as a mismatch, so an answer without a leading verdict passes.
</details>

**6. Which known defect do neither the exact nor the semantic checks catch, and why?**

<details><summary>Answer</summary>

G-07's unsupported "free return label". It isn't a missing fact, a wrong number or a contradiction; it's an addition. Catching additions needs a faithfulness check against the policy.
</details>

**7. Why is it important to document a semantic check's tolerance?**

<details><summary>Answer</summary>

So others can reproduce the check, review whether the tolerance is right and see what evidence it was based on. An undocumented tolerance can't be challenged or trusted.
</details>

## Glossary

- **Semantic assertion:** a check that an output means what it should, with a stated tolerance.
- **Tolerance:** how much difference a check accepts, as a rule or a threshold.
- **Normalisation:** removing harmless differences (case, contractions, number words) from both texts before comparing.
- **Synonym list:** a maintained mapping of phrases treated as equivalent.
- **Fuzzy matching:** measuring character-level similarity between strings.
- **Bag-of-words:** representing a text as counts of its words, ignoring order.
- **Cosine similarity:** a measure from 0 to 1 of how much two count vectors point in the same direction.
- **Dot product:** the sum of products of matching counts in two vectors.
- **Embedding:** a vector of numbers representing a text's meaning, produced by a trained model.
- **Entailment (natural language inference):** deciding whether one sentence follows from, contradicts or is neutral to another.
- **Polarity:** whether an answer says "yes" or "no".
- **Contradiction trap:** an answer that contains the expected words but means the opposite.
- **Threshold:** the score at which a similarity check switches from fail to pass.
- **False alarm and miss:** a correct answer failed by a check, and a wrong answer passed by it.

## Summary

- Semantic assertions check meaning with a stated tolerance. Use them only for free-text meaning, after the exact layer.
- Techniques range from normalisation (cheap, explainable) through synonyms, fuzzy matching, bag-of-words and embeddings, to entailment models and LLM judges (flexible, less predictable).
- `l05_semantic.py` showed normalisation passing G-03 ("3 to 5") while still failing G-04 ("1-3"): a tolerance that gains correct passes without losing true failures.
- Cosine similarity didn't separate right from wrong: correct G-01 scored 0.45 and wrong G-04 scored 0.75. **Similarity is not correctness.**
- A polarity check caught G-09's contradiction; its first version raised a false alarm on G-10, fixed by treating only a clear "yes" versus "no" as a mismatch.
- Choose tolerances from labelled examples and document method, threshold, evidence and date. G-07's unsupported addition still needs a faithfulness check.

## Additional Resources

- [Sentence Transformers: Semantic Textual Similarity](https://sbert.net/docs/usage/semantic_textual_similarity.html): computing embeddings for texts and comparing them with cosine similarity.
- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): grading methods for LLM output, including an example that uses embedding similarity to check answer consistency.
- [Beyond Accuracy: Behavioral Testing of NLP Models with CheckList (Ribeiro et al., ACL 2020)](https://arxiv.org/abs/2005.04118): why negation and small meaning-changing edits are a classic failure for language models and the checks built on them.
