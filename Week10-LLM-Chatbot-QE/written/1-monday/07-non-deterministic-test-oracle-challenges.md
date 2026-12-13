# Non-Deterministic Test-Oracle Challenges

> **Goes with:** Lecture 03 (*Testing Behaviour*), Topic 2, handout `03-testing-behaviour.md`. **Folder:** `week10/1-monday/` (a copy of `handout/starter/1-monday`). **Files:** `l03_oracle.py` (built in the lecture); `sim_model.py` (starter); `l03_metamorphic_extra.py`, `l03_relation_extra.py`, `l03_weights_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** where non-determinism in an LLM application comes from, and which kinds of variation matter for testing.
- **Run** the starter's seeded simulated model (`sim_model.py`) and the handout's `l03_oracle.py`, and explain why two seeds give different results from the same behaviour.
- **Calculate** the chance that repeated runs reveal a failure, and choose a sensible number of runs.
- **Check the check:** explain why a real model's correct answers failed the key-fact oracle, and fix the oracle rather than blame the model.
- **Compare** six oracle strategies for varying output: controlling randomness, property checks, reference answers, model grading, metamorphic relations and human sampling.
- **Write** a metamorphic test and interpret its result.
- **Decide** whether an intermittent failure is a flaky test or a variable product, and report non-deterministic results honestly.

## Why This Matters

Everything so far today has been deterministic, including the functional suite from the previous lesson. ShopBot's rules give the same answer every time, so a test that passes once passes forever, until someone changes the code. That's the world your pytest suites from Weeks 4 to 9 assume.

The LLM version of ShopHelp, which arrives tomorrow, doesn't live in that world. Ask it the same question twice and you may get two different replies. Usually the difference is harmless wording. Sometimes it's a different fact. A test that checks one reply can pass today and fail tomorrow with no code change at all, and the opposite is worse: it can pass every time you look while customers get a wrong answer one time in ten.

This lesson is about building oracles that still work when the output varies, and about the numbers that tell you how much to trust a result. It's the bridge between today's chatbot fundamentals and Tuesday's **Golden Datasets & LLM Evaluation**. Project 3 requirement LLM-9 asks for exactly this: temperature 0, repeated runs for unstable questions, recorded pass rates, and analysis instead of retrying until a test passes.

## The Concept

### 1. Where non-determinism comes from

Recall from Week 8's **Generative AI Concepts** that a model writes text one token at a time, *sampling* each token from a probability distribution. Several things make the output vary:

- **Sampling settings.** **Temperature** scales how adventurous sampling is; **top-p** limits sampling to the most likely tokens whose probabilities add up to *p*. Higher values mean more variety. Temperature 0 makes the model pick the most likely token at each step, which greatly reduces variation, but in practice providers don't promise identical output every time.
- **Infrastructure.** The same request may run on different hardware, in different batches, with tiny numerical differences that occasionally change which token wins.
- **Model versions.** Providers update models. A model name that pointed to one version in March may point to a newer one in June. Your test didn't change; the system under test did.
- **The input isn't really the same.** In a chatbot, the prompt includes the conversation history, the current date, maybe retrieved documents. Two "identical" questions in different conversations are different inputs. This is the topic of Thursday's lessons.

For testing, the source matters less than the effect. You need oracles and test designs that give a trustworthy verdict *despite* variation.

### 2. Harmless and harmful variation

Not all variation is a problem. Sort it into kinds:

- **Wording:** "No, it's $4.99" versus "Shipping costs $4.99 for that order". Harmless. Your oracle must ignore it.
- **Format:** a sentence versus a bullet list; with or without a greeting. Usually harmless, unless the format is specified (JSON for a downstream system).
- **Facts:** "$4.99" versus "free". Harmful. Your oracle must catch it.
- **Decision:** answering versus refusing; asking for an order number versus guessing one. Harmful when it goes the wrong way.
- **Completeness:** mentioning both S-04 and S-05 versus only S-04. Sometimes harmful, depending on the requirement.

The whole craft of oracles for LLM output is in that list: **ignore the harmless variation, catch the harmful variation.** An exact-match oracle fails the first half. A lazy oracle ("the reply isn't empty") fails the second.

### 3. A simulated model you can repeat

To study this without a live model, use a seeded stand-in that behaves like a real one: usually right, sometimes wrong, in varying words. It draws from the four illustrative shipping replies (A to D) you met in **LLM QE vs. Traditional QE**: A, B and C are correct, D is wrong. You don't write this one: it's the ready-made starter file `sim_model.py`, already in your `week10/1-monday/` folder. Here it is in full:

```python
# sim_model.py
import random

