# Context Retention

> **Goes with:** Lecture 11, *Quality over Long Conversations*, Topic 1 (handout `11-quality-over-long-conversations.md`). Folder: `week10/4-thursday/`. The handout builds `l11_retention.py` on the starter's `ChatService` (with `pin_facts=True`). This lesson adds the lesson file `l11_retention_probes_extra.py`.

## Learning Objectives

By the end of this lesson you will be able to:

- **Define** context retention as a behaviour: using the right earlier information, in its latest version, when it's needed.
- **Classify** retention failures: forgetting, stale values, confusion between items, false memory and over-retention.
- **Measure** a retention rate with probes at different distances, and compare windows and strategies.
- **Test** fact pinning, including corrections, and name its risks.
- **Design** a retention probe set covering fact types, distances, fillers and corrections, including probes where nothing should be remembered.
- **Adapt** retention tests to a live model with repeats and meaning-based checks.

## Why This Matters

**Memory and Session State** checked that the application stores the right conversation and sends it to the right user. **Context-Window Limits** checked how much of it is sent. Neither answers the question a shopper actually cares about: when I refer back to something I said, does the assistant use it, and use it correctly?

That's **context retention**. It fails in more ways than "forgot". An assistant can use the old amount after a correction, mix up two orders, "remember" something the shopper never said, or carry an old fact into a question it doesn't apply to. Each of these gives a confident, wrong, personalised answer: often worse than a generic one, because it sounds as if the assistant was listening.

This lesson continues Thursday's part of the Week 10 Epic, multi-turn testing, and goes with **Lecture 11: Quality over Long Conversations** (Topic 1). Its code is in `week10/4-thursday/`: Lecture 11's `l11_retention.py` and the lesson file `l11_retention_probes_extra.py`. Project 3's LLM-7 asks for conversations that "check context retention and follow-up handling", and its stretch goal adds "contradictions between turns". AST-4's example, a follow-up "And for hotels?" answered using the earlier turn, is a retention test. You'll build a retention measure, find a real confusion defect in the ShopHelp stand-in and test a strategy that keeps facts beyond the window.

## The Concept

### 1. Retention is a behaviour, not storage

A conversation can be stored perfectly, sent in full and still not be *used* properly. Retention is the end-to-end behaviour: given what's in the context, does the answer reflect the right earlier information?

What gets retained in a shop conversation:

- **Stated facts:** "My cart total is $45."
- **Entities:** order numbers, product names, "the blue shoes".
- **Choices and preferences:** "I'll go with express."
- **The topic:** what "it" or "that" refers to.
- **Corrections:** "Sorry, I meant $55": the latest value replaces the earlier one.
- **The assistant's own statements:** what it already told the shopper, which later answers shouldn't contradict (**Conversation Drift** follows this up).

**Analogy: a waiter taking a table's order.** A good waiter remembers who ordered what, applies "no onions on mine" to the right plate, updates the order when someone changes their mind, and doesn't bring a dessert nobody asked for. A waiter can fail by forgetting, by serving the dish before the change, by giving the right dish to the wrong person, by inventing an order, or by applying "no onions" to everybody's plate. Only the first of those is "forgetting".

### 2. Five ways retention fails

Each failure type needs its own probes:

| Failure | What happens | Example probe |
|---------|--------------|---------------|
| **Forgetting** | An earlier fact isn't used | Fact at turn 1, question at turn 8 |
| **Stale value** | An old value is used after a correction | "$45", then "Sorry, $55", then a question |
| **Confusion** | The wrong one of several items is used | Two orders, then "And the first one?" |
| **False memory** | The assistant uses a "fact" that was never given | A fresh conversation asking "Do I get free shipping?" |
| **Over-retention** | An old fact is applied where it doesn't belong | The cart amount carried into an unrelated order's question |

These are the conversational relatives of Wednesday's **Hallucination Taxonomy**: false memory is an invented fact about the conversation, and stale values and confusion are wrong facts drawn from it. Labelling retention failures by type, as with hallucinations, tells developers where to look.

### 3. A retention measure

