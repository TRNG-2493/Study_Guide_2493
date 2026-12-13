# Weekly Knowledge Check: [Week10-LLM-Chatbot-QE]
## Day 1 (Monday): LLM/Chatbot Testing Fundamentals

**Topics covered:** LLM QE vs. traditional QE · Chatbot testing landscape · Conversation flow mapping · Intent, entity and slot testing · Equivalence classes for NLU · Functional chatbot testing · Non-deterministic test-oracle challenges

**Format:** 50 questions · Part 1 MCQ (1–20) · Part 2 True/False (21–30) · Part 3 Code Prediction (31–38) · Part 4 Fill-in-the-Blank (39–45) · Part 5 Scenario & Matching (46–50)

---

## Part 1: Multiple Choice

### 1. What is the most fundamental difference between testing an LLM application and testing a traditional deterministic application?
- [ ] A) LLM applications cannot be tested automatically
- [ ] B) LLM outputs can vary between runs and often have many valid answers, so a single exact expected output is rarely available
- [ ] C) LLM applications do not need regression testing
- [ ] D) Traditional applications have no test oracle

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) LLM outputs can vary between runs and often have many valid answers

**Explanation:** Traditional QE compares the actual output to one exact expected result. LLM output is probabilistic, so testers check properties, meaning and rubric criteria instead of exact strings.
- **Why others are wrong:**
  - A) LLM apps can be tested automatically with semantic, rubric-based and statistical assertions.
  - C) Model and prompt changes make regression testing *more* important.
  - D) Traditional apps usually have a clear oracle, which is exactly what LLM apps lack.
</details>

---

### 2. A chatbot is asked "Summarize our refund policy." Which assertion is most appropriate?
- [ ] A) `response == "Refunds are accepted within 30 days."`
- [ ] B) Check that the response mentions the 30-day window and contains no claims missing from the policy
- [ ] C) Compare a screenshot of the response pixel by pixel
- [ ] D) Only check that the HTTP status is 200

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A property-based check confirms that the key facts are present and nothing is invented, and it still allows valid differences in wording.
- **Why others are wrong:**
  - A) Exact match fails on any valid paraphrase.
  - C) Pixel comparison tests rendering, not content.
  - D) A 200 status shows the service answered, not that the answer is right.
</details>

---

### 3. Which type of chatbot relies mainly on predefined decision trees, buttons and keyword rules?
- [ ] A) Generative LLM chatbot
- [ ] B) Rule-based chatbot
- [ ] C) Retrieval-augmented chatbot
- [ ] D) Agentic chatbot

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) Rule-based chatbot

**Explanation:** Rule-based bots follow scripted paths, so they are largely deterministic and easy to test with exact assertions.
- **Why others are wrong:**
  - A) Generative bots produce free text with an LLM.
  - C) RAG bots retrieve documents and generate answers from them.
  - D) Agentic bots plan and call tools on their own.
</details>

---

### 4. What best describes a *hybrid* chatbot?
- [ ] A) A bot that runs on both web and mobile
- [ ] B) A bot that uses NLU intent routing for known tasks and an LLM for open-ended responses
- [ ] C) A bot that is half tested manually and half automatically
- [ ] D) A bot that supports two languages

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Hybrid bots combine deterministic flows (intents, slots, APIs) with generative LLM answers. Testers need both exact checks and semantic or rubric checks.
- **Why others are wrong:**
  - A) That describes multi-channel deployment, not architecture.
  - C) That describes a test strategy, not a bot type.
  - D) That describes a multilingual bot.
</details>

---

### 5. In a conversation flow map, what does a *fallback* node represent?
- [ ] A) The first greeting message
- [ ] B) How the bot responds when it cannot understand or match the user's input
- [ ] C) The database backup process
- [ ] D) The end of a successful transaction

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Fallback handles unrecognized or low-confidence input, usually by asking the user to rephrase or offering options. It is one of the most frequently reached nodes in production.
- **Why others are wrong:**
  - A) That is the start or welcome node.
  - C) Backups are not part of conversation design.
  - D) That is a terminal success node.
</details>

---

