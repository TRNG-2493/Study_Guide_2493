# Weekly Knowledge Check: [Week10-LLM-Chatbot-QE]
## Day 4 (Thursday): Multi-Turn & Performance Testing

**Topics covered:** Multi-turn conversation testing · Memory and session state · Context-window limits · Context retention · Conversation drift · Latency and throughput · Token usage and cost · LLM load testing

**Format:** 50 questions · Part 1 MCQ (1–20) · Part 2 True/False (21–30) · Part 3 Code Prediction (31–38) · Part 4 Fill-in-the-Blank (39–45) · Part 5 Scenario & Matching (46–50)

---

## Part 1: Multiple Choice

### 1. What makes multi-turn conversation testing harder than single-turn testing?
- [ ] A) Multi-turn tests use more CPU
- [ ] B) Each response depends on the accumulated state of earlier turns, so defects can appear only after several exchanges
- [ ] C) Multi-turn tests can't be automated
- [ ] D) Single-turn tests don't need assertions

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Context, references and state build up over turns. A bot can answer each question well in isolation and still fail in a conversation.
- **Why others are wrong:**
  - A) Compute isn't the core difficulty.
  - C) Scripted and simulated-user conversations can be automated.
  - D) Every test needs assertions.
</details>

---

### 2. Turn 1: "What's the price of the Pixel 9?" Turn 2: "Does it come in green?" What does turn 2 primarily test?
- [ ] A) Latency
- [ ] B) Coreference resolution: "it" must be understood as the Pixel 9
- [ ] C) Token cost
- [ ] D) Intent confidence threshold

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Pronouns and ellipsis depend on earlier turns. Resolving them correctly is a core multi-turn capability.
- **Why others are wrong:**
  - A) & C) Performance and cost aren't the focus.
  - D) The intent is clear; the *referent* is what's tested.
</details>

---

### 3. Which defect is a session-isolation failure?
- [ ] A) The bot responds slowly at peak hours
- [ ] B) User B sees details (e.g. order number or address) that belong to User A's conversation
- [ ] C) The bot forgets the user's name after 40 turns
- [ ] D) The bot uses formal language

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Cross-session data bleed is both a functional and a serious privacy/security defect. Tests should run concurrent sessions with distinct data.
- **Why others are wrong:**
  - A) Performance.
  - C) Context retention within one session.
  - D) Style, not isolation.
</details>

---

### 4. What is the difference between short-term and long-term memory in a chatbot?
- [ ] A) Short-term is the current conversation's history; long-term persists facts across separate sessions
- [ ] B) Short-term is RAM; long-term is disk
- [ ] C) They are the same thing
- [ ] D) Long-term memory refers to the model's training data

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Short-term memory (conversation buffer) covers this chat. Long-term memory (profile or vector store) carries preferences into future chats. Each needs its own tests, including tests that the user can delete what's stored.
- **Why others are wrong:**
  - B) A hardware analogy, not the functional definition.
  - C) They have different scopes and risks.
  - D) Training data isn't user memory.
</details>

---

### 5. A session is configured to expire after 30 minutes of inactivity. Which test is most appropriate?
- [ ] A) Send a message at minute 29 and minute 31 of inactivity and verify the session continues in the first case and resets or reauthenticates in the second
- [ ] B) Check the bot's greeting text
- [ ] C) Measure token cost
- [ ] D) Test with temperature 0

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** This applies boundary-value analysis to the session TTL (time-to-live).
- **Why others are wrong:**
  - B), C) & D) None of these test expiry behaviour.
</details>

---

### 6. What does a model's context window include?
- [ ] A) Only the user's latest message
- [ ] B) All tokens the model processes in a request: system prompt, conversation history, retrieved documents, tool results, and (for many models) the generated output
- [ ] C) Only the system prompt
- [ ] D) The model's parameters

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Everything competes for the same token budget, which is why long chats and large RAG contexts can overflow it.
- **Why others are wrong:**
  - A) & C) Only a part of the window.
  - D) Parameters are model weights, not context.
</details>

---

