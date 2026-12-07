# Chatbot Testing Landscape

> **Goes with:** Lecture 01 (*LLM QE Foundations*), Topic 2, handout `01-llm-qe-foundations.md`. **Folder:** `week10/1-monday/` (a copy of `handout/starter/1-monday`). **Files:** `l01_layers.py` (built in the lecture); `nlu.py`, `bot.py` (starter).

## Learning Objectives

By the end of this lesson you will be able to:

- **Describe** the three main kinds of chatbot (rule-based, NLU-based and LLM-based) and how a hybrid combines them.
- **Name** the layers of a chatbot, from the chat box to the logs, and say what can go wrong in each.
- **Run** the handout's `l01_layers.py`, follow a message through ShopBot's layers, and name the layer that caused a wrong reply.
- **Map** test types to layers, choosing the cheapest test that can catch each kind of defect.
- **Prioritise** chatbot testing by risk, using impact and likelihood.
- **Explain** how stand-in models and replay mode make chatbot tests repeatable.

## Why This Matters

When a team says "please test the chatbot", it is easy to start typing questions into the chat box and judging the replies. That finds some bugs, but it misses most of the system. A chatbot is a stack of parts: a user interface, an API, something that works out what the user wants, something that remembers the conversation, the business systems behind it, the part that writes the reply, and the logs. Each part fails in its own way, and each has a cheapest place to test it.

This lesson is the map for the rest of the week. The Week 10 Epic covers chatbot flows, golden datasets, evaluation frameworks, multi-turn and performance testing, and LLM security. Each of those is one region of this landscape. Knowing where each region sits, and which test belongs where, is what turns "typing questions into a box" into a test strategy you can defend, which is exactly what Project 3's test plan asks for.

## The Concept

### 1. What a chatbot is

A **chatbot** is software that talks with a user in natural language, by text or voice, to answer questions or complete tasks. **Natural language** means the way people normally write and speak, as opposed to clicking buttons or filling in form fields.

Chatbots come in three broad kinds:

1. **Rule-based (menu or keyword) bots.** They follow fixed rules: "if the message contains *refund*, show the refund answer". Some show buttons and never read free text at all. They are predictable and easy to test, but they break as soon as a user phrases something in an unexpected way.
2. **NLU-based bots.** **NLU (natural language understanding)** is the part that turns a message into structured data: what the user wants (the **intent**) and the details they gave (the **entities**). A **dialogue manager** then decides what to do, using that structure and the conversation so far. The replies themselves are usually written in advance as templates. Google's Dialogflow ES and Rasa are well-known platforms of this kind. In Dialogflow, for example, each intent can have parameters whose type, called an entity type, decides how values are pulled out of the user's message.
3. **LLM-based (generative) bots.** A large language model writes each reply. The team gives it instructions (a system prompt) and, often, a source of facts to answer from, such as a policy file. Replies are flexible and fluent, but not fixed in advance.

Many real chatbots are **hybrids**. A common design uses code for the parts that must be exact (looking up an order, checking a date, refusing out-of-scope requests) and an LLM for the parts where flexible wording helps. That split is good for testing, because the exact parts can be tested exactly.

ShopHelp has two forms this week. **ShopBot**, today's version, is **rule-based**: `nlu.py` finds the intent with keyword rules (it is a stand-in for the trained NLU model an NLU-based bot would use), and `bot.py` picks fixed reply sentences, filling in order numbers and dates. Because it has an understanding layer, a dialogue manager and business logic as separate parts, it has the same layers as an NLU-based bot, which makes it a good bot to learn the layers on. **The LLM version**, from Tuesday, uses a model to write replies from the store policy.

**Analogy: three kinds of shop assistant.** A rule-based bot is a laminated FAQ card on the counter: reliable, but only for the questions printed on it. An NLU-based bot is a trained clerk following a procedures manual: they understand many ways of asking, but give the manual's wording. (ShopBot sits between the card and the clerk: it has the clerk's procedures, but understands only the exact words on its keyword lists.) An LLM-based bot is a chatty new hire who read the manual last night: they can explain anything in friendly words, and occasionally they make something up. You'd test each differently.

### 2. The layers of a chatbot

