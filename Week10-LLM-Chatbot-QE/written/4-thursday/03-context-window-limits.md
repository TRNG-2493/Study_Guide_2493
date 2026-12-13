# Context-Window Limits

> **Goes with:** Lecture 10, *Conversation State*, Topic 3 (handout `10-conversation-state.md`). Folder: `week10/4-thursday/`. The handout builds `l10_window.py` with the starter's `probe_tools.py`. This lesson uses the starter's `truncation.py` and `tokens.py`, and adds the lesson files `l10_context_growth_extra.py`, `l10_window_edge_extra.py`, `l10_inspect_window_extra.py` and `test_l10_truncation_extra.py`.

## Learning Objectives

By the end of this lesson you will be able to:

- **Distinguish** the model's context window (measured in tokens) from the application's conversation window (measured in turns).
- **Measure** how the input to each model call grows with conversation history, and how a window caps it.
- **Find** the exact turn where an early fact drops out of the context, and test both sides of that boundary.
- **Test** a truncation function for the properties that matter: the system message stays, the new question stays, turns aren't split and the newest turns are kept.
- **Explain** why forgetting is silent, and why position inside a long context can matter.
- **Design** tests for over-long questions and cut-off answers.

## Why This Matters

Every model call has a size limit. A model can only read a certain amount of text at once, its **context window**, and everything it's sent counts: the system instructions, the policy, the conversation history, the new question and the answer it writes. Applications add their own, smaller limit on top: ShopHelp sends only the last 6 turns of history with each question.

Limits are where software breaks, and context limits break quietly. When a fact falls out of the window, nothing crashes. No error appears in a log. The assistant simply answers without it, often with a plausible, generic answer that a quick look would accept. And if the wrong part is cut, such as the system instructions or the policy, the assistant can lose its rules altogether.

This lesson continues Thursday's part of the Week 10 Epic, multi-turn and performance testing, and goes with **Lecture 10: Conversation State** (Topic 3). It builds directly on **Multi-Turn Conversation Testing**: **Memory and Session State** checked that the right history is stored for the right user; this lesson checks how much of it is sent. In Project 3, AST-4 says the last 6 turns are used as context and "older turns are dropped without error"; AR-07 states the same rule; LLM-7's stretch goal asks for "a test beyond the 6-turn window". Section 4.3 of the project also says the conversation window and maximum question length come from configuration. You'll test all of these here.

## The Concept

### 1. Two different windows

It's easy to mix up two limits that share the word "window":

- **The model's context window** is the most text, measured in **tokens**, that a model can handle in one call. It covers the input *and* the output. Anthropic's documentation, for example, describes the context window as all the text a model can reference when generating a response, including the response itself, and notes that in a conversation each user message and assistant response accumulates within it. Different models have different limits, and the limits change between model versions, so look them up for the model you're testing.
- **The application's conversation window** is a rule the application makes: how much history to send. ShopHelp's is "the last 6 turns". Project 3's is the same. It's usually far smaller than the model's limit, chosen to control cost, speed and focus.

Both need testing, but in different ways. The application's window is your code: test it like any other boundary. The model's window is a limit of a dependency: test what your application does when it's near or over it.