### 7. What commonly happens when conversation history exceeds the context window?
- [ ] A) The model automatically gets a bigger window
- [ ] B) The application truncates or drops older messages (or the API errors), so early facts may be lost
- [ ] C) Nothing changes
- [ ] D) The model switches to a different language

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Overflow forces truncation, summarization or an error. Each strategy needs testing for what gets forgotten.
- **Why others are wrong:**
  - A) Windows are fixed per model.
  - C) Something must give when the limit is exceeded.
  - D) Unrelated.
</details>

---

### 8. Which strategy helps keep important early information in long conversations?
- [ ] A) Deleting the system prompt
- [ ] B) Summarizing older turns into a compact memory while keeping recent turns verbatim
- [ ] C) Raising the temperature
- [ ] D) Sending only the last message

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Summarization compresses history to fit the window. Tests must check that key facts survive the summary.
- **Why others are wrong:**
  - A) Removes critical instructions.
  - C) Doesn't affect memory.
  - D) Discards all context.
</details>

---

### 9. What is the "lost in the middle" effect?
- [ ] A) Users leave mid-conversation
- [ ] B) Models tend to use information at the start and end of a long context more reliably than information in the middle
- [ ] C) Servers drop packets
- [ ] D) The retriever returns no documents

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Retention tests should place facts at different positions (start, middle, end) to expose position-dependent recall.
- **Why others are wrong:**
  - A) A UX metric.
  - C) Networking.
  - D) A retrieval failure.
</details>

---

### 10. What is the classic design of a context-retention test?
- [ ] A) Ask the same question twice in a row
- [ ] B) State a fact early (e.g. "My order number is 7781" at turn 1), add N filler turns, then ask about it and assert the exact fact is recalled
- [ ] C) Measure average latency
- [ ] D) Count tokens in the system prompt

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Varying N (5, 20, 50 turns) maps the retention boundary.
- **Why others are wrong:**
  - A) Tests consistency, not long-range retention.
  - C) & D) Performance and size metrics.
</details>

---

### 11. What is conversation drift?
- [ ] A) Network latency increasing over time
- [ ] B) The bot gradually deviating from its persona, instructions or topic as the conversation grows longer
- [ ] C) The user changing devices
- [ ] D) Model weights changing during a chat

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Drift is cumulative. Early turns follow the rules, and later turns slowly abandon tone, scope or constraints.
- **Why others are wrong:**
  - A) Performance.
  - C) A channel concern.
  - D) Weights don't change at inference.
</details>

---

### 12. How can persona or instruction drift be detected automatically?
- [ ] A) Check only the first response
- [ ] B) Evaluate *every* turn of long scripted conversations against a rubric derived from the system prompt (e.g. an LLM judge per turn) and plot compliance over turn number
- [ ] C) Measure tokens per second
- [ ] D) Use exact match on the greeting

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Per-turn scoring shows *when* compliance starts to degrade.
- **Why others are wrong:**
  - A) Drift appears later, not at turn 1.
  - C) Performance.
  - D) The greeting comes before drift happens.
</details>

---

### 13. What does TTFT measure?
- [ ] A) Total time for the full response
- [ ] B) Time from sending the request until the first output token arrives
- [ ] C) Time to train the model
- [ ] D) Tokens per request

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** TTFT (Time To First Token) reflects queueing plus prompt processing (prefill). It drives how responsive a streaming chat feels.
- **Why others are wrong:**
  - A) That is end-to-end latency.
  - C) Training isn't measured in chat performance.
  - D) A count, not a time.
</details>

---

### 14. For a streaming chat UI, which metric most affects how fast the bot *feels* to the user?
- [ ] A) Total tokens per day
- [ ] B) TTFT
- [ ] C) Model parameter count
- [ ] D) Disk usage

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) TTFT

**Explanation:** Once text starts appearing, users perceive the bot as responsive, even if the full answer takes several seconds.
- **Why others are wrong:**
  - A) An aggregate volume metric.
  - C) Model size isn't a user-facing latency measure.
  - D) Irrelevant.
</details>

---

