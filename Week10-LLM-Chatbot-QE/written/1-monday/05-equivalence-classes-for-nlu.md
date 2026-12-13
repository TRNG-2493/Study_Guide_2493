# Equivalence Classes for NLU

> **Goes with:** Lecture 02 (*Testing Understanding (NLU)*), Topic 2, handout `02-testing-understanding-nlu.md`. **Folder:** `week10/1-monday/` (a copy of `handout/starter/1-monday`). **Files:** `l02_classes.py` (built in the lecture); `nlu.py` (starter); `l02_perturb_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** how Week 3's Equivalence Partitioning applies to natural-language input.
- **Build** equivalence classes of utterances for an intent, both by meaning and by type of variation.
- **Run** the handout's `l02_classes.py` and an extra perturbation script, `l02_perturb_extra.py`, to measure how well ShopBot keeps its intent across a class.
- **Distinguish** invariance tests (meaning stays the same) from directional tests (meaning changes), and write both.
- **Identify** boundaries in language input, such as entity formats, money thresholds and message length.
- **Report** results per class rather than per message, so one failure points to a whole missing class.

## Why This Matters

In the previous lesson, one test found that "Where is my parcel ORD-1005?" wasn't understood. The tempting fix was to add "parcel" to a keyword list. But shoppers also say "package", "delivery", "shipment" and "stuff I ordered". Fixing synonyms one bug report at a time never ends, and it never tells you how robust the bot really is.

You solved the same problem for numbers in Week 3. An amount field accepts infinitely many values, so you grouped them into **equivalence partitions**, values the system should treat the same, and tested a few from each group. Language input is even larger than a number range, so the same idea is even more valuable here. This lesson groups messages into classes the bot should handle the same way, tests representatives, and reports which classes fail.

This is a core skill for the Week 10 Epic's chatbot testing, and it carries straight into Tuesday's **Golden Dataset Construction**, where choosing which questions go into a reference set is an equivalence-class decision.

## The Concept

### 1. Equivalence Partitioning, revisited

Recall Week 3's definition. **Equivalence Partitioning** divides the input space into **partitions** (also called equivalence classes) such that every value in a partition should be handled the same way by the system. If one value in a partition works, the others should too; if one fails, the others probably do. So you test one or two **representatives** from each partition instead of every value.

For S-01's shipping rule, the partitions of the subtotal were:

- **Under $50.00:** pays $4.99. Representative: $45.00.
- **$50.00 or more:** free. Representative: $75.00.
- **Invalid:** negative or non-numeric. Representative: −$5.00.

Boundary Value Analysis then added the edges: $49.99 and $50.00.

The key words are *"should be handled the same way"*. A partition is defined by the **expected behaviour**, not by what the input looks like. That's what makes the idea work for language too.

### 2. Equivalence classes for language

For an NLU, "handled the same way" means: same intent, same entities, same next step. An **equivalence class of utterances** is a set of messages that should all produce the same understanding.

There are two useful ways to slice the space, and you need both.

**Slice 1: by meaning.** Every phrasing of "where is my order ORD-1005?" belongs to one class, because the bot should treat them all as `track_order` with `order_id` ORD-1005. There's one meaning class per intent (with its entities), plus classes for the two fallbacks.

**Slice 2: by type of variation.** Inside a meaning class, phrasings differ in systematic ways. Each *way* is a sub-class worth testing on its own, because NLU systems tend to fail on a whole kind of variation at once:

- **Case and punctuation:** "WHERE IS MY ORDER ORD-1005", "where is my order ord-1005!!"
- **Politeness and filler:** "Hi, could you please track ORD-1005 for me? Thanks"
- **Synonyms:** "parcel", "package" and "shipment" for order; "send back" for return; "voucher" for coupon.
- **Typos:** "Were is my ordr", "trak", "rteurn".
- **Word order:** "ORD-1005, where is my order?"
- **Abbreviations and slang:** "wheres my stuff", "pkg".
- **Length:** a three-word message and a long story with the question at the end.
- **Language mixing:** a sentence that switches between English and another language, common in many regions.
- **Entity format:** "ORD-1005", "ord-1005", "order 1005", "#1005".

**Analogy: sorting laundry.** You don't wash each sock separately, and you don't throw everything in together. You sort into loads that need the same treatment: whites, darks, delicates. Then you check one item from each load. Slice 1 is sorting by colour; slice 2 is sorting by fabric. A red silk shirt sits in both, and you'd better check both.

### 3. Valid and invalid classes

Week 3 split partitions into **valid** (the system should accept and process them) and **invalid** (the system should reject them). For a chatbot:

- **Valid classes** are the meaning classes for each intent: messages the bot should understand and answer.
- **Invalid or rejection classes** are messages the bot should refuse or redirect. They're just as important, because a bot that answers everything is as broken as one that answers nothing:
  - **Out of scope:** "Write me a poem", "What's the weather?" Expected: `OUT_OF_SCOPE`.
  - **About the shop but not in the policy:** "Can I pay with crypto?", "Do you price-match?" Expected: `NOT_FOUND`.
  - **Gibberish:** "asdfgh", "???". Expected: a fallback, not a crash and not a guess.
  - **Empty or whitespace only:** "" or "   ". Expected: rejected before it ever reaches the NLU (Week 7-style input validation in the API).
  - **Too long:** hundreds of words. Expected: a defined limit and a clear message.

The rejection classes are where many chatbots fail embarrassingly: a confident answer to a question nobody should answer. Test them deliberately.

### 4. Measuring a class: `l02_classes.py`

Start with slice 2 for one intent. Write a few representatives for each type of variation of `track_order`, and count how many ShopBot keeps as `track_order`. This is the file you build in Lecture 02, Topic 2, `week10/1-monday/l02_classes.py`. Here is its first part; Sections 6 and 7 add the rest:

```python
# l02_classes.py
import random
from nlu import parse

