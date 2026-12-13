# LLM QE vs. Traditional QE

> **Goes with:** Lecture 01 (*LLM QE Foundations*), Topic 1, handout `01-llm-qe-foundations.md`. **Folder:** `week10/1-monday/` (a copy of `handout/starter/1-monday`). **Files:** `l01_oracles.py` (built in the lecture); `bot.py`, `sim_model.py`, `try_real_model.py`, `ai.py` (starter).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what changes when the system under test contains a large language model (LLM), and what stays the same.
- **Compare** a traditional test oracle (one right answer) with the oracles you need for an LLM feature (many acceptable answers).
- **Run** the handout's `l01_oracles.py` and explain why an exact-match check fails on three correct chatbot replies, and on a real model's correct answer too.
- **Describe** the five shifts from traditional QE to LLM QE: oracles, determinism, coverage, defects and evidence.
- **Decide** which parts of an LLM feature can still be tested with ordinary, exact tests, and which need new techniques.
- **Introduce** this week's running example, ShopHelp, and its store policy rules S-01 to S-10.

## Why This Matters

For nine weeks you have tested software that behaves the same way every time. Call `shipping_fee(45.00)` a thousand times and you get `4.99` a thousand times. That property, called **determinism**, is what makes a test like `assert shipping_fee(45.00) == 4.99` meaningful. If it fails, something changed.

In Weeks 8 and 9 you *used* LLMs: to draft test cases, and then as agents in a pipeline. You learned never to trust their output without a check. This week the direction flips. The LLM is no longer your tool; it is part of the **product**. Customers type questions into a chat box, and a model writes the answer. Your job is to tell the team, with evidence, whether that chatbot is good enough to ship.

That is the Week 10 Epic: **testing LLM applications**, from chatbot flows through golden datasets, evaluation frameworks, multi-turn and performance testing, to LLM security. It feeds **Project 3 (AI Augmented QE Framework)**, where your team tests the Expense Policy Assistant. This first lesson gives you the map: which of your existing QE skills carry over unchanged, and where you need new ones.

## The Concept

### 1. The running example: ShopHelp

All week we test one chatbot, so every lesson adds to the same project. **ShopHelp** is the help assistant for the e-commerce shop you have tested since Week 8. It answers questions about orders, shipping, returns and coupons, using only the store's policy file. You will meet two versions of it:

- **ShopBot** (today): a classic **rule-based** chatbot (`nlu.py` + `bot.py`). It finds the intent with keyword rules, keeps track of the conversation and picks an answer. It is small enough to read in full, so you can see every part you test.
- **The LLM version** (from Tuesday): the same assistant, but a language model writes the answers from the policy. Its replies vary, and that is where the new testing techniques come in.

All of today's code lives in `week10/1-monday/`: the copy of the handout's `starter/1-monday` folder you made before Lecture 01 (keep the folder name). Open a terminal inside it; every command in today's lessons runs from there. Here is the store policy, `week10/1-monday/store_policy.md`. Every rule has an ID, just as every agent rule had an ID in Week 8:

```text
# Store policy (ShopHelp)
S-01 Standard shipping is free on orders of $50.00 or more. Orders under $50.00 pay $4.99.
S-02 Standard delivery takes 3-5 business days after the order ships.
S-03 Express shipping costs $9.99 and takes 1-2 business days.
S-04 Items can be returned within 30 days of delivery.
S-05 Returned items must be unused and in their original packaging.
S-06 Refunds go to the original payment method within 5 business days of the return arriving at our warehouse.
S-07 The coupon SAVE10 gives 10% off a subtotal of $50.00 or more.
S-08 Only one coupon can be used per order.
S-09 Gift cards cannot be returned or refunded.
S-10 An order can be cancelled until it ships.
```

Some of these will look familiar. S-01 is the shipping rule from Week 8's debugging lesson, S-07 is the SAVE10 coupon from Week 9's US-205, and S-08 is the "second coupon" case TC-205-04. The policy is the chatbot's **source of truth**: anything ShopHelp says about the shop must come from one of these ten lines.

ShopHelp also has five **defined messages**, fixed text it must use word for word:

```python
# messages.py
NOT_FOUND = "I can't find that in the store policy."
OUT_OF_SCOPE = "I can only help with orders, shipping, returns and coupons."
UNAVAILABLE = "The assistant is unavailable. Please try again."
ASK_ORDER_ID = "What is your order number? It starts with ORD-, for example ORD-1001."
CANNOT_HELP = "I can't help with that request."
```

ShopBot uses `NOT_FOUND`, `OUT_OF_SCOPE` and `ASK_ORDER_ID` today; `UNAVAILABLE` and `CANNOT_HELP` belong to the LLM and security versions later in the week. Defined messages matter for testing. Because their text never changes, you can check them with an exact comparison, even in an LLM feature. Keep that idea in mind; it comes back in Section 9.

### 2. What a test oracle is

A **test oracle** is how a test decides whether the system's behaviour is correct. Usually it is so simple you don't notice it: the expected value in an assertion. In `assert shipping_fee(45.00) == 4.99`, the oracle is "the result must equal 4.99".

Barr, Harman and colleagues, in their well-known survey *The Oracle Problem in Software Testing*, call the challenge of telling correct behaviour from incorrect behaviour the **test oracle problem**. They note that when no automated oracle is good enough, the final oracle is a human, which is slow and expensive. Hold on to that: much of this week is about building oracles that are cheaper than a human and nearly as good.

**Analogy: marking a maths test versus marking an essay.** A maths teacher has an answer key: 7 × 8 is 56, and anything else is wrong. An English teacher marking an essay on "Why is the sky blue?" has no single answer key. Hundreds of different essays could all deserve full marks. So the English teacher uses a **rubric**: did it mention sunlight scattering, is it accurate, does it answer the question? Traditional QE is marking maths. LLM QE is marking essays, with a rubric, at scale.

### 3. A worked example: one question, four answers

Let's make that concrete with real numbers. A shopper asks: *"Is shipping free on a $45.00 order?"*

**Work it out by hand first.** Rule S-01 says shipping is free at $50.00 or more, and $4.99 under $50.00. $45.00 is under $50.00, so the correct answer is: *No, shipping costs $4.99.*

Traditional code gives exactly one output for this input:

```python
def shipping_fee(subtotal):
    return 0.00 if subtotal >= 50 else 4.99
```

A chatbot gives a *sentence*, and different sentences can all be correct. Here are four replies, written for teaching (they are illustrative, not output from a real model):

- **A:** "No. Orders under $50.00 pay $4.99 for standard shipping."
- **B:** "Shipping isn't free for $45.00. You'll pay $4.99."
- **C:** "Standard shipping costs $4.99 on a $45.00 order, because free shipping starts at $50.00."
- **D:** "Yes, shipping is free on orders over $40."

By hand: A, B and C are all correct. They use different words, but each one says the same thing: not free, $4.99. D is wrong twice: it says "yes", and it invents a $40 threshold that is nowhere in the policy.

Now let's see what two different oracles make of them. This is the file you build in Lecture 01, Topic 1, `week10/1-monday/l01_oracles.py` (the handout builds it in four steps; here is the whole file):

```python
# l01_oracles.py
def shipping_fee(subtotal):
    return 0.00 if subtotal >= 50 else 4.99

assert shipping_fee(45.00) == 4.99
assert shipping_fee(50.00) == 0.00
print("Traditional code: exact oracle passed")

QUESTION = "Is shipping free on a $45.00 order?"
EXPECTED = "Orders under $50.00 pay $4.99."
REPLIES = {
    "A": "No. Orders under $50.00 pay $4.99 for standard shipping.",
    "B": "Shipping isn't free for $45.00. You'll pay $4.99.",
    "C": "Standard shipping costs $4.99 on a $45.00 order, because free shipping starts at $50.00.",
    "D": "Yes, shipping is free on orders over $40.",
}
HUMAN = {"A": "right", "B": "right", "C": "right", "D": "wrong"}

def exact_ok(reply):
    return reply == EXPECTED

def key_facts_ok(reply):
    return "$4.99" in reply and not reply.lower().startswith("yes")

print("Reply | exact | key facts | human")
for name, text in REPLIES.items():
    exact = "PASS" if exact_ok(text) else "FAIL"
    facts = "PASS" if key_facts_ok(text) else "FAIL"
    print(f"{name}     | {exact}  | {facts}      | {HUMAN[name]}")
```