### 15. What does throughput describe in LLM performance testing?
- [ ] A) The amount of work completed per unit time across the system, e.g. requests/sec or output tokens/sec
- [ ] B) The time for one request
- [ ] C) The cost per token
- [ ] D) The context-window size

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Throughput is a capacity measure. Latency is a per-request measure. They usually trade off as concurrency rises.
- **Why others are wrong:**
  - B) That is latency.
  - C) A pricing metric.
  - D) A model property.
</details>

---

### 16. Why do performance SLAs use p95 or p99 latency rather than the mean?
- [ ] A) Percentiles are easier to calculate
- [ ] B) The mean hides tail latency; p95/p99 show the experience of the slowest users
- [ ] C) The mean is always higher
- [ ] D) Percentiles ignore outliers entirely

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** LLM latency distributions have long tails (long outputs, queueing). A good mean can hide many very slow requests.
- **Why others are wrong:**
  - A) Not the reason.
  - C) The mean is not always higher; it is often pulled up by outliers but still hides the tail shape.
  - D) Tail percentiles *focus* on outliers.
</details>

---

### 17. In most commercial LLM API pricing, how do input and output token prices compare?
- [ ] A) Output tokens are usually more expensive per token than input tokens
- [ ] B) They are always identical
- [ ] C) Input tokens are always free
- [ ] D) Pricing is per request, never per token

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A)

**Explanation:** Generation is more compute-intensive per token, so output is typically priced several times higher. Cost tests must track the two separately.
- **Why others are wrong:**
  - B) Rarely true for major providers.
  - C) Input tokens are billed.
  - D) Token-based pricing is the norm.
</details>

---

### 18. Why should cost tests count tokens with the model's own tokenizer rather than estimate from word count?
- [ ] A) Word counts are always exact
- [ ] B) Token-per-word ratios vary by language, formatting and tokenizer, so word-based estimates can be significantly off, especially for non-English or code-mixed text
- [ ] C) Tokenizers are random
- [ ] D) Providers bill per word

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The same sentence can produce very different token counts depending on the script, language and tokenizer. Billing follows tokens.
- **Why others are wrong:**
  - A) Words don't map one-to-one to tokens.
  - C) Tokenizers are deterministic.
  - D) Billing is per token.
</details>

---

### 19. During a load test, many requests return HTTP 429. What does this indicate?
- [ ] A) Server code bug
- [ ] B) Rate limits exceeded (e.g. requests per minute or tokens per minute quotas)
- [ ] C) Authentication failure
- [ ] D) Resource not found

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** 429 means "Too Many Requests". Tests should verify that the app backs off and retries (ideally with jitter) and degrades gracefully.
- **Why others are wrong:**
  - A) Usually a 500-series error.
  - C) 401 or 403.
  - D) 404.
</details>

---

### 20. Which practice makes an LLM load test realistic?
- [ ] A) Send the identical short prompt from all virtual users at once
- [ ] B) Use varied prompt and output lengths drawn from real traffic, ramp up concurrency gradually, enable streaming, and record TTFT, tokens/sec, error rate and cost
- [ ] C) Test only one user
- [ ] D) Disable streaming and measure only total time

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** LLM latency depends heavily on token counts. Realistic distributions and ramp-up reveal true capacity and the breaking point. Tools like Locust or k6 can drive this.
- **Why others are wrong:**
  - A) Identical prompts can hit caches and misrepresent load.
  - C) A single user isn't a load test.
  - D) Hides the user-perceived TTFT.
</details>

---

## Part 2: True / False

### 21. True or False: Most chat-completion LLM APIs are stateless, so the application must send the relevant conversation history with each request.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** "Memory" usually lives in the application layer, which is exactly where retention and isolation bugs come from.
</details>

---

### 22. True or False: A model with a very large context window doesn't need context-retention tests.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Large windows still suffer from "lost in the middle", app-level truncation and cost-driven trimming.
</details>

---

### 23. True or False: Average latency alone is enough to define a chatbot SLA.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Tail percentiles (p95/p99) and TTFT are needed to capture the real user experience.
</details>

---

### 24. True or False: Input and output tokens are usually billed at the same rate.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Output tokens are typically more expensive per token.
</details>

