# Token Usage and Cost

> **Goes with:** Lecture 12, *Performance and Cost*, Topic 2 (handout `12-performance-and-cost.md`). Folder: `week10/4-thursday/`. The handout builds `l12_cost.py` on the starter's `tokens.py`. This lesson adds `l12_cost_extra.py` (cost by category, a 50-turn conversation, an evaluation run and a projection) and `test_l12_cost_extra.py` (cost-defect tests). All token counts are **estimates** (characters ÷ 4) and all prices are **illustrative**.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** how LLM calls are priced by input and output tokens, and why estimated and reported counts differ.
- **Calculate** the cost of a call, a question, a conversation and an evaluation run from token counts and prices.
- **Identify** what drives cost in a conversational assistant: the system prompt and policy, history, answer length, repeats and judge calls.
- **Show** how a conversation window changes cost as conversations get longer.
- **Write** tests that catch cost defects: extra model calls and inputs that grow without limit.
- **Report** token use and cost per question with clear labels, and project monthly cost with stated assumptions.

## Why This Matters

Most software costs roughly the same whether a user clicks once or ten times. LLM applications don't. Every model call is billed by the number of tokens sent and received, so cost depends directly on how the application is built: how long the instructions are, how much history is sent, how long the answers are, how often a call is repeated. A design choice that seems harmless, such as sending the full conversation every turn, can double the bill for long conversations. A defect such as an automatic retry loop can multiply it.

Testing has costs too. Every golden question run five times, every LLM-as-judge verdict, every load-test request is a paid call. A QE engineer who can't estimate what a test plan costs will either overspend or under-test.

This lesson continues the performance half of Thursday's part of the Week 10 Epic. Project 3's LLM-8 asks for "input and output tokens, and cost per question" in the performance report. AGT-2 says every model call records tokens, AGT-10 asks for tokens and cost per agent in the chain report, AST-9 records `tokens_in` and `tokens_out` per request, and OBS-2 asks for "token use and cost" in the monitoring view.

## The Concept

### 1. How LLM calls are priced

Model providers usually charge per token, with **separate prices for input tokens and output tokens**. Output tokens typically cost several times more than input tokens, because generating each one is more work than reading one. Prices are quoted per million tokens and differ widely between models, often by ten times or more between a small model and a large one. They also change, so always check the current price list for the model you're using.

For one call:

```text
cost = input tokens x input price + output tokens x output price
```

The handout's `l12_cost.py` (Lecture 12, Topic 2) starts with ShopHelp's version, using **illustrative** prices chosen for teaching: $1.00 per million input tokens and $4.00 per million output tokens. They're not any provider's real prices.

```python
# l12_cost.py (Lecture 12, part)
import json
from chat_model import ChatModel
from chat_service import ChatService
from llm_app import ScriptedModel, build_messages
from tokens import estimate_tokens, message_tokens

PRICE_PER_MILLION = {"input": 1.00, "output": 4.00}

def call_cost(tokens_in, tokens_out):
    return (tokens_in * PRICE_PER_MILLION["input"] + tokens_out * PRICE_PER_MILLION["output"]) / 1_000_000
```

`estimate_tokens(text)`, from the starter's `tokens.py`, is characters ÷ 4, rounded up; `message_tokens(messages)` adds it up over a list of messages. Dividing by 1,000,000 turns a price per million into a price per token.

Keep prices in **one place**, as data, like the gates file from Wednesday. When the model or the price changes, one line changes, and every report uses the new value.

**Analogy: a taxi meter.** You pay a rate for the distance, and a different rate for waiting. A long trip costs more than a short one, a detour costs more than the direct route, and if the driver circles the block three times looking for the address, you pay for that too. Tokens are the distance. The system prompt is a fixed distance on every trip. History is a detour that grows longer with every turn. A retry loop is circling the block.

### 2. Estimated counts and reported counts

ShopHelp estimates tokens as characters divided by 4 (**Context-Window Limits** introduced `estimate_tokens()`). That's fine for planning and for comparing designs. It isn't what you're billed for. Every model has its own tokenizer, so the same text gives different counts on different models, and none of them is exactly "characters / 4".

For real numbers, use what the provider reports. Model APIs return the exact token counts used by each call in the response, usually in a **usage** field with input and output counts. Anthropic's token counting documentation, for example, notes that the Messages API response reports the tokens used in its `usage` object, and offers a separate endpoint to count tokens before sending a request.

