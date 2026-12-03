# Agent Architecture

> **Goes with:** Lecture 07, *What Makes an Agent*, Topic 1 · your `week08/agent` folder.
> Every file named here is one you build in that folder during Lectures 07–10. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what an AI agent is, and how it differs from a one-off prompt.
- **Name** the six parts of TestCaseDesigner and the file each one lives in.
- **Describe** how the agent runs this week: which steps code does, and which step you do.
- **Apply** the "one agent, one job" idea to an agent of your own.
- **Point** to where a bad answer can slip in, and which part guards against it.

## Why This Matters

From Monday to Wednesday you used AI as a conversation partner: you typed a prompt, read the answer, fixed it and moved on. That's fine for one task on one day. Now imagine ten testers on a team, each asking for test cases in their own words. Monday's cases are a table, Tuesday's are paragraphs, Wednesday's invent a rule about second coupons that nobody wrote down. Nobody can compare the answers, and no program can read them.

An **agent** turns a good prompt into something a team can reuse: the wording is written down once, the shape of the answer is agreed, and every answer is checked before anyone uses it. That's this week's goal: build **TestCaseDesigner**, one agent that turns a user story into test cases, the same way every time.

## The Concept

### 1. What an AI agent is

An **AI agent** is an AI model set up to do **one specific job, the same way every time**. A one-off prompt is something you type once; an agent is a **package** you build once and reuse.

| | One-off prompt | Agent |
|---|---|---|
| Written | Fresh each time | Once, then reused |
| Instructions | Whatever you remember to type | The same tested instructions every run |
| Answer format | Different every time | Fixed (JSON), so code can read it |
| Checked? | By eye, if at all | Every answer, by a script and a person |

**Analogy: a recipe card in a restaurant kitchen.** A home cook makes the dish differently each time. A restaurant writes the recipe down, fixes the plate it goes on, keeps a photo of what a finished plate looks like, and the head chef checks every plate before it leaves. The cooking is the same skill; the card, the plate, the photo and the check are what make it repeatable.

Building an agent is mostly careful **writing and checking**, not heavy programming. Lectures 07 and 08 have no code at all.

### 2. See the problem first

The handout starts with a one-off prompt: "Write test cases for this user story", followed by US-205, pasted into two new chats. The two replies usually differ in almost every way:

- **Count:** often anywhere from 6 to 15 test cases.
- **Format:** a numbered list, a table, paragraphs.
- **Assumptions:** at least one run decides what happens with a second coupon ("the second replaces the first"), although AC4 only says "Only one coupon per order".

Nothing here is the AI being bad. It was given no fixed shape, no limit and no permission to say "I don't know". The agent's parts fix exactly those gaps.

### 3. The six parts of TestCaseDesigner

| Part | What it does | File in your `agent` folder | Built in |
|---|---|---|---|
| **Role and goal** | Tells the AI who it is and its one job | Top of `instructions_v1.md` | Lecture 07 |
| **Instructions (rules)** | What it must always / never do | `instructions_v1.md` | Lectures 07, 09 |
| **Input template** | The fixed shape every story is sent in | `input_template.txt` | Lecture 07 |
| **Output format** | The exact JSON it must reply with | Part of the instructions | Lecture 08 |
| **Examples** | Good answers to copy the pattern from | `examples.txt` | Lecture 08 |
| **Checks** | Code and human review of every answer | `check_reply.py` + a checklist | Lectures 09–10 |

Match the handout's four problems to the parts:

| Problem with the one-off prompt | Part that fixes it |
|---|---|
| Different format each time | Output format (a fixed JSON shape) |
| Different number of test cases | Instructions ("at most 5") and the input template (states the maximum) |
| Invented behaviour for AC4 | Instructions ("don't guess; ask a question") and examples showing how to ask |
| No way to know if the answer is good | Checks (a script plus a human checklist) |

Notice that several problems need **two** parts. A rule in the instructions asks for something; a check makes sure it happened.

### 4. How our agent runs this week

Code does everything **except** talk to the AI. You do that step in your AI tool:

```text
stories/*.json ──► [CODE] build one prompt per story ──► prompts/v1/US-205.txt
                                                               │
                                 🤖 YOU paste it into your AI tool (new chat)
                                                               │
                   replies/v1/US-205.txt ◄── 📝 YOU save the AI's reply
                             │
            [CODE] check every reply ──► [CODE] write a results table ──► 👀 YOU review
```

Why keep a person in the middle? Two reasons. It works with any chat tool (ChatGPT, Copilot or Claude), with no API key or extra account. And it shows you every prompt and every reply, so nothing about the agent is hidden. Next week, one small piece of code replaces the two "YOU" steps, and the same agent runs on its own. The parts don't change, only who carries the message.

### 5. One agent, one job

"Design test cases for one story" is a good job. "Do all our testing" isn't. A small job has three advantages:

- **It's checkable.** You can write rules for "test cases for one story". You can't for "all our testing".
- **It's improvable.** When a reply is wrong, there's one set of instructions to fix.
- **It's reusable.** Another agent (a test-data agent, a script writer) can take TestCaseDesigner's output as its input.

If your agent's job description needs the word "and" twice, it's probably two agents.

### 6. Where bad answers slip in

Every arrow in Section 4 is a place where something can go wrong, and each has a part that guards it:

| Where | What can go wrong | What guards it |
|---|---|---|
| Story → prompt | A placeholder left unfilled, a story in a different shape | The input template (Lecture 07), and code that fills it (Lecture 09) |
| Prompt → AI | Instructions missing or pasted into an old chat | The handout's "new chat, one message" habit |
| AI → reply | Invented rules, wrong format, too many cases | Instructions, examples, the output format |
| Reply → use | A bad reply used as if it were good | `check_reply.py` (rules R1–R5) and the human checklist (H1–H4) |