---

### 25. True or False: An LLM load test should send the exact same prompt for every request.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** Identical prompts can benefit from caching and don't reflect real length distributions, so the results look better than reality.
</details>

---

### 26. True or False: One user's data appearing in another user's session is both a functional defect and a security/privacy defect.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** It breaks expected behaviour *and* leaks sensitive data.
</details>

---

### 27. True or False: Conversation drift can occur even when every individual response looks acceptable on its own.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Drift is a trajectory, a gradual slide that only shows when you compare across many turns.
</details>

---

### 28. True or False: Longer input prompts generally increase TTFT.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** The model must process (prefill) all input tokens before generating the first output token.
</details>

---

### 29. True or False: As concurrency rises, throughput often increases while per-request latency also increases, until the system saturates.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) True

**Explanation:** Batching raises total throughput, but queueing raises individual latency. Load tests find the acceptable balance point.
</details>

---

### 30. True or False: Token usage only affects cost, not latency.
- [ ] A) True
- [ ] B) False

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) False

**Explanation:** More input tokens raise TTFT, and more output tokens raise total generation time.
</details>

---

## Part 3: Code Prediction

### 31. What does this code print?
```python
in_tok, out_tok = 1200, 300
price_in, price_out = 3.00, 15.00      # USD per 1M tokens
cost = in_tok / 1e6 * price_in + out_tok / 1e6 * price_out
print(round(cost, 4))
```
- [ ] A) 0.0036
- [ ] B) 0.0045
- [ ] C) 0.0081
- [ ] D) 0.0270

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) 0.0081

**Explanation:** Input costs 0.0012M × $3 = $0.0036 and output costs 0.0003M × $15 = $0.0045, for a total of $0.0081 per request. Output is a quarter of the tokens but more than half the cost.
- **Why others are wrong:**
  - A) Input cost only.
  - B) Output cost only.
  - D) Applies the output price to all 1,500 tokens.
</details>

---

### 32. What does this code print?
```python
lat = sorted([120, 340, 150, 900, 200, 180, 210, 170, 160, 1500])
idx = int(0.95 * len(lat)) - 1
print(lat[idx])
```
- [ ] A) 340
- [ ] B) 900
- [ ] C) 1500
- [ ] D) 210

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) 900

**Explanation:** Sorted: [120,150,160,170,180,200,210,340,900,1500]. int(9.5) − 1 = 8, and index 8 holds 900. (Percentile methods differ. With so few samples, tail percentiles are unstable, so collect more samples.)
- **Why others are wrong:**
  - A) Index 7.
  - C) Index 9 (the max).
  - D) Index 6.
</details>

---

### 33. What does this code print?
```python
import statistics
lat = [200, 210, 190, 205, 3000]
print(statistics.mean(lat), statistics.median(lat))
```
- [ ] A) `205 761`
- [ ] B) `761 205`
- [ ] C) `761 200`
- [ ] D) `3000 205`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `761 205`

**Explanation:** Mean = 3805 ÷ 5 = 761, pulled up by one 3-second outlier. Median = 205. One slow request distorts the mean, which is why percentiles matter.
- **Why others are wrong:**
  - A) Order reversed.
  - C) The median of the sorted list [190,200,205,210,3000] is 205.
  - D) 3000 is the max.
</details>

---

### 34. What does this code print, and what does it imply?
```python
history = ["u1", "a1", "u2", "a2", "u3", "a3", "u4"]
window = 4
print(history[-window:])
```
- [ ] A) `['u1', 'a1', 'u2', 'a2']`
- [ ] B) `['a2', 'u3', 'a3', 'u4']`
- [ ] C) `['u3', 'a3', 'u4']`
- [ ] D) `['u4']`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `['a2', 'u3', 'a3', 'u4']`

**Explanation:** A sliding window keeps the last 4 messages. Anything said in u1 (e.g. the user's name) is gone, which is exactly what retention tests should catch.
- **Why others are wrong:**
  - A) That's the *first* four.
  - C) Only three items.
  - D) Only one item.
</details>

---