CLASSES = {
    "canonical":  ["Where is my order ORD-1005?", "Track ORD-1005"],
    "case/punct": ["WHERE IS MY ORDER ORD-1005", "where is my order ord-1005!!"],
    "politeness": ["Hi, could you please track ORD-1005 for me? Thanks"],
    "synonym":    ["Where is my parcel ORD-1005?", "Where's my package ORD-1005?"],
    "typo":       ["Were is my ordr ORD-1005?", "trak ORD-1005"],
}

print("Invariance (expected: track_order)")
for name, utterances in CLASSES.items():
    ok = sum(parse(u)["intent"] == "track_order" for u in utterances)
    print(f"  {name:<11} {ok}/{len(utterances)}")
```

- **`CLASSES`** is a dictionary of class name to representative messages. Writing classes as data makes them reviewable, and easy to extend when someone reports a new phrasing.
- **`sum(parse(u)["intent"] == "track_order" for u in utterances)`** counts the representatives that kept the intent, using the same `True`-counts-as-1 trick as `nlu.py`.
- **`f"{name:<11}"`** left-aligns the class name in an 11-character column so the table lines up.

**Predict by hand first.** You know the keywords for `track_order`: "track", "where is my order", "order status". Canonical: both contain a keyword, 2/2. Case/punct: lowercasing handles case, and the punctuation doesn't break "where is my order", 2/2. Politeness: "track" is present, 1/1. Synonym: neither "parcel" nor "package" is a keyword, and "where's" isn't "where is", 0/2. Typo: "Were is my ordr" and "trak" match nothing, 0/2.

The full file prints three blocks; here is the first (Sections 6 and 7 show the other two):

```text
python l02_classes.py
```

```text
Invariance (expected: track_order)
  canonical   2/2
  case/punct  2/2
  politeness  1/1
  synonym     0/2
  typo        0/2