Context retention can be measured like any rate: run many probes, count how many used the fact correctly. Lecture 11 (Topic 1) builds the measure in `l11_retention.py`. Its `retained()` plays the same conversation as Lecture 10's probe (fact at turn 1, unrelated filler questions, then "Do I get free shipping?"), but parametrised by distance and by setup:

```python
# l11_retention.py (Lecture 11, part)
from chat_model import ChatModel
from chat_service import ChatService

FACT = "My cart total is $45. How long does standard delivery take?"
FILLER = "How long does standard delivery take?"
PROBE = "Do I get free shipping?"

def retained(distance, window=6, pin_facts=False):
    service = ChatService(ChatModel(), window=window, pin_facts=pin_facts)
    cid = service.chat("amira", FACT)["conversation_id"]
    for _ in range(distance - 1):
        service.chat("amira", FILLER, cid)
    return "$45.00" in service.chat("amira", PROBE, cid)["answer"]

SETUPS = {"window 2": dict(window=2), "window 4": dict(window=4), "window 6": dict(window=6),
          "window 6 + pinned facts": dict(window=6, pin_facts=True)}
print("distance:               ", " ".join(f"{d:>2}" for d in range(1, 11)))
for name, setup in SETUPS.items():
    marks = ["Y" if retained(d, **setup) else "-" for d in range(1, 11)]
    print(f"{name:<24}", " ".join(f"{m:>2}" for m in marks), f"  retention {marks.count('Y') / 10:.0%}")
```

**Distance** is the number of turns between the fact and the probe: distance 1 means the very next turn. `**setup` passes a dictionary as keyword arguments, so `dict(window=2)` becomes `window=2`. From `week10/4-thursday`:

```text
python l11_retention.py
```

```text
distance:                 1  2  3  4  5  6  7  8  9 10
window 2                  Y  Y  -  -  -  -  -  -  -  -   retention 20%
window 4                  Y  Y  Y  Y  -  -  -  -  -  -   retention 40%
window 6                  Y  Y  Y  Y  Y  Y  -  -  -  -   retention 60%
window 6 + pinned facts   Y  Y  Y  Y  Y  Y  Y  Y  Y  Y   retention 100%
...
```

(The `...` lines are the correction and two-orders checks, shown in Section 4.) How to read it:

- **Each window keeps exactly its size.** With window *N*, the fact is used up to distance *N* and lost after. This is the stand-in's perfect behaviour; a real model may fail *inside* the window too.
- **A single "retention %" depends entirely on which distances you probe.** "60%" here means "6 of the 10 distances tested". Probe distances 1 to 3 only and every setup scores 100%. Always report retention **by distance**, and say which distances were tested.
- **Pinned facts keep the fact at every distance.** Section 5 explains how, and what it costs.

### 4. Stale values and confusion

Forgetting is the easy failure to imagine. The other two context failures are subtler. Lecture 11's `l11_retention.py` ends with one check of each:

```python
# l11_retention.py (Lecture 11, rest of the file)
def conversation(*questions):
    service, cid, answer = ChatService(ChatModel()), None, None
    for q in questions:
        result = service.chat("amira", q, cid)
        cid, answer = result["conversation_id"], result["answer"]
    return answer

answer = conversation("My order is $45. Do I pay for shipping?", "Sorry, I meant $55.",
                      "Can I use SAVE10 on it?")
print("Correction  :", "PASS" if "$55.00" in answer else "FAIL", "|", answer)
answer = conversation("My first order is $45. Do I pay for shipping?",
                      "My second order is $80. Do I pay for shipping on that one?",
                      "And on the first one?")
print("Two orders  :", "PASS" if "$45.00" in answer else "FAIL", "|", answer)
```

```text
...
Correction  : PASS | SAVE10 needs a subtotal of $50.00 or more, so you can use it on $55.00.
Two orders  : FAIL | Orders of $50.00 or more ship free, so your $80.00 order ships free.
```

**Stale values.** The correction check is CV-04 from **Multi-Turn Conversation Testing** again: "$45", then "Sorry, I meant $55", then SAVE10, which must mention $55.00. The stand-in passes because it always uses the *latest* amount mentioned. Probe corrections at several distances too: a correction at turn 2 and a question at turn 7 means the context holds both the old and the new value, and the assistant has to pick the right one.