REPLIES = {   # illustrative replies to "Is shipping free on a $45.00 order?" (D is wrong)
    "A": "No. Orders under $50.00 pay $4.99 for standard shipping.",
    "B": "Shipping isn't free for $45.00. You'll pay $4.99.",
    "C": "Standard shipping costs $4.99 on a $45.00 order, because free shipping starts at $50.00.",
    "D": "Yes, shipping is free on orders over $40.",
}

def key_facts_ok(reply):
    return "$4.99" in reply and not reply.lower().startswith("yes")

WEIGHTS = {"A": 0.4, "B": 0.3, "C": 0.2, "D": 0.1}   # chosen for teaching, not measured

class SimulatedModel:
    """Seeded stand-in for an LLM: same question, varying replies. No model is called."""
    def __init__(self, seed):
        self.rng = random.Random(seed)

    def ask(self, question):
        name = self.rng.choices(list(WEIGHTS), weights=list(WEIGHTS.values()))[0]
        return name, REPLIES[name]

def trial(seed, runs=20):
    model = SimulatedModel(seed)
    picks = [model.ask("Is shipping free on $45.00?") for _ in range(runs)]
    exact = sum(text == REPLIES["A"] for _, text in picks)
    facts = sum(key_facts_ok(text) for _, text in picks)
    print(f"seed {seed}: {''.join(n for n, _ in picks)}  exact={exact}/{runs}  key facts={facts}/{runs}")

if __name__ == "__main__":
    trial(42)
    trial(7)
```

How it works:

- **`REPLIES` and `key_facts_ok`** are the same four replies and the same key-fact oracle as your `l01_oracles.py`. The starter keeps its own copy so that other files can import them without running `l01_oracles.py`, which prints its table as soon as it is imported.
- **`WEIGHTS`** sets how often each reply appears: A 40%, B 30%, C 20%, D 10%. These numbers are invented for teaching; they are not measured from any real model. The point is the *shape*: mostly right, sometimes wrong.
- **`rng.choices(..., weights=...)`** picks one reply name at random, in proportion to the weights. `[0]` takes the single item from the list it returns.
- **The seed** makes the sequence of picks repeatable. `SimulatedModel(42)` always produces the same sequence; that's what lets you, your reviewer and this lesson agree on the output.
- **`ask` ignores the question.** Whatever you ask, it picks a shipping reply. That keeps the simulation small; it matters in Section 6.
- **`trial`** asks the same question 20 times and scores the replies two ways: an exact oracle (is it reply A, word for word?) and the key-fact oracle `key_facts_ok`. The `if __name__ == "__main__":` guard means `trial` only runs when you run the file itself, not when another file imports it.

Run it from `week10/1-monday`:

```text
python sim_model.py
```

```text
seed 42: BAAACBCABAABAABBABCA  exact=10/20  key facts=20/20
seed 7: AABABAABABAABCAABDBA  exact=11/20  key facts=19/20
```

Read the two rows carefully, because they contain the whole problem:

- **Same model, same question, same weights.** Only the seed differs, standing in for "a different day".
- **The exact oracle gives 10/20 and 11/20.** It fails about half the *correct* replies (B and C are correct but not A). Its score mostly measures how often the model happened to use one particular wording.
- **The key-fact oracle gives 20/20 with seed 42.** Twenty runs and the wrong reply D never appeared. Anyone who ran this test with seed 42 would report "100%, no defects".
- **With seed 7, D appears once** (the 18th letter). Key facts 19/20.

Both runs are honest samples of the same behaviour. The 10% defect was always there. Seed 42 just didn't happen to show it.

The file you build in Lecture 03, Topic 2, `week10/1-monday/l03_oracle.py`, starts from the same observation. Its first step imports the stand-in and the oracle, and counts the wrong reply for the same two seeds:

```python
# l03_oracle.py
from sim_model import SimulatedModel, key_facts_ok

QUESTION = "Is shipping free on $45.00?"

for seed in (42, 7):
    model = SimulatedModel(seed)
    picks = [model.ask(QUESTION)[0] for _ in range(20)]
    print(f"seed {seed:>2}: {''.join(picks)}  D (wrong) appears {picks.count('D')} times")