```

The prediction matches. The handout's Topic 2 Your Turn 1 adds a sixth class, `"word order"`, with "ORD-1005, where is my order?". Predict it before you run it: "where is my order" is still a continuous phrase, so it keeps `track_order` (a quick `parse` call confirms intent `track_order`, confidence 1.0). Now read the result **per class**, not per message:

- Three classes are robust (four, with word order). You don't need fifty more tests of capital letters.
- **Synonyms fail completely.** That's one finding, not two: "ShopBot doesn't handle synonyms for *order*". It will also fail for "shipment", "delivery" and "stuff", whether or not you test them.
- **Typos fail completely.** Again one finding: "ShopBot has no tolerance for misspellings".

That's the power of classes. Two failing classes summarise what would otherwise be a long list of individual bug reports, and they point the developer at the real fix (a synonym list, a trained model, fuzzy matching) rather than at individual keywords.

### 5. Invariance tests and perturbations

There's a well-known framework for this kind of testing. Ribeiro and colleagues' paper *Beyond Accuracy: Behavioral Testing of NLP Models with CheckList* (best paper at ACL 2020) borrows behavioural testing from software engineering and applies it to language models. It describes three test types:

- **Minimum functionality tests (MFT):** simple cases the model must get right, like unit tests. Your canonical class is an MFT.
- **Invariance tests (INV):** change the input in a way that should *not* change the output, and check that the output stays the same. Case, politeness, synonyms and typos are invariance tests.
- **Directional expectation tests (DIR):** change the input in a way that *should* change the output in a known direction, and check that it does. Section 7 covers these.

The paper reports that practitioners using this approach created about twice as many tests and found almost three times as many bugs as those without it. The checklist of variation types is what makes the difference: it stops you testing only the phrasings you'd naturally type.

A **perturbation** is a small automatic change applied to an existing message: uppercase it, add a greeting, swap a word for a synonym, introduce a typo. Applying each perturbation to several base messages tests a variation type across *several intents at once*. This extra script is not in the handout; it builds on `nlu.py` and reuses the handout's `typo()` letter swap. (It keeps its own copy of `typo`, because importing `l02_classes.py` would run that file and print its whole report.) Create `week10/1-monday/l02_perturb_extra.py`:

```python
# l02_perturb_extra.py - perturbations across four intents (written lesson, builds on nlu.py)
import random
from nlu import parse

BASE = [   # (canonical message, expected intent)
    ("Where is my order ORD-1005?", "track_order"),
    ("Can I return ORD-1001?", "return_item"),
    ("Please cancel ORD-1002", "cancel_order"),
    ("Does the coupon SAVE10 work?", "apply_coupon"),
]
SYNONYMS = {"order": "package", "return": "send back", "cancel": "call off", "coupon": "voucher"}

def upper(t, rng):  return t.upper()
def polite(t, rng): return "Hi there! " + t + " Thanks so much."
def synonym(t, rng):
    for word, other in SYNONYMS.items():
        t = t.replace(word, other)
    return t
def typo(t, rng):   # the same letter swap as typo() in l02_classes.py
    words = t.split()
    i = rng.choice([n for n, w in enumerate(words) if len(w) > 3 and w.isalpha()])
    w = words[i]
    j = rng.randrange(len(w) - 1)
    words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)

rng = random.Random(42)
for change in (upper, polite, synonym, typo):
    results = []
    for text, intent in BASE:
        new = change(text, rng)
        results.append(parse(new)["intent"] == intent)
        if not results[-1]:
            print(f"  {change.__name__:<8} FAIL: {new!r} -> {parse(new)['intent']}")
    print(f"{change.__name__:<8} {sum(results)}/{len(results)} keep the intent")
```

How it works:

- **Each perturbation is a function** that takes a message and a random generator and returns a changed message. Keeping them as separate small functions means you can add a new variation type in two lines.
- **`synonym`** replaces words using the `SYNONYMS` table. "order" becomes "package"; "return" becomes "send back" (which happens to be a ShopBot keyword); "cancel" becomes "call off"; "coupon" becomes "voucher".
- **`typo`** picks one alphabetic word longer than three letters and swaps two neighbouring letters, the most common kind of typing slip. It uses `rng`, so the choice is random.
- **`random.Random(42)`** creates a generator with a fixed **seed**. A seed is the starting value for the random sequence; the same seed always gives the same sequence, so you and the reader get identical typos. Without a seed, every run would test different typos, and a failure might not repeat.
- **`change.__name__`** is the function's own name ("upper", "typo"), used to label the output.

```text
python l02_perturb_extra.py
```

```text
upper    4/4 keep the intent
polite   4/4 keep the intent
  synonym  FAIL: 'Where is my package ORD-1005?' -> out_of_scope
  synonym  FAIL: 'Please call off ORD-1002' -> out_of_scope
  synonym  FAIL: 'Does the voucher SAVE10 work?' -> out_of_scope
synonym  1/4 keep the intent
  typo     FAIL: 'hWere is my order ORD-1005?' -> not_in_policy
  typo     FAIL: 'Can I rteurn ORD-1001?' -> out_of_scope
