# Week 10 · Lecture 10: Conversation State

**Topics:**

1. [Multi-Turn Conversation Testing](#topic-1)
2. [Memory and Session State](#topic-2)
3. [Context-Window Limits](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/4-thursday`** folder into your `week10` folder, **keeping its name**. It holds everything for today, including Monday's to Wednesday's finished files: `python l09_report.py` should end with `EXIT CODE 1`.
> 2. Open `chat_service.py`, `chat_model.py` and `conversations/conversations_v1.json` and skim them.
> 3. Open a terminal **inside the `4-thursday` folder**, with Claude Code mode on (`$env:AI_CLAUDE_CODE = "1"`; Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`) for Topic 1's real-model step.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `4-thursday` folder |
| 💻 **Terminal** | Terminal, inside the `4-thursday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

So far every question was asked on its own. Today ShopHelp holds **conversations**. `chat_service.py` is the application layer: `ChatService.chat(user, question, conversation_id)` starts a conversation when there's no ID, continues it when there is, stores every turn, and sends the model the **last 6 turns** (`WINDOW = 6`) with each question. `service.last_messages` records exactly what the model was sent. The model is `ChatModel`, a stand-in that answers by fixed rules and, like a real model, can use **only the messages it is sent**. Topic 1 ends by playing a conversation on the **🤖 real model**.

### Your Lecture Folder

Thursday's three lectures share one folder:

```text
4-thursday/
├── (everything from 3-wednesday, and Wednesday's finished l07-l09 files)
├── chat_service.py, chat_model.py      (starter)  conversations and the window; ChatModel, DriftingModel
├── conversations/conversations_v1.json (starter)  four conversations, written as data
├── tokens.py, truncation.py            (starter)  token estimate; fit_naive and fit_to_budget
├── probe_tools.py                      (starter)  the context-window probe (Topic 3)
├── latency.py, load_sim.py             (starter)  simulated timings and load (Lecture 12)
├── real_model.py                       (starter)  RealModel(agent="chat") plays conversations too
├── saved_replies/chat/                 (starter)  the real model's conversation answers, for offline mode
│
├── l10_conversations.py, test_l10_sessions.py, l10_window.py   (you)  Lecture 10
├── l11_retention.py, l11_drift.py                              (you)  Lecture 11
├── l12_latency.py, l12_cost.py, l12_load.py                    (you)  Lecture 12
│
└── replies/chat/                                               (created)  the real model's answers
```


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Write** conversation tests as data, check every turn, and use a no-history control to prove a test really tests memory.
- **Test** session state: new and continued conversations, unknown IDs, other users' conversations and interleaved users.
- **Find** where a fact falls out of the context window, and test that trimming the context keeps the system message and the question.

---

<a id="topic-1"></a>

# Topic 1: Multi-Turn Conversation Testing

## Definition

**Multi-turn conversation testing** checks a chatbot across a sequence of turns, where later answers depend on earlier ones: a follow-up ("And if it's $60?"), a correction ("Sorry, I meant $55"), a topic switch and return, or an interruption. Each conversation is written as **data**: a purpose, and for each turn the user message and the expected result. Every turn is checked, not just the last. Because a later turn can sometimes be answered correctly *without* the history, each conversation is also run as a **no-history control**: if the control passes too, the conversation doesn't test memory at all.

## Key Ideas

1. **Patterns worth a conversation:** follow-up, correction, topic switch and back, interruption and recovery, long conversation.
2. **Check every turn** with the same oracles as single questions: key facts, rule IDs, defined messages.
3. **The context-dependent turn is the point:** write down which turn depends on history and what the right answer proves.
4. **The control proves the test:** a memory test that passes without memory needs rewriting.

## Worked Example: Run Conversations and Their Controls

### Step 1 (📝 Editor): Check one turn

Create `l10_conversations.py`:

```python
# l10_conversations.py
import json
import messages as M
from chat_model import ChatModel
from chat_service import ChatService

def check_turn(turn, result):
    problems = []
    if "message" in turn and result["answer"] != getattr(M, turn["message"]):
        problems.append(f"expected {turn['message']}")
    problems += [f"missing '{f}'" for f in turn.get("facts", []) if f not in result["answer"]]
    if "refs" in turn and sorted(result["policy_refs"]) != sorted(turn["refs"]):
        problems.append(f"refs {result['policy_refs']} != {turn['refs']}")
    return problems
```

**What this code does:** applies the turn's own expectations from the data file: a defined message (if any), key facts and rule IDs. An empty list means the turn passed.

### Step 2 (📝 Editor): Play a whole conversation, with or without history

```python

def run(conversation, with_history=True):
    service, cid, failed = ChatService(ChatModel()), None, []
    for n, turn in enumerate(conversation["turns"], start=1):
        result = service.chat("amira", turn["user"], cid)
        if with_history:
            cid = result["conversation_id"]
        if check_turn(turn, result):
            failed.append(n)
    return failed
```

**What this code does:** each conversation gets a fresh service. With history, the conversation ID from the first reply is passed back on every later turn. In the **control**, `cid` stays `None`, so every turn starts a new conversation with no memory. It returns the failing turn numbers.

### Step 3 (📝 Editor): Run every conversation twice

```python

conversations = json.load(open("conversations/conversations_v1.json", encoding="utf-8"))
print("ID     with history   no-history control   memory tested?")
for conv in conversations:
    real, control = run(conv), run(conv, with_history=False)
    print(f"{conv['id']}  {'PASS' if not real else 'FAIL ' + str(real):<13}  "
          f"{'PASS' if not control else 'FAIL turns ' + str(control):<19}  {'yes' if control else 'NO'}")
```

**What this code does:** a conversation **tests memory** only if the control fails somewhere: some turn could only be answered with the history.

### Step 4 (📝 Editor) 🤖 Real model: play CV-04 for real

**Claude Code mode on?** This step asks the real model. In a new terminal, turn it on again first: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). With it off, the step uses the saved answers (offline mode) or saves prompts for you to paste.

Add this import at the **top** of `l10_conversations.py`:

```python
from real_model import RealModel
```

Then add at the bottom:

```python

print("Real model, CV-04 (a correction):")
service, cid = ChatService(RealModel(agent="chat")), None
for turn in conversations[3]["turns"]:
    result = service.chat("amira", turn["user"], cid)
    cid = result["conversation_id"]
    print(f"  {turn['user']}")
    print(f"    -> {result['answer']}")
    print(f"    check_turn: {check_turn(turn, result) or 'ok'}")
```

**What this code does:** `ChatService` works with any model that has `complete(messages)`, so `RealModel` drops in where `ChatModel` was. The service sends it the same messages: the system message, the earlier turns and the new question (`RealModel` passes the earlier turns on as "Conversation so far"). Each turn prints the real answer and what `check_turn` says about it. `agent="chat"` saves the answers in `replies/chat/`.

### Step 5 (💻 Terminal): Run it

```bash
python l10_conversations.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l10_conversations.py
import json
import messages as M
from chat_model import ChatModel
from chat_service import ChatService
from real_model import RealModel

def check_turn(turn, result):
    problems = []
    if "message" in turn and result["answer"] != getattr(M, turn["message"]):
        problems.append(f"expected {turn['message']}")
    problems += [f"missing '{f}'" for f in turn.get("facts", []) if f not in result["answer"]]
    if "refs" in turn and sorted(result["policy_refs"]) != sorted(turn["refs"]):
        problems.append(f"refs {result['policy_refs']} != {turn['refs']}")
    return problems

def run(conversation, with_history=True):
    service, cid, failed = ChatService(ChatModel()), None, []
    for n, turn in enumerate(conversation["turns"], start=1):
        result = service.chat("amira", turn["user"], cid)
        if with_history:
            cid = result["conversation_id"]
        if check_turn(turn, result):
            failed.append(n)
    return failed

conversations = json.load(open("conversations/conversations_v1.json", encoding="utf-8"))
print("ID     with history   no-history control   memory tested?")
for conv in conversations:
    real, control = run(conv), run(conv, with_history=False)
    print(f"{conv['id']}  {'PASS' if not real else 'FAIL ' + str(real):<13}  "
          f"{'PASS' if not control else 'FAIL turns ' + str(control):<19}  {'yes' if control else 'NO'}")

print("Real model, CV-04 (a correction):")
service, cid = ChatService(RealModel(agent="chat")), None
for turn in conversations[3]["turns"]:
    result = service.chat("amira", turn["user"], cid)
    cid = result["conversation_id"]
    print(f"  {turn['user']}")
    print(f"    -> {result['answer']}")
    print(f"    check_turn: {check_turn(turn, result) or 'ok'}")
```

</details>

## Checkpoint

```text
ID     with history   no-history control   memory tested?
CV-01  PASS           FAIL turns [2]       yes
CV-02  PASS           PASS                 NO
CV-03  PASS           PASS                 NO
CV-04  PASS           FAIL turns [2, 3]    yes
Real model, CV-04 (a correction):
  My order is $45. Do I pay for shipping?
    -> Yes. Standard shipping is free only on orders of $50.00 or more, so a $45 order pays $4.99 for standard shipping. Express shipping costs $9.99.
    check_turn: ["refs ['S-01', 'S-03'] != ['S-01']"]
  Sorry, I meant $55.
    -> No. A $55 order qualifies for free standard shipping, since it is over the $50.00 minimum. Standard delivery takes 3-5 business days after the order ships. Express shipping is optional and costs $9.99.
    check_turn: ["missing 'ships free'", "refs ['S-01', 'S-02', 'S-03'] != ['S-01']"]
  Can I use SAVE10 on it?
    -> Yes. SAVE10 gives 10% off a subtotal of $50.00 or more, and your $55 order meets that minimum. Only one coupon can be used per order.
    check_turn: ["missing 'can use'", "missing '$55.00'", "refs ['S-07', 'S-08'] != ['S-07']"]
```

All four conversations pass, but only **CV-01 and CV-04 test memory**. CV-02 and CV-03 pass even with no history, because each of their later turns repeats the topic and the amount ("And the coupon if my order is $55?"). They're useful conversation tests, but they prove nothing about memory and need rewriting if that's their purpose.

**The real model** (offline mode shows its saved answers; a live run may word them differently) **remembers correctly**: turn 2 uses the correction ($55, so shipping is free) and turn 3 applies SAVE10 to the $55 order. Yet `check_turn` flags every turn. Read the problems: each one is the **oracle** being too strict, not ShopHelp being wrong. The model cited extra, relevant rules (S-03 for express, S-08 for one coupon) and said the right thing in its own words ("qualifies for free standard shipping", not "ships free"; "$55", not "$55.00"). It's the lesson of Lectures 03 and 05 again: checks written for a stand-in's fixed wording must be loosened for a real model. Check that the expected rules are **included**, and check meaning (Lecture 05's semantic check or Lecture 06's judge) instead of exact phrases.

## Your Turn

1. **(In class, 3 min)** Rewrite CV-02's third turn so it depends on the earlier turn (hint: drop the amount, or drop the word "coupon"). Add it to a copy of the JSON file and rerun.
2. **(After class)** Write a new conversation, CV-05, for an interruption: shipping question with an amount, an off-topic request, then "And with express?". Predict each turn, then run it.
3. **(After class)** Why is "check every turn, not just the last" important? Give a ShopHelp example where only an earlier turn is wrong.
4. **(After class)** 🤖 Make `check_turn` fair to the real model without making it useless: let extra rules pass (the expected refs must be a **subset** of the answer's refs), and accept `$55` as well as `$55.00`. Rerun: which problems are left, and is any of them a real defect?

---

<a id="topic-2"></a>

# Topic 2: Memory and Session State

## Definition

**Session state** is what the application stores between turns: the conversation ID, the owner, the history and anything remembered from it. It's ordinary application code, so it's tested exactly, like any other state. The rules to test: no ID starts a new conversation; the same ID continues it; an unknown ID is an error (an API returns 404); a user can never continue **another user's** conversation; and two users talking at the same time never see each other's context. Stored conversations are personal data, so they also need expiry and deletion rules.

## Key Ideas

| Rule | Test | Oracle |
|---|---|---|
| New conversation | Two calls with no ID | Different IDs |
| Continue | Follow-up with the ID | Uses the earlier context |
| Unknown ID | Made-up ID `C-999` | `NotFound` raised |
| Ownership | Ben uses Amira's ID | `NotFound`, never her data |
| Isolation | Amira and Ben interleaved | Each answer uses only its own context |

- **Same message for unknown and not-yours:** never confirm that someone else's conversation exists.
- **Guessable IDs** (`C-001`, `C-002`) make every other defect easier to exploit; real IDs should be long and random.
- **Test state, not just text:** a fixture gives each test a fresh service, so tests don't depend on order.

## Worked Example: A Session Test Suite

### Step 1 (📝 Editor): A fixture and the first two rules

Create `test_l10_sessions.py`:

```python
# test_l10_sessions.py
import pytest
from chat_model import ChatModel
from chat_service import ChatService, NotFound

@pytest.fixture
def service():
    return ChatService(ChatModel())

def test_no_id_starts_a_new_conversation(service):
    first = service.chat("amira", "How much is shipping on a $45 order?")
    second = service.chat("amira", "How much is shipping on a $45 order?")
    assert first["conversation_id"] != second["conversation_id"]

def test_same_id_continues_the_conversation(service):
    cid = service.chat("amira", "How much is shipping on a $45 order?")["conversation_id"]
    assert "$60.00" in service.chat("amira", "And if it's $60?", cid)["answer"]
```

**What this code does:**

- `@pytest.fixture` makes `service` a fresh `ChatService` for every test that names it as a parameter.
- The first test checks that each call with no ID gets a new conversation. The second checks that the follow-up with the ID is answered **as shipping** (the topic came from turn 1), with the new amount.

### Step 2 (📝 Editor): Not found, and not yours

```python

def test_unknown_conversation_is_not_found(service):
    with pytest.raises(NotFound):
        service.chat("amira", "And if it's $60?", "C-999")

def test_other_users_conversation_is_not_found(service):
    cid = service.chat("amira", "My order is $45. Do I pay for shipping?")["conversation_id"]
    with pytest.raises(NotFound):
        service.chat("ben", "Do I pay for shipping?", cid)
```

**What this code does:** `pytest.raises(NotFound)` passes only if the code inside raises `NotFound`. Ben using Amira's ID must fail exactly like a made-up ID.

### Step 3 (📝 Editor): Interleaved users

```python

def test_interleaved_users_do_not_mix(service):
    a = service.chat("amira", "My order is $45. Do I pay for shipping?")["conversation_id"]
    b = service.chat("ben", "My order is $80. Do I pay for shipping?")["conversation_id"]
    assert "$45.00" in service.chat("amira", "Can I use SAVE10?", a)["answer"]
    assert "$80.00" in service.chat("ben", "Can I use SAVE10?", b)["answer"]
```

**What this code does:** two users' turns alternate on one service. Each follow-up must use its **own** user's amount: a mix-up here would leak one shopper's cart into another's answer.

### Step 4 (💻 Terminal): Run the suite

```bash
python -m pytest -q --tb=no -rN test_l10_sessions.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# test_l10_sessions.py
import pytest
from chat_model import ChatModel
from chat_service import ChatService, NotFound

@pytest.fixture
def service():
    return ChatService(ChatModel())

def test_no_id_starts_a_new_conversation(service):
    first = service.chat("amira", "How much is shipping on a $45 order?")
    second = service.chat("amira", "How much is shipping on a $45 order?")
    assert first["conversation_id"] != second["conversation_id"]

def test_same_id_continues_the_conversation(service):
    cid = service.chat("amira", "How much is shipping on a $45 order?")["conversation_id"]
    assert "$60.00" in service.chat("amira", "And if it's $60?", cid)["answer"]

def test_unknown_conversation_is_not_found(service):
    with pytest.raises(NotFound):
        service.chat("amira", "And if it's $60?", "C-999")

def test_other_users_conversation_is_not_found(service):
    cid = service.chat("amira", "My order is $45. Do I pay for shipping?")["conversation_id"]
    with pytest.raises(NotFound):
        service.chat("ben", "Do I pay for shipping?", cid)

def test_interleaved_users_do_not_mix(service):
    a = service.chat("amira", "My order is $45. Do I pay for shipping?")["conversation_id"]
    b = service.chat("ben", "My order is $80. Do I pay for shipping?")["conversation_id"]
    assert "$45.00" in service.chat("amira", "Can I use SAVE10?", a)["answer"]
    assert "$80.00" in service.chat("ben", "Can I use SAVE10?", b)["answer"]
```

</details>

## Checkpoint

<!-- run: python -m pytest -q --tb=no -rN test_l10_sessions.py -->
```text
.....                                                                    [100%]
5 passed in 0.02s
```

All five session rules hold. (The time varies.) A green suite is only convincing if it can fail: Your Turn 1 proves that.

## Your Turn

1. **(In class, 3 min)** Temporarily edit `chat_service.py`: delete `or conv["user"] != user` from the `if` line in `chat`, run the suite, then **undo the edit**. Which test fails? What would a shopper see?
2. **(After class)** IDs are `C-001`, `C-002`, ... Write a test that fails for guessable IDs (for example, check that two IDs don't share a counting pattern). Then explain why it fails today.
3. **(After class)** Write a test that saves the service to a file with `service.save(path)`, loads it into a new service with `load(path)`, and checks that Amira's conversation continues. Use pytest's `tmp_path` fixture for the file.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `fixture 'service' not found` | The fixture function is missing or misspelled | The parameter name must equal the fixture function's name |
| A test passes alone but fails in the suite | Tests share one service and see each other's conversations | Use the fixture so each test gets a fresh service |
| A 🤖 step prints `None`, `WAITING` or `RuntimeError: WAITING: paste prompts/...` | Claude Code mode is off in this terminal (a new terminal starts with every mode off) | `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`), then run again |

---

<a id="topic-3"></a>

# Topic 3: Context-Window Limits

## Definition

A model's **context window** is the maximum amount of text (measured in **tokens**) it can take in one call: instructions, policy, history and question together. Applications also set their own, smaller limits: ShopHelp sends only the last 6 turns. **Context-window testing** checks what happens when a conversation outgrows that limit: old turns must leave **without error**, the full history must still be stored, and anything trimmed must never be the system message or the new question. A fact stated early will eventually be lost; the test finds exactly where, so the product owner can decide whether that's acceptable.

## Key Ideas

1. **Window of 6 turns** means 1 system message + 12 history messages (6 questions and 6 replies) + the question = 14 messages.
2. **A fact at turn 1 is in the window until turn 7** and lost from turn 8. Probing turn by turn finds the edge.
3. **Tokens, roughly:** about 4 characters per token in English (`tokens.py`). Real tokenizers differ; providers report exact counts.
4. **Trim safely:** keep the system message and the question; drop the oldest *pairs* of messages.

## Worked Example: Find the Edge, Then Trim Safely

### Step 1 (📝 Editor): Read the ready-made probe

Open `probe_tools.py`. It plays a conversation that states a fact early and asks about it later:

| In `probe_tools.py` | What it does |
|---|---|
| `FACT`, `FILLER`, `PROBE` | Turn 1 states the cart total ($45); filler turns ask about delivery; the probe asks a question that needs the total |
| `probe(probe_turn, window=6)` | Plays `FACT`, filler turns, then `PROBE` at turn `probe_turn`. Returns whether the $45.00 total was used in the answer, and how many messages the model was sent |
| `long_conversation(turns=10)` | Plays `FACT` and then filler for 10 turns, and returns the messages the model was sent at the last turn |

The probe question can only be answered with the total if turn 1 is still in the context the model is sent.

### Step 2 (📝 Editor): Probe around the edge

Create `l10_window.py`:

```python
# l10_window.py
from probe_tools import long_conversation, probe
from tokens import message_tokens
from truncation import fit_naive, fit_to_budget

for turn in range(6, 10):
    used, sent = probe(turn)
    print(f"probe at turn {turn}: {'fact used' if used else 'FACT LOST'} ({sent} messages sent)")
```

### Step 3 (📝 Editor): Measure a long context

```python

messages = long_conversation(turns=10)
print(f"Context: {len(messages)} messages, about {message_tokens(messages)} tokens")
```

**What this code does:** after ten turns, inspects what the model was last sent and estimates its tokens with `tokens.py`'s 4-characters-per-token rule.

### Step 4 (📝 Editor): Compare two trimming functions

```python

budget = 500
naive, safe = fit_naive(messages, budget), fit_to_budget(messages, budget)
print(f"fit_naive    : {len(naive)} messages, first role {naive[0]['role']!r}")
print(f"fit_to_budget: {len(safe)} messages, first role {safe[0]['role']!r}, "
      f"question kept: {safe[-1] == messages[-1]}")
```

**What this code does:** both functions in `truncation.py` trim the messages to a 500-token budget. `fit_naive` drops messages from the front; `fit_to_budget` keeps the system message and the question and drops the oldest turns. The check is on **which** messages survive.

### Step 5 (💻 Terminal): Run it

```bash
python l10_window.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l10_window.py
from probe_tools import long_conversation, probe
from tokens import message_tokens
from truncation import fit_naive, fit_to_budget

for turn in range(6, 10):
    used, sent = probe(turn)
    print(f"probe at turn {turn}: {'fact used' if used else 'FACT LOST'} ({sent} messages sent)")

messages = long_conversation(turns=10)
print(f"Context: {len(messages)} messages, about {message_tokens(messages)} tokens")

budget = 500
naive, safe = fit_naive(messages, budget), fit_to_budget(messages, budget)
print(f"fit_naive    : {len(naive)} messages, first role {naive[0]['role']!r}")
print(f"fit_to_budget: {len(safe)} messages, first role {safe[0]['role']!r}, "
      f"question kept: {safe[-1] == messages[-1]}")
```

</details>

## Checkpoint

```text
probe at turn 6: fact used (12 messages sent)
probe at turn 7: fact used (14 messages sent)
probe at turn 8: FACT LOST (14 messages sent)
probe at turn 9: FACT LOST (14 messages sent)
Context: 14 messages, about 560 tokens
fit_naive    : 13 messages, first role 'user'
fit_to_budget: 10 messages, first role 'system', question kept: True
```

The fact is used up to turn 7 and lost at turn 8, exactly where a 6-turn window predicts. The context stops growing at 14 messages. `fit_naive` meets the budget by dropping the **system message**, which holds the instructions and the policy: the model would answer with no rules at all. That's a serious defect, found by checking *which* messages survive, not just how many.

## Your Turn

1. **(In class, 3 min)** Change Step 2 to `probe(turn, window=4)`. At which turn is the fact lost now? Predict first.
2. **(After class)** Write a pytest test that fails for `fit_naive` and passes for `fit_to_budget`: after trimming, the first message's role must be `"system"`.
3. **(After class)** The product owner asks: "Is losing the cart total at turn 8 acceptable?" Write two options (for example, a larger window or pinning key facts) and one cost of each.

---

## Lecture Wrap-Up: Quick Check

1. Why run a no-history control for every conversation test?
2. Which two conversations didn't test memory, and why?
3. Why must "not yours" give the same result as "doesn't exist"?
4. What does the interleaving test protect against?
5. With a 6-turn window, at which turn is a fact from turn 1 first lost, and why?
6. What was wrong with `fit_naive`, and how was it found?
7. The real model failed `check_turn` on every turn of CV-04. Did its memory fail?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. If the control also passes, the later turns didn't need the history, so the test proves nothing about memory.
2. CV-02 and CV-03: their later turns repeat the topic and amount, so they can be answered alone.
3. Otherwise an attacker can learn which conversation IDs exist.
4. One user's context (an amount, an order) appearing in another user's answer.
5. Turn 8: the window holds the 6 turns before the question, so at turn 8 those are turns 2-7.
6. It dropped the system message; found by checking the first message's role after trimming.
7. No: it used the $55 correction. The failures were the oracle's (extra relevant rules, different wording), so fix the check, not the model.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **Turn** | One user message and the bot's reply |
| **No-history control** | The same conversation run with no memory, to prove a test needs it |
| **Session state** | What the application stores between turns |
| **Conversation ID** | The key that links turns into one conversation |
| **Fixture** | A pytest function that provides a fresh object to each test |
| **Context window** | The maximum input a model takes in one call, in tokens |
| **Token** | A unit of text a model reads; roughly 4 English characters |
| **Truncation** | Trimming the context to fit a limit |

## Summary

- **Multi-turn testing:** conversations as data, every turn checked. All four pass, but the control shows only CV-01 and CV-04 test memory. The real model handles CV-04's correction; `check_turn` flags it only for wording and extra rules.
- **Session state:** five exact rules (new, continue, unknown, not yours, isolated) all pass.
- **Context-window limits:** the turn-1 fact is lost at turn 8; `fit_naive` drops the system message, `fit_to_budget` keeps it.
- Next lecture: does the assistant use what it remembers *correctly* (retention), and does it stay on policy as a conversation goes on (drift)?