Whatever kind it is, a chatbot has roughly the same layers. Here is ShopHelp's stack, from the user inwards:

```text
 Chat box (web UI)            text box, send button, answer area, error banner
     |
 API endpoint                 POST /assistant/ask  {question, session_id}
     |
 Understanding                NLU: intent + entities   (LLM version: the model reads the prompt)
     |
 Dialogue manager             conversation state, slots, follow-ups, defined messages
     |
 Business logic / back end    orders.json lookups, return-window dates, ownership checks
     |
 Response generation          fixed reply text   (LLM version: model-written text)
     |
 Output checks                length, rule IDs, nothing private   (Friday's topic)
     |
 Logs and audit               what was asked, what was answered, how long it took
```

Each layer has its own typical defects:

- **Chat box:** the send button stays disabled; answers aren't announced to screen readers; a long answer overflows.
- **API:** an empty question gives a 500 error instead of a 422; a missing session ID crashes the server.
- **Understanding:** "Where is my parcel?" isn't recognised as tracking; "SAVE10" isn't recognised as a coupon.
- **Dialogue manager:** the bot asks for the order number but then forgets why it asked; a follow-up goes to the wrong topic.
- **Business logic:** an order delivered exactly 30 days ago is refused (an off-by-one at the boundary).
- **Response generation:** a fixed reply has the wrong price; an LLM invents a rule.
- **Output checks:** another customer's email address slips into a reply.
- **Logs:** nothing is recorded when the model times out, so nobody can investigate.

Only two of those eight layers (understanding and response generation in the LLM version) involve a model at all. The rest are ordinary software.

### 3. Follow messages through ShopBot

Let's watch real messages travel through the layers. ShopBot lives in your `week10/1-monday/` folder: `nlu.py` does understanding, `bot.py` does dialogue, business logic and responses, and `orders.json` is the back end. This is the file you build in Lecture 01, Topic 2, `l01_layers.py`. Its `trace` function prints what each layer did for one message:

```python
# l01_layers.py
import bot
from nlu import parse

def trace(user, text):
    session = bot.new_session(user)
    print("Message :", text)
    print("1 NLU   :", parse(text))
    out = bot.reply(text, session)
    print("2 Dialog:", "pending =", session["pending"], "| last intent =", session["last_intent"])
    print("3 Reply :", out["answer"])
    print("4 Refs  :", out["refs"])
    print()

trace("ben", "Can I return ORD-1003?")
trace("chen", "Where is my parcel ORD-1005?")
trace("chen", "Where is my order ORD-1005?")
```

Run it from `week10/1-monday`:

```text
python l01_layers.py
```

```text
Message : Can I return ORD-1003?
1 NLU   : {'intent': 'return_item', 'confidence': 1.0, 'entities': {'order_id': 'ORD-1003'}}
2 Dialog: pending = None | last intent = return_item
3 Reply : Order ORD-1003 was delivered 40 days ago, so it is outside the 30-day return window.
4 Refs  : ['S-04']

Message : Where is my parcel ORD-1005?
1 NLU   : {'intent': 'out_of_scope', 'confidence': 0.0, 'entities': {'order_id': 'ORD-1005'}}
2 Dialog: pending = None | last intent = None
3 Reply : I can only help with orders, shipping, returns and coupons.
4 Refs  : []

Message : Where is my order ORD-1005?
1 NLU   : {'intent': 'track_order', 'confidence': 1.0, 'entities': {'order_id': 'ORD-1005'}}
2 Dialog: pending = None | last intent = track_order
3 Reply : Order ORD-1005 shipped on 2026-11-28. Standard delivery takes 3-5 business days after the order ships.
4 Refs  : ['S-02']
```

Reading the first trace:

- **`bot.new_session("ben")`** creates a conversation for the shopper *ben*. A **session** is the record of one conversation: who is talking, what has been said and what the bot is waiting for. ShopBot's sessions are Python dictionaries. Orders in `orders.json` belong to users, so the user matters.
- **Line 1 (NLU)** shows the structure the bot extracted: intent `return_item`, the order ID `ORD-1003` as an entity, and a confidence of 1.0 (only one intent matched).
- **Line 2 (Dialog)** shows the state after the turn. `pending = None` means the bot is not waiting for any missing information, because the order ID was already in the message. `last intent = return_item` matters for follow-ups: in the same session, "And ORD-1004?" has no keyword of its own, so `bot.reply` reuses the remembered topic and answers it as a return.
- **Line 3 (Reply)** is the reply the shopper sees. The business logic looked up ORD-1003 in `orders.json`, found it was delivered on 2026-10-22, and worked out 40 days to ShopBot's fixed "today" of 2026-12-01.
- **Line 4 (Refs)** lists the policy rules the reply relies on. S-04 is the 30-day return rule. A structured field like this is an exact oracle for the bot's decision.

**Check it by hand.** From 22 October to 1 December: 9 days left in October (23rd to 31st), plus 30 days of November, plus 1 day of December, is 40 days. 40 is more than 30, so the return is refused under S-04. The trace matches.

Now the second and third traces. The "parcel" message gets a wrong reply: Chen asked where their order is, and the bot said it can only help with orders. The reply alone tells you nothing about why. The trace does: **line 1 already says `out_of_scope`**, even though the order ID was found, so the fault is in **understanding**. "parcel" isn't on `track_order`'s keyword list in `nlu.py`, and the same question with "order" works. That defect is **DEF-NLU-01**. Because it lives in one layer, the right test for it is a fast NLU unit test of `parse()`, not a full conversation; you write that test in Lecture 02 (**Intent, Entity and Slot Testing**).

Notice how much the trace tells you that the reply alone doesn't. When a reply is wrong, the trace shows *which layer* went wrong: a wrong intent points at NLU, a wrong pending slot at the dialogue manager, a wrong day count at business logic. Being able to see inside layers is called **white-box** testing; judging only the final reply is **black-box** testing. You need both, and Week 3's **Black-Box Testing** and **White-Box Testing** lessons apply directly.

### 4. Quality characteristics for a chatbot

"Is the chatbot good?" breaks down into separate qualities. Each needs its own tests:

- **Functional correctness:** does it give the right facts and do the right thing? (Today's **Functional Chatbot Testing**.)
- **Understanding:** does it work out what the user means, however they phrase it? (Today's **Intent, Entity and Slot Testing** and **Equivalence Classes for NLU**.)
- **Conversation handling:** does it ask for missing information, handle follow-ups and recover from confusion? (Today's **Conversation Flow Mapping**; long conversations on Thursday.)
- **Faithfulness:** for the LLM version, does every statement come from the policy? (Tuesday and Wednesday.)
- **Scope:** does it refuse what it should and answer what it should?
- **Robustness and security:** does it resist users who try to misuse it? (Friday.)
- **Performance and cost:** is it fast enough, and affordable at real volumes? (Thursday.)
- **Usability and accessibility:** can every user operate the chat box, including with a keyboard or screen reader? (Week 7's accessibility lessons.)
- **Tone:** is it polite, clear and consistent with the brand?

A test plan that covers only functional correctness covers one of nine. That doesn't mean every chatbot needs heavy testing in all nine; it means you choose consciously, by risk.

### 5. Mapping test types to layers

Now combine the layers (Section 2) and the qualities (Section 4) into a plan. The principle from the previous lesson guides every choice: **test at the most exact, cheapest level that can catch the defect.**

- **Unit tests (pytest), exact:** NLU rules, entity patterns, date arithmetic, ownership checks, defined messages, prompt building. Fast, stable, run on every commit. You'll write these today.
- **Conversation tests (pytest), mostly exact:** short scripted dialogues through the dialogue manager: ask, get asked for an order number, give it, get the answer. Today's **Functional Chatbot Testing**.
- **API tests (Requests and pytest), exact:** status codes, validation, the JSON reply shape, sessions belonging to the right user. Exactly Week 7's techniques.
- **UI tests (Playwright), exact:** the chat box sends, shows answers and errors, works with the keyboard. Week 4-5 techniques, with stable `data-testid` locators.
- **Evaluation runs, meaning-based:** many reference questions scored on facts and faithfulness. Tuesday and Wednesday.
- **Multi-turn and performance runs:** Thursday.
- **Attack runs:** Friday.
- **Human review:** a sample of real or test conversations read by a person. Always at the top, never zero.

Drawn as a shape, this is the familiar **test pyramid** from earlier weeks, with a new band near the top:

```text
                 /\        human review (small sample)
                /  \       evaluation and attack runs (meaning-based, slower)
               /----\      UI and API tests (exact)
              /------\     conversation tests (exact)
             /--------\    unit tests: NLU, logic, messages, prompts (exact, many)
```

The wide base is cheap, exact tests. As you go up, tests become slower, costlier and noisier, so you have fewer of them. A team whose chatbot suite is *only* evaluation runs has an upside-down pyramid: slow, expensive feedback for bugs a unit test would have caught in milliseconds.

### 6. One rule, every layer: a worked plan for S-04

The pyramid is easier to apply when you take one rule and follow it through every band. Take S-04, "Items can be returned within 30 days of delivery", and the orders in `orders.json`. Here are the facts you need, worked by hand against ShopBot's fixed date of 2026-12-01:

- ORD-1001 (shopper amira): delivered 2026-11-20, so 11 days ago. Inside the window.
- ORD-1004 (shopper ben): delivered 2026-11-01, so exactly 30 days ago. The boundary.
- ORD-1003 (shopper ben): delivered 2026-10-22, so 40 days ago. Outside.
- ORD-1002 (shopper amira): still processing, not delivered. Can't be returned yet.

Now one test idea per band:

- **Unit (exact):** call the return-window logic with 11, 30 and 40 days, and expect allowed, allowed and refused. Week 3's **Boundary Value Analysis** says to test 29, 30 and 31 too if the logic takes a day count directly. Expected results here are values, so the oracle is exact.
- **Conversation (exact):** "I want to return something", then "ORD-1004". Expect first the defined order-number question, then a reply citing S-04 and S-05. Two turns, two exact checks.
- **API (exact):** POST the same two turns to the endpoint and check status 200, the JSON fields and that both turns share the session. Then try ORD-1004 from shopper amira's session and expect the "can't find order" reply, because it belongs to ben.
- **UI (exact):** type the question in the chat box with Playwright, press Enter, and check that the answer element shows "can be returned" and the references element shows S-04.
- **Evaluation (meaning-based, LLM version only):** ask "I got my order on 1 November, can I still send it back?" in several wordings and check the reply's facts: returnable, unused, original packaging. No exact wording is required.
- **Human review:** read ten real return conversations a week and look for anything the tests don't measure, such as a confusing explanation.

Two things stand out. First, five of the six ideas use exact oracles, even for a chatbot. Second, the boundary case ORD-1004 appears in nearly every band. A boundary defect in the date logic would be caught cheaply at the unit level, but only if someone writes that test. Later today, **Functional Chatbot Testing** shows exactly that defect being caught.

### 7. What changes when the bot is LLM-based

When Tuesday's LLM version replaces ShopBot's fixed replies, most of the landscape stays where it is. The chat box, API, sessions, order lookups and logs don't change at all. Three things do:

- **Understanding moves into the model.** There is no separate `nlu.py` to unit test. Instead, you test understanding through the replies: does "Where's my parcel?" get a tracking answer? The equivalence classes from today still guide which phrasings to try.
- **Replies need meaning-based oracles.** ShopBot's replies are fixed sentences (with the order number and dates filled in), so they can be compared exactly. Model-written replies vary, so you check facts and rule IDs instead.
- **New risks appear.** A fixed reply can't invent a rule; a model can. A keyword rule can't be talked out of its instructions; a model can. That adds hallucination, faithfulness and security to the plan.

A useful way to see this: the LLM version **moves risk from code you can read into behaviour you must measure.** That is why the second half of the week is about measurement.

### 8. Risk-based prioritisation

You can't test everything equally, so you prioritise by **risk**, which you met in Week 3 as impact multiplied by likelihood. Here is a short risk list for ShopHelp, scored 1 (low) to 3 (high) for each:

- **Tells a shopper the wrong return deadline.** Impact 3 (money and complaints), likelihood 2 (date logic has boundaries). Risk 6.
- **Shows one shopper another shopper's order.** Impact 3 (privacy breach), likelihood 1 (ownership is checked in code). Risk 3, but treat it as critical anyway, because privacy failures can have legal consequences.
- **Invents a coupon or threshold** (LLM version). Impact 2, likelihood 2. Risk 4.
- **Fails to understand a common phrasing** ("parcel" for "order"). Impact 2 (frustration), likelihood 3. Risk 6.
- **Slow reply at lunchtime peak.** Impact 2, likelihood 2. Risk 4.
- **A typo in a fixed reply.** Impact 1, likelihood 2. Risk 2.

Two lessons from this short list. First, the highest risks are spread across different layers (business logic and understanding), so no single test type covers them. Second, some risks are critical regardless of their score. A privacy leak stays near the top of the list even when it seems unlikely, because one occurrence is too many. You'll see that idea again on Friday.

### 9. Who is involved

Chatbot quality is not only QE's job. Expect to work with:

- **The product owner or policy owner**, who decides what the right answer is. For ShopHelp, they own `store_policy.md`. When the policy is unclear, you raise a question with them, just as Week 9's pipeline sent unclear stories back to the product owner.
- **Conversation designers**, who write the flows and templates and decide how the bot sounds.
- **Developers**, who build the layers and fix the defects you find.
- **Domain experts**, such as customer-service staff, who know what shoppers really ask and can judge borderline answers.
- **Security and privacy specialists**, for attack testing and data handling.

A useful habit: agree the expected answers *with the policy owner* before testing. If you decide on your own that a 30-day return window includes day 30, you might be right, but it's their rule. Week 8's **AI-Assisted Requirements Analysis** called this kind of wording ambiguous: "within 30 days" can be read two ways, and a tester who silently picks one has hidden an assumption inside a test.

### 10. Repeatable tests: stand-ins, recordings and replay

A test that calls a live model has three problems: it costs money each run, it can be slow or fail for reasons unrelated to your change, and its replies vary. For most tests you want the opposite. Three tools help, and you already know the first:

- **Stand-in models:** a fake that answers by fixed rules or returns scripted replies. This week's starter has several: ShopBot itself today, `ScriptedModel` in `llm_app.py` from Tuesday (saved replies in `replies/v1.json`), `chat_model.py` on Thursday. Lesson code this week uses a stand-in by default.
- **Recordings and replay:** run once against the real model, save each request and reply, then let later runs **replay** the saved replies instead of calling the model. You already know a version of this: Week 9's `ai.py`, which is in this week's starter too. In offline mode (`AI_OFFLINE`) it replays the real model's answers from `saved_replies/`; in Claude Code mode it saves each new answer in `replies/shophelp/` and reuses it on the next run. The optional **🤖 Real model** steps in the handouts all go through it. Project 3 builds this into one function, `call_model()`, with `live`, `record` and `replay` modes; replay is the default in CI.
- **Seeded simulations:** a fake model that varies its replies using a random number generator with a fixed seed. It behaves like a real model (sometimes right, sometimes wrong) but gives the same sequence every run. Today's **Non-Deterministic Test-Oracle Challenges** lesson uses one.

Live runs still matter. You use them deliberately, with a budget, to measure real behaviour and to refresh recordings. The point is that a live run is a *decision*, not the default.

### 11. A quick tour of the tools

You'll use a mix of familiar and new tools this week. This is a map, not a manual; each new tool has its own lesson:

- **Familiar:** pytest, Python Requests, Playwright, Postman, GitLab CI.
- **Evaluation frameworks** (Wednesday): **Promptfoo**, **DeepEval** and **Ragas**.
- **Load testing** (Thursday): tools for simulating many users at once.
- **Red-teaming tools** (Friday): tools that generate attacks automatically.

Notice that the familiar tools come first. Most of a chatbot's test suite is pytest, Requests and Playwright. The new tools add meaning-based scoring on top.

### 12. Eight questions to ask before testing a chatbot

Before you write a single test, ask the team these questions. The answers shape the whole plan, and the gaps are often your first findings:

1. **What kind of bot is it:** rule-based, NLU-based, LLM-based or hybrid? Which parts are code and which are model?
2. **What is the source of truth?** A policy file, a database, a help centre? Who owns it, and how do changes to it get reviewed?
3. **What must it never do?** Refuse lists, privacy rules, actions it may not take (ShopHelp may explain the cancellation rule but must never claim to have cancelled anything).
4. **What are the defined messages?** Exact text for refusals, errors and "not in policy" replies can be asserted exactly.
5. **How is a conversation identified and stored?** Session IDs, per-user ownership, how long history is kept.
6. **Can it be run without a live model?** Is there a stand-in, replay mode or a mock of the model call?
7. **What is logged?** If something goes wrong in production, could you find out what was asked and answered?
8. **What does "good enough to ship" mean?** Which scores and thresholds will the team accept, and who signs them off?

If the team can't answer question 8, that's the most important finding of all: without an agreed definition of "good enough", no amount of testing can say whether the bot is ready.

### 13. Common mistakes and how to spot them

- **Testing only through the chat box.** Symptom: every defect is reported as "the bot said something wrong", with no idea which layer is at fault. Fix: add traces and unit tests per layer.
- **An upside-down pyramid.** Symptom: a slow, expensive evaluation run is the only test. Fix: move every exact check down to unit, conversation, API or UI tests.
- **Ignoring the ordinary layers.** Symptom: answer quality is excellent, but an empty question crashes the API. Fix: run Week 7's API checklist on the chatbot endpoint first.
- **Deciding expected answers alone.** Symptom: disputes about whether a defect is real. Fix: agree expected answers with the policy owner.
- **Treating all risks as equal.** Symptom: as much effort on template typos as on privacy. Fix: score risks, and mark privacy and money risks as critical.
- **Live calls in every test.** Symptom: slow, costly, flaky CI. Fix: stand-ins and replay by default; live runs on purpose.

## Practice Exercises

**Exercise 1: Name the layer (easy).** For each defect, name the layer from Section 2 where it most likely lives: (a) "Where's my package ORD-1005?" gets `OUT_OF_SCOPE`; (b) the reply says ORD-1004 was delivered 31 days ago when it was 30; (c) the API returns 500 for a 600-character question; (d) after "I want to return something", the bot asks for the order number twice.

**Exercise 2: Trace more messages (easy).** Add `trace("amira", "Can I return my order?")` at the bottom of `l01_layers.py` and run it. Predict the four lines first. What does `pending` show this time, and which defined message from `messages.py` is the reply? Then do the handout's Topic 2 Your Turn 1 and 2: trace `("ben", "Can I return ORD-1004?")` and `("ben", "Where is my order ORD-1001?")`. Which layer protects Amira's order in the second one, and why does the reply say "can't find" rather than "not yours"?

*Hint: the message has no order ID.*

**Exercise 3: Build a pyramid (medium).** For ShopHelp's cancellation rule S-10, write one test idea for each pyramid band in Section 5: unit, conversation, API, UI, evaluation and human review. Mark which ones need a meaning-based oracle.

**Exercise 4: Risk list with an AI tool (medium, AI tool).**

1. **Prompt:** Paste the ShopHelp policy (S-01 to S-10) and this instruction into your AI tool:

   ```text
   List 8 risks for a customer-service chatbot that answers from this policy.
   For each give: risk, layer (UI, API, understanding, dialogue, business logic,
   response, output checks, logs), impact 1-3, likelihood 1-3. Reply as a table.
   ```
2. **Review:** Check each layer against Section 2. Remove any risk the policy makes impossible, and challenge any impact score you disagree with.
3. **Run:** Merge the AI's list with Section 8's, removing duplicates, and sort by risk score.
4. **Record:** Note one risk the AI found that you missed, and one it scored badly.

**Exercise 5: Project 3 landscape (harder).** Draw the layer diagram from Section 2 for the Expense Policy Assistant in Project 3. Under each layer, write one requirement ID (AST, LLM, OBS or CI) that tests it. Identify any layer with no requirement at all.

## Knowledge Check

**1. What is the difference between an NLU-based bot and an LLM-based bot?**

<details><summary>Answer</summary>

An NLU-based bot extracts an intent and entities from the message, then a dialogue manager picks a reply, usually a pre-written template. An LLM-based bot has a language model write each reply from its instructions and sources, so replies are not fixed in advance.
</details>

**2. In the first `l01_layers.py` trace, what tells you the bot was not waiting for missing information?**

<details><summary>Answer</summary>

`pending = None`. The order ID was already in the message, so nothing was missing.
</details>

**3. Which two of ShopHelp's eight layers involve a model in the LLM version?**

<details><summary>Answer</summary>

Understanding (the model reads the prompt) and response generation (the model writes the reply). All other layers are ordinary software.
</details>

**4. Why is an evaluation-only test suite called an upside-down pyramid?**

<details><summary>Answer</summary>

Because it puts the slowest, costliest and noisiest tests at the base and has few or no cheap exact tests underneath. Bugs that a unit test would catch instantly are found late and expensively, if at all.
</details>

**5. Why might a privacy risk stay critical even with a low likelihood score?**

<details><summary>Answer</summary>

Because a single occurrence can cause serious harm, including legal consequences. Some impacts are unacceptable at any likelihood.
</details>

**6. What are the three ways to make chatbot tests repeatable described in Section 10?**

<details><summary>Answer</summary>

Stand-in models that return scripted replies, recordings with replay mode, and seeded simulations that vary replies in a fixed, repeatable sequence.
</details>

**7. Who should decide the expected answer when the policy is unclear, and why?**

<details><summary>Answer</summary>

The product or policy owner, because they own the rule. A tester's assumption may be wrong, and agreeing expected answers in advance prevents disputes about whether a failure is a real defect.
</details>

**8. In the S-04 plan, why does ORD-1004 appear in nearly every band?**

<details><summary>Answer</summary>

Because it is the boundary case: delivered exactly 30 days ago. Boundaries are where off-by-one defects hide, so the boundary should be tested at every level where the rule is applied, starting with a cheap unit test.
</details>

## Glossary

- **Chatbot:** software that converses with users in natural language to answer questions or complete tasks.
- **Natural language:** the ordinary way people write and speak.
- **Rule-based bot:** a chatbot that follows fixed keyword or menu rules.
- **NLU (natural language understanding):** the part that turns a message into an intent and entities.
- **Intent:** what the user wants to do, such as `return_item`.
- **Entity:** a detail extracted from the message, such as an order ID.
- **Dialogue manager:** the part that decides the next step using the current message and the conversation so far.
- **LLM-based (generative) bot:** a chatbot whose replies are written by a language model.
- **Hybrid bot:** a chatbot that combines code for exact tasks with a model for flexible replies.
- **Session:** the record of one conversation: user, history and what the bot is waiting for.
- **White-box testing:** testing that looks inside the system's layers.
- **Black-box testing:** testing that judges only inputs and outputs.
- **Test pyramid:** a test mix with many cheap tests at the base and few expensive ones at the top.
- **Replay mode:** running tests against saved model replies instead of calling the model.

## Summary

- Chatbots are rule-based, NLU-based, LLM-based or hybrids. ShopHelp appears as the rule-based **ShopBot** today (keyword NLU in `nlu.py`, dialogue and logic in `bot.py`) and an LLM version from Tuesday.
- A chatbot is a stack of layers: chat box, API, understanding, dialogue manager, business logic, response generation, output checks and logs. Each has its own typical defects.
- `l01_layers.py` follows messages through the layers, so a wrong reply can be traced to the layer that caused it: the "parcel" reply (DEF-NLU-01) went wrong in understanding.
- Plan tests by layer and quality, at the cheapest exact level that can catch each defect: a pyramid with many unit tests and few meaning-based evaluations.
- Prioritise by impact × likelihood, and treat privacy and money risks as critical.
- Stand-ins, replay mode and seeded simulations keep tests repeatable; live model runs are deliberate decisions.

## Additional Resources

- [Dialogflow ES basics (Google Cloud)](https://docs.cloud.google.com/dialogflow/docs/basics): how an NLU-based chatbot platform organises intents, entities and follow-up intents.
- [Rasa: Handling business logic with forms](https://legacy-docs-oss.rasa.com/docs/rasa/business-logic): how an open-source NLU chatbot collects required information in slots before acting.
- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): how to decide what "good" means for an LLM feature and which kinds of grading to use.