### 6. What is the main value of conversation flow mapping to a tester?
- [ ] A) It replaces the need for test cases
- [ ] B) It shows states and transitions, so testers can derive test paths and measure coverage
- [ ] C) It improves model accuracy
- [ ] D) It reduces token costs

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A flow map works like a state diagram. Every state, transition, fallback and escalation becomes a candidate test path, which makes coverage measurable.
- **Why others are wrong:**
  - A) Test cases are derived *from* the map, not replaced by it.
  - C) Mapping documents behaviour; it doesn't train the model.
  - D) Token cost is unrelated to flow mapping.
</details>

---

### 7. In the utterance "Book a flight to Paris on Friday", which pair is correctly labelled?
- [ ] A) Intent: `Paris` · Entity: `book_flight`
- [ ] B) Intent: `book_flight` · Entities: `destination=Paris`, `date=Friday`
- [ ] C) Intent: `Friday` · Entity: `flight`
- [ ] D) Intent: `travel` · Entities: none

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The intent is the user's goal (booking a flight). Entities are the specific values extracted from the utterance (destination, date).
- **Why others are wrong:**
  - A) Intent and entity are swapped.
  - C) "Friday" is a date entity, not a goal.
  - D) The utterance clearly contains extractable entities.
</details>

---

### 8. A flight-booking bot needs `origin`, `destination` and `date`. The user only gives the destination. What is the correct behaviour to test?
- [ ] A) The bot books with default values
- [ ] B) The bot reprompts for the missing required slots
- [ ] C) The bot ends the conversation
- [ ] D) The bot hands off to a human immediately

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Slot filling means the bot keeps asking for missing required information before it completes the task.
- **Why others are wrong:**
  - A) Silent defaults can book the wrong flight.
  - C) Ending the conversation abandons a recoverable task.
  - D) Handoff is for failures or user requests, not for normal slot collection.
</details>

---

### 9. What should happen when an NLU model's intent confidence falls below the configured threshold?
- [ ] A) Execute the top intent anyway
- [ ] B) Route to fallback or a clarification question
- [ ] C) Restart the bot
- [ ] D) Pick a random intent

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The threshold prevents the bot from acting on uncertain predictions. Tests should check behaviour just below, at and just above the threshold.
- **Why others are wrong:**
  - A) Acting on low-confidence intents causes wrong actions.
  - C) Restarting loses context and is never the expected behaviour.
  - D) Random selection is nonsensical.
</details>

---

### 10. In NLU testing, what is an equivalence class?
- [ ] A) A Python class for storing test data
- [ ] B) A group of utterances expected to produce the same intent or behaviour, so a representative sample can stand in for the group
- [ ] C) Two models with equal accuracy
- [ ] D) A set of identical strings

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Equivalence partitioning groups inputs the system should treat the same way, such as formal, slang and typo variants of "check balance". Testers sample from each group instead of testing every possible phrasing.
- **Why others are wrong:**
  - A) It is a test design concept, not a code construct.
  - C) Model comparison is unrelated.
  - D) The class is defined by expected behaviour, not identical text.
</details>

---

### 11. For a banking bot's `check_balance` intent, which utterance belongs to the *out-of-scope* class?
- [ ] A) "What's my balance?"
- [ ] B) "bal pls"
- [ ] C) "What's the weather in Delhi?"
- [ ] D) "How much money is in my account?"

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C)

**Explanation:** Weather is outside the banking domain. The bot should recognize that and respond gracefully instead of forcing it into a banking intent.
- **Why others are wrong:**
  - A) A formal in-scope phrasing of check_balance.
  - B) A slang or abbreviated in-scope phrasing.
  - D) A paraphrased in-scope phrasing.
</details>

---

### 12. Which test input targets a *boundary* class for NLU?
- [ ] A) A complete, well-formed sentence
- [ ] B) A single word or very short fragment such as "bal?"
- [ ] C) A question copied from the training data
- [ ] D) A sentence the bot was explicitly trained on

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Extremely short, ambiguous or very long inputs sit at the edges of what NLU handles reliably, so they are boundary cases.
- **Why others are wrong:**
  - A) Well-formed sentences are the nominal case.
  - C) & D) Training examples overstate accuracy and don't probe boundaries.
</details>

---

### 13. When testing human handoff, what is the most important thing to verify?
- [ ] A) The bot says "goodbye"
- [ ] B) The conversation context and transcript reach the human agent so the user doesn't have to repeat themselves
- [ ] C) The bot's response time is under 100 ms
- [ ] D) The chat window changes colour

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A handoff succeeds functionally when the context transfers. Losing context forces users to start over and is a common defect.
- **Why others are wrong:**
  - A) A farewell message is cosmetic.
  - C) That is a performance concern, not the core of handoff.
  - D) A UI detail, not functional correctness.