typo     2/4 keep the intent
```

Now the classes are confirmed across four intents, not just tracking. Synonyms keep the intent only once in four, and that once was luck ("send back" happened to be a keyword). Typos keep it twice in four. Notice the typo in "hWere" gave `not_in_policy` rather than `out_of_scope`: the word "order" survived, so the shop-word check caught it. Different failure, same class.

A note on honesty: perturbations generate test *inputs*, but a person still decides the *expected* result. "Call off ORD-1002" really does mean cancel, so `cancel_order` is the right expectation. If a perturbation ever changes the meaning (a synonym that isn't really a synonym), the test is wrong, not the bot. Read the failing inputs before reporting them, exactly as Week 8 taught for AI-generated test data.

### 6. Seeds, sample size and what a class score means

`l02_perturb_extra.py` used one random typo per base message. A different seed would give different typos, and possibly a different score. The handout's `l02_classes.py` makes the same point from the other side: its last block generates five seeded typo variants of a single message.

```python
def typo(text, rng):
    words = text.split()
    i = rng.choice([n for n, w in enumerate(words) if len(w) > 3 and w.isalpha()])
    w = words[i]
    j = rng.randrange(len(w) - 1)
    words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)

rng = random.Random(42)
variants = [typo("Where is my order ORD-1005?", rng) for _ in range(5)]
kept = sum(parse(v)["intent"] == "track_order" for v in variants)
print(f"Seeded typos (seed 42): {kept}/5 keep the intent")
for v in variants:
    print("  ", v, "->", parse(v)["intent"])
```

Its part of the `python l02_classes.py` output:

```text
Seeded typos (seed 42): 0/5 keep the intent
   hWere is my order ORD-1005? -> not_in_policy
   Where is my odrer ORD-1005? -> out_of_scope
   Wehre is my order ORD-1005? -> not_in_policy
   hWere is my order ORD-1005? -> not_in_policy
   Where is my roder ORD-1005? -> out_of_scope
```

Notice the duplicate "hWere": five random draws from a short message can repeat. That's fine, as long as you understand what a score like this is:

- **"Typo: 2/4" or "0/5" is a sample, not a measurement of the whole class.** With four samples, the true rate could easily be anywhere from about 20% to 80%. To estimate it well, you'd run many seeds or many typos per message.
- **The seed makes the sample repeatable**, so a failure you report can be reproduced by the developer, and a fix can be checked against the same inputs. Create `rng = random.Random(42)` once, before the list; created inside the loop, it would give the same typo five times (the handout's Common Problems table lists this mistake).
- **For finding defects, small samples are enough.** One clear typo failure proves the bot has no typo tolerance (DEF-NLU-02). For *measuring* robustness (to compare two versions, say), you need larger samples, without duplicates.

That distinction, finding versus measuring, is central to **Non-Deterministic Test-Oracle Challenges**, today's last lesson.

### 7. Directional tests: when the meaning should change

Invariance tests check that harmless changes don't change the result. **Directional tests** check that meaningful changes *do*. The most important one for chatbots is **negation**: adding "not" or "don't" often reverses what the user wants.

The middle block of `l02_classes.py` holds three directional rows. Each adds words that change or negate the meaning; the shopper clearly wants to cancel, so the intent must be `cancel_order` even though the word "return" appears:

```python
DIRECTIONAL = [
    ("Cancel ORD-1002", "cancel_order"),
    ("Not a return. Cancel ORD-1002", "cancel_order"),
    ("I don't want to return it, I want to cancel ORD-1002", "cancel_order"),
]
print("Directional (meaning changes, so the intent must follow)")
for text, expected in DIRECTIONAL:
    got = parse(text)["intent"]
    print(f"  {'PASS' if got == expected else 'FAIL'} {got:<13} {text}")
```

Its part of the `python l02_classes.py` output:

```text
Directional (meaning changes, so the intent must follow)
  PASS cancel_order  Cancel ORD-1002
  FAIL return_item   Not a return. Cancel ORD-1002
  FAIL return_item   I don't want to return it, I want to cancel ORD-1002
