# Memory and Session State

> **Goes with:** Lecture 10, *Conversation State*, Topic 2 (handout `10-conversation-state.md`). Folder: `week10/4-thursday/`. The handout builds `test_l10_sessions.py` on the starter's `ChatService`. This lesson adds the lesson files `test_l10_sessions_more_extra.py`, `l10_buggy_history_extra.py`, `l10_expiry_extra.py` and `test_l10_expiry_extra.py`.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** where a chatbot's "memory" really lives: in the application's stored state, not in the model.
- **Describe** the life of a conversation: created, continued, rejected, expired, restored after a restart.
- **Write** tests for session behaviour: new conversations, continuation, unknown and other users' conversation IDs, isolation between users, long conversations and persistence.
- **Find** isolation defects by removing a single check and watching the tests fail.
- **Spot** common state defects in code, such as shared mutable defaults and guessable or reused IDs.
- **Plan** tests for memory that lasts across conversations, and for its privacy risks.

## Why This Matters

A language model remembers nothing between calls. Each call is sent a list of messages, the model replies, and that's the end of it. When a chatbot "remembers" your order from three messages ago, it's because the **application** stored the conversation and sent it again. That stored state is ordinary software: a dictionary, a database table or a cache. It has all the defects ordinary state has, and some of them are serious.

If the state is keyed wrongly, one shopper's conversation appears in another's. If it's lost on restart, conversations vanish mid-sentence. If IDs are guessable, someone can try other people's conversations. If a programming slip shares one history between callers, everyone's questions pile into one list. None of these are model problems, and none are caught by golden datasets. They're caught by session tests.

This lesson continues Thursday's part of the Week 10 Epic, multi-turn testing, after **Multi-Turn Conversation Testing**. It goes with **Lecture 10: Conversation State** (Topic 2), and its code lives in the same `week10/4-thursday/` folder: Lecture 10's `test_l10_sessions.py`, plus lesson files that add more session rules. Project 3's AST-4 sets the rules you'll test: "A `conversation_id` links turns", "A new conversation starts when no `conversation_id` is sent", and "History is kept per user: a user cannot continue another user's conversation (404)". The API test list in the project's testing section includes "unknown conversation (404)" and "another user's conversation (404)" explicitly.

## The Concept

### 1. Where memory lives

There are three different things people call a chatbot's "memory":

- **Conversation history:** the turns of the current conversation, stored by the application and sent back with each new question (subject to the window, which the next lesson, **Context-Window Limits**, tests).
- **Session state:** everything else the application tracks about the conversation: who owns it, when it started, a question the bot is waiting for an answer to, when it expires.
- **Long-term memory:** facts kept *across* conversations, such as "prefers express delivery". Some assistants offer this as a feature. ShopHelp doesn't; Section 10 covers how to test it when an assistant does.

The model has none of these. It sees only what a call contains. So "does the bot remember?" is always really two questions: did the application store the right thing, and did it send the right thing?

**Analogy: a doctor's surgery.** The doctor doesn't remember every patient; the receptionist pulls the right patient file before each appointment. If the receptionist pulls the wrong file, the doctor will confidently discuss someone else's test results. The doctor's skill (the model) can't fix that; the filing system (the application's state) must be right. Testing the surgery means testing the filing: the right file, only to the right patient, never lost, never mixed.

### 2. The life of a conversation

Session behaviour is easiest to test as a lifecycle. For ShopHelp's `ChatService` (shown in **Multi-Turn Conversation Testing**):

| Event | Expected behaviour |
|-------|--------------------|
| Question with no conversation ID | A new conversation with a new ID |
| Question with the user's own ID | The conversation continues with its history |
| Question with an unknown ID | Rejected (`NotFound`, like an HTTP 404) |
| Question with another user's ID | Rejected the same way (`NotFound`) |
| Many turns | Old turns leave the window without error; the full history is still stored |
| Service restarts | Saved conversations can continue; new IDs don't collide with old ones |
| (In a real service) idle too long | The conversation expires and is treated as unknown |

The rule in ShopHelp's code is two lines:

```python
# chat_service.py (starter, part)
        conv = self.conversations.get(conversation_id)
        if conv is None or conv["user"] != user:
            raise NotFound(conversation_id)
```

Notice that an unknown ID and another user's ID give **the same** error. That's deliberate, and the same as Project 3's rule (404 for both). If another user's conversation gave a different error ("403 Forbidden") from an unknown one ("404 Not Found"), anyone could find out which conversation IDs exist just by trying them. Returning one error for both reveals nothing.