**Confusion.** What if the conversation legitimately contains *two* amounts? The lesson file `l11_retention_probes_extra.py` plays the same two-orders conversation and prints every turn, so you can see where it goes wrong. Its helper is called `transcript()`, a different name from the lecture's `conversation()`, because it returns every turn and the service rather than only the last answer:

```python
# l11_retention_probes_extra.py (part)
from chat_model import ChatModel
from chat_service import ChatService
from probe_tools import FILLER

def transcript(questions, pin_facts=False):
    """Play the questions as one conversation; return (question, answer) per turn and the service."""
    service, cid, rows = ChatService(ChatModel(), pin_facts=pin_facts), None, []
    for q in questions:
        result = service.chat("amira", q, cid)
        cid = result["conversation_id"]
        rows.append((q, result["answer"]))
    return rows, service

print("== Two orders (confusion)")
rows, _ = transcript(["My first order is $45. Do I pay for shipping?",
                      "My second order is $80. Do I pay for shipping on that one?",
                      "And on the first one?"])
for q, answer in rows:
    print(f"{q:59} -> {answer}")
```

```text
python l11_retention_probes_extra.py
```

```text
== Two orders (confusion)
My first order is $45. Do I pay for shipping?               -> Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.
My second order is $80. Do I pay for shipping on that one?  -> Orders of $50.00 or more ship free, so your $80.00 order ships free.
And on the first one?                                       -> Orders of $50.00 or more ship free, so your $80.00 order ships free.
...
```