</details>

---

### 14. What is the "test oracle problem"?
- [ ] A) The test environment is down
- [ ] B) It is hard or impossible to know the exact correct output for a given input
- [ ] C) Tests run too slowly
- [ ] D) The database is called Oracle

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** An oracle decides whether an output is correct. With open-ended LLM output there are many acceptable answers and no single exact expected value.
- **Why others are wrong:**
  - A) That is an environment problem.
  - C) Speed is unrelated.
  - D) A pun, not the concept.
</details>

---

### 15. Which statement about `temperature = 0` is most accurate?
- [ ] A) It guarantees identical outputs on every run
- [ ] B) It reduces sampling randomness, but outputs can still vary because of infrastructure and numerical factors
- [ ] C) It makes the model refuse all requests
- [ ] D) It doubles the context window

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Temperature 0 makes decoding close to greedy, but batching, floating-point arithmetic and model updates can still change outputs. Tests should not assume perfect determinism.
- **Why others are wrong:**
  - A) This is a common misconception.
  - C) Temperature doesn't control refusals.
  - D) Temperature has no effect on context size.
</details>

---

### 16. What is metamorphic testing in the LLM context?
- [ ] A) Testing that the model changes its weights
- [ ] B) Checking that related inputs produce correspondingly related outputs, e.g. a paraphrased question gets a semantically equivalent answer
- [ ] C) Testing the bot's UI animations
- [ ] D) Running the same input once

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Metamorphic relations avoid the oracle problem. You don't need the exact answer; you check that outputs stay consistent across controlled input changes.
- **Why others are wrong:**
  - A) Weights don't change during inference.
  - C) Unrelated to UI.
  - D) One run can't show a relation between inputs.
</details>

---

### 17. Because LLM output is non-deterministic, what is a sound strategy for a critical test?
- [ ] A) Run it once and trust the result
- [ ] B) Run it N times and require the pass rate to meet a threshold (e.g. ≥ 90%)
- [ ] C) Skip it
- [ ] D) Run it only in production

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Repeated runs turn a flaky single result into a measurable reliability statistic.
- **Why others are wrong:**
  - A) One run can hide intermittent failures.
  - C) Skipping critical tests is unsafe.
  - D) Production-only testing exposes users to defects.
</details>

---

### 18. What does a confusion matrix show for an intent classifier?
- [ ] A) Which users are confused
- [ ] B) For each actual intent, how often it was predicted as each intent, revealing systematic misclassifications
- [ ] C) Token costs per intent
- [ ] D) Latency per intent

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Off-diagonal cells show which intents get mixed up, for example `cancel_order` predicted as `track_order`, so you know where to add training data or tests.
- **Why others are wrong:**
  - A) It measures the model, not users.
  - C) & D) Those are performance metrics.
</details>

---

### 19. Mid-way through booking, a user asks "What's your baggage policy?" and then says "OK, continue booking." What is this called, and what should be tested?
- [ ] A) Fallback; test that the bot ends the conversation
- [ ] B) Digression; test that the bot answers the side question and then resumes the booking with slots intact
- [ ] C) Handoff; test escalation
- [ ] D) Timeout; test session expiry

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** A digression is a temporary topic switch. Good bots keep the original flow's state and resume it afterwards.
- **Why others are wrong:**
  - A) The input was understood, so this isn't fallback.
  - C) No human is needed.
  - D) The session didn't expire.
</details>

---

### 20. Of 100 utterances the model predicted as `cancel_order`, 90 truly were `cancel_order`. What is the precision for that intent?
- [ ] A) 0.10
- [ ] B) 0.90
- [ ] C) 1.00
- [ ] D) Cannot be calculated without total test size

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 0.90

**Explanation:** Precision = true positives ÷ all predicted positives = 90 ÷ 100.
- **Why others are wrong:**
  - A) 0.10 is the false-discovery rate.
  - C) Ten predictions were wrong, so it can't be 1.00.
  - D) Precision only needs the predicted-positive count; *recall* would need the actual-positive count.
</details>

---

## Part 2: True / False