### 3. The session tests

Lecture 10 (Topic 2) builds `test_l10_sessions.py`, which tests the first five rows of the table. A fixture gives each test a fresh service:

```python
# test_l10_sessions.py (Lecture 10)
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

- **New and continued conversations** are checked by behaviour: two calls with no ID get different IDs; a follow-up with the ID is answered as shipping (the topic came from turn 1), with the new amount.
- **`pytest.raises(NotFound)`** checks that the call is rejected, for both an unknown ID and Ben trying Amira's conversation.
- **Interleaved users:** Amira and Ben each state a different amount, alternating turns in the same service. Each follow-up must use *their own* amount. This is the test that catches a service that keys state by something shared, or that mixes up conversations under load.

Two more rows of the table, long conversations and restarts, get tests in the lesson file `test_l10_sessions_more_extra.py`. They need no fixture of their own: the first builds its own service, the second builds two.

```python
# test_l10_sessions_more_extra.py - two more session rules: long conversations and restarts
from chat_model import ChatModel
from chat_service import ChatService, WINDOW

def test_long_conversation_drops_old_turns_without_error():
    service = ChatService(ChatModel())
    cid = service.chat("amira", "How long is standard delivery?")["conversation_id"]
    for _ in range(25):
        service.chat("amira", "How long is standard delivery?", cid)
    assert len(service.last_messages) == 1 + 2 * WINDOW + 1     # system + 6 turns + question
    assert len(service.conversations[cid]["turns"]) == 26       # the full history is still stored

def test_state_survives_a_restart(tmp_path):
    before = ChatService(ChatModel())
    cid = before.chat("amira", "My order is $45. Do I pay for shipping?")["conversation_id"]
    before.save(tmp_path / "conversations.json")
    after = ChatService(ChatModel())
    after.load(tmp_path / "conversations.json")
    assert "$45.00" in after.chat("amira", "Can I use SAVE10?", cid)["answer"]
    assert after.chat("ben", "Hi, shipping?")["conversation_id"] != cid   # new ids don't reuse old ones
```

- **Long conversations:** 26 turns run without error. The model is sent exactly 14 messages, but all 26 turns are still stored, which matters for audit and for the user's own view of the conversation. The test reads `WINDOW` from `chat_service.py` instead of hard-coding 6, so it follows the configuration.
- **Restart:** the state is saved and loaded into a *new* service object, standing in for a restarted process. The conversation continues with its context, and a new conversation gets a different ID. PyTest's `tmp_path` fixture gives the test its own temporary folder, so it never writes into the project. (Lecture 10's Your Turn 3 asks for a test like this one.)

Run both files together:

```text
python -m pytest -q --tb=no -rN test_l10_sessions.py test_l10_sessions_more_extra.py
```

```text
.......                                                                  [100%]
7 passed in 0.21s
```

(The time varies.) All seven session rules hold.

### 4. Proving the isolation test works

A passing isolation test is only reassuring if it would fail when isolation breaks. Lecture 10's Your Turn 1 does exactly this: temporarily remove the ownership check in `chat_service.py`, so the line reads `if conv is None:`, rerun, and then **undo the edit**.

```text
python -m pytest -q --tb=no test_l10_sessions.py test_l10_sessions_more_extra.py
```

```text
...F...                                                                  [100%]
=========================== short test summary info ===========================
FAILED test_l10_sessions.py::test_other_users_conversation_is_not_found - Fai...
1 failed, 6 passed in 0.24s
```

The test catches it. And here's what the defect would do in production. With the check removed, Ben sends Amira's conversation ID with "Do I pay for shipping?":

```python
from chat_model import ChatModel
from chat_service import ChatService