Practical rules:

- **Record the reported counts** for every live call, as Project 3's audit row (`tokens_in`, `tokens_out`) does.
- **Use estimates only where there's no call**, such as planning, replay mode or tests with stand-ins, and label them as estimates.
- **Never mix estimated and reported counts** in one total without saying so.

The usage data looks roughly like this inside a response (an illustrative shape; check your provider's documentation):

```json
{"usage": {"input_tokens": 351, "output_tokens": 27}}
```

Field names vary between providers and APIs: some use `input_tokens` and `output_tokens`, others `prompt_tokens` and `completion_tokens`, and some report extra counts, such as tokens read from a cache. That's one more reason Project 3 routes every call through one function, `call_model()` (AGT-2): it can translate whatever the provider returns into the same two fields, `tokens_in` and `tokens_out`, for every record. A small test for that translation, with a recorded response from each provider you support, protects every cost report built on top of it.

How far apart are estimates and real counts? It depends on the text and the tokenizer: ordinary English prose is often close to the rule of thumb, while numbers, code, unusual words and other languages can differ a lot. If you plan with estimates, compare them once with reported counts on a sample of your own real traffic, and record the ratio you found.

### 3. What a golden run costs

The rest of `l12_cost.py` costs the golden run with Tuesday's saved v1 replies, compares conversation lengths (Section 4) and checks a budget:

```python
# l12_cost.py
import json
from chat_model import ChatModel
from chat_service import ChatService
from llm_app import ScriptedModel, build_messages
from tokens import estimate_tokens, message_tokens

PRICE_PER_MILLION = {"input": 1.00, "output": 4.00}

def call_cost(tokens_in, tokens_out):
    return (tokens_in * PRICE_PER_MILLION["input"] + tokens_out * PRICE_PER_MILLION["output"]) / 1_000_000

model = ScriptedModel("replies/v1.json")
total_in = total_out = 0
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
for g in golden:
    messages = build_messages(g["question"])
    total_in += message_tokens(messages)
    total_out += estimate_tokens(model.complete(messages))
cost = call_cost(total_in, total_out)
print(f"Golden run: {total_in} tokens in, {total_out} out, ${cost:.4f} (${cost / len(golden):.6f} per question)")
print(f"Share of cost from input: {total_in * PRICE_PER_MILLION['input'] / 1_000_000 / cost:.0%}")

QUESTIONS = ["How much is shipping on a $45 order?", "What about express?", "How long is standard delivery?",
             "Can I use SAVE10 on $55?", "How long do I have to return things?", "Can I return a gift card?"]

def conversation_tokens(turns, window):
    service, cid, tokens_in = ChatService(ChatModel(), window=window), None, 0
    for i in range(turns):
        cid = service.chat("amira", QUESTIONS[i % len(QUESTIONS)], cid)["conversation_id"]
        tokens_in += message_tokens(service.last_messages)
    return tokens_in

for turns in (4, 12, 30):
    full, windowed = conversation_tokens(turns, 1000), conversation_tokens(turns, 6)
    print(f"{turns:2} turns: all history {full:6} tokens in, last 6 turns {windowed:6}, ratio {full / windowed:.2f}")

BUDGET = 0.0005
per_question = cost / len(golden)
print(f"Budget per question ${BUDGET}: {'PASS' if per_question <= BUDGET else 'FAIL'}")
```

```text
python l12_cost.py
```

```text
Golden run: 4808 tokens in, 364 out, $0.0063 ($0.000447 per question)
Share of cost from input: 77%
 4 turns: all history   1574 tokens in, last 6 turns   1574, ratio 1.00
12 turns: all history   6462 tokens in, last 6 turns   5936, ratio 1.09
30 turns: all history  26010 tokens in, last 6 turns  16022, ratio 1.62
Budget per question $0.0005: PASS
```

The first two lines say a lot about where the money goes:

- **4,808 input tokens against 364 output tokens.** About 343 input tokens per question, of which about 334 are the system message (instructions plus policy) sent with *every* call. The question itself is a few tokens. The answers are short JSON, about 26 tokens each.
- **77% of the cost is input**, even though output tokens cost four times as much. For ShopHelp, the fixed system message is the biggest cost item.
- **The budget check passes:** $0.000447 per question against $0.0005. That's a margin of about 10%, so a modest growth in the policy text would break it.

That changes where savings come from. Shortening answers would barely help here; trimming the instructions or the policy text sent with each call would. Some providers also offer reduced prices when the same input prefix (such as a fixed system message) is sent repeatedly, often called prompt caching; check whether yours does and what it changes.

The ratio depends on the application. An assistant that writes long answers, or a summariser that reads long documents and writes short summaries, has a very different split. Measure it; don't assume it.

This lesson's extra script, `l12_cost_extra.py`, builds on `l12_cost.py`: it imports `QUESTIONS`, `call_cost` and `conversation_tokens` from it, and adds a breakdown by category, a 50-turn conversation (the handout's Your Turn 2), an evaluation run and a projection. Importing a file runs it, so `l12_cost.py`'s six lines print first; the extra's own output starts after the `-- l12_cost_extra.py --` line.

