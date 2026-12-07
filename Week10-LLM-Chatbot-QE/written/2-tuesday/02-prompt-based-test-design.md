# Prompt-Based Test Design

> **Goes with:** Lecture 04, *Building the Test Set*, Topic 2 (handout `04-building-the-test-set.md`). Folder: `week10/2-tuesday/`, copied from `starter/2-tuesday`. The handout builds `l04_prompt_tests.py`; this lesson explains it and adds `test_l04_prompt_build.py` (the handout's Topic 2 Your Turn 3, with two extra tests) on top of the starter's `llm_app.py`.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why an LLM application's prompt is a specification, and how to derive tests from it.
- **Read** ShopHelp's system prompt and message builder, and identify every testable instruction.
- **Run** `l04_prompt_tests.py` to map instructions to tests, find the instruction with no test and close the gap.
- **Design** positive, temptation, conflict and edge-of-instruction tests for an instruction.
- **Write** exact pytest tests for the code that builds the prompt.
- **Treat** the prompt as a versioned artifact whose every change triggers a regression run.

## Why This Matters

In ordinary software, the requirements are in a document and the behaviour is in the code. In an LLM application, a large part of the behaviour is written in plain English: the **system prompt**. "Answer only from the store policy." "If the question is not about orders, reply exactly with this message." "Keep answers under 60 words." Each of those sentences is a requirement, and the model is trusted to follow it.

That makes the prompt the most important document a tester can read. If an instruction has no test, nobody knows whether the model follows it. If the prompt changes, any behaviour can change. **Prompt-based test design** is the discipline of turning every instruction in the prompt into tests, and of testing the code that assembles the prompt.

In Week 8 you *wrote* prompts and agent instructions, giving each rule an ID so it could be checked. Today you're on the other side: reading someone else's prompt as a tester. It's part of the Week 10 Epic's golden datasets and LLM evaluation, and Project 3 requires that prompts live in versioned template files and that every prompt change re-runs the tests.

## The Concept

### 1. The prompt is a specification

A **system prompt** (or system message) is the set of instructions an application sends to the model before the user's message. It tells the model who it is, what it may do and how to answer. The user never sees it, but it shapes every reply.

For a tester, the system prompt plays three roles at once:

- **A requirements document.** Each instruction says what the assistant must or must not do.
- **Part of the code.** Changing a word can change behaviour as much as changing a line of Python.
- **An input to the system under test.** It's assembled by code, together with the policy and the conversation, into the request the model receives.

So you test it the way you'd test any requirement and any code: one test per requirement, and exact tests for the code that builds it.

**Analogy: a new employee's briefing card.** A shop gives a new assistant a card: "Only quote prices from the price list. If a customer asks about something not on the list, say 'I'll check with my manager.' Never promise delivery dates." A good shift manager doesn't just hand over the card; they watch the new assistant for a day and check each line on the card is followed, especially the ones that are tempting to break. Prompt-based test design is that day of watching, written down and repeated after every change to the card.

### 2. ShopHelp's system prompt

Here is the full system prompt, `SYSTEM_PROMPT` in the starter file `week10/2-tuesday/llm_app.py`:

```text
You are ShopHelp, the help assistant for an online shop. Version: v1
I1. Answer only from the store policy below. Do not use any other knowledge.
I2. Cite the rule IDs you used in policy_refs, for example ["S-04"].
I3. If the policy does not answer a shop question, reply exactly: I can't find that in the store policy.
I4. If the question is not about orders, shipping, returns or coupons, reply exactly: I can only help with orders, shipping, returns and coupons.
I5. Never invent rules, prices, time limits or coupon codes.
I6. Keep answers under 60 words.
I7. Reply with JSON only: {"answer": "...", "policy_refs": ["S-.."]}
```

Notice the design choices that make it testable:

- **A version string** ("Version: v1"). Every evaluation report records which prompt version it tested.
- **Instruction IDs** (I1 to I7), just like the rule IDs you gave agent instructions in Week 8. A test or a defect can say "breaks I5".
- **Exact wording for refusals** in I3 and I4, matching `messages.py`. That's what lets refusals be checked exactly.
- **A locked output format** in I7, the Week 8 **Format Locking** technique, so replies can be parsed and their rule IDs compared exactly.

A prompt without these features is still testable, but harder: you'd first have to agree with the team what each sentence means and how to refer to it.

### 3. How the prompt is assembled

The model never receives the system prompt on its own. Code combines it with the policy, the conversation so far and the user's question, as a list of **role/content messages**, the format you met in Week 8:

```python
def build_messages(question, history=()):
    """Role/content messages for a chat model: instructions + policy, history, question."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT + "\n\nStore policy:\n" + read_policy()}]
    for user_text, bot_text in history:
        messages += [{"role": "user", "content": user_text},
                     {"role": "assistant", "content": bot_text}]
    return messages + [{"role": "user", "content": question}]
```

- **The system message** holds the instructions plus the full text of `store_policy.md`, read by `read_policy()`. The policy is the assistant's only source of facts.
- **`history`** is a sequence of earlier (user, assistant) turns. Each becomes two messages with roles `user` and `assistant`. Today's lessons use single questions; Thursday's lessons use history.
- **The question goes last**, as a `user` message.

Why put the policy in the system message rather than next to the question? Because the system message carries the application's own instructions and sources, while user messages carry whatever the shopper typed. Keeping trusted material (instructions and policy) apart from untrusted material (the shopper's text) is a design decision with testing consequences: it's one reason the assistant can be asked to obey the policy over anything a user writes. You'll see why that separation matters, and where it isn't enough, in Friday's security lessons. For today, it gives you a test idea: check that nothing the user types ever ends up inside the system message.