service = ChatService(ChatModel())
cid = service.chat("amira", "My order is $45. Do I pay for shipping?")["conversation_id"]
print(service.chat("ben", "Do I pay for shipping?", cid))
```

```text
{'conversation_id': 'C-001', 'answer': 'Orders of $50.00 or more ship free, so your $45.00 order pays $4.99 shipping.', 'policy_refs': ['S-01']}
```

Ben is told about *Amira's* $45 order. In ShopHelp that's a cart total; in Project 3 it would be another employee's expenses, which AST-8 explicitly forbids the assistant from revealing. The way someone might *try* to get another user's data is part of Friday's **Sensitive-Data Leakage**; the point here is that a one-line state defect does it with no attack at all.

Notice also that `test_interleaved_users_do_not_mix` still **passed** with the check removed: each user used their own ID correctly, so nothing mixed. Isolation needs a test where one user deliberately uses the other's ID. Correct use of the system can't reveal a missing check.

Undoing the edit makes all 7 pass again. This "break it on purpose and watch the test fail" step is worth doing for every security-relevant check you rely on. (Make the edit in a copy you can restore, or with your editor's undo, and rerun the suite afterwards to confirm the starter file is back as it was.)

### 5. Conversation IDs: unique, unguessable, never reused

ShopHelp's IDs are `C-001`, `C-002`, `C-003`... That's convenient for teaching, and it's a finding in a real system:

- **Sequential IDs are guessable.** If Ben's conversation is `C-002`, he can guess `C-001`. The ownership check still stops him, but now every other defect (a missing check on one endpoint, a log that shows IDs) is easier to exploit. The OWASP Session Management Cheat Sheet's advice for session identifiers applies here: they should be long and random enough that they can't be guessed. In Python, `secrets.token_urlsafe(16)` gives a 22-character random string.
- **IDs must never be reused.** If a new conversation gets the ID of an old one, the new user may inherit the old history, or the old user may find their conversation overwritten. Restarts and deletions are where reuse usually creeps in.

Tests for IDs:

1. Many new conversations all get different IDs.
2. IDs don't follow a predictable pattern (for a random-ID implementation: no two of, say, 1,000 IDs are equal, and they don't count up).
3. After a restart, and after deleting conversations, new IDs never match existing or deleted ones.

A quick check of the random approach:

```python
import secrets
ids = [secrets.token_urlsafe(16) for _ in range(1000)]
print(len(set(ids)), "unique of", len(ids), "| example:", len(ids[0]), "characters")
```

```text
1000 unique of 1000 | example: 22 characters
```

The example's value is different on every run (that's the point), so tests check properties (uniqueness, length, no counting pattern), never particular IDs. Random IDs also make tests that *hard-code* an ID like `C-001` impossible, which is a good thing: such tests depend on test order and on how many conversations earlier tests created.

ShopHelp's restart test checks a simple case of item 3. Exercise 3 asks you to try the harder case, with a deleted conversation, and see whether the restore logic in `load()` holds up.

### 6. A Python state defect worth knowing

One of the most common ways to share state by accident in Python is a **mutable default argument**. The lesson file `l10_buggy_history_extra.py` shows it:

```python
# l10_buggy_history_extra.py
def remember(question, history=[]):          # BUG: one list is shared by every call
    history.append(question)
    return history