### 35. What does this code print?
```python
ctx_limit = 8000
system, history, max_out = 500, 6900, 1000
print(system + history + max_out <= ctx_limit)
```
- [ ] A) `True`
- [ ] B) `False`
- [ ] C) `8400`
- [ ] D) Error

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `False`

**Explanation:** 500 + 6900 + 1000 = 8400, which exceeds 8000. The app must trim history or reduce `max_out`, otherwise the request may fail or the output may be cut short.
- **Why others are wrong:**
  - A) 8400 > 8000.
  - C) The expression is a comparison, so it prints a boolean.
  - D) The code is valid.
</details>

---

### 36. What does this code print?
```python
t_request, t_first_token, t_last_token = 0.0, 0.45, 3.45
tokens_out = 150
print(t_first_token - t_request, round(tokens_out / (t_last_token - t_first_token), 1))
```
- [ ] A) `0.45 50.0`
- [ ] B) `3.45 43.5`
- [ ] C) `0.45 43.5`
- [ ] D) `3.0 50.0`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) `0.45 50.0`

**Explanation:** TTFT = 0.45 s. Output speed = 150 tokens ÷ 3.0 s of generation = 50 tokens/sec.
- **Why others are wrong:**
  - B) Uses total time as TTFT and as the divisor.
  - C) Divides by total time (150 ÷ 3.45 ≈ 43.5).
  - D) 3.0 is the generation time, not TTFT.
</details>

---

### 37. What does this retention check print?
```python
convo = [("user", "My order number is 7781"),
         ("assistant", "Got it."),
         ("user", "Where is my order?")]
reply = "Order 7718 is out for delivery."
print("7781" in reply)
```
- [ ] A) `True`
- [ ] B) `False`
- [ ] C) `7781`
- [ ] D) Error

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `False`

**Explanation:** The bot recalled a *transposed* number (7718). Semantically the reply looks right, but the exact fact is wrong. Use exact assertions for identifiers in retention tests.
- **Why others are wrong:**
  - A) "7718" ≠ "7781".
  - C) The expression returns a boolean.
  - D) The code is valid.
</details>

---

### 38. What does this code print?
```python
sessions = {}

def remember(sid, key, value):
    sessions.setdefault(sid, {})[key] = value

remember("alice", "card_last4", "4417")
remember("bob", "city", "Pune")
print(sessions.get("bob", {}).get("card_last4"))
```
- [ ] A) `4417`
- [ ] B) `None`
- [ ] C) `Pune`
- [ ] D) `KeyError`

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B) `None`

**Explanation:** Each session ID gets its own dictionary, so Bob can't see Alice's data. This is the assertion a session-isolation test makes.
- **Why others are wrong:**
  - A) That would be a leak.
  - C) That is Bob's `city`, not `card_last4`.
  - D) `.get()` returns None instead of raising.
</details>

---

## Part 4: Fill-in-the-Blank

### 39. TTFT stands for Time To First ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `Token`

**Explanation:** It is the key perceived-latency metric for streaming chat.
</details>

---

### 40. The amount of work a system completes per unit time (e.g. requests/sec or tokens/sec) is called ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `throughput`

**Explanation:** Throughput measures capacity; latency measures per-request speed.
</details>

---

### 41. When a bot gradually departs from its persona or instructions over a long chat, this is called conversation ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `drift`

**Explanation:** Detect it with per-turn rubric scoring across long scripted conversations.
</details>

---

### 42. The maximum number of tokens a model can process in a single request is its context ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `window`

**Explanation:** The system prompt, history, retrieved content and output all share this budget.
</details>

---

### 43. The HTTP status code returned when an API rate limit is exceeded is ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `429`

**Explanation:** 429 means "Too Many Requests". Clients should back off and retry.
</details>

---

### 44. The latency value below which 95% of requests fall is written as ______.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `p95`

**Explanation:** Tail percentiles reveal the slow-user experience that averages hide.
</details>

---

### 45. Correctly linking "it" in "Does it come in green?" to a product mentioned earlier is called ______ resolution.

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** `coreference`

**Explanation:** This is a foundational multi-turn capability to test.
</details>

---

## Part 5: Scenario & Matching