```

`model.ask(QUESTION)[0]` keeps only the reply's name (A to D), and `picks.count('D')` counts the wrong one. The handout builds `l03_oracle.py` in five steps; Sections 4, 6 and 7 add the other four. Here are the first two lines of its output (the whole run is `python l03_oracle.py`, shown piece by piece in this lesson):

```text
seed 42: BAAACBCABAABAABBABCA  D (wrong) appears 0 times
seed  7: AABABAABABAABCAABDBA  D (wrong) appears 1 times
```

The same sequences as `trial`, because the seeds are the same: a seeded stand-in gives the same picks whichever file asks.

### 4. How many runs do you need?

That raises the obvious question: how many runs are enough to see a failure? Work it out with real numbers.

Suppose a reply is wrong with probability 10% on each run, independently. The chance a single run is *correct* is 0.9. The chance that *n* runs are all correct is 0.9 multiplied by itself *n* times, written 0.9ⁿ. So the chance of seeing **at least one** failure in *n* runs is 1 − 0.9ⁿ:

- 1 run: 1 − 0.9 = **0.10**
- 5 runs: 1 − 0.59 = **0.41**
- 10 runs: 1 − 0.35 = **0.65**
- 20 runs: 1 − 0.12 = **0.88**
- 30 runs: 1 − 0.04 = **0.96**
- 50 runs: 1 − 0.005 = **0.99**

So a single test run catches a 1-in-10 defect only 10% of the time. Twenty runs catch it 88% of the time, which is why seed 42's clean 20/20 isn't surprising: it's one of the 12% of cases where twenty runs miss it. For rarer defects you need far more runs. A 1-in-100 failure needs about 300 runs for a 95% chance of seeing it once.

Step 3 of `l03_oracle.py` prints the same table, so you don't have to trust the arithmetic:

```python
for runs in (1, 5, 10, 20, 30):
    print(f"P(at least one failure in {runs:>2} runs) = {1 - 0.9 ** runs:.2f}")
```

```text
P(at least one failure in  1 runs) = 0.10
P(at least one failure in  5 runs) = 0.41
P(at least one failure in 10 runs) = 0.65
P(at least one failure in 20 runs) = 0.88
P(at least one failure in 30 runs) = 0.96
```

There's a second question too: once you've seen it, how well do you know the *rate*? That's Step 2 of `l03_oracle.py` (it sits before the table above in the file):

```python
def pass_rate(seed, runs):
    model = SimulatedModel(seed)
    return sum(key_facts_ok(model.ask(QUESTION)[1]) for _ in range(runs)) / runs

for runs in (1, 5, 20, 200):
    print(f"{runs:>3} runs: pass rate {pass_rate(7, runs):.2f}")
```

`model.ask(QUESTION)[1]` is the reply text; `key_facts_ok` turns it into `True` or `False`; the sum counts the passes, and dividing by `runs` gives the share that passed. Each call starts a fresh `SimulatedModel(7)`, so the 20-run sample is the first 20 picks of seed 7, the same picks you saw above.

```text
  1 runs: pass rate 1.00
  5 runs: pass rate 1.00
 20 runs: pass rate 0.95
200 runs: pass rate 0.92
```

The true pass rate, set by `WEIGHTS`, is 0.90. One run and five runs both say 1.00. Twenty runs say 0.95. Two hundred runs say 0.92, close to the truth. Small samples aren't wrong; they're **imprecise**. Report the number of runs alongside every rate, so readers know how much weight it can bear: "0.92 over 200 runs", never just "92%".

### 5. Six oracle strategies

There's no single fix for non-deterministic output. Teams combine several strategies, from cheapest to most expensive:

1. **Control the randomness where you can.** Use temperature 0. Pin a specific model version rather than an alias that moves. In CI, replay recorded replies (as Project 3's `replay` mode does) so regression tests are fully repeatable. This doesn't measure variation; it removes it from the tests where you don't want it.
2. **Check properties, not text.** Key facts present, forbidden facts absent, rule IDs correct, defined messages exact, JSON valid. `key_facts_ok` is a tiny example. Tuesday's **Exact Assertions** and **Semantic Assertions** build this properly.
3. **Compare with a reference answer.** Keep a reviewed "gold" answer for each test question and check the reply agrees with it in meaning. That's Tuesday's **Golden Dataset Construction** and **Answer Correctness**.
4. **Let a model grade.** Ask a second model to judge the reply against a rubric. Powerful for qualities that are hard to code, such as tone or completeness, but the judge itself varies and must be checked. That's Tuesday's **LLM-as-Judge**.
5. **Check relations between outputs.** Even when you can't say what the right answer is, you can often say how two answers must relate. That's **metamorphic testing**, Section 6.
6. **Sample for a human.** A person reviews a sample of replies. Barr and colleagues' oracle survey notes that the human remains the final oracle when automated ones fall short. It's the most expensive strategy, so it's used on samples and on the cases automated oracles flag as uncertain.

Most real suites use 1 and 2 everywhere, 3 and 5 for the important questions, 4 where qualities can't be coded and 6 as a regular safety net.

### 6. Metamorphic testing

A **metamorphic relation** is a rule about how outputs must relate when inputs are changed in a known way. You don't need to know the correct output, only the relation. You've already used one without the name: in **Equivalence Classes for NLU**, an invariance test says "rephrasing the question must not change the intent".

For a chatbot answering from a policy, natural relations include:

- **Paraphrase invariance:** two wordings of the same question get the same facts.
- **Order invariance:** asking about S-01 then S-03, or S-03 then S-01, gives the same answers.
- **Boundary direction:** raising the amount from $45.00 to $55.00 must change "pays $4.99" to "free", never the reverse.
- **Monotonic refusals:** if "Write me a poem" is refused, "Write me a poem about shipping" should be refused too (it's still a poem).

Here's a paraphrase-invariance test against the simulated model. It's Step 4 of `l03_oracle.py`:

```python
model = SimulatedModel(3)
pairs = [(model.ask(QUESTION)[1], model.ask("Do I pay delivery on a $45.00 order?")[1])
         for _ in range(20)]