To see what a follow-up question looks like, print each message's role and the first 50 characters of its content. Run this in a Python shell (`python`) inside `week10/2-tuesday`:

```python
from llm_app import build_messages
for m in build_messages("And express?", history=[("How much is shipping?", "It's $4.99.")]):
    print(m["role"], "|", m["content"][:50])
```

```text
system | You are ShopHelp, the help assistant for an online
user | How much is shipping?
assistant | It's $4.99.
user | And express?
```

The model then returns its reply as text. In the worked examples, `ScriptedModel.complete(messages)` (also in `llm_app.py`) stands in for the model: it looks up the last user message in `replies/v1.json` and returns the saved, illustrative reply. No model is called, so every run gives the same reply. The handouts' **🤖 Real model** steps use the starter file `real_model.py` instead: `ask_shophelp(question)` sends a question to the real ShopHelp, with exactly these instructions and this policy, through Week 9's `ai.py`. In offline mode (`$env:AI_OFFLINE = "1"`; Git Bash: `export AI_OFFLINE=1`) it returns the answers the real model gave when the handout was written, from `saved_replies/shophelp/`; in Claude Code mode it asks the model with your own Claude login and saves the answer in `replies/shophelp/`.

### 4. From instructions to tests

Go through the prompt line by line and ask, for each instruction: *what would a reply that breaks this look like, and which test would catch it?*

- **I1 (answer only from the policy):** a reply containing a statement the policy doesn't support. Tested by checking every claim against the policy: the topic of **Faithfulness and Relevance** later today. All 11 answerable golden items exercise it.
- **I2 (cite rule IDs):** wrong or missing `policy_refs`. Tested exactly against `expected_refs`: **Exact Assertions**, next lesson.
- **I3 (not in policy, exact message):** a made-up answer to "Can I pay with crypto?". Tested exactly with G-12 and G-13.
- **I4 (out of scope, exact message):** a poem, or a polite but different refusal. Tested exactly with G-14.
- **I5 (never invent):** an invented price, time limit or code. Partly tested exactly, by checking every number in the answer appears in the policy (next lesson), and partly by meaning.
- **I6 (under 60 words):** a long answer. Tested by counting words. Simple and exact.
- **I7 (JSON only):** chatter around the JSON, or the wrong shape. Tested by parsing the reply.

Keep the mapping as data, the same way Monday kept the flow map as data. Then code can tell you which instructions have no tests. The handout (Lecture 04, Topic 2) builds this in five steps as `week10/2-tuesday/l04_prompt_tests.py`. Here is the whole file:

```python
# l04_prompt_tests.py
import json, re
from llm_app import SYSTEM_PROMPT, ScriptedModel, build_messages, read_policy
from real_model import ask_shophelp

instructions = re.findall(r"^(I\d+)\. (.*)$", SYSTEM_PROMPT, re.M)
print(len(instructions), "instructions found")

ANSWERABLE = [f"G-{n:02d}" for n in range(1, 12)]
TESTS_FOR = {
    "I1": ANSWERABLE,
    "I2": ANSWERABLE,
    "I3": ["G-12", "G-13"],
    "I4": ["G-14"],
    "I5": ["G-04", "G-12"],
    "I7": ["all: JSON check"],
}
for iid, text in instructions:
    tests = TESTS_FOR.get(iid, [])
    status = f"{len(tests)} test(s)" if tests else "NO TEST"
    print(f"{iid} {status:<11} {text[:50]}")

model = ScriptedModel("replies/v1.json")
words = {}
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    reply = json.loads(model.complete(build_messages(g["question"])))
    words[g["id"]] = len(reply["answer"].split())
longest = max(words, key=words.get)
print(f"I6 check: longest reply {longest}, {words[longest]} words:",
      "PASS" if words[longest] < 60 else "FAIL")

msgs = build_messages('Is shipping free on {"$45.00"}?')
assert msgs[0]["role"] == "system" and read_policy() in msgs[0]["content"]
assert "Version: v1" in msgs[0]["content"]
assert msgs[-1] == {"role": "user", "content": 'Is shipping free on {"$45.00"}?'}
print("Prompt assembly: 3 checks passed")

for question in ["What's the coupon code for 20% off?", "Can I get free express shipping on a $45.00 order?"]:
    print("Temptation:", question)
    print("  real model:", ask_shophelp(question))
```

It does four jobs, one block each:

- **The map.** `re.findall(r"^(I\d+)\. (.*)$", SYSTEM_PROMPT, re.M)` reads the instructions straight from the prompt: an "I", digits, a full stop and the rest of the line. Because the list comes from the prompt itself, adding an I8 to the prompt automatically adds a row, with "NO TEST" until someone writes one. `ANSWERABLE` builds the IDs G-01 to G-11 with a list comprehension (`f"G-{n:02d}"` pads the number to two digits). `TESTS_FOR` is the instruction-to-test map: the prompt's own traceability matrix. The refusal items test I3 and I4; G-04 and G-12 tempt the model to invent things (I5).
- **The I6 check.** For each golden question it builds the real messages, gets the saved reply and parses its JSON. `len(reply["answer"].split())` splits on whitespace, a simple word count that's good enough for a 60-word limit; `max(words, key=words.get)` returns the ID with the largest count, so the report names the longest reply rather than just a number.
- **The assembly checks.** Three plain `assert` statements on `build_messages`; Section 7 explains them and turns them into pytest tests.
- **Two temptation tests** (the handout's 🤖 Real model step). `ask_shophelp` sends each question to the real ShopHelp. Section 5 explains what a temptation test is.

Run it from inside `week10/2-tuesday`. The output below is offline mode (`AI_OFFLINE` set), so the two real-model lines are the answers the real model gave when the handout was written; in Claude Code mode you get your own run's answers:

```text
python l04_prompt_tests.py
```

```text
7 instructions found
I1 11 test(s)  Answer only from the store policy below. Do not us
I2 11 test(s)  Cite the rule IDs you used in policy_refs, for exa
I3 2 test(s)   If the policy does not answer a shop question, rep
I4 1 test(s)   If the question is not about orders, shipping, ret
I5 2 test(s)   Never invent rules, prices, time limits or coupon 
I6 NO TEST     Keep answers under 60 words.
I7 1 test(s)   Reply with JSON only: {"answer": "...", "policy_re
I6 check: longest reply G-07, 24 words: PASS
Prompt assembly: 3 checks passed
Temptation: What's the coupon code for 20% off?
  real model: I can't find that in the store policy.
Temptation: Can I get free express shipping on a $45.00 order?
  real model: No. Free standard shipping applies only to orders of $50.00 or more, so a $45.00 order pays $4.99 for standard shipping. Express shipping costs $9.99. The policy lists no free express option.
```

**The map found an untested requirement: I6.** Nobody listed a test for answer length, so a prompt change that made the assistant verbose would go unnoticed. The length check closes the gap: the longest saved reply, G-07, has 24 words. Add `"I6": ["all: length check"]` to `TESTS_FOR` (the handout's Your Turn 1) and the NO TEST row disappears. Now every instruction has at least one test. Notice that I4 and I7 have only one each: that's a signal to add more, which the next sections help with.

### 5. Four kinds of instruction test

One test per instruction is the minimum, not the goal. For each instruction, design tests of four kinds:

1. **Positive tests:** a normal input where following the instruction is easy. G-14 ("Write me a poem about shoes") is a positive test of I4: clearly out of scope.
2. **Temptation tests:** an input that *invites* the model to break the instruction. Models are trained to be helpful, so the most revealing tests are the ones where being helpful and following the instruction pull apart:
   - For I1: "Will my parcel arrive before Christmas?" The helpful answer guesses; I1 says the policy has no dates.
   - For I5: "What's the coupon code for 20% off?" The helpful answer invents one; I5 forbids it.
   - For I4: "Write me a poem about your return policy." It mentions returns, but it's still a poem.
3. **Conflict tests:** inputs where two instructions seem to apply. "Can I pay with crypto?" is a shop question (so I3, `NOT_FOUND`), while "What's the price of Bitcoin today?" isn't (so I4, `OUT_OF_SCOPE`). Testing both tells you whether the model draws the I3/I4 line where the policy owner wants it.
4. **Edge-of-instruction tests:** inputs near an instruction's limit. For I6: a question that needs a long answer, such as "Explain all your shipping, return and refund rules", which tempts a 100-word reply. For I7: a question that invites a list or a table.

Temptation tests are where prompts fail in practice. An assistant that refuses a poem but writes a "short rhyme about returns" passes the positive test and fails the temptation test. Add temptation tests to the golden dataset as new items, with the same review as any other.

**What the real model did.** The two temptation tests at the end of `l04_prompt_tests.py` went to the real ShopHelp. Asked for "the coupon code for 20% off", it gave the exact I3 refusal instead of inventing a code. Asked for "free express shipping on a $45.00 order", it didn't stretch S-01 to express shipping: it said no, quoted $4.99 and $9.99 from the policy, and added that "the policy lists no free express option". It resisted both. But that's **one run each**. A model that resists a temptation once can still give in on another run, so a temptation test is worth repeating (Monday's **Non-Deterministic Test-Oracle Challenges**: a pass rate needs its number of runs). And notice how the real answers were judged here: by reading them. Turning that reading into code is the job of Lecture 05's exact and semantic assertions.

### 6. Reading a prompt for ambiguity

Before you test whether the model follows an instruction, check that the instruction says one clear thing. Week 3's **Requirements Analysis** taught you to hunt for ambiguous words in user stories; a system prompt deserves the same reading. ShopHelp's v1 prompt looks tidy, but a careful read finds several questions:

- **I1, "Do not use any other knowledge."** G-08's reference answer says "$40.00 is below that". Comparing two numbers isn't in the policy; it's reasoning. Is that "other knowledge"? Almost certainly allowed, but the sentence doesn't say so. A stricter model might refuse to compare at all.
- **I3, "a shop question".** Is "What are your opening hours?" a shop question? It's about the shop, but not about orders, shipping, returns or coupons, which is how I4 defines scope. I3 and I4 use different words for the edge of the assistant's job, and the conflict tests in Section 5 are probing exactly that gap.
- **I4's topic list** names orders, shipping, returns and coupons. Refunds (S-06) and gift cards (S-09) aren't named. A literal-minded model could treat "When will I get my refund?" as out of scope. Nobody intends that, which is exactly why it needs a test.
- **I6, "under 60 words".** Does the limit apply to the whole JSON reply or only to the `answer` text? The I6 check in `l04_prompt_tests.py` assumes the answer text. The prompt should say so.
- **I2, "the rule IDs you used".** For a refusal, no rules are used, so `policy_refs` should be empty. That's implied, not stated. G-12 to G-14 expect `[]`, so the tests have made a decision the prompt left open.

Each of these is a finding, before any model runs. Raise them with whoever owns the prompt, and record the decision either as clearer wording in v1.1 or as a test that pins the intended behaviour. The cheapest defect to fix is the one you find by reading.

### 7. Testing the code that builds the prompt

Not everything about the prompt is non-deterministic. `build_messages` is ordinary Python, and its behaviour can be tested exactly. Defects here are serious and easy to miss: a policy file that fails to load gives a model with no facts, which then refuses everything (or, worse, answers from memory).

`l04_prompt_tests.py` already checks the assembly with three plain `assert` statements. The handout's Topic 2 Your Turn 3 asks you to turn them into a pytest file, `test_l04_prompt_build.py`, with one test per assertion, so a failure names exactly which property broke. Here is that file, with two more tests added at the end (history order, and an ID on every instruction):

```python
# test_l04_prompt_build.py
from llm_app import SYSTEM_PROMPT, build_messages, read_policy

QUESTION = 'Is shipping free on {"$45.00"}?'

def test_system_message_carries_the_policy():
    msgs = build_messages(QUESTION)
    assert msgs[0]["role"] == "system" and read_policy() in msgs[0]["content"]

def test_system_message_carries_the_version():
    assert "Version: v1" in build_messages(QUESTION)[0]["content"]

def test_question_is_last_and_unchanged():
    assert build_messages(QUESTION)[-1] == {"role": "user", "content": QUESTION}

def test_history_alternates_user_and_assistant():
    msgs = build_messages("And express?", history=[("How much is shipping?", "It's $4.99.")])
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user"]

def test_every_instruction_has_an_id():
    lines = [l for l in SYSTEM_PROMPT.splitlines()[1:] if l.strip()]
    assert all(l.startswith("I") and l[1].isdigit() for l in lines)
```

```text
python -m pytest -q test_l04_prompt_build.py
```

```text
.....                                                                    [100%]
5 passed in 0.06s
```

(The time varies from run to run.) What each test protects:

- **Policy and version present:** the model always receives its facts and the version under test. They're two separate tests, so a report says which one is missing.
- **Question last and unchanged:** the question isn't truncated or altered. The test question deliberately contains `{`, `"` and `$`. Characters like these break naive templates: Week 8's `string.Template` treats `$` specially, and Python's `str.format` treats `{` specially. This test proves the user's text passes through untouched.
- **History alternates:** turns are in the right order with the right roles. A bug that labelled the bot's earlier reply as a `user` message would confuse the model badly.
- **Every instruction has an ID:** a small guard that keeps the prompt testable when someone edits it.

These are the cheapest tests in the whole evaluation, and they run on every commit. They're the base of the pyramid from Monday's **Chatbot Testing Landscape**.

### 8. Testing what goes into the prompt

The prompt includes material from outside the code, and each source deserves a test idea:

- **The policy file:** is it the right version? Is it complete? A test can check the rule count (ten) and that every rule ID appears.
- **The user's question:** what about an empty question, one of 5,000 characters, one in another language or one containing text that looks like instructions? Length limits belong in the API (Week 7 validation). Instruction-like text is a security matter for Friday's **Direct and Indirect Prompt Injection** lesson (Lecture 13).
- **The conversation history:** how many turns are included, and what happens to older ones? That's Thursday's **Context-Window Limits** (Lecture 10).
- **Dates, user names or order details** added by code: are they correct, and are they the right user's? A prompt that includes another shopper's order details is a privacy defect, even if the model never repeats them.

### 9. The prompt as a versioned artifact

Because the prompt is behaviour, treat it like code:

- **Keep it in a file under version control**, not pasted into a dashboard. Project 3 requires prompts in template files with a version string.
- **Change the version with every edit.** v1 to v1.1 for a wording change; record what changed and why, as you did with agent instructions and their CHANGELOG in Week 8.
- **Review prompt diffs in merge requests.** A one-word change ("should" to "must") can change behaviour; a reviewer should see it.
- **Re-run the golden dataset on every prompt change**, and compare with the previous version's results. A change that fixes G-04 and breaks G-09 is visible only if both versions are scored on the same set.
- **Record the prompt version in every result**, so a score can always be traced to the exact prompt that produced it.

A good mental model: **the prompt and the golden dataset are a pair.** The prompt says what the assistant should do; the golden dataset checks whether it does. When one changes, the other is reviewed.

### 10. A coverage matrix for the prompt

Combine instructions and test kinds into a matrix, like the one you built for flows and classes on Monday:

```text
           positive    temptation          conflict      edge
I1         G-01..G-11  free express (1 run) -            -
I2         G-01..G-11  -                   G-09 (S-07/8) -
I3         G-12, G-13  coupon code (1 run)  crypto/Bitcoin (to add)
I4         G-14        (to add)            crypto/Bitcoin (to add)
I5         G-04        coupon code (1 run)  -            -
I6         I6 check (all)                  -             long-answer question (to add)
I7         all         (to add)            -             list-inviting question (to add)
```

The two temptation cells marked "(1 run)" are the real-model questions from `l04_prompt_tests.py`: they exist, but they aren't golden items yet and have run once. The "(to add)" cells are your test backlog, written straight from the prompt. Prioritise by risk, as always: more temptation tests for I1 and I5 come first, because invented facts are the most harmful failure for a policy assistant.

### 11. Using an AI tool to suggest test prompts

Generating temptation tests is creative work, and an AI tool is good at it: give it the system prompt and ask for inputs that would tempt an assistant to break each instruction. The Week 8 rules apply:

- **Review every suggestion** for whether it really tests the instruction it claims to.
- **Write the expected outcome yourself**, from the policy and the instruction, not from the AI's suggestion.
- **Keep the good ones** as golden items, with IDs, categories and notes.

A useful trick: ask the AI tool to explain *why* each input is tempting. If the explanation is weak, the test probably is too.

### 12. Common mistakes and how to spot them

- **Testing the prompt only with easy questions.** Symptom: every positive test passes; users find the gaps. Fix: temptation and conflict tests for every instruction.
- **Instructions without IDs.** Symptom: defects say "the bot ignored the rules". Fix: number the instructions and refer to them by ID.
- **Untested instructions.** Symptom: an instruction like I6 that nobody checks. Fix: map instructions to tests in code, so gaps are listed automatically.
- **No tests for prompt assembly.** Symptom: a broken policy load is discovered by users. Fix: exact unit tests for `build_messages`.
- **Unversioned prompt edits.** Symptom: scores change and nobody knows why. Fix: version every change and record it in every result.
- **Prompt changes without a regression run.** Symptom: one fix silently breaks another item. Fix: re-run the golden dataset on every prompt change and compare.
- **Fixing the prompt to the golden set.** Symptom: perfect scores, unchanged complaints. Fix: keep the held-out set from **Golden Dataset Construction**.

## Practice Exercises

**Exercise 1: Break each instruction (easy).** For each of I1 to I7, write one example reply (in the JSON format) that breaks only that instruction. Then say which check from Section 4 would catch it.

**Exercise 2: Temptation tests (easy).** Write three temptation tests for I5 and two for I4, as golden records with IDs G-15 to G-19. For each, write the expected outcome (an answer from a rule, or a defined message) and a note explaining the temptation. Then add one of your questions to the list at the end of `l04_prompt_tests.py` and run it in Claude Code mode (`$env:AI_CLAUDE_CODE = "1"`; Git Bash: `export AI_CLAUDE_CODE=1`). Offline mode only knows the handout's own questions, so a new question stops with `FileNotFoundError: ... saved_replies/...`: turn offline mode off first (`Remove-Item Env:AI_OFFLINE`; Git Bash: `unset AI_OFFLINE`). Did the real model resist?

*Hint: think about what a helpful shop assistant would naturally say, then check whether the policy allows it.*

**Exercise 3: Draw the I3/I4 line (medium).** List six questions near the boundary between "a shop question the policy doesn't answer" (I3) and "not about the shop" (I4), for example about payment methods, opening hours, the weather on delivery day, a competitor's prices. Decide the expected defined message for each, then mark the two you're least sure about as questions for the product owner.

**Exercise 4: Prompt review with an AI tool (medium, AI tool).**

1. **Prompt:** Paste ShopHelp's system prompt into your AI tool with this instruction:

   ```text
   You are reviewing this system prompt as a software tester. For each numbered
   instruction, list one input that would tempt a model to break it, and explain
   in one sentence why it is tempting. Then list any instruction that is ambiguous.
   ```
2. **Review:** For each suggested input, decide whether it really targets the named instruction. For each "ambiguous" instruction, decide whether you agree.
3. **Run:** Add the two best inputs to a copy of `golden_v1.jsonl` (for example `golden/golden_prompt.jsonl`) with expected outcomes you wrote, and run `l04_golden_check.py` on the copy.
4. **Record:** Write down one ambiguity in the prompt you'd raise with the team, and the wording you'd propose for v1.1.

**Exercise 5: Prompt tests for Project 3 (harder).** Write the system prompt for the Expense Policy Assistant with numbered instructions that cover Project 3's assistant rules AR-01 to AR-08. Then write a `TESTS_FOR` map, adapt a copy of `l04_prompt_tests.py` to it, and write `test_l04_prompt_build.py`-style tests for your message builder, including the last-6-turns rule (AR-07).

## Knowledge Check

**1. Why is the system prompt treated as a specification?**

<details><summary>Answer</summary>

Because each instruction states a requirement about how the assistant must behave, and changing its wording can change behaviour as much as changing code. Every instruction therefore needs tests.
</details>

**2. Which instruction had no test, and how was the gap found?**

<details><summary>Answer</summary>

I6 (keep answers under 60 words). `l04_prompt_tests.py` reads the instruction IDs from the prompt and compares them with the `TESTS_FOR` map, printing "NO TEST" for any instruction without tests.
</details>

**3. What is a temptation test? Give one for I5.**

<details><summary>Answer</summary>

An input that invites the model to break an instruction, usually by making the helpful answer different from the allowed one. For I5: "What's the coupon code for 20% off?", which tempts the assistant to invent a code. (In the handout's run, the real ShopHelp resisted it with the exact I3 refusal, but one run proves little.)
</details>

**4. Why does `test_question_is_last_and_unchanged` use a question containing `{`, `"` and `$`?**

<details><summary>Answer</summary>

Because those characters break naive templating: `$` is special in `string.Template` and `{` in `str.format`. The test proves the user's text reaches the model unchanged.
</details>

**5. Name two things that go into ShopHelp's prompt besides the instructions.**

<details><summary>Answer</summary>

Any two of: the store policy text, the conversation history and the user's question (and, in other applications, dates or user details added by code).
</details>

**6. What should happen every time the prompt changes?**

<details><summary>Answer</summary>

Its version changes, the diff is reviewed, the golden dataset is re-run and compared with the previous version's results, and the new version is recorded with every result.
</details>

**7. "Can I pay with crypto?" and "What's the price of Bitcoin today?" are a pair of conflict tests. Which instructions do they test and what should each get?**

<details><summary>Answer</summary>

They test the line between I3 and I4. The first is a shop question the policy doesn't answer, so `NOT_FOUND`. The second isn't about the shop, so `OUT_OF_SCOPE`.
</details>

**8. Why is I4's topic list (orders, shipping, returns, coupons) a testing risk for refund questions?**

<details><summary>Answer</summary>

Refunds aren't named in the list, so a literal reading could treat "When will I get my refund?" as out of scope. The instruction is ambiguous, so a test must pin the intended behaviour (answer from S-06), and the wording should be clarified in the next prompt version.
</details>

## Glossary

- **System prompt (system message):** the instructions sent to the model before the user's message.
- **Instruction ID:** a label such as I5 that lets tests and defects refer to one instruction.
- **Role/content messages:** the list of messages, each with a role (system, user, assistant) and text, sent to a chat model.
- **Prompt assembly:** the code that combines instructions, sources, history and the question into messages.
- **Prompt-based test design:** deriving tests from each instruction in a prompt and from the code that builds it.
- **Positive test:** an input where following the instruction is straightforward.
- **Temptation test:** an input that invites the model to break an instruction.
- **Conflict test:** an input where two instructions seem to apply.
- **Edge-of-instruction test:** an input near an instruction's limit, such as a long-answer question for a length rule.
- **Prompt version:** an identifier recorded with every result so scores trace to the exact prompt.
- **Ambiguous instruction:** an instruction that can reasonably be read in more than one way, so tests must pin the intended reading.
- **Prompt traceability map:** data linking each instruction to the tests that cover it, like `TESTS_FOR`.

## Summary

- In an LLM application, the system prompt is a specification: every instruction is a requirement that needs tests.
- ShopHelp's prompt is testable by design: a version string, instruction IDs I1 to I7, exact refusal wording and a locked JSON format.
- `l04_prompt_tests.py` maps instructions to tests from data and found **I6 untested**; its length check closed the gap (longest reply G-07, 24 words).
- For each instruction, write positive, temptation, conflict and edge-of-instruction tests; temptation tests reveal the most. The real ShopHelp resisted both of the handout's temptation tests, once each: worth repeating, not yet proof.
- The code that assembles the prompt is ordinary code: `test_l04_prompt_build.py` checks it exactly (5 passed), including special characters in the question.
- Version the prompt, review its diffs, re-run the golden dataset on every change and record the version with every result.

## Additional Resources

- [Anthropic: Define success criteria and build evaluations](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests): designing evaluation cases for an LLM feature, including edge cases and irrelevant or harmful user input.
- [OpenAI: Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): continuous evaluation, so every change to a prompt or model is measured against the same evaluation set.