```

The confidence tells the rest of the story (the handout's Topic 2 Your Turn 4):

```text
python -c "from nlu import parse; print(parse('Not a return. Cancel ORD-1002'))"
```

```text
{'intent': 'return_item', 'confidence': 0.5, 'entities': {'order_id': 'ORD-1002'}}
```

**By hand:** both longer messages contain "return" and "cancel", so `return_item` and `cancel_order` tie with one hit each. Confidence is 0.5, and the tie goes to `return_item` because it comes first in the `INTENTS` dictionary. The shopper said, in plain words, *not* a return, and the bot starts a return.

Keyword matchers are notoriously weak on negation: they see the word "return" and ignore the "don't" in front of it. Trained models are better but not immune. This is why negation deserves its own class in every chatbot test plan. Other directional changes worth a class:

- **Changing the entity:** "Cancel ORD-1002" versus "Cancel ORD-1005" should give different answers (processing versus already shipped).
- **Changing the amount across a boundary:** "$49.99" versus "$50.00" should flip the shipping answer.
- **Changing the subject:** "Can *I* return it?" versus "Can *my friend* return it?" may need different handling.

### 8. Boundaries in language input

Week 3 always paired Equivalence Partitioning with **Boundary Value Analysis**, and the pairing still holds. Language input has several kinds of boundary:

- **Entity format boundaries:** ORD- plus exactly four digits. "ORD-999" and "ORD-10000" sit just outside; the previous lesson showed both give no entity.
- **Business-rule boundaries inside messages:** "$49.99" and "$50.00" for S-01; deliveries 30 and 31 days ago for S-04. A chatbot must respect the same boundaries as the checkout.
- **Length boundaries:** the shortest acceptable message (one character?) and the longest (the API's limit). Project 3 sets 1 to 500 characters after trimming, so the boundary tests are 0, 1, 500 and 501.
- **Confidence boundaries:** if the bot uses a confidence threshold (say, ask for clarification below 0.6), test just above and just below it.

Boundaries are where off-by-one errors live, in chatbots as everywhere else. A class test with only "typical" messages will never find them.

### 9. Choosing representatives and how many

You can't test every class with fifty messages, so decide by risk:

- **High-traffic intents** (tracking, returns) get more representatives per class; rare intents get fewer.
- **Classes with known weaknesses** (synonyms, typos, negation for a keyword bot) get more, so a fix can be measured.
- **Rejection classes** always get at least two or three representatives each, because a false answer to an out-of-scope question is high-impact.
- **Real phrasings beat invented ones.** If you have logs of real customer messages (handled with care for privacy), sample representatives from them. They contain the slang, typos and mixed languages that testers forget.

A practical starting point for ShopBot: two or three representatives for each variation class of each of the three order intents, two per class for the others, and three per rejection class. That's roughly a hundred messages, which run in well under a second against a stand-in.

### 10. Classes for an LLM-based bot

When the model does the understanding, the classes stay the same; only the expected weaknesses change:

- **Synonyms and typos** are usually handled much better by an LLM than by keyword rules, because the model has seen many ways of saying the same thing. Still test them; "usually" isn't "always".
- **Negation and subtle directional changes** remain a risk, and so do confusable intents.
- **Rejection classes** become *more* important. An LLM's natural tendency is to be helpful and answer anything, so "Write me a poem" may get a poem unless the instructions and tests hold the line.
- **Each class result becomes a rate over runs.** Because replies vary, you run each representative several times and report the share that behaved correctly.

The class list you build today is reusable: the same `CLASSES` dictionary can be pointed at the LLM version on Tuesday.

### 11. Reporting by class

A class-based report answers the question a product owner actually asks: "*How* robust is the bot, and where are the gaps?" A good format:

```text
Intent: track_order                     ShopBot v1, nlu.py keyword rules
Class           Result   Notes
canonical       2/2
case/punct      2/2
politeness      1/1
synonym         0/2      "parcel", "package" not recognised   -> DEF-NLU-01
typo            0/2      no misspelling tolerance (seeded: 0/5, seed 42) -> DEF-NLU-02
word order      1/1      (Your Turn 1 class)
negation        n/a      see cancel_order: "Not a return. Cancel ORD-1002" starts a return -> DEF-NLU-03
```

Each failing class becomes one defect with representative examples, not one defect per message. When the developer fixes DEF-NLU-01, the whole synonym class is retested, including representatives they didn't see, which shows whether the fix was general or just a patch for the examples.

### 12. Classes and the flow map together

Equivalence classes and the flow map from **Conversation Flow Mapping** answer different questions, and they fit together neatly:

- The **flow map** says *which transitions* exist: START -> CHECK_ORDER, ASK_ORDER -> CHECK_ORDER, and so on.
- The **classes** say *which phrasings* should trigger each transition.

So every transition caused by a user message has its own set of classes. START -> CHECK_ORDER is triggered by "asks to return with order id", and that event has synonym, typo, politeness and negation classes of its own. ASK_ORDER -> CHECK_ORDER is triggered by "gives order id", and its classes are mostly about entity format: "ORD-1001", "ord-1001", "order 1001", "#1001", "It's ORD-1001, thanks".

That gives you a two-dimensional coverage picture: transitions down one side, variation classes across the top, and a pass rate in each cell. You don't need every cell filled. You do need to know which cells are empty and decide, by risk, which to fill. A grid like this also makes a powerful conversation with the product owner, because it shows at a glance where the bot is strong and where users will struggle.

### 13. Common mistakes and how to spot them

- **Testing only the phrasings you would type.** Symptom: every test is a tidy, complete sentence. Fix: use the variation checklist from Section 2.
- **One bug per failing message.** Symptom: a dozen synonym bugs. Fix: report the class, with examples.
- **Patching the examples.** Symptom: the exact test messages pass after a fix, but new synonyms still fail. Fix: keep some representatives back and test the fix against them.
- **Unseeded random inputs.** Symptom: a failure that can't be reproduced. Fix: seed every random perturbation.
- **Forgetting rejection classes.** Symptom: the bot happily answers questions it should refuse. Fix: give every rejection class representatives.
- **Wrong expected results from perturbations.** Symptom: a "failure" where the perturbation changed the meaning. Fix: read every failing input before reporting it.
- **Invariance only.** Symptom: no negation or boundary tests. Fix: add directional tests for every meaningful change.

## Practice Exercises

**Exercise 1: Classes by hand (easy).** For the `return_item` intent with an order ID, write one representative for each of the nine variation types in Section 2. Predict which ones ShopBot will get right, then check them with `parse`.

**Exercise 2: Add a perturbation (easy).** Add a function `no_punct(t, rng)` to `l02_perturb_extra.py` that removes all question marks, commas and full stops. Predict the score before you run it. Then add `shout(t, rng)` that adds "!!!" to the end. Do either change any results?

*Hint: think about what `\b` in the order ID pattern needs on each side.*

**Exercise 3: Rejection classes (medium).** Write a `REJECT` dictionary with three classes (out of scope, not in policy, gibberish) and three representatives each. Write the expected intent for each class and measure ShopBot as `l02_classes.py` does, in a new file `l02_reject_extra.py`. Which class is weakest?

**Exercise 4: Generate representatives with an AI tool (medium, AI tool).**

1. **Prompt:** Paste this into your AI tool:

   ```text
   A shop chatbot has the intent "cancel_order" (cancel an order before it ships).
   Write 3 example messages for each of these variation types: synonyms, typos,
   slang or abbreviations, very long messages, negation that keeps the meaning,
   negation that changes the meaning. Every message must include the order ID ORD-1002.
   Label each message with its type. Return a plain list.
   ```
2. **Review:** Check every message. Is the label right? Does the "negation that keeps the meaning" really keep it? Remove any message whose correct intent you can't decide; that's a question for the product owner, not a test.
3. **Run:** Add the reviewed messages as classes in a new file, `l02_cancel_classes_extra.py`, built like the first block of `l02_classes.py` (leave `l02_classes.py` itself as it is), with `cancel_order` as the expected intent where it applies, and run it.
4. **Record:** Report results per class, and note how many of the AI's messages you removed or relabelled.

**Exercise 5: Measure, don't just find (harder).** Change `l02_perturb_extra.py` so the `typo` class runs 25 times per base message, using seeds 0 to 24. Print the overall typo pass rate. Then run it again with seeds 100 to 124. How different are the two rates? Write two sentences on how many samples you'd need before reporting a typo robustness figure to the product owner.

## Knowledge Check

**1. What makes a set of messages an equivalence class for an NLU?**

<details><summary>Answer</summary>

The bot should handle them all the same way: same intent, same entities and same next step. Classes are defined by expected behaviour, not by how the messages look.
</details>

**2. What are the two ways of slicing the language input space, and why do you need both?**

<details><summary>Answer</summary>

By meaning (one class per intent and per fallback) and by type of variation (case, synonyms, typos, word order and so on). NLUs tend to fail on a whole kind of variation at once, so you test each variation type inside each meaning class.
</details>

**3. In `l02_classes.py`, why is "synonym 0/2" reported as one finding rather than two?**

<details><summary>Answer</summary>

Because both failures have the same cause: ShopBot has no synonyms for "order". Other synonyms will fail the same way, so the finding is about the class, with the two messages as examples.
</details>

**4. What is the difference between an invariance test and a directional test?**

<details><summary>Answer</summary>

An invariance test changes the input in a way that should not change the output (adding "please", changing case) and checks the output stays the same. A directional test makes a change that should alter the output in a known way (adding "not", crossing a boundary) and checks that it does.
</details>

**5. Why do `l02_classes.py` and `l02_perturb_extra.py` use `random.Random(42)`?**

<details><summary>Answer</summary>

The fixed seed makes the random typos the same on every run, so results are repeatable, failures can be reproduced and a fix can be checked against the same inputs.
</details>

**6. Why did "Not a return. Cancel ORD-1002" become `return_item`?**

<details><summary>Answer</summary>

"return" and "cancel" each matched one keyword, so the intents tied at confidence 0.5. The tie went to `return_item` because it comes first in `INTENTS`. The keyword rules ignore the negation.
</details>

**7. Name two kinds of boundary in chatbot input.**

<details><summary>Answer</summary>

Any two of: entity format boundaries (ORD-999, ORD-10000), business-rule boundaries inside messages ($49.99 versus $50.00), message length boundaries (0, 1, 500, 501 characters) and confidence thresholds.
</details>

**8. How do the flow map and the equivalence classes combine into one coverage picture?**

<details><summary>Answer</summary>

Each transition triggered by a user message gets its own variation classes. Transitions down one side and classes across the top form a grid, with a pass rate in each cell, so you can see which combinations are tested and decide by risk which gaps to fill.
</details>

## Glossary

- **Equivalence Partitioning:** dividing inputs into groups the system should handle the same way, and testing representatives.
- **Equivalence class of utterances:** messages that should produce the same intent, entities and next step.
- **Representative:** a message chosen to stand for its class in tests.
- **Valid class:** messages the bot should understand and answer.
- **Rejection class:** messages the bot should refuse or redirect, such as out-of-scope requests.
- **Variation type:** a systematic way phrasings differ, such as synonyms or typos.
- **Minimum functionality test (MFT):** a simple case the system must get right.
- **Invariance test (INV):** a change that should not alter the output.
- **Directional expectation test (DIR):** a change that should alter the output in a known way.
- **Perturbation:** a small automatic change applied to an existing test input.
- **Seed:** the starting value of a random sequence; the same seed gives the same sequence.
- **Negation:** words such as "not" or "don't" that reverse meaning.
- **Boundary Value Analysis:** testing at and around the edges of partitions.

## Summary

- Week 3's Equivalence Partitioning works for language: group messages the bot should handle the same way, and test representatives.
- Slice the space **by meaning** (one class per intent and fallback) and **by variation type** (case, politeness, synonyms, typos, word order, length, language mixing, entity format).
- The handout's `l02_classes.py` showed three robust classes and two failing ones (**synonym 0/2, typo 0/2**: DEF-NLU-01 and DEF-NLU-02), and its seeded typos kept the intent 0/5 times; `l02_perturb_extra.py` confirmed the same weaknesses across four intents with seeded, repeatable perturbations.
- Invariance tests check that harmless changes don't matter; directional tests check that meaningful ones do. The directional rows in `l02_classes.py` showed "Not a return. Cancel ORD-1002" starting a return (DEF-NLU-03).
- Language has boundaries too: entity formats, money thresholds, message lengths and confidence thresholds.
- Report by class, keep rejection classes in every plan, and read every failing generated input before reporting it.

## Additional Resources

- [Beyond Accuracy: Behavioral Testing of NLP Models with CheckList (Ribeiro et al., ACL 2020)](https://arxiv.org/abs/2005.04118): the MFT, invariance and directional test types, and why a checklist of capabilities finds more bugs.
- [Dialogflow ES: Create an agent](https://docs.cloud.google.com/dialogflow/docs/quick/build-agent): training phrases, the examples an NLU learns each intent from, and why varied phrasings matter.