The last row matters most. However good the instructions are, the AI can still ignore them. Only the checks stand between a bad answer and the tester who would use it.

### 7. Where the person stays

The agent doesn't replace the tester. It moves them:

- **Before:** you write and improve the instructions, the template and the examples.
- **During:** this week, you carry each prompt to the AI and each reply back.
- **After:** you review every result with the H1–H4 checklist (Lecture 10) and decide what to change.

A script can check that a reply has no invented AC ids (R2). Only a person can tell whether "Total is $45.00" is the **right** answer for $50.00. Lecture 10 is built around that split.

### 8. Your folder, planned

The handout has you copy the folder plan into `README.txt`, so you always know what goes where:

```text
agent/
├── instructions_draft.md   (Lecture 07)  first version of the instructions
├── input_template.txt      (Lecture 07)  the shape every story is sent in
├── contract.md             (Lecture 08)  what goes in and what must come out
├── examples.txt            (Lecture 08)  two good example answers
├── stories/                (Lecture 08)  the stories, one JSON file each
├── instructions_v1.md      (Lecture 09)  the finished instructions
├── build_prompts.py        (Lecture 09)  code: builds one prompt per story
├── check_reply.py          (Lecture 09)  code: checks one AI reply
├── prompts/  replies/      (Lecture 09)  prompts to paste / replies you save
├── run_agent.py            (Lecture 10)  code: runs everything and records results
├── results_v1.md           (Lecture 10)  results table written by run_agent.py
└── instructions_v1.1.md    (Lecture 10)  improved instructions, plus CHANGELOG.md
```

Each part has its own file. That's deliberate: when something goes wrong, you know which file to open.

**An illustrative scenario** (invented for this course): a team kept their "agent" as one long prompt in a shared document. Different testers edited different paragraphs. When the answers got worse, nobody could say which edit caused it, because instructions, examples and data were all mixed together. Splitting it into separate files, each with a version, made the next problem take ten minutes to find instead of a week.

### 9. Common mistakes and how to spot them

- **Calling a good prompt an agent.** Symptom: no fixed format, no checks. Fix: add the missing parts.
- **An agent with many jobs.** Symptom: instructions that keep growing. Fix: one job per agent.
- **Comparing runs in the same chat.** Symptom: two identical replies. Fix: a new chat for every run.
- **Trusting the instructions alone.** Symptom: "we told it not to invent". Fix: a check for every rule that matters.
- **Everything in one file.** Symptom: nobody knows which change broke it. Fix: one file per part.

## Practice Exercises

All exercises use your `week08/agent` folder after Topic 1. ✍️ means pen and paper; 🤖 means your AI tool, in a new chat.

**Exercise 1: Two runs (easy, 🤖).** Paste the handout's one-off US-205 prompt into two new chats. Record for each reply: the number of test cases, the format, and what it says about a second coupon. Which differences would stop a program from reading both?

**Exercise 2: Match the parts (easy, ✍️).** For each problem, name the agent part that fixes it: (a) a reply in Spanish; (b) a test for "page loads in under 2 seconds" on a story that gives no time; (c) 12 test cases when 5 were asked for; (d) a reply that starts "Sure! Here are your tests:".

**Exercise 3: Code or you? (easy, ✍️).** Using Section 4, list each step of one run and write "code" or "me" beside it. Which step could go wrong without anyone noticing, and which part would catch it?

**Exercise 4: Another agent (medium, ✍️).** Design a one-job agent that turns a bug description into a bug report. Fill in the six parts from Section 3, one line each. What would its "I can't" answer look like?

**Exercise 5: Too many jobs (medium, 🤖).** Ask your AI tool: *"Design an AI agent that does all the testing for an online shop."* Split its answer into one-job agents. How many did you get, and which one would you build first?

## Knowledge Check

1. What's the difference between a one-off prompt and an agent?
2. Name the six parts of TestCaseDesigner.
3. Which step do you do this week, and which steps does code do?
4. Why do some problems need two agent parts to fix?
5. Why is "one agent, one job" a good rule?
6. Which part stands between a bad answer and the tester who would use it?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. A one-off prompt is typed fresh and gives a different shape each time. An agent reuses the same instructions, template and output format, and its answers are checked.
2. Role and goal, instructions (rules), input template, output format, examples, checks.
3. You paste each prompt into your AI tool and save the reply. Code builds the prompts, checks the replies and writes the results table.
4. A rule asks for something; a check makes sure it happened. The AI can ignore a rule.
5. A small job is checkable, easier to improve, and its output can feed another agent.
6. The checks: `check_reply.py` (R1–R5) and the human checklist (H1–H4).

</details>

## Glossary

| Term | Meaning |
|---|---|
| **AI agent** | An AI model set up to do one job the same way every time, with fixed instructions, format, examples and checks |
| **One-off prompt** | A prompt typed fresh for a single answer |
| **TestCaseDesigner** | This week's agent: one user story in, test cases out |
| **Input template** | The fixed shape every story is sent in |
| **Output format** | The exact JSON shape every reply must have |
| **Checks** | Code (`check_reply.py`) and a person (the H1–H4 checklist) testing every reply |

## Summary

- An **agent** is a reusable package for **one job**: instructions, input template, output format, examples and checks.
- A one-off prompt gives a **different shape every time**; the agent's parts fix each problem.
- This week, **code** builds prompts, checks replies and records results; **you** carry each prompt to the AI.
- **Checks** stand between a bad answer and its use: instructions ask, checks make sure.
- One part per file, so you always know where to look.

## Additional Resources

- [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents): simple, composable agents and when to use them.
- [OpenAI: Prompt engineering guide](https://platform.openai.com/docs/guides/prompt-engineering): writing clear instructions for models.