```python
# l12_cost_extra.py - cost by category, a longer conversation, an evaluation run and a projection
# (written lesson, builds on l12_cost.py; importing l12_cost runs it first, so its lines print first)
import json
from chat_model import ChatModel
from chat_service import ChatService
from judge import JUDGE_PROMPT
from l12_cost import QUESTIONS, call_cost, conversation_tokens
from llm_app import ScriptedModel, build_messages, read_policy
from tokens import estimate_tokens, message_tokens

print("-- l12_cost_extra.py --")
model = ScriptedModel("replies/v1.json")
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
rows = []
for g in golden:
    messages = build_messages(g["question"])
    text = model.complete(messages)
    judge_prompt = JUDGE_PROMPT.format(policy=read_policy(), question=g["question"],
                                       reference=g["reference"], answer=json.loads(text)["answer"])
    rows.append({"category": g["category"], "in": message_tokens(messages), "out": estimate_tokens(text),
                 "judge_in": estimate_tokens(judge_prompt)})

print("category        questions  avg tokens out  cost per question")
for cat in dict.fromkeys(r["category"] for r in rows):
    group = [r for r in rows if r["category"] == cat]
    out = sum(r["out"] for r in group) / len(group)
    cost = sum(call_cost(r["in"], r["out"]) for r in group) / len(group)
    print(f"{cat:<15} {len(group):9}  {out:14.1f}  ${cost:.6f}")

full, windowed = conversation_tokens(50, 1000), conversation_tokens(50, 6)
print(f"50 turns: all history {full:6} tokens in, last 6 turns {windowed:6}, ratio {full / windowed:.2f}")

answers = sum(call_cost(r["in"], r["out"]) for r in rows)
judge_in = sum(r["judge_in"] for r in rows)
judging = sum(call_cost(r["judge_in"], 30) for r in rows)          # about 30 tokens per verdict
print(f"evaluation, 5 runs per item + one judge call per answer: ${5 * (answers + judging):.4f} "
      f"(judge prompts {judge_in} tokens in per run)")

def conversation_cost(turns, window=6):
    service, cid, cost = ChatService(ChatModel(), window=window), None, 0.0
    for i in range(turns):
        cid = service.chat("amira", QUESTIONS[i % len(QUESTIONS)], cid)["conversation_id"]
        reply_text = service.conversations[cid]["turns"][-1][1]
        cost += call_cost(message_tokens(service.last_messages), estimate_tokens(reply_text))
    return cost

four, twelve = conversation_cost(4), conversation_cost(12)
print(f"conversation cost: 4 turns ${four:.4f}, 12 turns ${twelve:.4f}")
print(f"projection, 10,000 four-question conversations a month: ${10_000 * four:.2f}")
```

```text
python l12_cost_extra.py
```

The first part of its output (after `l12_cost.py`'s lines), by golden category:

```text
-- l12_cost_extra.py --
category        questions  avg tokens out  cost per question
limit                   4            26.2  $0.000449
boundary                1            32.0  $0.000474
process                 2            36.0  $0.000486
eligibility             4            24.2  $0.000441
out_of_policy           2            17.5  $0.000411
out_of_scope            1            23.0  $0.000433
```

The cheapest questions are refusals (`out_of_policy`, `out_of_scope`): the defined messages are short. The most expensive are the two `process` answers, because v1's G-07 reply adds a whole extra sentence (the free return label that Tuesday's checks flagged). A hallucinated addition costs money as well as trust. But the range is only about 18%, because every call carries the same fixed system message. In an application with retrieval, the picture would be different: each question pulls in different documents, and cost per question can vary several-fold by category. A breakdown like this, by category, route or user type, is how you find the expensive corners.