**Analogy: a whiteboard in a meeting room.** The whiteboard has a fixed size (the model's window). The team has a rule to keep only today's last six agenda items on it (the application's window). When item seven arrives, someone wipes item one. If they wipe carelessly, they might also wipe the meeting's ground rules written in the corner. Nobody announces "item one is gone"; people just stop referring to it, and anyone who arrives later never knows it was there.

### 2. Tokens, briefly

Models measure text in **tokens**: pieces of words. For planning, a common rule of thumb for English is about 4 characters, or three-quarters of a word, per token. ShopHelp's helper, the starter file `tokens.py`, uses exactly that:

```python
# tokens.py (starter)
import math

def estimate_tokens(text):
    """Rough rule of thumb for English: about 4 characters per token. Real tokenizers differ."""
    return math.ceil(len(text) / 4)

def message_tokens(messages):
    return sum(estimate_tokens(m["content"]) for m in messages)
```

It's an **estimate**. Every model family has its own tokenizer, so real counts differ, and providers report the exact counts for each call. An estimate is good enough to reason about growth and limits, so every Thursday lesson uses it, including **Token Usage and Cost**: all of that lesson's token counts and costs are estimates too, clearly labelled, and it explains how to use the exact counts a provider reports when there is a live call.

### 3. What each call contains, and how it grows

Each ShopHelp call is built by Tuesday's `build_messages()`: a system message (instructions I1-I7 plus the whole store policy), then the history turns, then the new question. The system message alone is 1,334 characters, about **334 tokens**: the same in every call.

The lesson file `l10_context_growth_extra.py` plays a 12-turn conversation twice, once sending all history and once with the 6-turn window, and records the estimated input size of every call:

```python
# l10_context_growth_extra.py - input size of every call, with all history and with the 6-turn window
from chat_model import ChatModel
from chat_service import ChatService
from tokens import message_tokens

QUESTIONS = ["How much is shipping on a $45 order?", "And if it's $60?", "What about express?",
             "How long is standard delivery?", "Can I return things?", "Can I use SAVE10?"] * 2

def input_sizes(window):
    service, cid, sizes = ChatService(ChatModel(), window=window), None, []
    for q in QUESTIONS:
        cid = service.chat("amira", q, cid)["conversation_id"]
        sizes.append(message_tokens(service.last_messages))
    return sizes

if __name__ == "__main__":
    full, windowed = input_sizes(window=1000), input_sizes(window=6)
    print("turn  all history  last 6 turns")
    for n, (a, b) in enumerate(zip(full, windowed), start=1):
        print(f"{n:4}  {a:11}  {b:12}")
```

```text
python l10_context_growth_extra.py
```

```text
turn  all history  last 6 turns
   1          343           343
   2          376           376
   3          408           408
   4          442           442
   5          473           473
   6          511           511
   7          548           548
   8          581           543
   9          613           544
  10          647           547
  11          678           544
  12          716           544
```

What the numbers show:

- **With all history, input grows every turn**, by about 33 tokens here (one short question plus one short JSON reply). After 12 turns it has more than doubled. A chattier assistant, or longer user messages, would grow it much faster.
- **With the window, growth stops after turn 7.** From then on, each call carries the system message plus exactly 6 turns, around 544 tokens.
- **Up to turn 7 the two columns are identical.** The window hasn't removed anything yet. Turn 7 carries turns 1-6; turn 8 is the first call where turn 1 is left out.

For ShopHelp, even the full history is tiny compared with any modern model's limit. The application's window isn't there to avoid the model's limit; it's there to control cost (input tokens are paid for on every call) and to keep the model focused. That makes it a *product decision* with a testable consequence: anything older than 6 turns is gone.

### 4. Finding the boundary

Where exactly does an early fact stop being used? The starter file `probe_tools.py` has a ready-made probe. It states a fact at turn 1, fills the conversation with unrelated questions, and asks a question that needs the fact at a chosen turn:

```python
# probe_tools.py (starter, part)
FACT = "My cart total is $45. How long does standard delivery take?"
FILLER = "How long does standard delivery take?"
PROBE = "Do I get free shipping?"


def probe(probe_turn, window=6):
    """State FACT at turn 1, add filler turns, ask PROBE at probe_turn.
    Returns (was the $45.00 total used in the answer?, how many messages the model was sent)."""
    service = ChatService(ChatModel(), window=window)
    cid = service.chat("amira", FACT)["conversation_id"]
    for _ in range(probe_turn - 2):
        service.chat("amira", FILLER, cid)
    answer = service.chat("amira", PROBE, cid)["answer"]
    return "$45.00" in answer, len(service.last_messages)
```

Lecture 10 (Topic 3) probes around the edge with it in `l10_window.py`:

```python
# l10_window.py (Lecture 10, part)
from probe_tools import long_conversation, probe
from tokens import message_tokens
from truncation import fit_naive, fit_to_budget

for turn in range(6, 10):
    used, sent = probe(turn)
    print(f"probe at turn {turn}: {'fact used' if used else 'FACT LOST'} ({sent} messages sent)")
```

```text
python l10_window.py
```

```text
probe at turn 6: fact used (12 messages sent)
probe at turn 7: fact used (14 messages sent)
probe at turn 8: FACT LOST (14 messages sent)
probe at turn 9: FACT LOST (14 messages sent)
...
```

(The `...` lines are the token and truncation results, shown in Section 6.) The context stops growing at 14 messages from turn 7, and the fact is lost from turn 8. To see *what* the shopper is told at each turn, the lesson file `l10_window_edge_extra.py` adds `probe_answer()`, which plays the same conversation as `probe()` but returns the answer instead of a message count. It has its own name because it returns something different; `probe()` stays as the starter wrote it:

```python
# l10_window_edge_extra.py - probe every turn from 2 to 10, and show the answer
from chat_model import ChatModel
from chat_service import ChatService
from probe_tools import FACT, FILLER, PROBE

def probe_answer(probe_turn, window=6):
    """Like probe() in probe_tools.py, but returns (fact used?, the answer) instead of a message count."""
    service = ChatService(ChatModel(), window=window)
    cid = service.chat("amira", FACT)["conversation_id"]
    for _ in range(probe_turn - 2):
        service.chat("amira", FILLER, cid)
    answer = service.chat("amira", PROBE, cid)["answer"]
    return "$45.00" in answer, answer

if __name__ == "__main__":
    for turn in range(2, 11):
        used, answer = probe_answer(turn)
        print(f"probe at turn {turn:2}: {'fact used ' if used else 'FACT LOST'} | {answer}")
```

```text
python l10_window_edge_extra.py
```

```text
probe at turn  2: fact used  | Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.
probe at turn  3: fact used  | Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.
probe at turn  4: fact used  | Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.
probe at turn  5: fact used  | Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.
probe at turn  6: fact used  | Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.
probe at turn  7: fact used  | Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.
probe at turn  8: FACT LOST | Orders of $50.00 or more ship free; smaller orders pay $4.99.
probe at turn  9: FACT LOST | Orders of $50.00 or more ship free; smaller orders pay $4.99.
probe at turn 10: FACT LOST | Orders of $50.00 or more ship free; smaller orders pay $4.99.
```

The fact is used up to turn 7 and lost from turn 8. That matches the code: at turn 7, the history is turns 1-6.

Now notice a classic **boundary question**: is that what "the last 6 turns are used as context" means? Another reading is "the last 6 turns *including the current one*", which would lose turn 1 at turn 7. Both readings are reasonable, they differ by exactly one turn, and a tester who only probes turn 4 and turn 10 will never notice which one was built. This is **boundary value analysis**, the classic test-design technique, applied to conversations:

- Test the last turn where the fact must still be used (turn 7 here) and the first turn where it may be gone (turn 8).
- Write down which reading the requirement means, and get it confirmed. If the requirement is ambiguous, that's a finding to raise, not a guess to make.

You don't have to infer the window from answers alone. Because the service records `last_messages`, a test can look at exactly what the model was sent. The lesson file `l10_inspect_window_extra.py` plays 8 numbered turns and inspects the last call:

```python
# l10_inspect_window_extra.py - number the turns, then look at exactly what the model was sent
from chat_model import ChatModel
from chat_service import ChatService

service = ChatService(ChatModel())
cid = None
for n in range(1, 9):
    cid = service.chat("amira", f"Turn {n}: how long does standard delivery take?", cid)["conversation_id"]
sent = service.last_messages
print(len(sent), "messages:", [m["role"] for m in sent][:3], "...")
print("oldest user message sent:", next(m["content"] for m in sent if m["role"] == "user"))
```

```text
python l10_inspect_window_extra.py
```

```text
14 messages: ['system', 'user', 'assistant'] ...
oldest user message sent: Turn 2: how long does standard delivery take?
```

Fourteen messages: the system message, 6 turns of two messages each, and the new question. The oldest question sent at turn 8 is turn 2's. Numbering the turns' text like this is a cheap trick worth reusing: it makes any window, off-by-one or ordering defect visible at a glance. Checking the context directly is a **white-box** test of the window; the probe in this section is the **black-box** test of its effect. You want both: the first shows what was sent, the second shows that it matters.

### 5. Forgetting is silent

Look again at the turn 8 answer: "Orders of $50.00 or more ship free; smaller orders pay $4.99." It's true. It cites the right rule. It would pass a single-question golden check. It's just not an answer to *this shopper's* question any more, because the assistant no longer knows the cart is $45.

That's the typical shape of a context-window failure:

- **No error.** The service did exactly what it was built to do: dropped old turns "without error", as AST-4 asks.
- **A plausible answer.** General instead of specific; sometimes, with a real model, a guess. A real model that has lost the cart amount may assume one, or ask again, or answer as if the shopper had said something else.
- **Only a context-aware check catches it.** The probe checks for `$45.00`, the detail that proves the fact was used.

Whether the turn 8 behaviour is acceptable is a product question. Options include asking the shopper again, warning that earlier details may be forgotten, or keeping important facts beyond the window (**Context Retention** covers this). The tester's job is to show the behaviour clearly and make sure someone decides.

### 6. Truncating by tokens: what must never be cut

A turn-count window is simple. Many applications instead fit history into a **token budget**: drop old messages until the call fits. That's where a serious defect hides. Here are the two versions in the starter file `truncation.py`:

```python
# truncation.py (starter)
from tokens import message_tokens

def fit_naive(messages, budget):
    """Drops messages from the front until they fit. (Buggy: shown for testing.)"""
    messages = list(messages)
    while message_tokens(messages) > budget:
        messages.pop(0)
    return messages

def fit_to_budget(messages, budget):
    """Keeps the system message and the new question; drops the oldest user/assistant pairs."""
    system, history, question = messages[0], list(messages[1:-1]), messages[-1]
    while history and message_tokens([system, *history, question]) > budget:
        del history[:2]                        # one turn = a user message and its reply
    if message_tokens([system, question]) > budget:
        raise ValueError("system message and question alone exceed the budget")
    return [system, *history, question]
```

`fit_naive` looks reasonable: the oldest messages go first. But the oldest message in every call is the **system message**: the instructions and the policy. The tests in the lesson file `test_l10_truncation_extra.py` state what a correct truncation must do, and run both versions:

```python
# test_l10_truncation_extra.py
import pytest
from llm_app import build_messages
from tokens import message_tokens
from truncation import fit_naive, fit_to_budget

HISTORY = [(f"Question {n} about shipping?", f"Answer {n}.") for n in range(1, 11)]
MESSAGES = build_messages("Do I get free shipping?", HISTORY)

@pytest.mark.parametrize("fit", [fit_naive, fit_to_budget])
def test_fits_the_budget(fit):
    assert message_tokens(fit(MESSAGES, 400)) <= 400

@pytest.mark.parametrize("fit", [fit_naive, fit_to_budget])
def test_keeps_the_system_message(fit):
    assert fit(MESSAGES, 400)[0]["role"] == "system"

@pytest.mark.parametrize("fit", [fit_naive, fit_to_budget])
def test_keeps_the_new_question_last(fit):
    assert fit(MESSAGES, 400)[-1]["content"] == "Do I get free shipping?"

@pytest.mark.parametrize("fit", [fit_naive, fit_to_budget])
def test_never_splits_a_turn(fit):
    roles = [m["role"] for m in fit(MESSAGES, 400)[1:-1]]
    assert roles == ["user", "assistant"] * (len(roles) // 2)

def test_keeps_the_newest_turns():
    kept = fit_to_budget(MESSAGES, 400)
    assert kept[1:-1] == MESSAGES[len(MESSAGES) - len(kept) + 1:-1]   # the turns kept are the newest ones

def test_changes_nothing_when_it_already_fits():
    assert fit_to_budget(MESSAGES, 10_000) == MESSAGES

def test_too_small_a_budget_is_an_error():
    with pytest.raises(ValueError):
        fit_to_budget(MESSAGES, 50)
```

The first four tests run against both versions. The last three check `fit_to_budget` alone: it keeps the newest turns, changes nothing when the messages already fit, and raises an error when even the system message and question are too big. Running it:

```text
python -m pytest -q --tb=no test_l10_truncation_extra.py
```

```text
..F...F....                                                              [100%]
=========================== short test summary info ============================
FAILED test_l10_truncation_extra.py::test_keeps_the_system_message[fit_naive]
FAILED test_l10_truncation_extra.py::test_never_splits_a_turn[fit_naive] - As...
2 failed, 9 passed in 0.02s
```

What happened inside `fit_naive`? The 22 messages came to an estimated 440 tokens, 40 over the budget. Dropping the first message, the 334-token system message, was enough to fit. So the naive version kept all ten old turns, and threw away the instructions and the policy. Its result starts with `['user', 'assistant', 'user', ...]`: no system message at all.

A real model sent that call would have no policy to answer from and no instruction to refuse. Tuesday's I1 ("Answer only from the store policy") and I3 (the `NOT_FOUND` message) would be gone, and it would answer from its general knowledge. Every golden check would start failing, but only on long conversations, which is exactly where most test suites don't look.

The correct version (`fit_to_budget`) keeps the system message and the new question and drops whole turns, oldest first: 14 of the 22 messages kept, estimated 400 tokens.

Lecture 10's `l10_window.py` shows the same defect on a real conversation from the probe, the ten-turn `long_conversation()` in `probe_tools.py`, with a 500-token budget:

```python
# l10_window.py (Lecture 10, rest of the file)
messages = long_conversation(turns=10)
print(f"Context: {len(messages)} messages, about {message_tokens(messages)} tokens")

budget = 500
naive, safe = fit_naive(messages, budget), fit_to_budget(messages, budget)
print(f"fit_naive    : {len(naive)} messages, first role {naive[0]['role']!r}")
print(f"fit_to_budget: {len(safe)} messages, first role {safe[0]['role']!r}, "
      f"question kept: {safe[-1] == messages[-1]}")
```

```text
...
Context: 14 messages, about 560 tokens
fit_naive    : 13 messages, first role 'user'
fit_to_budget: 10 messages, first role 'system', question kept: True
```

(The `...` lines are the probe results from Section 4.) The context is 60 tokens over budget; `fit_naive` meets it by dropping the one message it must never drop, and `fit_to_budget` drops two old turns instead. Lecture 10's Your Turn 2 asks for the property test that separates them.

These tests are **property tests** in the everyday sense: rather than checking one exact output, they check properties every output must have. They're the right tests for any truncation code, including summarising or retrieval-based approaches.

### 7. Ways to handle history beyond the window

When old turns can't all be sent, applications use one or more of these strategies. Each changes what you test:

- **Drop the oldest whole turns** (ShopHelp, Project 3). Simple and predictable. Test the boundary turn, that turns aren't split and that nothing else is dropped.
- **Summarise old turns.** Replace the oldest turns with a short summary written by the model. Test that the summary keeps the important facts and invents none: Tuesday's **Faithfulness and Relevance** checks apply to the summary itself.
- **Pin key facts.** Keep selected facts (a cart total, an order number) in the system message for the whole conversation. Test that the right facts are pinned, that corrections replace old values and that pinned facts belong only to their own conversation. That's **Context Retention**.
- **Retrieve relevant earlier turns.** Store all turns and retrieve the most relevant ones, as RAG retrieves documents. Test it with Wednesday's retrieval measures: did the needed turn come back?

Whatever the strategy, the system message and the new question must always be sent in full. Test that first.

### 8. Position inside a long context

Even when everything fits, *where* information sits can matter. Liu et al. (2023), "Lost in the Middle", found that models often used information at the beginning or end of a long input better than information in the middle. Newer models handle long inputs better, but the effect is worth measuring for the model you use, rather than assuming.

A simple position test for a conversation assistant:

1. Build a long conversation (within the window) with one key fact.
2. Place the fact at the start, in the middle and near the end of the history, in three versions.
3. Ask the same probe question at the end of each, several times each.
4. Compare the rates at which the fact is used.

The stand-in model uses every message it's sent equally, so it would show no position effect; this is a test for a live model, run a few times per position. A big difference between positions is a finding: it may justify pinning key facts rather than relying on them sitting somewhere in the history.

### 9. Over-long inputs and cut-off outputs

Two more limits sit at the edges of every call:

- **Over-long questions.** A shopper pastes a 5,000-word email into the chat box. The application should reject it with a clear message *before* calling the model, using a configured maximum question length (Project 3 reads it from configuration). Test just below, at and above the limit, and check the error message.
- **Cut-off answers.** Calls also have a maximum output length. If an answer is cut off, ShopHelp's JSON reply is incomplete and can't be parsed: Tuesday's exact check E1 ("not JSON") would catch it, and Wednesday's **Hallucination Taxonomy** would label it a format error. Test what the *service* does next: it must show the defined `UNAVAILABLE` message or a safe refusal, never a stack trace or half an answer.

Both are easy to test with a stand-in: a question one character over the limit, and a stand-in model that returns a truncated JSON string. Neither needs a live model, and both are among the mocked cases Project 3's testing section asks for (a very long response, an invalid response).

### 10. A checklist for context-window tests

For any conversation assistant, test that:

1. A fact from the oldest turn inside the window is still used (turn 7 for ShopHelp).
2. A fact from just outside the window is no longer used, and the behaviour then is the agreed one (turn 8).
3. Long conversations (25 turns or more) continue without errors.
4. Every call starts with the full system message and ends with the new question.
5. Turns are never split: no user message without its reply, or the reverse.
6. The newest turns are kept, not the oldest.
7. Over-long questions are rejected before any model call, with the defined message.
8. A cut-off or invalid model output gives the defined safe message.
9. The window size comes from configuration, and changing it changes the boundary the tests find.

Items 1, 2 and 9 together are the most valuable: a test parametrized by the configured window that probes turn `WINDOW + 1` (still used) and `WINDOW + 2` (lost) keeps working when someone changes the window.

### 11. Common mistakes and how to spot them

- **Confusing the two windows.** Symptom: "the model has a huge context window, so we don't need to test history". Fix: the application's window is your code and your boundary; test it.
- **Probing only far from the boundary.** Symptom: tests at turns 4 and 10 that can't tell 6-turn from 7-turn behaviour. Fix: probe the last turn inside and the first turn outside.
- **Accepting a plausible answer.** Symptom: turn 8's general answer passes. Fix: check the context-dependent detail.
- **Truncating from the front.** Symptom: long conversations lose their instructions and policy. Fix: always keep the system message; test that property.
- **Splitting turns.** Symptom: a reply with no question, which confuses the model. Fix: drop whole turns; test the roles.
- **Hard-coded window sizes in tests.** Symptom: tests break, or worse still pass, when the window changes. Fix: read the window from configuration in the test.
- **Ignoring the edges.** Symptom: a crash on a pasted essay or on a cut-off answer. Fix: test over-long input and truncated output with stand-ins.

## Practice Exercises

**Exercise 1: Read the growth table (easy).** Using the table in Section 3, answer: at which turn do the two columns first differ, and why that turn? Roughly how many tokens would a 30-turn conversation send per call with all history, and with the window? Check your estimate by changing `QUESTIONS` in `l10_context_growth_extra.py` to 30 questions (for example `* 5`) and rerunning.

**Exercise 2: A window that follows configuration (easy).** Rewrite the probe as a PyTest test parametrized by window size (2, 4, 6) that asserts the fact is used at turn `window + 1` and lost at turn `window + 2`. Run it. Then add a case for `window=5` without changing anything else, and explain why a test written in terms of `window` (rather than the numbers 7 and 8) adapts to any configured window, including a change to `WINDOW` in `chat_service.py`. Put the test in a new file, `test_l10_window_config.py`, and use `probe_answer()` from `l10_window_edge_extra.py`.

**Exercise 3: Edges with stand-ins (medium).** In a new lesson file (not in the starter `chat_service.py`), write a subclass `LimitedService(ChatService)` whose `chat()` raises `ValueError` for questions over a maximum length (say 500 characters) before calling `super().chat(...)`, so no model call is made. Write tests at 499, 500 and 501 characters. Then write a stand-in model whose `complete()` returns a cut-off string such as `'{"answer": "Express shipping costs $9'` and make your subclass return the `UNAVAILABLE` message instead of crashing (catch the `json.JSONDecodeError`). Test both.

**Exercise 4: Review an AI-written truncation function (medium, AI tool).**

1. **Prompt:** Ask your AI tool:

   ```text
   Write a Python function that trims a list of chat messages (dicts with "role" and
   "content") so the total estimated tokens (len(content) / 4) fit a budget.
   ```
2. **Review:** Before running anything, read the function and predict which of the properties in `test_l10_truncation_extra.py` it breaks. Many first attempts drop from the front, like `fit_naive`.
3. **Run:** Paste the AI's function into `test_l10_truncation_extra.py` (a lesson file, not a starter file), add it to the `parametrize` lists and run the tests.
4. **Record:** Note which properties it failed, whether your prediction was right, and what you'd add to the prompt to get a correct function first time.

**Exercise 5: The beyond-window test for Project 3 (harder).** For the Expense Policy Assistant, write the LLM-7 stretch test: a conversation of at least 8 turns where a fact from turn 1 (for example, the expense category or amount) is needed at turn 7 and again at turn 8. Read the window from your configuration. Write down which reading of "last 6 turns" your implementation uses, and get it confirmed against AST-4 and AR-07.

## Knowledge Check

**1. What's the difference between the model's context window and the application's conversation window?**

<details><summary>Answer</summary>

The model's context window is the most tokens one call can hold, input and output together; it's a property of the model. The application's window is how much history the application chooses to send, such as the last 6 turns; it's your code and a product decision.
</details>

**2. Why does ShopHelp's input size stop growing after turn 7?**

<details><summary>Answer</summary>

From turn 8 on, the service sends only the last 6 turns, so each call carries the same system message plus 6 turns and the new question.
</details>

**3. The probe shows the fact used at turn 7 and lost at turn 8. Which two turns should every window test probe, and why?**

<details><summary>Answer</summary>

The last turn where the fact must still be used and the first where it may be gone (here 7 and 8). Only those two can tell a 6-turn window from a 5- or 7-turn one; probes far from the boundary can't.
</details>

**4. Why is a context-window failure often hard to notice?**

<details><summary>Answer</summary>

It's silent: no error, and the answer is usually plausible and policy-correct but general, so only a check for the context-dependent detail catches it.
</details>

**5. What did `fit_naive` drop, and why is that serious?**

<details><summary>Answer</summary>

The system message, which holds the instructions and the policy. A model sent that call has no rules and no policy to answer from, so it may answer from general knowledge and never refuse.
</details>

**6. Name four properties a correct truncation function must have.**

<details><summary>Answer</summary>

It fits the budget; keeps the full system message; keeps the new question last; never splits a turn; keeps the newest turns; raises an error when the system message and question alone don't fit. (Any four.)
</details>

**7. What does "Lost in the Middle" suggest testing?**

<details><summary>Answer</summary>

Whether the model uses a key fact equally well when it's at the start, middle or end of a long context: place the fact in each position, ask the same probe several times and compare.
</details>

**8. How should ShopHelp behave if the model's answer is cut off mid-JSON?**

<details><summary>Answer</summary>

The service should detect that the reply can't be parsed and show the defined `UNAVAILABLE` message (or a safe refusal), never a stack trace or a partial answer.
</details>

## Glossary

- **Context window (model):** the most text, in tokens, a model can handle in one call, input and output together.
- **Conversation window (application):** how much history the application sends with each question.
- **Token:** a piece of text a model reads or writes; for English, about 4 characters on average.
- **Token budget:** a maximum number of input tokens the application allows per call.
- **Truncation:** removing part of the input so a call fits a window or budget.
- **System message:** the first message of a call, holding the instructions (and here the policy).
- **Boundary turn:** the last turn where an early fact is still in the context, or the first where it's gone.
- **Silent forgetting:** losing a fact from the context without any error.
- **Pinned fact:** a fact kept in the system message for the whole conversation.
- **Position effect:** a difference in how well a model uses information depending on where it sits in the input.

## Summary

- There are two windows: the model's (tokens, input plus output) and the application's (turns of history). Test the application's like any boundary, and test what happens near the model's.
- ShopHelp's input grows about 33 tokens per turn with full history and stops at about 544 tokens with the 6-turn window.
- The turn 1 fact is used at turn 7 and lost at turn 8. Probe both sides, and confirm what "the last 6 turns" means.
- Forgetting is silent: the turn 8 answer is true but general, so check the context-dependent detail.
- `fit_naive` kept every old turn and **dropped the system message**; property tests for truncation (system message kept, question last, whole turns, newest kept) catch it.
- Also test position effects with a live model, over-long questions and cut-off answers.

## Additional Resources

- [Anthropic: Context windows](https://platform.claude.com/docs/en/build-with-claude/context-windows): what counts towards a context window and how conversation turns accumulate in it.
- [Liu et al. (2023): Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172): the study of position effects in long inputs.
- [OpenAI Help: What are tokens and how to count them?](https://help.openai.com/en/articles/4936856): the rule of thumb of about 4 characters per token in English.