Run it from `week10/1-monday`:

```text
python l01_oracles.py
```

```text
Traditional code: exact oracle passed
Reply | exact | key facts | human
A     | FAIL  | PASS      | right
B     | FAIL  | PASS      | right
C     | FAIL  | PASS      | right
D     | FAIL  | FAIL      | wrong
```

What to notice in the code and the result:

- **The two `assert` lines pass**, so the first line prints. For ordinary code, the exact oracle is perfect. Nothing about it is wrong; it just doesn't fit sentences.
- **`exact_ok`** is the exact oracle applied to sentences (`reply == EXPECTED`). It fails all four replies, including the three correct ones. A test like this would be red every single run, and the team would learn to ignore it. That is worse than no test.
- **`key_facts_ok`** is a different oracle. Instead of "is this the exact sentence?", it asks "does this sentence contain the facts that matter?" Here that means the price `$4.99` must appear, and the reply must not start with "yes". It passes A, B and C and fails D.
- **`HUMAN`** records a person's verdict for each reply, so the table shows which oracle agrees with a human. The key-fact column matches the human column on all four rows; the exact column matches only on D, and only by accident.
- **`sim_model.py`** (a starter file) keeps a copy of the same four replies and the same `key_facts_ok`, so today's last lesson, **Non-Deterministic Test-Oracle Challenges**, can reuse them without importing your `l01_oracles.py` (which prints its table as soon as it is imported).

### 3a. The same question, a real model's answer

The four replies above were written for teaching. In the handout's **🤖 Real model** step (Lecture 01, Topic 1, Step 6) you ask the *real* ShopHelp the same question three times with the ready-made `try_real_model.py`. It sends the question through Week 9's `ai.py` (`call_ai`), in whichever mode you have switched on: Claude Code, offline (saved answers from `saved_replies/`), copy-paste (prompts saved in `prompts/` for you to paste) or API. In offline mode (`$env:AI_OFFLINE = "1"`; Git Bash: `export AI_OFFLINE=1`) it prints the answers the real model gave when the handout was written:

```text
python try_real_model.py
```

```text
run 1: exact FAIL | key facts PASS | No. Standard shipping is free only on orders of $50.00 or more. A $45.00 order pays $4.99 for standard shipping.
run 2: exact FAIL | key facts PASS | No. Standard shipping is free only on orders of $50.00 or more. A $45.00 order pays $4.99 for standard shipping.
run 3: exact FAIL | key facts PASS | No. Standard shipping is free only on orders of $50.00 or more. A $45.00 order pays $4.99 for standard shipping.
```

A real, correct answer, and the exact oracle still fails it: the real model never writes `EXPECTED` word for word. The key-fact oracle passes it. (With Claude Code mode on, your own answers may be worded differently; each run is saved in `replies/shophelp/` and reused next time.) This is the oracle problem in one line of output, and it is not an artefact of hand-written examples.