### 4. Conversations: how history changes cost

Every turn of a conversation resends the system message and the history. So the cost of turn *n* grows with *n*, and the cost of a whole conversation grows faster than its length. `l12_cost.py`'s `conversation_tokens(turns, window)` plays a conversation of `turns` questions and adds up the input tokens of every call: `window=1000` effectively sends all history, `window=6` is ShopHelp's setting. Its lines above, with the 50-turn line from `l12_cost_extra.py`:

```text
 4 turns: all history   1574 tokens in, last 6 turns   1574, ratio 1.00
12 turns: all history   6462 tokens in, last 6 turns   5936, ratio 1.09
30 turns: all history  26010 tokens in, last 6 turns  16022, ratio 1.62
50 turns: all history  61608 tokens in, last 6 turns  27228, ratio 2.26
```

- **Short conversations cost the same either way.** With 4 turns, the window has dropped nothing.
- **The gap widens with length.** At 12 turns, all history sends 9% more input; at 30, **62% more**; at 50, more than **twice** as much.
- **Without a window, input per call keeps growing.** The 50-turn conversation's input is 61,608 tokens, an average of about 1,232 per call against 343 for the first.

With a window, each call's input has a ceiling, so a conversation's cost grows roughly in proportion to its length. Without one, it grows roughly with the *square* of its length: each turn adds one more turn's worth of history to every later call.

This is the same window that decided retention in **Context Retention**: a shorter window saves money and forgets sooner; pinning facts keeps them and adds tokens to every call. Cost is one side of that trade-off, and it's measurable.

### 5. What an evaluation run costs

Evaluation is paid for too. `l12_cost_extra.py`'s evaluation line assumes 5 runs of each golden question (to handle non-determinism, as Project 3's LLM-9 asks) plus one judge call per answer, using Tuesday's `JUDGE_PROMPT` from the starter's `judge.py` with about 30 output tokens per verdict:

```text
evaluation, 5 runs per item + one judge call per answer: $0.0648 (judge prompts 5007 tokens in per run)
```

Result: **$0.0648** for one evaluation run, about ten times the cost of answering the 14 questions once ($0.0063). Two reasons:

- **Repeats multiply everything.** Five runs cost five times one run.
- **Judge prompts are bigger than the questions.** Tuesday's judge prompt includes the whole policy, the question, the reference and the answer: 5,007 tokens for 14 verdicts, slightly more than the assistant's own input. (The handout's Your Turn 3 makes the same estimate by hand, with about 360 tokens per judge call.)

At illustrative prices of $1 per million input tokens these numbers are tiny. But the *structure* scales: a 300-question golden set, 10 runs each, a larger judge model priced ten times higher, run on every merge request, adds up quickly. Before agreeing a test plan, multiply it out:

```text
cost per evaluation run = questions x runs x (assistant call + judge calls per answer)
cost per month          = cost per run x runs per day x working days
```

This is one reason Project 3 runs everyday pipelines in **replay** mode (CI-10) and keeps live calls to a separate job with a stated number of calls.

### 6. Projections

The last lines of `l12_cost_extra.py` cost whole conversations (input and output, with the 6-turn window) and project a month: 10,000 conversations of four questions each, at illustrative prices:

```text
conversation cost: 4 turns $0.0020, 12 turns $0.0073
projection, 10,000 four-question conversations a month: $20.10
```

A projection is only as good as its assumptions, so state them:

```text
Projection (illustrative): $20.10 / month
Assumes: 10,000 conversations/month; 4 questions each; answers ~26 tokens;
         estimated tokens (chars / 4); prices $1.00 / $4.00 per million in / out
Sensitive to: conversation length (Section 4), price, answer length, retries
```

Then test the sensitivity. If conversations average 12 turns instead of 4, the cost per conversation rises from $0.0020 to $0.0073, more than three times. If prices change by a factor of ten (a bigger model), so does the bill. The useful output of a projection is often not the number but **which assumption it's most sensitive to**, because that's the one to measure in production.

### 7. Cost defects, and tests that catch them

Many expensive defects are cheap to catch with a stand-in that counts calls. This lesson's `test_l12_cost_extra.py`:

```python
# test_l12_cost_extra.py - cost defects caught with a stand-in that counts calls (written lesson, extra)
from chat_model import ChatModel
from chat_service import ChatService
from tokens import message_tokens

class CountingModel(ChatModel):
    """Stand-in that counts calls and records the input size of each one."""
    def __init__(self):
        self.calls, self.sizes = 0, []

    def complete(self, messages):
        self.calls += 1
        self.sizes.append(message_tokens(messages))
        return super().complete(messages)

def test_one_model_call_per_question():
    model = CountingModel()
    service = ChatService(model)
    cid = service.chat("amira", "How much is shipping on a $45 order?")["conversation_id"]
    service.chat("amira", "And if it's $60?", cid)
    assert model.calls == 2

def test_input_stays_within_budget_in_long_conversations():
    model = CountingModel()
    service, cid = ChatService(model), None
    for _ in range(25):
        cid = service.chat("amira", "How long is standard delivery?", cid)["conversation_id"]
    assert max(model.sizes) <= 600, f"largest input {max(model.sizes)} tokens"
```

```text
python -m pytest -q --tb=no -rN test_l12_cost_extra.py
```

```text
..                                                                       [100%]
2 passed in 0.02s
```

- **One call per question.** If someone adds a hidden second call (a rewrite step, a check that calls the model, a retry on every reply), the count shows it immediately.
- **A token budget per call.** Over 25 turns, the largest input is 546 tokens, within the 600 budget. With the window removed (`window=1000`), the same conversation's largest input is 1,158 tokens, and the test fails. A change that breaks the window is caught as a *cost* failure, even if no answer changes.

Other cost defects worth a test or a review:

- **Retry loops:** every failed parse retried indefinitely. Test with a stand-in that always returns invalid JSON: the number of calls must stop at the agreed limit.
- **Duplicate requests:** the shopper clicks send twice. Project 3's AST-7 disables the send button while a request runs; test the button, and test that the service doesn't call the model twice for one request.
- **Verbose answers:** answers creeping past the length limit cost more to generate. The 60-word check from **Conversation Drift** doubles as a cost check.
- **Sending things twice:** the policy in both the system message and a user message, or history included twice by a buggy merge. A test on the exact messages sent (as in **Context-Window Limits**) catches it.
- **Judge on everything:** an LLM judge run on every turn of every conversation in every pipeline. A review of the test plan catches it; Section 5's formula shows the price.

A good habit is to treat call counts and token budgets like any other contract in the test suite. When a change legitimately adds a call (a new safety check that uses the model, say), the test fails, someone updates the expected count, and the review shows the cost impact in one line. That's far better than discovering the extra call from the monthly invoice. The same idea applies to the agents in Project 3's chain: AGT-10's report shows tokens and cost per agent, and an unexpected jump for one agent is a finding to investigate.

### 8. Reporting token use and cost

LLM-8 asks for input and output tokens and cost per question. A minimal report, in the shape of Wednesday's **Automated LLM Evaluation Reporting**:

```text
Settings: saved v1 replies and ChatModel stand-in; estimated tokens (chars / 4); illustrative prices $1.00 / $4.00 per million
Golden run (14 questions):  4,808 in / 364 out; $0.0063 total; $0.000447 per question (budget $0.0005: PASS)
Cost split:                 77% input (system message ~334 tokens per call)
Conversations:              12 turns $0.0073 with window 6; input 1.62x without a window at 30 turns, 2.26x at 50
Evaluation run:             5 runs + judge: $0.0648
Budget tests:               1 call per question; max input 546 tokens over 25 turns (budget 600)
Limits: estimated counts; prices illustrative; no live calls; no retries or errors in this run
```

With live calls, replace estimates with reported counts and add:

- **Percentiles of tokens in and out**, not only totals; a few very long answers or very long conversations can dominate the bill, as slow calls dominate latency.
- **Cost by category or route**, so you can see which kinds of question are expensive.
- **Cost of failures:** calls that errored or timed out are often still billed.

Gates are the same idea as latency gates, for example `"cost_per_question_usd": 0.001, "max_tokens_in": 600` in the gates file, set from measurements, with a margin.

### 9. Keeping spending under control while testing

Cost tests check the application; it's also worth protecting the *test process* from expensive mistakes:

- **Replay by default.** Everyday pipelines replay recorded model outputs and cost nothing per run (Project 3's CI-10). Only the live job calls the model.
- **A stated call limit for live jobs.** The job declares how many calls it will make (CI-10 asks for this) and stops if it reaches the limit, for example because a loop keeps calling.
- **A spending limit on the account or key used for testing.** Most providers let you set usage limits or alerts; a separate key for testing makes test spending visible and stops it affecting production.
- **A cost line in every live run's report.** If a run that normally costs $0.06 suddenly costs $6, someone should notice the same day.
- **Load tests sized deliberately.** A load test multiplies calls by users and duration. **LLM Load Testing** shows how to test most of the system's behaviour under load without paying for every request.

None of this needs a live model to set up, and all of it is cheaper than discovering a runaway test at the end of the month.

### 10. Cost and quality trade-offs

Cost decisions are quality decisions. Each lever has a quality side, and each needs testing after a change:

- **Shorter system prompt:** cheaper on every call; risks losing rules. Rerun the golden set and the refusal checks.
- **Smaller window:** cheaper long conversations; forgets sooner. Rerun retention probes.
- **Smaller or cheaper model:** much cheaper; may be less accurate or drift more. Rerun everything, and compare per item.
- **Shorter answers:** cheaper and faster; may drop needed detail. Check expected facts still appear.
- **Fewer evaluation runs:** cheaper testing; less reliable pass rates. Recalculate how much uncertainty you're accepting.

A QE engineer's contribution is to make each trade-off visible: "the cheaper model saves 80% and fails two refusal items" is a decision someone can make; "it's cheaper" isn't.

### 11. Common mistakes and how to spot them

- **Reporting estimates as real costs.** Symptom: invoices that don't match reports. Fix: use reported usage for live calls; label estimates.
- **Hard-coded prices in many places.** Symptom: some reports use old prices. Fix: one price table, as data.
- **Ignoring history growth.** Symptom: costs much higher than planned once conversations get long. Fix: cost conversations by length; keep a window or a token budget, and test it.
- **Optimising the wrong part.** Symptom: shortening answers when 77% of the cost is input. Fix: measure the split first.
- **Forgetting test costs.** Symptom: an evaluation plan that costs more than the product's usage. Fix: multiply questions, runs and judge calls before agreeing the plan.
- **Projections without assumptions.** Symptom: a monthly number nobody can check. Fix: state every assumption and the most sensitive one.
- **No call-count tests.** Symptom: a hidden extra call doubles cost unnoticed. Fix: a counting stand-in in the test suite.

## Practice Exercises

**Exercise 1: Cost by hand (easy).** First, the handout's Your Turn 1: which single change would cut the golden run's cost most (shorter replies, a shorter system prompt, or a cheaper output price)? Decide from the 77% figure, then test one by editing `PRICE_PER_MILLION` in a copy of `l12_cost.py`. Then: a call sends 1,200 input tokens and receives 150 output tokens. At $1.00 and $4.00 per million, what does it cost? What does a conversation of 10 such calls cost? Check with `call_cost()`. Then repeat with prices ten times higher.

**Exercise 2: The system message share (easy).** Use `estimate_tokens()` to measure the system message (instructions plus policy) and the average question and answer in the golden run. What share of input tokens is the system message? If you removed half the policy text, roughly how much would the golden run's cost fall? What would you have to retest?

**Exercise 3: A retry-loop test (medium).** Write a stand-in model that always returns invalid JSON, and a function `ask_with_retries(model, messages, max_retries)` that retries on invalid JSON and then returns the `UNAVAILABLE` message. Write tests that the number of model calls is exactly `max_retries + 1` and that the result is the defined message. Compute the cost of one such failed question with the stand-in's token estimates.

**Exercise 4: A cost plan with an AI tool, checked (medium, AI tool).** Work in pairs: driver and navigator, swapping halfway.

1. **Prompt:** Give your AI tool the numbers from Section 3 and Section 5:

   ```text
   A golden run is 14 questions, about 343 input and 26 output tokens each. Each answer
   also gets a judge call of about 358 input and 30 output tokens. Prices are $1.00 and
   $4.00 per million input and output tokens. Estimate the monthly cost of running
   5 repeats of the golden set with judging on every merge request, 20 per working day.
   ```
2. **Review:** The navigator checks every multiplication and the assumptions (working days, rounding).
3. **Run:** Write a short Python calculation of the same estimate and compare.
4. **Record:** Note any arithmetic or assumption errors in the AI's answer, and which assumption the result is most sensitive to.

**Exercise 5: The LLM-8 cost report for Project 3 (harder).** Extend your Project 3 `call_model()` records so every call stores reported input and output tokens (estimated in replay mode, clearly labelled). Produce a report with tokens in and out, cost per question (with your price table as data), cost per conversation for your LLM-7 conversations, and the cost of one evaluation run. Add a counting-stub test for one call per question and a token-budget test for a long conversation.

## Knowledge Check

**1. How is the cost of one LLM call calculated?**

<details><summary>Answer</summary>

Input tokens times the input price, plus output tokens times the output price. Output tokens usually cost more per token than input tokens.
</details>

**2. Why do estimated token counts differ from billed counts?**

<details><summary>Answer</summary>

Each model has its own tokenizer, so the same text gives different counts, and none is exactly characters divided by 4. Billed counts are the ones the API reports in its usage data.
</details>

**3. ShopHelp's output tokens cost four times as much as input tokens, yet 77% of the cost is input. Why?**

<details><summary>Answer</summary>

Every call sends the ~334-token system message (instructions plus policy) but receives only about 26 output tokens, so input volume outweighs the higher output price.
</details>

**4. Why does a conversation without a window send more than twice as much input at 50 turns?**

<details><summary>Answer</summary>

Each turn resends all earlier turns, so input per call keeps growing (an average of about 1,232 tokens against 343 for the first call). With a window, input per call has a ceiling.
</details>

**5. Why did one evaluation run cost about ten times more than answering the golden questions once?**

<details><summary>Answer</summary>

It used 5 repeats of every question, and each answer also had a judge call whose prompt (with the whole policy) was larger than the assistant's input.
</details>

**6. What does a projection need besides a number?**

<details><summary>Answer</summary>

Its assumptions (volumes, conversation length, answer length, token method, prices) and which assumption it's most sensitive to.
</details>

**7. What two cost defects do the tests in `test_l12_cost_extra.py` catch?**

<details><summary>Answer</summary>

An extra model call per question (the call count must equal the number of questions) and input that grows without limit in long conversations (the largest input must stay within the token budget).
</details>

**8. A cheaper model saves 80% of the cost. What should a QE engineer do before recommending it?**

<details><summary>Answer</summary>

Rerun the golden, refusal, retention and drift tests on it and compare per item with the current model, so the saving can be weighed against any quality loss.
</details>

## Glossary

- **Input tokens:** tokens sent to the model: instructions, history, question.
- **Output tokens:** tokens the model generates in its answer.
- **Price per million tokens:** how providers usually quote token prices, separately for input and output.
- **Usage data:** the token counts an API reports for each call.
- **Token estimate:** an approximate count, such as characters divided by 4, used where there's no real call.
- **Cost per question:** total cost of a run divided by the number of questions.
- **Token budget:** a maximum number of input tokens allowed per call.
- **Counting stand-in:** a test model that records how many calls it receives and their sizes.
- **Projection:** an estimate of future cost from stated assumptions.
- **Prompt caching:** a provider feature that may reduce the price of repeatedly sent identical input.

## Summary

- Calls are priced per input and output token, at different rates. Keep prices in one table as data, and use reported usage for live calls.
- ShopHelp's golden run (`l12_cost.py`): 4,808 tokens in, 364 out, $0.0063, with **77% of cost from input**, mostly the system message sent with every call (estimated tokens, illustrative prices).
- History makes long conversations expensive: without a window, a 30-turn conversation sends **62% more** input than with the 6-turn window, and a 50-turn one more than twice as much.
- Evaluation costs add up: 5 repeats plus judging cost about ten times one plain run. Multiply out test plans before agreeing them.
- Projections need stated assumptions and a sensitivity check.
- Counting stand-ins catch extra calls and unbounded input; every cost lever has a quality side that needs retesting.

## Additional Resources

- [OpenAI Help: What are tokens and how to count them?](https://help.openai.com/en/articles/4936856): what tokens are, and the rough rule of about 4 characters per token in English.
- [Anthropic: Token counting](https://platform.claude.com/docs/en/build-with-claude/token-counting): counting tokens before sending a request, and the `usage` object in responses.
- [Anthropic: Context windows](https://platform.claude.com/docs/en/build-with-claude/context-windows): how conversation turns accumulate in each request's input.