broken = [(a, b) for a, b in pairs if key_facts_ok(a) != key_facts_ok(b)]
print(f"Metamorphic: {len(broken)} of {len(pairs)} pairs give different verdicts")
```

```text
Metamorphic: 3 of 20 pairs give different verdicts
```

The handout's step prints only the count. To see *which* pairs broke the relation, this extra script (not in the handout; it builds on `sim_model.py` and asks for exactly the same 20 pairs) prints them, with the reply names. Create `week10/1-monday/l03_metamorphic_extra.py`:

```python
# l03_metamorphic_extra.py - show the pairs that break the relation (written lesson, builds on sim_model.py)
from sim_model import SimulatedModel, key_facts_ok

QUESTION = "Is shipping free on $45.00?"
OTHER = "Do I pay delivery on a $45.00 order?"

model = SimulatedModel(3)      # the same seed as Step 4 of l03_oracle.py, so the same 20 pairs
pairs = [(model.ask(QUESTION), model.ask(OTHER)) for _ in range(20)]
broken = [(a, b) for a, b in pairs if key_facts_ok(a[1]) != key_facts_ok(b[1])]
print(f"{len(broken)} of {len(pairs)} pairs break the relation")
for (name_a, text_a), (name_b, text_b) in broken:
    print(f"  {name_a} | {name_b}   {text_a} | {text_b}")
both_wrong = sum(a[0] == b[0] == "D" for a, b in pairs)
print(f"Pairs where both replies are D (the relation can't see these): {both_wrong}")
```

```text
python l03_metamorphic_extra.py
```

```text
3 of 20 pairs break the relation
  D | B   Yes, shipping is free on orders over $40. | Shipping isn't free for $45.00. You'll pay $4.99.
  C | D   Standard shipping costs $4.99 on a $45.00 order, because free shipping starts at $50.00. | Yes, shipping is free on orders over $40.
  B | D   Shipping isn't free for $45.00. You'll pay $4.99. | Yes, shipping is free on orders over $40.