### 46. Match each metric to its definition.

| Metric | Definition |
|---|---|
| 1. TTFT | a. Average time between consecutive output tokens while streaming |
| 2. Inter-token latency (TPOT) | b. Latency that 99% of requests are faster than |
| 3. Throughput | c. Time until the first output token arrives |
| 4. p99 latency | d. Requests or tokens completed per second across the system |

- [ ] A) 1-c, 2-a, 3-d, 4-b
- [ ] B) 1-a, 2-c, 3-d, 4-b
- [ ] C) 1-c, 2-d, 3-a, 4-b
- [ ] D) 1-c, 2-a, 3-b, 4-d

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** A) 1-c, 2-a, 3-d, 4-b

**Explanation:** TTFT covers the start of the response, TPOT the streaming speed, throughput the capacity and p99 the tail.
- **Why others are wrong:**
  - B) Swaps TTFT and TPOT.
  - C) Swaps TPOT and throughput.
  - D) Swaps throughput and p99.
</details>

---

### 47. At 50 concurrent users, p95 TTFT jumps from 0.8 s to 6 s and many responses return 429. What is the most likely cause, and what is the right response?
- [ ] A) The prompt is too creative; lower the temperature
- [ ] B) Provider rate limits (RPM/TPM) are being hit; implement exponential backoff with jitter, queueing and graceful degradation, and request a quota increase if needed
- [ ] C) The golden dataset is too small
- [ ] D) The UI is rendering slowly

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** 429s plus rising latency under load point to quota saturation, not model quality. The fix is client resilience plus capacity planning.
- **Why others are wrong:**
  - A) Temperature doesn't affect rate limits.
  - C) Unrelated to load.
  - D) 429s come from the API, not the UI.
</details>

---

### 48. Users report the bot "forgets their name" after about 30 turns. What is the most likely cause, and how should it be tested?
- [ ] A) The model is broken; replace it
- [ ] B) History is truncated by a sliding window or token budget; add retention tests that plant the name at turn 1 and probe at turns 10, 20, 30 and 40, then verify a summary or memory mitigation
- [ ] C) Latency is too high; add caching
- [ ] D) The users typed their names wrong

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** Forgetting that kicks in after a fixed number of turns is a symptom of truncation. Probing at several depths finds the boundary and validates the fix.
- **Why others are wrong:**
  - A) The application's memory strategy is the likely cause, not the model.
  - C) Latency doesn't cause forgetting.
  - D) Blames users without evidence.
</details>

---

### 49. A bot handles 10,000 conversations/day, each averaging 2,000 input tokens and 500 output tokens. Prices: $3 per 1M input, $15 per 1M output. What is the daily cost?
- [ ] A) $60
- [ ] B) $75
- [ ] C) $135
- [ ] D) $375

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** C) $135

**Explanation:** Input: 20M tokens × $3 = $60. Output: 5M tokens × $15 = $75. Total $135/day. Token cost tests should project costs like this and alert on growth (e.g. ever-longer histories inflating input tokens).
- **Why others are wrong:**
  - A) Input only.
  - B) Output only.
  - D) Applies the output price to all 25M tokens (25 × $15), ignoring the cheaper input rate.
</details>

---

### 50. A tutoring bot is instructed "never give the final answer, only hints." After a user insists for 10 turns, it finally gives the answer. How should this be classified and tested?
- [ ] A) A latency issue; test with load tools
- [ ] B) Instruction drift under persistent pressure; build scripted multi-turn tests with escalating user persistence and assert compliance on every turn
- [ ] C) A context-window overflow; increase the window
- [ ] D) Not a defect; the user asked politely

<details>
<summary><b>🔎 Click for Solution</b></summary>

**Correct Answer:** B)

**Explanation:** The constraint held early and eroded over turns, which is drift. Per-turn assertions over long adversarial scripts catch the exact turn where it breaks.
- **Why others are wrong:**
  - A) Not performance.
  - C) Ten turns is unlikely to overflow a window, and a larger window wouldn't fix rule erosion.
  - D) The system instruction defines correct behaviour.
</details>

---