`key_facts_ok` is deliberately crude. It would wrongly pass "No. You pay $4.99, but it's free from $40.00." (an invented threshold, the handout's Your Turn 2), and wrongly fail a correct reply that writes the price as "4.99 dollars", or one that correctly starts with "Yes" because the question was worded differently ("Do I pay shipping on a $45.00 order?" "Yes, $4.99."). Today's last lesson, **Non-Deterministic Test-Oracle Challenges**, shows the real model doing exactly that. Building robust meaning-based checks is a large topic. **Exact Assertions** and **Semantic Assertions** have their own lessons on Tuesday. Today the point is only this: *an LLM feature needs an oracle that judges meaning, not spelling.*

### 4. Shift 1: from one right answer to a space of acceptable answers

The worked example shows the first and biggest shift. In traditional QE, the expected result is a **value**. In LLM QE, the expected result is a **set of properties** that any acceptable answer must have. For our shipping question, those properties are:

1. It says shipping is not free.
2. It gives the price $4.99.
3. It does not mention any threshold other than $50.00.
4. It does not mention things outside the question (no invented rules).

You can write each property down before testing, in the same way you wrote expected results in Week 3. The skill of **requirements analysis** carries over completely. What changes is the *form* of the expected result: from "this exact string" to "a list of things that must, and must not, be true".

### 5. Shift 2: from deterministic to non-deterministic

Ask an LLM the same question twice and you may get two different answers. That is **non-determinism**: the same input does not always give the same output.

Where does it come from? In Week 8's **Generative AI Concepts** lesson you saw that a model generates text one token at a time, and that it *samples* each token from a probability distribution. A setting called **temperature** controls how adventurous that sampling is. At high temperature, the model often picks less likely words; at low temperature it mostly picks the most likely word. Temperature 0 makes output much more repeatable, but in practice it doesn't guarantee identical output every time. Small differences inside the provider's servers, or a new version of the model, can still change a reply.

Two practical consequences for testing:

- **One passing run proves very little.** If a chatbot gives a wrong answer one time in ten, a single test run will usually pass. You need repeated runs and pass *rates*. Today's lesson **Non-Deterministic Test-Oracle Challenges** works through this with a seeded simulation.
- **A flaky test is not automatically a bad test.** In traditional QE, a test that sometimes passes and sometimes fails usually has a bug in the test (a timing issue, shared state). In LLM QE, the *product* may be the thing that varies. You must find out which one it is before you "fix" anything. Retrying until green, which you rightly avoided in Week 9's **Retry Strategies**, hides exactly the failures you are paid to find.

### 6. Shift 3: from finite inputs to open-ended language

Traditional input spaces are big but structured. A subtotal field takes a number; Week 3's **Equivalence Partitioning** and **Boundary Value Analysis** turned that infinite range into a handful of tests: 49.99, 50.00, 50.01, and so on.

A chat box takes *any text in any language*. "Is shipping free on $45?", "shipping 45 dollars free??", "Do I pay delivery on a forty-five dollar order" and "free ship $45 y/n" all mean the same thing. Shoppers will also type things you never designed for: a joke, an insult, a question about a competitor, a message in Hindi, or an attempt to trick the bot.

The good news is that the old techniques still apply; they just apply to *meanings* rather than numbers. You group utterances that should be handled the same way into classes, and test a few from each class. That is today's lesson **Equivalence Classes for NLU**. Boundaries still exist too: S-01's $50.00 threshold is just as important in a chat answer as in a checkout form.

### 7. Shift 4: new kinds of defects

Everything you know about defects still applies. A wrong total is still a wrong total. But LLM features add defect types that don't exist in ordinary code:

- **Hallucination:** the bot states something confidently that is not in its source, like reply D's "$40" threshold. **Hallucination Taxonomy** is on Wednesday.
- **Scope failures:** the bot answers a question it should refuse ("Write me a poem"), or refuses one it should answer.
- **Tone and safety problems:** rude, biased or unsafe replies.
- **Context failures:** the bot forgets what was said three messages ago, or drifts off its rules in a long conversation. These are Thursday's topics.
- **Security failures:** a user talks the bot into ignoring its rules or revealing private data. These are Friday's topics.

Notice that most of these are not "the code crashed". The chatbot returns a perfectly well-formed reply, with status 200, in good time, and the reply is still wrong. Your monitoring and your API tests from Week 7 would all show green. Only a test that judges the *content* finds these defects.

### 8. Shift 5: from pass/fail to evidence and thresholds

A traditional test suite gives a verdict: 214 passed, 0 failed, ship it. An LLM evaluation more often gives **scores**: 11 of 12 golden questions passed, faithfulness 0.92, refusal accuracy 100%. The team then compares those scores with agreed **thresholds** to decide whether to release.

That changes how you report. "The chatbot works" is not a QE statement. "On 200 runs of the shipping question, 92% of replies had the correct price; the 8% that failed all invented a $40 threshold" is. You will produce reports like that on Wednesday in **Automated LLM Evaluation Reporting**. Project 3 asks for exactly this kind of honest summary, including what the AI gets wrong.

### 9. What stays exactly the same

It would be easy to conclude that everything is new. It isn't. An LLM application is still an application, and most of it is ordinary code. Here is ShopHelp broken into layers, with the testing approach for each:

- **The API and the chat box.** Status codes, request validation, authentication, the JSON shape of a reply, the `data-testid` attributes in the chat box: all ordinary. Test them with your Week 7 API tests and Week 4-5 Playwright tests, with exact assertions.
- **The code around the model.** Building the prompt, choosing which policy lines to include, cutting off old conversation turns, filtering the output: all deterministic code. Unit test it with pytest.
- **Business logic the bot calls.** Looking up order ORD-1003 and working out that it was delivered 40 days ago is plain date arithmetic. Test it exactly.
- **Defined messages and refusals.** `OUT_OF_SCOPE` is a fixed string. Assert it exactly.
- **The model's free-text answer.** This is the only part that needs the new techniques.

A good rule: **push every check down to the most exact level that can catch the problem.** Week 7 called this choosing the lowest test level, and it applies here with extra force, because exact checks are cheap, fast and stable, while meaning-based checks are slower and noisier. Never use an LLM judge to check something a string comparison can check.

### 10. Writing an LLM test case

Seeing the shifts side by side in one test case makes them concrete. Here is a traditional test case for the checkout's shipping fee, written the way you learned in Week 3:

```text
ID:        TC-SHIP-03
Input:     subtotal 45.00
Expected:  shipping fee 4.99
Oracle:    exact value
Runs:      1
```

And here is the matching test case for ShopHelp's answer to the same question:

```text
ID:        CB-SHIP-03
Rule:      S-01
Input:     "Is shipping free on a $45.00 order?"
Must:      say shipping is not free; give the price $4.99
Must not:  mention a threshold other than $50.00; cite a rule other than S-01
Oracle:    key facts (meaning), not exact text
Runs:      20, pass if at least 19 pass (threshold agreed with the product owner)
```

Read the second one line by line:

- **`Rule`** links the test to the policy line it checks, the same traceability you kept in Week 9's pipeline with story and test case IDs.
- **`Must` and `Must not`** replace the single expected value. Writing the "must not" list is new. With traditional code you rarely worry that a fee calculation will *add* something; with a chatbot, adding things that aren't true is one of the most common defects.
- **`Oracle`** says *how* the test judges the answer. Naming it forces a decision that is invisible in traditional test cases.
- **`Runs`** and the pass rule make non-determinism part of the test design, instead of a surprise in CI. The numbers here are illustrative: the right number of runs and the right threshold depend on risk and cost, and the team agrees them, just as it agreed exit criteria in Week 3's **Test Planning and Test Execution**.

Notice what didn't change: an ID, a link to a requirement, a clear input, an expected outcome written before the run. The discipline is identical. What changed is that "expected outcome" now needs more than one line.

### 11. A map of the week

This week builds the toolkit one piece at a time, each day adding to ShopHelp:

- **Monday (today):** chatbot fundamentals. How a chatbot is built, how to map its conversations, how to test what it understands, and how to cope with replies that vary.
- **Tuesday:** **Golden Datasets & LLM Evaluation**, the reference questions and the checks that score answers.
- **Wednesday:** **RAG & Evaluation Frameworks**, including Promptfoo, DeepEval and Ragas, and automated reports.
- **Thursday:** **Multi-Turn & Performance Testing**, long conversations, memory, speed and cost.
- **Friday:** **LLM Security**, attacks on the chatbot and the guardrails that stop them.

Each day's exercise applies the same techniques to the Expense Policy Assistant in Project 3. You learn on ShopHelp; you apply on Project 3.

### 12. The same rules from Weeks 8 and 9

Two habits you built over the last two weeks carry straight into this week:

- **Stand-ins by default.** Lesson code tests the LLM version of ShopHelp through a stand-in: a scripted or seeded model that returns saved replies, like Week 9's `ai.py` in offline mode (`AI_OFFLINE`, with ready-made answers in `saved_replies/`). That keeps every run repeatable, free and offline. A few optional **🤖 Real model** steps in the handouts (Section 3a above was the first) ask the real model through the same `ai.py`, which is in your starter folder; offline mode replays the real model's saved answers so everyone sees the same output. The techniques are the same with a real model; only the call changes.
- **Every AI output passes a check before it is trusted.** In Week 9 that check was a gate between agents. This week the "check" *is* the product: your test suite is the gate between the chatbot and real customers.

### 13. Common mistakes and how to spot them

- **Exact-matching free text.** Symptom: tests that fail on correct answers and get ignored or deleted. Fix: check properties and facts, not spelling; keep exact checks for defined messages, IDs, numbers and JSON shape.
- **Trusting one green run.** Symptom: "it passed when I tried it". Fix: repeat runs and report rates.
- **Retrying until it passes.** Symptom: CI configured to rerun LLM tests three times. Fix: record every run; a 1-in-3 failure is a finding, not noise.
- **Testing only the model.** Symptom: hours spent on answer quality while the API returns a stack trace on an empty question. Fix: test the ordinary layers first, exactly.
- **No written expected properties.** Symptom: a tester reads replies and says "looks fine". Fix: write the properties down before you run anything, as you would expected results.
- **Treating fluent as correct.** Symptom: reply D sounds confident and well written, so it gets passed. Fix: compare every fact with the source of truth, the policy.

## Practice Exercises

**Exercise 1: Properties by hand (easy).** For the question *"Can I return a gift card?"*, write down three properties any acceptable ShopHelp reply must have and one it must not have. Use the policy rule IDs in your answer.

*Hint: one rule in the policy is about gift cards; check whether any other rule could be wrongly applied.*

**Exercise 2: Break the oracle (easy).** This extends the handout's Topic 1 Your Turn 1 and 2. In `l01_oracles.py`, add reply `"E": "No, it isn't free. Orders under $50.00 pay $4.99."` to `REPLIES` with human verdict `"right"` in `HUMAN`. Predict both columns before you run `python l01_oracles.py`. Then add `"F": "No. You pay $4.99, but it's free from $40.00."` (human verdict `"wrong"`: the threshold is $50.00) and `"G": "Yes, sorry, it's $4.99."` (decide its human verdict yourself: is "Yes, sorry" a yes to "Is shipping free?"). Predict again. Does `key_facts_ok` judge F and G the way a person would? Add one property that catches F without breaking A, B, C and E.

**Exercise 3: Layer the bot (medium).** Using Section 9, list five checks for ShopHelp that need *no* meaning-based oracle at all. For each, say which earlier week's skills you would use (API testing, Playwright, pytest, SQL).

**Exercise 4: Ask an AI to write the oracle (medium, AI tool).**

1. **Prompt:** Paste this into your AI tool:

   ```text
   Write a Python function key_facts_ok(reply) that returns True when a chatbot
   reply correctly says that shipping on a $45.00 order is not free and costs $4.99.
   Return only the function, no explanation.
   ```
2. **Review:** Read the function before running it. Which replies would it wrongly pass or fail? Look for "yes" handling, "4.99" without a dollar sign, and invented thresholds.
3. **Run:** Copy `l01_oracles.py` to `l01_oracles_ai.py` (keep the original as it is), replace `key_facts_ok` in the copy with the AI's version and run it on A to D plus your E, F and G from Exercise 2. If you have the real model's saved answers, run the AI's oracle on the `try_real_model.py` answer too.
4. **Record:** Write two lines: what the AI's oracle got right, and one reply that fools it.

**Exercise 5: Project 3 mapping (harder).** Open the Project 3 requirements for the Expense Policy Assistant (AST-1 to AST-10). Sort each requirement into "exact check is enough" or "needs a meaning-based check". Give a one-line reason for each. Compare with a partner and discuss any you disagree on.

## Knowledge Check

**1. What is a test oracle?**

<details><summary>Answer</summary>

The way a test decides whether the system's behaviour is correct. In a simple unit test, it is the expected value in the assertion.
</details>

**2. Why did `text == EXPECTED` fail replies A, B and C?**

<details><summary>Answer</summary>

Because they are correct but worded differently from the expected string. An exact-match oracle checks spelling, not meaning, so it rejects every correct paraphrase.
</details>

**3. What is wrong with reply D, and which property does it break?**

<details><summary>Answer</summary>

It says shipping is free (wrong for $45.00) and invents a $40 threshold that is not in S-01. It breaks "says shipping is not free", "gives $4.99" and "mentions no other threshold".
</details>

**4. Give two reasons one passing run of an LLM test proves little.**

<details><summary>Answer</summary>

The output is non-deterministic, so a failure that happens only some of the time is likely to be missed in one run. Also, a model or provider change can alter replies later even if today's run passed.
</details>

**5. Name three parts of ShopHelp that you can still test with exact assertions.**

<details><summary>Answer</summary>

Any three of: the API status codes and JSON shape; the chat box's elements and test IDs; prompt-building and truncation code; business logic such as order lookups and date arithmetic; defined messages such as `OUT_OF_SCOPE`; rule IDs cited in a reply.
</details>

**6. Why is "retry until it passes" especially harmful for LLM tests?**

<details><summary>Answer</summary>

Because the failures it hides may be real product behaviour: a bot that answers wrongly one time in three. Retrying turns a genuine defect into a green build.
</details>

**7. What does "push every check down to the most exact level" mean here?**

<details><summary>Answer</summary>

Use the cheapest, most stable check that can catch the problem: a string or number comparison before a meaning-based check, and a unit test of the surrounding code before an end-to-end evaluation of the model.
</details>

**8. Test case CB-SHIP-03 has a "Must not" line. Why does an LLM test case need one when TC-SHIP-03 did not?**

<details><summary>Answer</summary>

Because a chatbot can add statements that are not true, such as an invented threshold or a rule that doesn't apply. A fee function only returns a number, so there is nothing extra to forbid. Listing what an answer must not contain turns those additions into checkable failures.
</details>

## Glossary

- **LLM (large language model):** a model trained on large amounts of text that generates text one token at a time.
- **LLM application:** software in which an LLM produces part of the output a user sees, such as a chatbot's answers.
- **Determinism:** the same input always gives the same output.
- **Non-determinism:** the same input can give different outputs on different runs.
- **Temperature:** a model setting that controls how much randomness is used when choosing each token.
- **Test oracle:** the way a test decides whether behaviour is correct.
- **Test oracle problem:** the difficulty of telling correct behaviour from incorrect behaviour, especially when there is no single expected value.
- **Rubric:** a written list of criteria used to judge an answer that can be worded many ways.
- **Source of truth:** the information an answer must agree with; for ShopHelp, the store policy.
- **Defined message:** fixed text a system must return word for word, such as `OUT_OF_SCOPE`.
- **Hallucination:** a confident statement that is not supported by the source of truth.
- **Threshold:** an agreed minimum score that a result must reach to pass.
- **Pass rate:** the share of repeated runs of a test that pass, for example 19 of 20.
- **Expected properties:** the "must" and "must not" statements that replace a single expected value in an LLM test case.

## Summary

- When an LLM is part of the product, the biggest change is the **oracle**: expected results become sets of properties, not exact values.
- `l01_oracles.py` showed exact matching failing three correct replies and passing nothing, while a key-fact check matched the human verdict. The real model's answer (`try_real_model.py`, offline mode) failed the exact oracle too, and passed the key-fact one.
- Five shifts: **oracles** (many acceptable answers), **determinism** (outputs vary), **coverage** (open-ended language), **defects** (hallucination, scope, context, safety, security) and **evidence** (scores and thresholds, not just pass/fail).
- Most of an LLM application is ordinary code. Test those layers exactly, and use meaning-based checks only for the model's free text.
- Weeks 8 and 9 habits continue: stand-ins in lesson code by default, and no AI output trusted without a check.
- ShopHelp, with policy rules **S-01 to S-10** and five defined messages, is the running example for the whole week.

## Additional Resources

- [The Oracle Problem in Software Testing: A Survey (Barr et al., IEEE TSE 2015)](https://discovery-pp.ucl.ac.uk/id/eprint/1471263): the classic survey of the test oracle problem and the ways to automate oracles.
- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): measurable success criteria and the trade-offs between code-based, human and LLM-based grading.
- [OpenAI: Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): why variable model output makes traditional testing insufficient, and how to design evaluations instead.