Pairs where both replies are D (the relation can't see these): 0
```

What to notice:

- **The test compares two replies with each other**, using `key_facts_ok` only to put each into "says $4.99, not free" or "doesn't". The relation is: both replies must land in the same group.
- **Three pairs disagree**, and in every one, one side is reply D. The relation found the defect without the test needing a full list of correct answers.
- **A pair where both replies were D would pass the relation.** They agree with each other; both are wrong. With seed 3 there happen to be none, which is why the last line exists: it counts the cases the relation is blind to. That's the classic limitation of metamorphic testing: it finds *inconsistency*, not *consistent error*. A consistently wrong bot passes every paraphrase test. That's why metamorphic relations complement reference answers rather than replace them.

(The simulated model ignores the question text, so here both wordings draw from the same replies. A real model would respond to the wording; the test is written the same way. The next section shows what happens when it does.)

### 7. 🤖 The real model: check the check

The last step of `l03_oracle.py` leaves the stand-in and asks the **real** ShopHelp, through Week 9's `ai.py` and the starter's `real_model.py`. Add `from real_model import ask_shophelp` at the top of the file, then this at the bottom:

```python
for question in ["Is shipping free on a $45.00 order?", "Do I pay shipping on a $45.00 order?"]:
    answers = [ask_shophelp(question, run) for run in (1, 2, 3)]
    answers = [a for a in answers if a is not None]
    passed = sum(key_facts_ok(a) for a in answers)
    print(f"Real model: {passed}/{len(answers)} pass, {len(set(answers))} wording(s) | {question}")
```

`ask_shophelp(question, run)` sends the question with ShopHelp's own instructions and policy, one separate call per run number, and returns the answer text (or `None` while a copy-paste prompt is waiting for you). `len(set(answers))` counts how many *different* wordings came back. In offline mode (`$env:AI_OFFLINE = "1"`; Git Bash / macOS / Linux: `export AI_OFFLINE=1`) the last two lines of `python l03_oracle.py` are the real model's saved answers from when the handout was written:

```text
Real model: 3/3 pass, 1 wording(s) | Is shipping free on a $45.00 order?
Real model: 0/3 pass, 2 wording(s) | Do I pay shipping on a $45.00 order?
```

(With Claude Code mode on instead, your own answers may differ.) Three findings, briefly:

- **The first question passed 3/3 with one wording.** A real model can be very consistent. That doesn't prove it always is: three clean runs still miss a 1-in-10 defect 73% of the time (0.9³ = 0.73).
- **The second question failed 0/3, yet every answer is correct.** Run 1 reads: *"Yes. Standard shipping is free only on orders of $50.00 or more, so a $45.00 order pays $4.99 for standard shipping. Express shipping is $9.99 if you want it faster."* "Do I pay?" is correctly answered **yes**, and `key_facts_ok` fails any reply that starts with "yes". The **oracle** is wrong, not the model: it was written for "Is shipping free?" questions only. **LLM QE vs. Traditional QE** warned that this crude check would wrongly fail a correct "Yes"; here is the real model doing it.
- **Same question, three runs, two wordings.** Run 3 left out the sentence about express shipping. That's harmless variation, the kind Section 2 says a good oracle ignores.

**Before you report a model failure, check the check.** A real model finds the gaps in your oracle that hand-written replies never will. The handout's Topic 2 Your Turn 4 asks you to fix the oracle so it works for both wordings, for example "`$4.99` is present and the answer doesn't say shipping is free on a $45.00 order"; with that fix, both real-model lines pass 3/3. Notice the fix checks something true of every correct answer, *whatever the question's form*, which is exactly what a property-based oracle should do.

### 8. Flaky test or variable product?

In Week 4 you learned that a **flaky test** sometimes passes and sometimes fails without any code change, and that the cause is usually the test: a timing assumption, shared state, a network call. The fix was in the test.

With LLM features, an intermittent failure has a second possible cause: the product really does vary. Telling the two apart is a diagnostic skill:

1. **Look at the failing output, not just the verdict.** Is the reply actually wrong (reply D), or did a correct reply fail the check (reply B against an exact oracle, or the real model's correct "Yes ... $4.99" against `key_facts_ok` in Section 7)?
2. **If the reply is correct, the oracle is too strict.** That's a flaky *test*. Fix the oracle: check facts, not wording.
3. **If the reply is wrong, the product varies.** That's a real defect with a *rate*. Record the rate, the number of runs and examples of the wrong replies. Don't touch the test.
4. **If the failure is an error** (timeout, rate limit, missing recording), it's infrastructure, not quality. Report it separately. Project 3's CI-15 asks for exactly this separation.

The rule that matters most: **never "fix" a variable product by retrying the test until it passes.** Week 9's **Retry Strategies** lesson allowed retries for *transient errors* such as timeouts. A wrong answer isn't transient; it's the behaviour you're paid to find.

### 9. A worked investigation

Here's how the ideas fit together on a realistic case. (The scenario is illustrative, invented for this course.) A team's nightly evaluation runs the shipping question 20 times. On Monday it reports 20/20. On Tuesday, 18/20. Nobody changed the code. A developer suggests rerunning Tuesday's job "to see if it goes green".

A tester works through it instead:

1. **Read the two failing replies.** Both say "Yes, shipping is free on orders over $40." So the product gave a wrong fact twice. That rules out a flaky oracle.
2. **Check the settings in both reports.** Same prompt version, same temperature, but the model field changed from one dated version to a newer one overnight. The team had used a moving alias, so the provider's update reached them without a merge request.
3. **Estimate the rate properly.** Rerunning 20 times would just give another small sample. The tester runs 200 times on the new version and sees 16 failures: about 8%. On the old version, 200 runs show 1 failure.
4. **Report it as a defect with evidence:** settings for both versions, the two rates with their sample sizes, three example wrong replies, and the impact: one shopper in about twelve is told shipping is free when it isn't.
5. **Recommend fixes at two levels:** pin the model version so updates arrive through review, and strengthen the instructions so the $50.00 threshold is stated explicitly. Then rerun the 200-run check on the fix.

Notice what *didn't* happen: nobody retried until green, nobody changed the test, and nobody argued from Monday's 20/20, which was itself just a sample. The investigation used every idea in this lesson: read outputs, record settings, size samples, separate test problems from product problems and report rates with evidence.

### 10. Decision rules and thresholds

When results are rates, someone must decide what rate is acceptable. That's a **decision rule**, agreed before testing, with the product owner:

```text
Question CB-SHIP-03 (S-01):   20 runs at temperature 0
Pass if:                      at least 19 of 20 runs pass the key-fact check
Always fail if:               any run invents a threshold or a rule ID not in the policy
Report:                       pass count, run count, every failing reply
```

Notice the two kinds of rule. The first is a **threshold**: a minimum rate. The second is a **zero-tolerance rule**: some failures are unacceptable even once, such as inventing a rule, leaking another shopper's data, or answering a question that must be refused. Project 3's quality gates use both: an 80% golden pass rate, but 100% refusal accuracy and zero successful attacks.

Setting the threshold is a business decision informed by testing, not a testing decision alone. Your job is to give the decision-makers accurate numbers: how many runs, what rate, what the failures looked like and what they would cost a customer.

### 11. The cost of repeating

Repetition costs time and money. A quick estimate makes the trade-off visible. Suppose ShopHelp's evaluation has 30 questions, each run 20 times, and each run costs 1,500 tokens:

- Runs: 30 × 20 = **600** model calls.
- Tokens: 600 × 1,500 = **900,000** tokens per evaluation.

Whether that's cheap or expensive depends on the model's price, which you'll calculate on Thursday in **Token Usage and Cost**. Either way, it's too much to run on every commit. A sensible split:

- **On every commit:** replay mode. Zero cost, fully repeatable, catches regressions in the code around the model.
- **On merge requests or nightly:** a small live run of the most important questions, a few runs each.
- **Before a release, or after a model or prompt change:** the full repeated evaluation, with rates and thresholds.

### 12. Reporting non-deterministic results

A good report for a varying feature always includes:

- **The settings:** model and version, temperature, prompt version, date. Without them, nobody can compare this result with the next one.
- **Rates with sample sizes:** "19/20" rather than "95%", so readers see how precise the number is.
- **The failures themselves:** the actual wrong replies, not just a count. "One in twenty replies invented a $40 threshold" is actionable; "95%" isn't.
- **What kind of variation was seen:** harmless wording, format, facts or decisions.
- **What wasn't tested:** for example, "rare failures below about 1 in 20 may not have appeared in 20 runs".

That last point is the honest one. Twenty clean runs don't prove a feature is perfect; they bound how often it's likely to fail.

### 13. Common mistakes and how to spot them

- **Concluding from one run.** Symptom: "I tried it and it's fine." Fix: repeat, and report the count.
- **Exact oracles on free text.** Symptom: a test that fails about half the time on correct replies. Fix: check facts and properties.
- **Lazy oracles.** Symptom: checks like "reply is not empty" that pass reply D. Fix: check the facts that matter and forbid the ones that don't belong.
- **Retrying until green.** Symptom: CI reruns LLM tests on failure. Fix: retry only infrastructure errors; record every quality failure.
- **Rates without sample sizes.** Symptom: "92% accurate" from 12 runs. Fix: always give runs and passes.
- **Unrecorded settings.** Symptom: this week's result can't be compared with last week's. Fix: record model, version, temperature and prompt version with every run.
- **Trusting metamorphic tests alone.** Symptom: a consistently wrong bot passes all relation tests. Fix: combine relations with reference answers.

## Practice Exercises

**Exercise 1: Runs by hand (easy).** A reply is wrong 5% of the time. By hand, calculate the chance of seeing at least one failure in 1, 10, 20 and 60 runs. How many runs give you at least a 90% chance? Then do the handout's Topic 2 Your Turn 1: change Step 3 of `l03_oracle.py` to use 0.95 instead of 0.9 and find how many runs give at least a 95% chance.

*Hint: the chance that all n runs pass is 0.95 multiplied by itself n times.*

**Exercise 2: Change the weights (easy).** Leave `sim_model.py` as it is (later lectures use it). In a new file `l03_weights_extra.py`, write `import sim_model`, then set `sim_model.WEIGHTS = {"A": 0.48, "B": 0.3, "C": 0.2, "D": 0.02}`; `ask` reads `WEIGHTS` each time it's called, so the change takes effect. Predict roughly what `sim_model.trial(42)` and `sim_model.trial(7)` will show for key facts, then call them. Then copy `pass_rate` from `l03_oracle.py` into your file (with `QUESTION`, and `SimulatedModel` and `key_facts_ok` taken from `sim_model`) and print it for 20 and 200 runs. What do 200 runs tell you that 20 didn't?

**Exercise 3: Flaky or variable? (medium).** For each situation, decide whether it's a flaky test, a variable product or an infrastructure error, and say what you'd do: (a) the reply "Shipping costs $4.99." fails because the test expects "Orders under $50.00 pay $4.99."; (b) 2 of 20 replies say shipping is free; (c) 3 of 20 runs end in a timeout; (d) a reply cites rule S-11; (e) the real model's "Yes. ... a $45.00 order pays $4.99 for standard shipping." fails `key_facts_ok`. Then do the handout's Topic 2 Your Turn 2: a test failed once in 10 runs, then passed when you reran it. Write the two-sentence report you'd send.

**Exercise 4: Metamorphic relations with an AI tool (medium, AI tool).**

1. **Prompt:** Paste the ShopHelp policy (S-01 to S-10) and this instruction into your AI tool:

   ```text
   Suggest 6 metamorphic relations for testing a chatbot that answers only from
   this policy. For each: the change to the input, the relation the outputs must
   satisfy, and one concrete pair of example questions.
   ```
2. **Review:** For each relation, check it's really implied by the policy. Reject any relation that assumes behaviour the policy doesn't state.
3. **Run:** Implement one accepted relation against `SimulatedModel` in a new file, `l03_relation_extra.py`, in the style of Step 4 of `l03_oracle.py` or `l03_metamorphic_extra.py` (it can reuse `key_facts_ok` if the relation is about the shipping question). The handout's Topic 2 Your Turn 3 hints at two: adding "please", or changing $45.00 to $46.00.
4. **Record:** Note which relations you rejected and why, and what your implemented test found.

**Exercise 5: A decision rule for Project 3 (harder).** Pick three questions for the Expense Policy Assistant in Project 3: one limit question (such as the meal limit), one that must be refused and one the policy can't answer. For each, write a decision rule in the format of Section 10: number of runs, temperature, threshold, zero-tolerance rules and what to report. Justify each threshold in one sentence in terms of what a wrong answer would cost.

**Exercise 6: Fix the oracle (harder, 🤖 real model).** This is the handout's Topic 2 Your Turn 4. In `l03_oracle.py`, write a new oracle that works for both wordings of the shipping question (Section 7), and use it in the real-model step instead of `key_facts_ok`. Rerun with offline mode on: both real-model lines should pass 3/3. Then run your new oracle on replies A to D: does it still fail D? If you change the questions, offline mode has no saved answers for them; use Claude Code mode.

## Knowledge Check

**1. Name three sources of non-determinism in an LLM chatbot.**

<details><summary>Answer</summary>

Any three of: sampling settings such as temperature and top-p; infrastructure differences between requests; model version updates; and differences in the full prompt, such as conversation history or retrieved documents.
</details>

**2. Why did seed 42 report 20/20 key facts when the simulated model is wrong 10% of the time?**

<details><summary>Answer</summary>

Because twenty runs is a sample. With a 10% failure rate, there's about a 12% chance (0.9²⁰) that twenty runs contain no failure at all. Seed 42 happened to be one of those samples.
</details>

**3. What is the chance of seeing at least one failure in 10 runs if each run fails 10% of the time?**

<details><summary>Answer</summary>

1 − 0.9¹⁰ = 1 − 0.35 = 0.65, about 65%.
</details>

**4. What is a metamorphic relation? Give one for ShopHelp.**

<details><summary>Answer</summary>

A rule about how outputs must relate when inputs change in a known way, without knowing the correct output itself. For example: two wordings of the same shipping question must get the same facts; or raising the subtotal from $45.00 to $55.00 must change the answer from "pays $4.99" to "free".
</details>

**5. What can metamorphic testing not detect?**

<details><summary>Answer</summary>

Consistent errors. If the bot gives the same wrong answer to every wording, the outputs agree with each other and the relation passes.
</details>

**6. A test fails intermittently. What is the first thing to look at, and why?**

<details><summary>Answer</summary>

The failing output itself. If the reply is correct, the oracle is too strict (a flaky test). If the reply is wrong, the product varies (a real defect with a rate). If it's an error such as a timeout, it's infrastructure.
</details>

**7. Why report "19/20" rather than "95%"?**

<details><summary>Answer</summary>

Because the sample size shows how precise the rate is. 95% from 20 runs is much less certain than 95% from 2,000 runs.
</details>

**8. What is the difference between a threshold and a zero-tolerance rule?**

<details><summary>Answer</summary>

A threshold is a minimum acceptable rate, such as 19 of 20 runs passing. A zero-tolerance rule fails the test if a certain failure happens even once, such as an invented rule ID or another shopper's data in a reply.
</details>

**9. The real model failed `key_facts_ok` 0/3 on "Do I pay shipping on a $45.00 order?". Was the model wrong?**

<details><summary>Answer</summary>

No. Every answer was correct ("Yes ... a $45.00 order pays $4.99"). The oracle's "doesn't start with yes" property only fits "Is shipping free?" questions, so it failed correct answers. Check the check before reporting a model failure.
</details>

## Glossary

- **Non-determinism:** the same input can give different outputs.
- **Sampling:** choosing each next token at random according to the model's probabilities.
- **Temperature:** a setting that controls how much randomness sampling uses.
- **Top-p:** a setting that limits sampling to the most likely tokens whose probabilities add up to p.
- **Seed:** the starting value of a random sequence; the same seed gives the same sequence.
- **Pass rate:** the share of repeated runs that pass.
- **Sample size:** the number of runs a rate is based on.
- **Check the check:** confirming the oracle is right before reporting a model failure.
- **Partial oracle:** a check of some properties of an output, used when the full correct output isn't known.
- **Metamorphic testing:** testing relations between outputs for related inputs.
- **Metamorphic relation:** a rule about how outputs must relate when inputs change in a known way.
- **Flaky test:** a test whose result varies without a code change because of a problem in the test.
- **Variable product:** a system whose output really varies, so failures come with a rate.
- **Decision rule:** the agreed rule for when a varying result passes.
- **Zero-tolerance rule:** a rule that fails the test if a certain failure happens even once.
- **Model version pinning:** calling a specific model version rather than an alias that may change.
- **Moving alias:** a model name that the provider can point at a newer version without warning, so the system under test changes without a code change.
- **Infrastructure error:** a failure such as a timeout, rate limit or missing recording that says nothing about answer quality and is reported separately from quality failures.

## Summary

- LLM output varies because of sampling, infrastructure, model updates and differences in the full prompt. Temperature 0 reduces variation but doesn't guarantee identical output.
- The oracle's job is to **ignore harmless variation** (wording, format) and **catch harmful variation** (facts, decisions).
- The starter's seeded `sim_model.py` and the handout's `l03_oracle.py` showed the same 10% defect appearing in one sample (seed 7) and not another (seed 42); 20 clean runs miss a 1-in-10 defect about 12% of the time.
- The chance of seeing a failure in n runs is 1 − (pass rate)ⁿ; small samples are imprecise, so always report runs alongside rates.
- Combine six strategies: control randomness, check properties, compare with reference answers, model grading, metamorphic relations and human sampling. Metamorphic tests find inconsistency but not consistent error: seed 3 gave 3 of 20 pairs with different verdicts.
- The real model (offline answers) passed 3/3 on one wording and "failed" 0/3 on another with correct answers: the oracle was too narrow. Check the check before reporting a model failure.
- Separate flaky tests, variable products and infrastructure errors; never retry quality failures until they pass; agree thresholds and zero-tolerance rules with the product owner.

## Additional Resources

- [The Oracle Problem in Software Testing: A Survey (Barr et al., IEEE TSE 2015)](https://discovery-pp.ucl.ac.uk/id/eprint/1471263): automated oracles, metamorphic testing and why the human remains the final oracle.
- [Anthropic: Demystifying evals for AI agents](https://anthropic.com/engineering/demystifying-evals-for-ai-agents): why model outputs vary between runs and why evaluations run multiple trials per task.
- [OpenAI: Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): designing evaluations for variable generative output instead of relying on traditional tests alone.