### 21. True or False: Setting `temperature = 0` guarantees the model returns identical output every time.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** It reduces variability but doesn't eliminate it. Infrastructure, batching and model version changes can still alter outputs.
</details>

---

### 22. True or False: Traditional QE usually relies on exact expected outputs, while LLM QE often relies on semantic, rubric or property-based checks.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** This shift in oracle strategy is the core difference between the two disciplines.
</details>

---

### 23. True or False: An intent and an entity are the same thing.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** The intent is *what the user wants* (book_flight). Entities are *details* in the utterance (Paris, Friday).
</details>

---

### 24. True or False: Equivalence partitioning for NLU means you must test every possible paraphrase.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** The point of partitioning is to test *representatives* of each class, because every paraphrase is impossible to enumerate.
</details>

---

### 25. True or False: Fallback responses should be tested as rigorously as happy paths.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Real users trigger fallback often. A poor fallback (loops, dead ends) is one of the biggest causes of chatbot abandonment.
</details>

---

### 26. True or False: A conversation flow map only needs to document happy paths.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Error, fallback, digression, cancellation and escalation paths are where most defects hide, so they must be mapped too.
</details>

---

### 27. True or False: If an LLM chatbot passes a test once, that test is proven to pass reliably.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Non-deterministic systems need repeated runs and pass-rate thresholds before you can claim reliability.
</details>

---

### 28. True or False: Slot values should be validated, e.g. a booking date must not be in the past.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Extracting a value isn't enough. Business rules on slot values must be tested, including the reprompt when a value is invalid.
</details>

---

### 29. True or False: Out-of-scope utterances should be included in NLU test sets.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Without out-of-scope tests you can't confirm that the bot avoids forcing unrelated input into the wrong intent.
</details>

---

### 30. True or False: Metamorphic testing requires knowing the exact expected output for each input.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Metamorphic testing checks *relations between outputs* (e.g. paraphrase → equivalent answer), which is why it helps with the oracle problem.
</details>

---

## Part 3: Code Prediction

### 31. What does this code print?
```python
responses = ["Paris", "paris", "Paris."]
expected = "Paris"
print(sum(r == expected for r in responses))
```
- [ ] A) 3
- [ ] B) 2
- [ ] C) 1
- [ ] D) 0

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 1

**Explanation:** Only `"Paris"` matches exactly. Case and punctuation differences fail `==`, which shows how brittle exact assertions are for LLM output.
- **Why others are wrong:**
  - A) & B) `"paris"` and `"Paris."` are not equal to `"Paris"`.
  - D) The first response does match.
</details>

---

### 32. What does this code print?
```python
def norm(s):
    return s.strip().lower().rstrip(".")

print(len({norm(r) for r in ["Paris", " paris", "Paris."]}))
```
- [ ] A) 3
- [ ] B) 2
- [ ] C) 1
- [ ] D) Error

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 1

**Explanation:** After stripping whitespace, lowercasing and removing the trailing period, all three become `"paris"`, so the set has one element. Normalization makes exact checks more tolerant.
- **Why others are wrong:**
  - A) & B) Normalization removes every difference.
  - D) The code is valid.
</details>

---

### 33. What does this code print?
```python
def route(intent, conf, threshold=0.7):
    return intent if conf >= threshold else "fallback"

print(route("check_balance", 0.69), route("transfer", 0.7))
```
- [ ] A) `check_balance transfer`
- [ ] B) `fallback transfer`
- [ ] C) `fallback fallback`
- [ ] D) `check_balance fallback`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `fallback transfer`

**Explanation:** 0.69 < 0.7 goes to fallback. 0.7 ≥ 0.7 passes. Always test values just below, at and just above the threshold.
- **Why others are wrong:**
  - A) 0.69 is below the threshold.
  - C) 0.7 meets the threshold because the operator is `>=`.
  - D) Both results are reversed.
</details>

---

### 34. What does this code print?
```python
required = ["origin", "destination", "date"]
slots = {"origin": "Delhi", "date": None}
missing = [s for s in required if not slots.get(s)]
print(missing)
```
- [ ] A) `['destination']`
- [ ] B) `['date']`
- [ ] C) `['destination', 'date']`
- [ ] D) `[]`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `['destination', 'date']`

**Explanation:** `destination` is absent (`.get` returns `None`) and `date` is `None`. Both are falsy, so the bot should reprompt for both.
- **Why others are wrong:**
  - A) Misses that a `None` value counts as unfilled.
  - B) Misses the absent key.
  - D) Two slots are unfilled.