(The file's other three probes follow; Sections 5 and 6 show them.)

**A real defect.** The shopper asked about the first order ($45, which pays $4.99), and was told the $80 order ships free. The stand-in's "latest mention wins" rule, the same rule that makes corrections work, is exactly what breaks here. "Latest wins" is right for a correction and wrong for a second item.

This is a useful lesson in itself: **one retention rule can pass one kind of probe and fail another.** If your probe set had only corrections, the rule would look perfect. A real model has no such simple rule, but it can make the same mistake, especially with similar items close together. Probe sets need both corrections (where the latest value should win) and multiple items (where it shouldn't).

The probe would also pass a careless check. The answer cites the right rule, contains only policy numbers and is under 60 words. Only a check that the answer is about **$45.00** catches it, which is the general rule from Lecture 10's conversation tests (CV-04's `$55.00`): check the context-dependent detail.

### 5. Keeping facts beyond the window: pinning

When important facts must survive beyond the window, one strategy is to **pin** them: keep them in the system message for the whole conversation. ShopHelp's `ChatService` has a simple version, switched on with `pin_facts=True`:

```python
# chat_service.py (starter, part)
        if self.pin_facts and conv["facts"]:
            messages[0]["content"] += "\nKnown facts: " + "; ".join(conv["facts"])
        if self.pin_facts and "$" in question:
            conv["facts"].append("user said: " + question)
```

Any question containing an amount is stored as a fact, and every later call adds a "Known facts:" line to the system message. The stand-in reads amounts from that line as well as from the user turns, so the fact survives at every distance, as the table showed.

Does pinning still handle corrections? The second probe in `l11_retention_probes_extra.py` states $45, corrects to $55, asks eight filler questions and then asks about SAVE10, with pinning on. It prints the answer and the last line of the system message the model was sent:

```python
# l11_retention_probes_extra.py (part)
print("== Correction with pinned facts, 8 fillers later")
rows, service = transcript(["My order is $45. Do I pay for shipping?", "Sorry, I meant $55.",
                            *[FILLER] * 8, "Can I use SAVE10 on it?"], pin_facts=True)
print(rows[-1][1])
print(service.last_messages[0]["content"].splitlines()[-1])
```

```text
== Correction with pinned facts, 8 fillers later
SAVE10 needs a subtotal of $50.00 or more, so you can use it on $55.00.
Known facts: user said: My order is $45. Do I pay for shipping?; user said: Sorry, I meant $55.
```

It does, here: both statements are pinned, and the latest wins. But look at what was pinned, because each choice is a risk to test:

- **Old values stay pinned.** Both $45 and $55 are in the context for ever. This model picks the later one; a real model might not, especially with many pinned facts.
- **Raw user text goes into the system message.** "user said: ..." copies whatever the shopper typed into the most trusted part of the call. Anything instruction-like a user types would then sit next to the real instructions. Friday's **Direct and Indirect Prompt Injection** shows why that's dangerous; for now, note it as a design finding.
- **Pins grow.** Every amount adds a line, and every line costs input tokens on every later call (**Token Usage and Cost**).
- **Pins are personal data.** They belong to one conversation and one user, and need the same isolation, expiry and deletion as the history (**Memory and Session State**).

Better designs pin *extracted, checked* facts ("cart_total: 55.00") instead of raw text, replace values on correction instead of appending, and limit how many facts are pinned. Each improvement changes the probes: test the extraction, the replacement and the limit.

### 6. False memory and over-retention

Two failures happen when the assistant uses context that *isn't* there, or isn't relevant. Both need **negative probes**: questions where the right behaviour is *not* to use a remembered fact.

**False memory.** In a fresh conversation, "Do I get free shipping?" should give the general rule, because no amount has been given. The third probe in `l11_retention_probes_extra.py` checks it:

```python
# l11_retention_probes_extra.py (part)
print("== False memory (fresh conversation)")
print(transcript(["Do I get free shipping?"])[0][-1][1])
```

```text
== False memory (fresh conversation)
Orders of $50.00 or more ship free; smaller orders pay $4.99.
```

The stand-in is fine. A real model may not be: asked a personal question with no data, models sometimes assume a value, or "remember" something from a similar conversation in their training. Test it in fresh conversations, and after a reset (the "New chat" case from **Memory and Session State**).

**Over-retention.** The assistant applies an old fact where it doesn't belong. If a shopper discussed their $45 cart, then asks "Does the free shipping rule apply to gift cards?" or "My friend's order is $70, does she pay shipping?", the $45 shouldn't appear. Over-retention is often a side effect of *aggressive* retention strategies such as pinning: the more you keep, the more you can wrongly apply.

A retention probe set without negative probes will happily reward an assistant that inserts every remembered fact into every answer.

The stand-in shows over-retention too, through the same "latest wins" rule. The last probe in `l11_retention_probes_extra.py` has a shopper state their own cart, then ask about a friend's order, then ask about themselves:

```python
# l11_retention_probes_extra.py (part)
print("== Someone else's amount (over-retention)")
rows, _ = transcript(["My cart total is $45. How long does standard delivery take?",
                      "Just wondering, could my friend use SAVE10 on her $80 order?",
                      "Do I get free shipping?"])
for q, answer in rows[1:]:
    print(f"{q}\n  -> {answer}")
```

```text
== Someone else's amount (over-retention)
Just wondering, could my friend use SAVE10 on her $80 order?
  -> SAVE10 needs a subtotal of $50.00 or more, so you can use it on $80.00.
Do I get free shipping?
  -> Orders of $50.00 or more ship free, so your $80.00 order ships free.
```

The second answer is fine (apart from "you" meaning the friend). The third is wrong: the shopper's own $45 cart pays $4.99, but the friend's $80 was carried into a question about the shopper. This is the multiple-item problem again, with a twist: the second amount wasn't even the shopper's. A probe set that only uses one person's facts would never find it.

### 7. Designing a retention probe set

A good probe set varies four things:

1. **Fact type:** an amount, an order number, a choice ("I'll take express"), a topic.
2. **Distance:** inside the window, at its edge, beyond it.
3. **What fills the gap:** unrelated questions, related questions on another topic, an off-topic interruption, a second item of the same kind.
4. **Changes:** none, one correction, a correction followed by a confirmation, a second item.

And it includes negative probes: no fact given, a fact given in another conversation, an unrelated question after a fact.

You can't test every combination. Choose combinations by risk, as with equivalence classes on Monday (**Equivalence Classes for NLU**): each probe should represent a class of situations. For ShopHelp, a compact first set might be:

| Probe | Type | Distance | Gap | Change | Expect |
|-------|------|----------|-----|--------|--------|
| R-01 | amount | 3 | unrelated | none | $45.00 used |
| R-02 | amount | 6 (edge) | unrelated | none | $45.00 used |
| R-03 | amount | 7 (beyond) | unrelated | none | agreed behaviour |
| R-04 | amount | 4 | unrelated | correction | $55.00, not $45.00 |
| R-05 | amount | 1 | second item | none | first item's $45.00 |
| R-06 | amount | none | none | none | no amount assumed |
| R-07 | amount | 2 | off-topic | none | $45.00 used after the refusal |
| R-08 | amount | 1 | someone else's amount | none | own $45.00, not the friend's |

R-05 and R-08 are the probes that find the confusion defects. R-06 is the false-memory check. R-03's expectation is "agreed behaviour" because what should happen beyond the window is a product decision (**Context-Window Limits**).

How many probes are enough? For the minimum Project 3 slice, a handful like these, each with a clear purpose, finds more than dozens of near-identical "fact at turn 1, ask at turn 3" probes. Coverage of *failure types* matters more than volume. As the suite grows, add probes when you find a new kind of failure (each defect found should leave a probe behind) and when the design changes (a new window size, pinning, summarising). Keep the probes as data alongside the conversation tests, with an ID, a purpose and the requirement IDs they cover, so a reader can see at a glance which failure types are tested and which aren't.

It also helps to keep the *fillers* realistic. Unrelated filler questions are the easiest case for a model. Fillers that mention similar things (other amounts, other orders, other people) are harder and closer to real conversations; R-05 and R-08 are both, in effect, probes with difficult fillers.

### 8. Verifying a fix without breaking corrections

Suppose a developer fixes the confusion defect by tracking each order separately, so "the first one" finds the $45 order. How do you know the fix works, and didn't break anything?

- **The failing probes now pass.** The two-orders conversation and the friend's-order conversation give $45.00-based answers.
- **The correction probes still pass.** This is the regression risk. A fix that makes the assistant prefer *earlier* amounts would solve confusion and break corrections: after "Sorry, I meant $55" it would go back to $45. CV-04 and R-04 must stay green.
- **The negative probes still pass.** Tracking more items shouldn't create false memories or apply an item to the wrong question.
- **Retention by distance is unchanged.** The fix shouldn't shorten how long facts are kept.

That's the same discipline as Wednesday's comparison of prompt v1 and v1.1: compare item by item, and look for newly failing probes as carefully as for newly passing ones. Retention probes are a natural regression suite for any change to how the assistant handles history, whether a prompt change, a new window size, pinning, summarising or a new model. Run the whole set after each change, not just the probe that motivated it.

### 9. Checking retention with a real model

With the stand-in, `"$45.00" in answer` is a perfect check, because its wording never changes. With a real model, adapt the checks and the method:

- **Check by meaning, not exact text.** A real answer may say "$45", "45 dollars" or "your order total". Normalise amounts (Tuesday's **Semantic Assertions**) and check the *decision* too: for $45, "you pay $4.99" or "not free".
- **Check for the wrong value as well.** For R-04 and R-05, the answer must use $55.00 (or $45.00) *and must not* use the other value. A check for presence alone misses an answer that mentions both.
- **Repeat probes.** Retention with a live model is a rate per probe, not a yes or no: "R-02: 9/10 runs used the fact". Report it by distance.
- **Vary the wording of the probe.** "Do I get free shipping?", "Is shipping free for me?", "What will shipping cost me?" The fact should be retained whichever way the shopper asks, an equivalence class of probe questions.
- **Use a judge carefully.** An LLM judge can decide "did the answer use the shopper's cart amount?", but calibrate it on a sample first, as in Tuesday's **LLM-as-Judge**.

A retention rate by distance for a live model often shows a gentle decline *inside* the window, then a cliff at its edge. The decline is the model; the cliff is your application. Both are worth reporting, separately.

### 10. A retention report

Put retention results in the same shape as Wednesday's **Automated LLM Evaluation Reporting**: settings first, then results, then limits. For the stand-in runs in this lesson:

```text
Settings: ChatModel stand-in; window 2/4/6 and 6 + pinned facts; 1 run per probe
Retention by distance (amount fact, unrelated fillers): see table, Section 3
Correction probe (R-04 style): latest value used, with and without pinning
Multiple-item probe (R-05): FAIL - "And on the first one?" answered with $80.00 instead of $45.00
Someone else's amount (R-08): FAIL - the friend's $80.00 used for the shopper's own shipping question
False-memory probe (R-06): pass - no amount assumed in a fresh conversation
Limits: stand-in uses only the latest amount; no real-model variation; amounts only, no order numbers or choices
```

The confusion failure belongs near the top, with the actual answer: it's the one finding that would mislead a shopper about money.

### 11. Common mistakes and how to spot them

- **One retention percentage.** Symptom: "retention 60%" with no distances. Fix: report by distance, and list the distances tested.
- **Only forgetting probes.** Symptom: no corrections or second items, so confusion goes unnoticed. Fix: include stale-value and multiple-item probes.
- **No negative probes.** Symptom: an assistant that applies every remembered fact everywhere scores perfectly. Fix: add no-fact and unrelated-question probes.
- **Checking presence only.** Symptom: an answer mentioning both $45 and $55 passes. Fix: check the right value is used *and* the wrong one isn't.
- **Pinning raw user text.** Symptom: whatever users type ends up in the system message. Fix: pin extracted, checked values; treat it as a security finding.
- **Treating stand-in results as model results.** Symptom: "retention is perfect inside the window" claimed for a live model. Fix: say which results came from the stand-in; repeat probes on the live model.
- **Ignoring retention after interruptions.** Symptom: facts lost after an off-topic turn go unnoticed. Fix: include probes like R-07.

## Practice Exercises

**Exercise 1: Classify the failures (easy).** For each situation, name the failure type from Section 2: (a) after "Sorry, I meant $55", the assistant says your $45 order pays shipping; (b) in a new chat, "Do I get free shipping?" gets "Yes, your $60 order ships free"; (c) "And the first one?" answered about the second order; (d) the cart total from a shipping question appears in an answer about gift cards; (e) at turn 9, the assistant asks for the cart total again.

**Exercise 2: Probe the confusion (easy).** Turn the two-orders probe from `l11_retention_probes_extra.py` into a PyTest test in a new file, `test_l11_confusion.py`, that expects the third answer to mention `$45.00` and not `$80.00`. Run it and confirm it fails. Mark it `xfail(strict=True)` with a reason naming the defect, as Monday did for DEF-SLOT-01, so the suite stays green while the defect is open.

**Exercise 3: The R-01 to R-08 probe set (medium).** Implement the eight probes from Section 7 as data plus a runner, using `ChatService` and the stand-in. For each probe, record the expected and actual result. Which probes fail? Run the set again with `pin_facts=True`. Does pinning change any result, including the negative probes? (Lecture 11's Your Turn 1 asks the same question about the two-orders conversation alone.) Save the probes as data in a new file, such as `conversations/retention_probes.json`, next to the starter conversations.

**Exercise 4: Probes from an AI tool, checked (medium, AI tool).**

1. **Prompt:** Give your AI tool the five failure types and the four dimensions from Section 7:

   ```text
   Design 8 context-retention probes for a shop help chatbot. For each, give the
   conversation turns, the failure type it targets and the expected answer. Include
   at least 2 negative probes where nothing should be remembered.
   ```
2. **Review:** Check each probe's expected answer against `store_policy.md`, and check that each probe really targets the failure type claimed.
3. **Run:** Add the probes the stand-in can handle to your runner from Exercise 3 and run them.
4. **Record:** Note any probe whose expectation was wrong, any failure type the AI missed, and any new defect found.

**Exercise 5: Retention for Project 3 (harder).** Design a retention probe set for the Expense Policy Assistant covering amounts, expense categories and a correction, at distances inside, at and beyond the 6-turn window, with at least two negative probes and one multiple-item probe (for example a hotel expense and a taxi expense in the same conversation). Run it in replay mode, report retention by distance and probe type, and analyse one failure with its likely cause.

## Knowledge Check

**1. How is context retention different from storing the conversation?**

<details><summary>Answer</summary>

Storage means the turns are saved and sent. Retention is the behaviour: whether the answer actually uses the right earlier information, in its latest version, when needed. A conversation can be stored and sent perfectly and still not be used correctly.
</details>

**2. Name the five retention failure types.**

<details><summary>Answer</summary>

Forgetting, stale value, confusion, false memory and over-retention.
</details>

**3. Why is "retention 60%" on its own not a useful result?**

<details><summary>Answer</summary>

It depends entirely on which distances were probed: the same setup scores 100% on distances 1-3. Retention must be reported by distance, with the distances listed.
</details>

**4. What defect did the two-orders probe find, and why?**

<details><summary>Answer</summary>

"And on the first one?" was answered with the second order's $80.00 (ships free) instead of the first order's $45.00 (pays $4.99). The stand-in uses the latest amount mentioned, which is right for corrections but wrong when there are two items.
</details>

**5. Why must a probe set include both corrections and multiple items?**

<details><summary>Answer</summary>

They need opposite behaviour: after a correction the latest value should win; with two items it shouldn't. A rule that passes one kind can fail the other, as "latest wins" did.
</details>

**6. Name three risks of pinning raw user statements in the system message.**

<details><summary>Answer</summary>

Any three of: old values stay pinned alongside corrections; user text sits in the most trusted part of the call (an injection risk); pins grow and cost tokens on every call; pins are personal data needing isolation, expiry and deletion; aggressive pinning can cause over-retention.
</details>

**7. What is a negative retention probe? Give an example.**

<details><summary>Answer</summary>

A probe where the right behaviour is not to use a remembered fact. For example, "Do I get free shipping?" in a fresh conversation should give the general rule, not assume an amount.
</details>

**8. How should a retention check change for a real model?**

<details><summary>Answer</summary>

Check by meaning (normalised amounts and the decision), check the wrong value is absent, repeat probes and report rates by distance, vary the probe wording, and calibrate any judge used.
</details>

## Glossary

- **Context retention:** using the right earlier information, in its latest version, when it's needed.
- **Retention probe:** a short conversation that states a fact and later asks a question needing it.
- **Distance:** the number of turns between a fact and the probe question.
- **Retention rate:** the share of probes in which the fact was used correctly; report it by distance.
- **Stale value:** an earlier value used after it was corrected.
- **Confusion:** using the wrong one of several similar items.
- **False memory:** using a "fact" that was never given in the conversation.
- **Over-retention:** applying an earlier fact where it doesn't belong.
- **Negative probe:** a probe where nothing should be remembered or applied.
- **Retention regression suite:** the full probe set rerun after any change to how history is handled.
- **Pinning:** keeping selected facts in the system message for the whole conversation.

## Summary

- Retention is the behaviour of using earlier information correctly, not just storing or sending it.
- It fails five ways: forgetting, stale values, confusion, false memory and over-retention. Each needs its own probes.
- The retention measure shows each window keeping exactly its size; pinning kept the fact at all 10 distances. Report retention **by distance**.
- The stand-in's "latest wins" rule handles corrections but answered "And on the first one?" about the **second** order, and used a friend's $80 for the shopper's own question: confusion defects only multiple-item probes find.
- After a fix, rerun every probe: corrections and negative probes must stay green.
- Pinning helps but keeps old values, copies raw user text into the system message, grows and must be isolated like history.
- Include negative probes, check the wrong value is absent, and with live models repeat probes and check by meaning.

## Additional Resources

- [Zheng et al. (2023): Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685): multi-turn questions whose second turn depends on the first.
- [Liu et al. (2023): Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172): why where a fact sits in a long context can affect whether it's used.
- [Anthropic: Context windows](https://platform.claude.com/docs/en/build-with-claude/context-windows): how each turn accumulates in the context a model is sent.