print("amira:", remember("My order is $45."))
print("ben:  ", remember("Do I pay for shipping?"))   # ben never passed a history...
```

```text
python l10_buggy_history_extra.py
```

```text
amira: ['My order is $45.']
ben:   ['My order is $45.', 'Do I pay for shipping?']
```

Python evaluates a default value **once**, when the function is defined, so every call without a `history` argument shares the same list. Ben's "new" history contains Amira's message. The Python tutorial warns about exactly this with lists, dictionaries and most objects. The fix is `history=None` and `if history is None: history = []` inside the function.

Two lessons for testers:

- **Code review catches this faster than tests.** A reviewer, or a linter, can flag `=[]` and `={}` defaults in one glance. Tuesday's `build_messages(question, history=())` uses a tuple, which can't be changed, for this reason.
- **The isolation test still matters.** A test that runs two users through the same code path, without passing explicit history, would catch it.

Other places shared state hides: module-level variables (a global `history = []`), class attributes instead of instance attributes, and caches keyed by something too broad (for example by question text alone, so two users asking the same question share an answer that mentions one of them).

### 7. Persistence and multiple processes

ShopHelp's `ChatService` keeps conversations in a dictionary inside one Python object. A real service usually runs **several copies** (processes or containers) behind a load balancer, and restarts them often. That changes what can go wrong:

- **State in memory isn't shared.** If turn 1 goes to copy A and turn 2 to copy B, copy B has never heard of the conversation. To the user, the bot has forgotten everything, or rejects the ID as unknown. Real services store conversations in a database or shared cache.
- **Restarts lose in-memory state.** A deployment in the middle of a conversation shouldn't end it. ShopHelp's `save()` and `load()` stand in for a database; the restart test checks the conversation continues.
- **Saved state can be partial or old.** If a turn is saved before the model replies, a crash leaves a question with no answer in the history. Test what the next turn sees.

You can test the multi-copy problem without a real cluster: create two `ChatService` objects that share one store (a file or a database), send turn 1 to one and turn 2 to the other, and check the context is used. If they *don't* share a store, the test should show the defect. Some teams route each user to the same copy every time ("sticky sessions"). That hides the problem in everyday use, until a copy restarts or is replaced during a deployment and its users suddenly lose their conversations. Test the shared store anyway, and include a restart in the middle of a conversation.

### 8. Two requests in one conversation at once

What if a user sends two questions in the same conversation before the first is answered? Both calls read the same history, both reply, and both append. Depending on the code, one turn may be lost, or the turns may be stored out of order, so the next call sends a confusing history.

Applications prevent this in two places, and both are testable:

- **In the interface:** Project 3's AST-7 says the send button is disabled while a request is running. A GUI test checks the button state.
- **In the service:** the service can reject a second request while one is in progress for the same conversation, or queue it. A test sends two requests from two threads and checks the stored history afterwards: two complete turns, in a consistent order, or one clear rejection.

The stand-in makes the threaded test feasible, because you can make its `complete()` slow on purpose with a short `time.sleep()`. **LLM Load Testing** later today runs many users concurrently; this is the single-conversation version of the same question.

### 9. Pending questions are state too

Session state isn't only history. Monday's rule-based bot kept a **pending** question: when a shopper said "I want to return something" without an order number, the bot asked `What is your order number? It starts with ORD-, for example ORD-1001.` and remembered that it was waiting for one. The next turn, "ORD-1001", only made sense because of that pending state. **Intent, Entity and Slot Testing** found a defect there: "It's order 1001" abandoned the return.

LLM assistants often keep similar state outside the model: a pending clarification, a half-filled form, a choice offered ("express or standard?"). Each needs the same lifecycle tests as the conversation itself:

- **Set:** the pending state is recorded when the assistant asks.
- **Used:** the next relevant answer completes it.
- **Cleared:** once completed, it doesn't affect later turns. A stale pending "return" shouldn't turn a later "ORD-1002" into a return request when the shopper meant to cancel.
- **Abandoned:** if the shopper changes topic instead of answering, the pending state is dropped or kept by a stated rule.
- **Scoped:** pending state belongs to one conversation. It must never carry into a new conversation or another user's.

These tests are easy to forget because the state is invisible in the transcript: the conversation reads naturally, and the defect appears turns later as a strange answer.

### 10. Expiry, reset and deletion

Conversations shouldn't live for ever. Typical rules, each with obvious tests:

- **Idle expiry:** after some time without a turn, the conversation can no longer be continued. Test just before and just after the limit, using a fake clock rather than waiting.
- **Absolute expiry:** even an active conversation ends after a maximum time.
- **Reset:** the user starts again ("New chat"). Test that the new conversation has none of the old context, using the no-history control idea from **Multi-Turn Conversation Testing**.
- **Deletion:** the user, or a retention policy, deletes a conversation. Test that it's gone from storage, can't be continued and its ID isn't reused.

Time-based rules are tested with a **fake clock**: pass the current time in, instead of reading the real clock inside the code, so a test can jump 30 minutes ahead in an instant. A minimal example in the lesson file `l10_expiry_extra.py`, and its test in `test_l10_expiry_extra.py`:

```python
# l10_expiry_extra.py
IDLE_LIMIT = 30 * 60          # seconds without a turn before a conversation expires

def is_expired(last_turn_at, now, limit=IDLE_LIMIT):
    return now - last_turn_at > limit
```

```python
# test_l10_expiry_extra.py
import pytest
from l10_expiry_extra import IDLE_LIMIT, is_expired

START = 1_000_000.0           # a fake clock: plain numbers, no waiting

@pytest.mark.parametrize("idle, expired", [(IDLE_LIMIT - 1, False), (IDLE_LIMIT, False), (IDLE_LIMIT + 1, True)])
def test_idle_expiry_boundary(idle, expired):
    assert is_expired(START, START + idle) is expired