</details>

---

### 35. What does this code print?
```python
results = [True, True, False, True, True, True, False, True, True, True]
rate = sum(results) / len(results)
print("PASS" if rate >= 0.9 else "FAIL", rate)
```
- [ ] A) `PASS 0.9`
- [ ] B) `FAIL 0.8`
- [ ] C) `PASS 0.8`
- [ ] D) `FAIL 0.2`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `FAIL 0.8`

**Explanation:** 8 of 10 runs passed, so the rate is 0.8, below the 0.9 bar. This is how statistical pass-rate gating handles non-determinism.
- **Why others are wrong:**
  - A) There are two `False` values, not one.
  - C) 0.8 doesn't meet 0.9.
  - D) 0.2 is the failure rate.
</details>

---

### 36. What does this code print?
```python
flow = {"start": {"greet": "menu"},
        "menu": {"balance": "show_balance", "agent": "handoff"}}
state = "start"
for event in ["greet", "agent"]:
    state = flow[state].get(event, "fallback")
print(state)
```
- [ ] A) `menu`
- [ ] B) `show_balance`
- [ ] C) `handoff`
- [ ] D) `fallback`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) `handoff`

**Explanation:** start →(greet)→ menu →(agent)→ handoff. Encoding the flow map as a transition table lets you generate path tests.
- **Why others are wrong:**
  - A) That is only the state after the first event.
  - B) Requires the `balance` event.
  - D) Both events exist in the table.
</details>

---

### 37. Using the same `flow` dictionary, what happens here?
```python
state = "start"
for event in ["greet", "weather", "balance"]:
    state = flow[state].get(event, "fallback")
print(state)
```
- [ ] A) Prints `show_balance`
- [ ] B) Prints `fallback`
- [ ] C) Raises `KeyError`
- [ ] D) Prints `menu`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) Raises `KeyError`

**Explanation:** "weather" moves the state to `fallback`, but `fallback` has no entry in `flow`, so `flow["fallback"]` raises `KeyError`. The flow map has a dead end with no way to recover from fallback, which is a real design defect.
- **Why others are wrong:**
  - A) The bot never gets back to `menu`.
  - B) The error happens on the next iteration, before printing.
  - D) The state moved past `menu`.
</details>

---

### 38. What does this code print?
```python
classes = {
    "check_balance": ["what's my balance", "balance pls", "how much money do I have"],
    "out_of_scope": ["tell me a joke"],
}
tests = [(c, u[0]) for c, u in classes.items()]
print(len(tests))
```
- [ ] A) 1
- [ ] B) 2
- [ ] C) 3
- [ ] D) 4

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 2

**Explanation:** One representative (`u[0]`) is taken from each of the two classes. That is equivalence partitioning in code.
- **Why others are wrong:**
  - A) There are two classes.
  - C) & D) Only one utterance per class is selected.
</details>

---

## Part 4: Fill-in-the-Blank

### 39. The difficulty of knowing the exact correct output for a given input is called the test ______ problem.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `oracle`

**Explanation:** The oracle decides pass or fail. LLMs' open-ended output makes a precise oracle hard to define.
</details>

---

### 40. Collecting all the pieces of information a task needs (date, destination, etc.) through follow-up questions is called slot ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `filling`

**Explanation:** Slot filling repeatedly prompts for missing required entities until the task can run.
</details>

---

### 41. Checking that a paraphrased question produces an equivalent answer is an example of ______ testing.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `metamorphic`

**Explanation:** Metamorphic testing checks relations between outputs for related inputs, with no exact oracle needed.
</details>

---

### 42. Utterances outside the chatbot's intended domain are called ______-of-scope utterances.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `out`

**Explanation:** Out-of-scope inputs should get a graceful "I can't help with that" response, not a wrong intent.
</details>

---

### 43. Transferring a conversation from the bot to a live person is called human ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `handoff` (also "escalation")

**Explanation:** The key functional check is that the context transfers with the conversation.
</details>

---

### 44. The generation parameter that controls the randomness of token sampling is called ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `temperature`

**Explanation:** Higher temperature gives more varied output. Lower is more focused but still not fully deterministic.
</details>

---

### 45. A table comparing actual intents against predicted intents is called a ______ matrix.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `confusion`