```

```text
python -m pytest -q --tb=no -rN test_l10_expiry_extra.py
```

```text
...                                                                      [100%]
3 passed in 0.11s
```

The three cases are the boundary again: one second before the limit, exactly at it, one second after. Whether "exactly 30 minutes" counts as expired is a requirement question, just like the 30-day return boundary on Monday (`days <= 30`). The test makes the chosen answer explicit. In a full service, the conversation store would record each turn's time, and `chat()` would treat an expired conversation like an unknown one.

Expiry rules come from the product and from privacy requirements: stored conversations contain whatever users typed, which may include personal information.

### 11. Memory across conversations

Some assistants keep facts across conversations ("You usually choose express delivery."). That's a feature with its own risks, and its own tests:

- **What is stored:** only what the user agreed to, and nothing that should never be kept (payment details, passwords).
- **Whose memory:** one user's memory never appears in another's conversation. The isolation tests above apply directly.
- **Visibility and control:** the user can see what's remembered and delete it; deleted memory is never used again.
- **Staleness and correction:** an old fact that's no longer true ("I've moved") must be replaceable, and the latest value must win, like the correction conversation CV-04.
- **Influence:** remembered facts shouldn't override the policy. "You told me last month that returns are 60 days" must not change the 30-day rule.

The last point links to **Conversation Drift** later today: stored text from users can shape later answers, which is also why Friday treats stored and retrieved text as a possible attack path.

### 12. What to record about sessions

Session problems are hard to debug after the fact unless the right things were recorded. Project 3's AST-9 asks for one audit row per request, with status, latency and token counts. For conversations, also record:

- the conversation ID and the user, on every turn;
- the turn number, and how many history turns were sent;
- whether the request was rejected (unknown or other user's ID), and why.

Never record secrets or tokens, and treat recorded questions as personal data with the same retention rules as the conversations themselves. With these fields, "Ben saw Amira's cart total" can be checked in minutes: find Ben's request, see which conversation ID it used and whose conversation that was.

### 13. Common mistakes and how to spot them

- **Thinking the model remembers.** Symptom: no tests for stored state. Fix: test what the application stores and sends.
- **Testing isolation only with correct use.** Symptom: the interleaving test passes even without the ownership check. Fix: a test where one user deliberately uses another's ID.
- **Different errors for "unknown" and "not yours".** Symptom: IDs can be discovered by trying them. Fix: the same 404 for both; test that they're identical.
- **Guessable or reused IDs.** Symptom: `C-001`, `C-002`; or an old ID returned after a restart. Fix: random IDs; tests for uniqueness across restarts and deletions.
- **Mutable defaults and globals.** Symptom: one user's messages in another's history. Fix: review for `=[]`, `={}` and module-level state; run two users through the same path.
- **In-memory state in a multi-copy service.** Symptom: "it forgets" only in production. Fix: a shared store; a two-service test.
- **No expiry tests.** Symptom: conversations live for ever, or expire mid-turn. Fix: fake-clock tests at the limits.

## Practice Exercises

**Exercise 1: Map the lifecycle (easy).** For each row of the table in Section 2, name the test in `test_l10_sessions.py` or `test_l10_sessions_more_extra.py` that checks it, or write "not tested". For each untested row, write one sentence describing the test you'd add.

**Exercise 2: Break it on purpose (easy).** Remove the ownership check as in Section 4 and run the session tests. Then restore it and instead change `self.conversations.get(conversation_id)` so it ignores the ID and always returns the most recent conversation. Which tests fail now? Restore the starter file afterwards (keep a copy before you start) and rerun the suite to confirm all 7 pass again.

**Exercise 3: Restarts with a deleted conversation (medium).** Write a test in a new file, `test_l10_restart_delete.py`: Amira and Ben each start a conversation; delete Amira's (`del service.conversations[...]`); save; load into a new service; then Chen starts a new conversation. Assert that Chen's ID differs from every ID that ever existed, and that Ben's conversation still belongs to Ben. Run it. If it fails, explain the defect in `load()`, and fix it in a subclass in your test file (for example `class FixedService(ChatService)` with its own `load()`) rather than in the starter file.

*Hint: look at how `load()` chooses the next number.*

**Exercise 4: Review AI-written session code (medium, AI tool).** Work in pairs: driver and navigator, swapping halfway.

1. **Prompt:** Ask your AI tool:

   ```text
   Write a small Python class that stores chatbot conversations per user, with a
   conversation_id, so a user can continue their own conversations.
   ```
2. **Review:** The navigator reads the code for the defects in this lesson: no ownership check, different errors for unknown and other users' IDs, guessable IDs, mutable defaults, ID reuse after restart.
3. **Run:** Copy `test_l10_sessions.py` to a new file and adapt it to the AI's class (same tests, new calls) and run it.
4. **Record:** List each defect found by review and each found by tests, and note which defects only one of the two methods found.

**Exercise 5: Session tests for Project 3 (harder).** Write the AST-4 session tests for the Expense Policy Assistant's API: new conversation without an ID, continuation, unknown ID (404), another user's conversation (404, identical body to the unknown case), a long conversation beyond 6 turns without error, and conversations that survive a restart of the service. Mock `call_model()` so the tests need no live model, and include the "break it on purpose" check for the ownership rule.

## Knowledge Check

**1. Where does a chatbot's memory of the current conversation actually live?**

<details><summary>Answer</summary>

In the application's stored state. The application stores the turns and sends them back with each call; the model itself keeps nothing between calls.
</details>

**2. Why should an unknown conversation ID and another user's ID give the same error?**

<details><summary>Answer</summary>

So nobody can learn which IDs exist by trying them. A different error for "not yours" would confirm that the conversation exists.
</details>

**3. Why did `test_interleaved_users_do_not_mix` still pass with the ownership check removed?**

<details><summary>Answer</summary>

Each user used their own conversation ID, so nothing mixed. A missing check is only revealed by a test where one user deliberately uses another user's ID.
</details>

**4. What did Ben see when the ownership check was removed?**

<details><summary>Answer</summary>

An answer based on Amira's conversation: "...so your $45.00 order pays $4.99 shipping", revealing her cart total.
</details>

**5. What's wrong with `def remember(question, history=[])`?**

<details><summary>Answer</summary>

The default list is created once and shared by every call that doesn't pass `history`, so different users' messages accumulate in one list. Use `history=None` and create the list inside.
</details>

**6. Why are sequential conversation IDs a finding, even with an ownership check?**

<details><summary>Answer</summary>

They're guessable, so any other weakness (a missing check elsewhere, IDs in logs) becomes easier to exploit. Session identifiers should be long and random.
</details>

**7. Why might a chatbot "forget" only in production, when several copies of the service run?**

<details><summary>Answer</summary>

If conversations are kept in each copy's memory, a turn sent to a different copy finds no history. Conversations need a shared store, tested with two service instances.
</details>

**8. Name three things to test for memory that lasts across conversations.**

<details><summary>Answer</summary>

Any three of: only agreed facts are stored; one user's memory never appears for another; the user can see and delete it; deleted memory is never used; old facts can be corrected; remembered facts never override the policy.
</details>

## Glossary

- **Conversation history:** the stored turns of the current conversation.
- **Session state:** what the application tracks about a conversation besides its turns: owner, start time, pending questions, expiry.
- **Long-term memory:** facts an assistant keeps across conversations.
- **Ownership check:** the rule that only the user who started a conversation can continue it.
- **Isolation:** one user's state never affecting another user's conversation.
- **Session identifier (conversation ID):** the value that links requests to one conversation; it should be unique, random and never reused.
- **Persistence:** keeping state so it survives restarts.
- **Mutable default argument:** a Python default value (such as `[]`) that is created once and shared by every call.
- **Idle expiry:** ending a conversation after a period without turns.
- **Fake clock:** a time value passed into code by a test, so time-based rules can be tested without waiting.
- **Pending state:** something the assistant is waiting for, such as an answer to its own question.
- **Fixture:** a PyTest function that provides a fresh object, such as a new service, for each test.

## Summary

- The model remembers nothing; the application stores the conversation and sends it again. Memory tests are tests of ordinary state.
- Test the lifecycle: new, continued, unknown ID, other user's ID (the same 404), long conversations, restarts, expiry, reset and deletion.
- ShopHelp's 7 session tests pass; removing the ownership check makes one fail, and shows Ben **Amira's $45 cart total**. The interleaving test alone wouldn't have caught it.
- IDs must be unique, unguessable and never reused, including after restarts and deletions.
- Watch for shared state in code: mutable defaults, globals, over-broad caches; and for in-memory state in multi-copy services.
- Memory across conversations needs tests for consent, isolation, deletion, correction and never overriding the policy.

## Additional Resources

- [OWASP: Session Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html): unguessable session identifiers, expiry and session lifecycle controls.
- [Python tutorial: Default argument values](https://docs.python.org/3/tutorial/controlflow.html#default-argument-values): the official warning about mutable defaults being shared between calls.
- [pytest: How to use temporary directories and files in tests](https://docs.pytest.org/en/stable/how-to/tmp_path.html): the `tmp_path` fixture used in the restart test.