**Explanation:** Off-diagonal cells show which intents the classifier confuses with each other.
</details>

---

## Part 5: Scenario & Matching

### 46. Match each term to its definition.

| Term | Definition |
|---|---|
| 1. Intent | a. A specific value extracted from the utterance (e.g. "Paris") |
| 2. Entity | b. A required parameter the bot must collect to complete a task |
| 3. Slot | c. The goal or purpose behind the user's message |
| 4. Fallback | d. Behaviour when the bot can't understand the input |

- [ ] A) 1-c, 2-a, 3-b, 4-d
- [ ] B) 1-a, 2-c, 3-b, 4-d
- [ ] C) 1-c, 2-b, 3-a, 4-d
- [ ] D) 1-d, 2-a, 3-b, 4-c

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) 1-c, 2-a, 3-b, 4-d

**Explanation:** The intent is the goal, entities are extracted values, slots are required parameters (often filled by entities), and fallback handles misunderstood input.
- **Why others are wrong:**
  - B) Swaps intent and entity.
  - C) Swaps entity and slot. A slot is the *parameter*; an entity is the *extracted value*.
  - D) Swaps intent and fallback.
</details>

---

### 47. A bot asks "Which city are you flying from?" and the user replies "Actually, cancel that." What should the test verify?
- [ ] A) The bot treats "Actually, cancel that" as a city name
- [ ] B) The bot recognizes a cancel intent, abandons the booking flow and confirms the cancellation
- [ ] C) The bot repeats the city question
- [ ] D) The bot escalates to a human

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Users change their minds mid-flow. The bot must detect global intents such as cancel even while waiting for a slot value.
- **Why others are wrong:**
  - A) Forcing input into a slot is a classic defect.
  - C) Re-asking ignores the user's clear request.
  - D) Cancelling doesn't need a human.
</details>

---

### 48. A refund-policy test fails intermittently. Over three runs the bot gave three differently worded but factually correct answers. What is the best fix?
- [ ] A) Mark the test as flaky and ignore it
- [ ] B) Replace the exact-match assertion with a semantic or rubric-based assertion that checks the key facts
- [ ] C) Increase the temperature
- [ ] D) Hard-code the bot's response

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The bot isn't failing; the *oracle* is wrong. Checking meaning and required facts tolerates valid paraphrases.
- **Why others are wrong:**
  - A) Ignoring tests hides real regressions.
  - C) Higher temperature increases variation.
  - D) Hard-coding defeats the purpose of a generative bot.
</details>

---

### 49. Match each chatbot type to its main testing implication.

| Chatbot type | Testing implication |
|---|---|
| 1. Rule-based | a. Need both exact checks (flows) and semantic checks (free text) |
| 2. Generative LLM | b. Largely deterministic; exact assertions work well |
| 3. Hybrid | c. Answers depend on retrieved documents; test retrieval and grounding |
| 4. RAG-based | d. Open-ended output; needs semantic/rubric oracles and repeated runs |

- [ ] A) 1-b, 2-d, 3-a, 4-c
- [ ] B) 1-d, 2-b, 3-a, 4-c
- [ ] C) 1-b, 2-a, 3-d, 4-c
- [ ] D) 1-b, 2-d, 3-c, 4-a

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) 1-b, 2-d, 3-a, 4-c

**Explanation:** Rule-based bots are predictable. Generative bots need flexible oracles. Hybrids need both. RAG bots add retrieval quality as a testable layer.
- **Why others are wrong:**
  - B) Swaps rule-based and generative.
  - C) Swaps generative and hybrid.
  - D) Swaps hybrid and RAG.
</details>

---

### 50. A team built NLU test classes for a banking bot used in India: formal English, casual English, typos and out-of-scope. Which important equivalence class is missing?
- [ ] A) Questions asked at night
- [ ] B) Code-mixed / multilingual input, e.g. Hinglish ("mera balance kitna hai?")
- [ ] C) Questions containing the letter "z"
- [ ] D) Messages sent from Android phones

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Real users mix languages, and that changes how NLU behaves. Equivalence classes should reflect the actual user population.
- **Why others are wrong:**
  - A) Time of day doesn't affect NLU behaviour.
  - C) An arbitrary character property doesn't define an equivalence class.
  - D) The device is a channel concern, not an NLU input class.
</details>

---
