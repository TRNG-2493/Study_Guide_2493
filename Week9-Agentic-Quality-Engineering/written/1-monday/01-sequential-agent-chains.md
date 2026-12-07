# Sequential Agent Chains

> **Goes with:** Lecture 01 (*Building Agent Chains*), Topic 1, handout `01-building-agent-chains.md`. **Folder:** `week09/01-building-agent-chains/`. **Files:** `chain.py` (built in the lecture); `ai.py`, `check_reply.py`, `prioritiser.md` (starter); `chain_trace_extra.py`, `gate2_by_hand_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a sequential agent chain is, and why splitting work across agents beats one large prompt.
- **Describe** the chain you built in class: designer, gate 1, prioritiser, gate 2.
- **Explain** where each agent's answer comes from: Claude Code, a saved reply, or a prompt you paste.
- **Read** a chain's output critically, and spot a "DONE" that hides a problem.
- **Estimate** how per-step reliability multiplies along a chain.

## Why This Matters

At the end of Week 8 your agent had one manual step left: you pasted each prompt into Claude and saved the reply by hand. That works for one story. It doesn't work for a sprint of thirty stories, or for a pipeline that runs every time someone changes the code.

This week, code takes over that step. And once code can ask an agent for an answer, it can ask **several** agents, one after another, each doing one job. That's the Week 9 Epic: chaining agents into pipelines for **Project 3 (AI Augmented QE)**.

Real QA work already looks like a chain. A test lead reads a story, designs test cases, decides which to run first, automates them and reports. Each is a different skill. In an agentic pipeline, each skill becomes a small agent, and the agents run in order.

## The Concept

### 1. What a sequential chain is

A **sequential agent chain** is a fixed series of steps in which each step's output is the next step's input, always in the same order. Some steps call an AI agent; others are plain code.

Anthropic's guide *Building effective agents* calls this pattern **prompt chaining**: split a task into steps, where each model call works on the previous one's output. The same guide recommends **gates**: programmatic checks between steps that confirm the process is still on track.

**Analogy: a relay race.** Each runner runs one leg and hands the baton on. A fast team still loses if someone drops the baton. In a chain, the baton is the structured output passed between agents, and a gate is the next runner checking they've really got the baton before setting off.

### 2. Why chain agents instead of writing one big prompt?

You could write one huge prompt: "Read this story, design test cases, prioritise them, output everything." Splitting it is better:

1. **One job per agent.** Short, focused instructions are followed more reliably (you saw this in Week 8).
2. **Checkable steps.** You can check the designer's output on its own, before anything else uses it. In one big answer, a design mistake would be buried.
3. **Reuse.** TestCaseDesigner is your finished Week 8 agent. You add a new agent after it and change nothing in the old one.
4. **Easier debugging.** When the final output is wrong, you look at each step's output and find the **first** step that went wrong, just like reading a failing test.

The cost: more AI calls and more time per story (Section 7).

### 3. The chain you built

```text
story ──► TestCaseDesigner ──► gate 1: check_reply (R1–R5) ──► TestPrioritiser ──► gate 2: check_priorities (P2–P3)
           (agent 1)                                              (agent 2)
```

The pattern is **agent, gate, agent, gate**. An agent's output is never used before a gate has checked it. That isn't an extra; it's the design.

- **Gate 1** is Week 8's `check_reply.py` (rules R1–R5): right story ID, no invented ACs, not too many test cases, every AC covered or asked about, exact expected results.
- **TestPrioritiser** is new. Its instructions, in `prioritiser.md`, have the same shape as your Week 8 instructions: a role, rules with IDs, and a locked output format.
- **Gate 2** is `check_priorities()` in your `chain.py`: every test case gets exactly one priority (P3), from the allowed list (P2).

### 4. Where an agent's answer comes from: `call_ai()`

The ready-made `ai.py` has one function every agent call goes through:

```python
reply = call_ai("designer", DESIGNER, designer_input(story), sid)
```

Four things go in: **which agent**, **its instructions**, **this story's data**, and an ID used to name files. Text comes out, or `None`. Inside, `call_ai()` tries these in order:

| Order | When | Where the answer comes from |
|---|---|---|
| 1 | Offline mode is on (`AI_OFFLINE`) | `saved_replies/<agent>/<story>.txt`: ready-made answers |
| 2 | A reply was saved earlier | `replies/<agent>/<story>.txt`: reused, so a second run is instant and free |
| 3 | Claude Code mode is on (`AI_CLAUDE_CODE`) | **Claude Code** (`claude -p`), with your own Claude login |
| 4 | An API key is set | The Claude API (you see this at the end of the week) |
| 5 | None of these | The prompt is saved in `prompts/` for you to paste into Claude; `None` means **WAITING** |

The important design idea: **the chain doesn't care which one answered.** `chain.py` depends only on `call_ai()`'s inputs and output (its **signature**), never on how it gets the reply. That's why the same chain runs live in class, offline for checkpoints, and with copy-paste when Claude Code isn't installed.

**Why save every reply?** A real answer differs a little each time. Saving it in `replies/` turns one live answer into a **record** you can read, re-run and debug. Delete the file to ask Claude again.

### 5. The handover line

In your `run_chain`, one line is where agent 1's output becomes agent 2's input:

```python
reply = call_ai("prioritiser", PRIORITISER, json.dumps(design["test_cases"], indent=2), sid)
```

`json.dumps` turns the designer's checked test cases back into text for the prioritiser. Notice the order in `run_chain`: this line comes **after** `if problems: return "FAILED", ...`. A wrong design is never handed on: the story stops at the gate.

### 6. Read DONE critically

In class, the first run of the chain (before you added the route in Topic 4) printed:

```text
US-205 | DONE | 4 test cases prioritised
US-311 | DONE | 0 test cases prioritised
```

A tester's job is to ask what DONE **means**. For US-311 the designer correctly said `needs_clarification` ("how fast is fast?"), but the chain still called the prioritiser with an empty list and called the result done. DONE only meant "no rule broke", not "work done". The real state is *waiting for the product owner*.

The rest of the day fixes what this first version can't do:

| Weakness of a plain sequential chain | Fixed by |
|---|---|
| A story that needs answers still runs to the end | Conditional Agent Chains (lesson 04) |
| One unreadable reply crashes every story | Error Handling (lesson 05) |
| A brief failure (a timeout) loses the story | Retry Strategies (lesson 06) |
| Nothing proves the whole chain works | Agent Pipeline Validation (lesson 07) |

A strictly sequential chain is the right **first** version: simple, readable, easy to test. But it trusts every step to succeed.

### 7. Reliability multiplies, and so do time and cost

Suppose each step gives a usable output 95% of the time. (An illustrative number for teaching, not a measurement.) The whole chain succeeds only if **every** step does, so the chances multiply:

- 2 agent steps: 0.95 × 0.95 ≈ **0.90**
- 5 agent steps: 0.95⁵ ≈ **0.77**
- 5 steps at 90% each: 0.9⁵ ≈ **0.59**, fewer than 6 runs in 10

That's why every agent gets a gate that catches its failures **at that step**, and why certain, cheap steps (reading files, checking rules, joining results) are plain code.

Time and cost add up too:

- **Calls:** stories × agents. Five stories × two agents = 10 calls.
- **Time:** steps run one after another. In class each story took about 15–30 seconds in Claude Code mode.
- **Usage:** every call uses part of your Claude plan's limit. Saved replies make re-runs free.

### 8. When a chain is the right tool, and when it isn't

Anthropic's guide warns: start with the simplest solution that works, and add complexity only when it's needed. Ask three questions:

1. **Does the task really have separate stages?** "Design, then prioritise" does: the second needs the finished output of the first, and a different judgement.
2. **Can each stage be checked on its own?** If you can't write a gate for it, splitting it out gains little.
3. **Does the stage need an AI at all?** Counting, sorting and formatting are plain code: free, instant, the same every time.

**An illustrative scenario** (invented for this course): a team built a five-agent chain for bug reports. One agent's only job was to uppercase the severity field. It cost a call per bug and sometimes returned "Hgh". One line of code, `severity.upper()`, replaced it. **An agent is for judgement; a function is for rules.**

### 9. Anatomy of one agent step

Every agent step in your chain has the same five parts. Naming them helps you see where a problem lives.

| Part | In the designer step | In the prioritiser step |
|---|---|---|
| **Instructions** (standing orders, the same for every story) | `instructions_v1.1.md` + `examples.txt` (`DESIGNER`) | `prioritiser.md` (`PRIORITISER`) |
| **Input** (this run's data) | `designer_input(story)`: the Week 8 template filled with one story | The handoff: test cases as JSON text |
| **Answer source** | `call_ai("designer", ...)` | `call_ai("prioritiser", ...)` |
| **Contract** (what a good answer looks like) | One JSON object with `story_id`, `status`, `test_cases`, `open_questions` | One JSON object with `priorities` |
| **Gate** (code that checks the contract and the rules) | `check_reply` (R1–R5) | `check_priorities` (P2–P3) |

The **instructions** and the **input** travel separately. In Claude Code mode, `ai.py` runs `claude -p` (print mode: ask once, print the answer, exit) with the instructions passed as `--system-prompt` and the story sent on standard input. It also passes `--tools ""`, so the agent can only answer, never read or change files, and removes any `ANTHROPIC_API_KEY` from the environment so nothing is billed to a key by accident. Keeping the two apart is the same idea as Week 8's template: the standing orders don't change, only the data does.

The **contract** is the part people forget to write down. The instructions describe it in words ("Reply with ONE JSON object and nothing else"); the gate enforces it in code. If the two disagree, the gate wins, because it's the one that runs every time.

When a story goes wrong, ask which part failed:

- Wrong input (a story with a missing AC): an **ingestion** problem (lesson 02).
- Right input, answer breaks a rule: an **instructions** problem, so FAILED goes to the agent's maintainer.
- No answer at all: an **answer source** problem, which lesson 05 calls ERROR.
- A bad answer that got through: a **gate** problem. Add the missing rule.

### 10. Worked example: one big prompt versus the chain, for US-205

Imagine doing US-205 with one prompt: "Design test cases for this story, then give each one a priority." It could work. Now compare what you can check.

| Question you want answered | One big prompt | The chain |
|---|---|---|
| Did the design invent an AC? | Only by reading the mixed answer | Gate 1, rule R2, before anything else runs |
| Did every test case get a priority? | Only if you write a parser for the mixed format | Gate 2, rule P3 |
| Which part was wrong, design or priority? | Hard to tell: one answer, one reply file | The trail: `replies/designer/US-205.txt`, then `replies/prioritiser/US-205.txt` |
| Can you improve prioritising without touching design? | No: one set of instructions | Yes: edit `prioritiser.md` only |
| How many calls? | 1 | 2 |

The chain costs one extra call per story. What you buy is a check point in the middle. Look at the designer's real US-205 reply in `saved_replies/designer/US-205.txt`: four test cases and one open question about AC4 ("What happens ... when a second coupon is entered?"). In one big prompt, a model might well prioritise a test case it *imagined* for AC4. In the chain that's impossible: the prioritiser only sees the four test cases that passed gate 1. **The gate between the agents is the reason to split them.**

### 11. Worked example: tracing every story through the chain

Reading the final lines tells you where each story ended. A **trace** tells you how it got there. This lesson-only script walks every story through the same steps as `run_chain`, printing each one. Run it after the lecture, when `chain.py` is finished and Topic 2's `ingest.py` has added US-315:

```python
# chain_trace_extra.py - follow every story through the Lecture 01 chain, one step at a time
import glob
import json
import os

from agents import DESIGNER, PRIORITISER, designer_input
from ai import call_ai, read_json
from chain import check_priorities
from check_reply import check_reply


def where_from(agent, sid):
    """Which source call_ai() uses for this agent and story (same order as ai.py)."""
    if os.environ.get("AI_OFFLINE"):
        return f"saved_replies/{agent}/{sid}.txt"
    if os.path.exists(f"replies/{agent}/{sid}.txt"):
        return f"replies/{agent}/{sid}.txt"
    if os.environ.get("AI_CLAUDE_CODE"):
        return "Claude Code (new answer)"
    return f"prompts/{agent}/{sid}.txt (waiting for you)"


def trace(story):
    sid = story["story_id"]
    print(sid)
    sent = designer_input(story)
    print(f"  1 designer     sends {len(sent)} chars, answer from {where_from('designer', sid)}")
    reply = call_ai("designer", DESIGNER, sent, sid)
    if reply is None:
        return "WAITING", 1
    problems = check_reply(story, reply)
    print(f"  2 gate 1       {'; '.join(problems) if problems else 'R1-R5 pass'}")
    if problems:
        return "FAILED", 1
    design = read_json(reply)
    print(f"                 status {design['status']}, {len(design['test_cases'])} test cases, "
          f"{len(design['open_questions'])} open question(s)")
    if design["status"] == "needs_clarification":
        return "WAITING_FOR_PO", 1
    full = json.dumps(design["test_cases"], indent=2)
    handoff = json.dumps([{"id": tc["id"], "title": tc["title"], "type": tc["type"]}
                          for tc in design["test_cases"]], indent=2)
    print(f"  3 handoff      {len(handoff)} chars (all 6 fields would be {len(full)})")
    print(f"  4 prioritiser  answer from {where_from('prioritiser', sid)}")
    reply = call_ai("prioritiser", PRIORITISER, handoff, sid)
    if reply is None:
        return "WAITING", 2
    problems = check_priorities(design["test_cases"], read_json(reply)["priorities"])
    print(f"  5 gate 2       {'; '.join(problems) if problems else 'P2-P3 pass'}")
    return ("FAILED" if problems else "DONE"), 2


if __name__ == "__main__":
    print(f"Instructions sent with every call: designer {len(DESIGNER)} chars, "
          f"prioritiser {len(PRIORITISER)} chars")
    total_calls = 0
    for path in sorted(glob.glob("stories/*.json")):
        with open(path, encoding="utf-8") as f:
            story = json.load(f)
        state, calls = trace(story)
        total_calls += calls
        print(f"  -> {state} after {calls} agent call(s)")
    print(f"Agent calls in this run: {total_calls}")
```

`where_from()` repeats `call_ai()`'s order of sources, so the trace says where each answer **would** come from without changing `ai.py`. It imports `check_priorities` from your `chain.py`, so it uses the gate you wrote.

With offline mode on (`$env:AI_OFFLINE = "1"`), `python chain_trace_extra.py` prints:

```text
Instructions sent with every call: designer 2615 chars, prioritiser 643 chars
US-205
  1 designer     sends 378 chars, answer from saved_replies/designer/US-205.txt
  2 gate 1       R1-R5 pass
                 status ok, 4 test cases, 1 open question(s)
  3 handoff      376 chars (all 6 fields would be 1155)
  4 prioritiser  answer from saved_replies/prioritiser/US-205.txt
  5 gate 2       P2-P3 pass
  -> DONE after 2 agent call(s)
US-311
  1 designer     sends 182 chars, answer from saved_replies/designer/US-311.txt
  2 gate 1       R1-R5 pass
                 status needs_clarification, 0 test cases, 1 open question(s)
  -> WAITING_FOR_PO after 1 agent call(s)
US-312
  1 designer     sends 264 chars, answer from saved_replies/designer/US-312.txt
  2 gate 1       R1-R5 pass
                 status ok, 2 test cases, 0 open question(s)
  3 handoff      191 chars (all 6 fields would be 541)
  4 prioritiser  answer from saved_replies/prioritiser/US-312.txt
  5 gate 2       P2-P3 pass
  -> DONE after 2 agent call(s)
US-313
  1 designer     sends 260 chars, answer from saved_replies/designer/US-313.txt
  2 gate 1       R1-R5 pass
                 status ok, 2 test cases, 0 open question(s)
  3 handoff      213 chars (all 6 fields would be 662)
  4 prioritiser  answer from saved_replies/prioritiser/US-313.txt
  5 gate 2       P2-P3 pass
  -> DONE after 2 agent call(s)
US-315
  1 designer     sends 262 chars, answer from saved_replies/designer/US-315.txt
  2 gate 1       R1-R5 pass
                 status ok, 2 test cases, 0 open question(s)
  3 handoff      182 chars (all 6 fields would be 652)
  4 prioritiser  answer from saved_replies/prioritiser/US-315.txt
  5 gate 2       P2-P3 pass
  -> DONE after 2 agent call(s)
Agent calls in this run: 9
```

**How to read it:**

- **The instructions are bigger than the data.** The designer's instructions and examples are 2,615 characters and go with every call; one story's input is 182–378 characters. Most of what each call sends is the standing orders. That's normal, and it's why the prompt-size habits in lesson 03 focus on the part that changes.
- **The handoff is a third of the size.** For US-205 the prioritiser gets 376 characters instead of 1,155. Lesson 03 explains why that matters.
- **US-311 stops after one call.** The finished chain routes it to the product owner, so the run makes 9 calls, not 10. Without the route (the Topic 1 version), US-311 would also have called the prioritiser, with an empty list: a call that does nothing useful.
- **Every line names its source.** Run the trace in Claude Code mode and the source changes to `replies/...` (or `Claude Code (new answer)` the first time) while nothing else in the chain changes: the point of Section 4.

### 12. What makes a good gate

A gate is only as useful as the rules in it. Good gates share four properties:

1. **Deterministic.** The same answer always gets the same verdict. `check_priorities` is plain Python: no AI, no randomness.
2. **Cheap.** It runs on every story, every run, so it must cost nothing. Both gates run in microseconds.
3. **Specific.** Every problem names the rule and the item: `P3: TC-312-02 has 0 priorities`, never just "invalid".
4. **Complete for its contract.** It checks every rule the next step relies on. If the join in lesson 03 needs exactly one priority per test case, gate 2 must check exactly that.

Try gate 2 on answers you write yourself. This script runs `check_priorities` from your `chain.py` on four made-up answers for US-312, and also a version with rule P1 added (the handout's Your Turn 3), defined under a new name so your `chain.py` stays as it is:

```python
# gate2_by_hand_extra.py - run gate 2 on answers you write yourself
from chain import check_priorities

US_312 = [{"id": "TC-312-01"}, {"id": "TC-312-02"}]     # the two test cases (only id is used)


def check_priorities_with_p1(test_cases, priorities):
    """Gate 2 plus rule P1: no test case id the prioritiser wasn't given."""
    problems = check_priorities(test_cases, priorities)
    known = [tc["id"] for tc in test_cases]
    for p in priorities:
        if p.get("tc_id") not in known:
            problems.append(f"P1: {p.get('tc_id')} is not one of the test cases")
    return problems


ANSWERS = {
    "good answer": [{"tc_id": "TC-312-01", "priority": "high"},
                    {"tc_id": "TC-312-02", "priority": "high"}],
    "two mistakes": [{"tc_id": "TC-312-01", "priority": "urgent"},
                        {"tc_id": "TC-312-09", "priority": "low"}],
    "one twice": [{"tc_id": "TC-312-01", "priority": "high"},
                  {"tc_id": "TC-312-01", "priority": "low"},
                  {"tc_id": "TC-312-02", "priority": "medium"}],
    "capital letter": [{"tc_id": "TC-312-01", "priority": "High"},
                       {"tc_id": "TC-312-02", "priority": "high"}],
}

for name, answer in ANSWERS.items():
    print(f"{name}:")
    print("  gate 2      :", check_priorities(US_312, answer) or "no problems")
    print("  gate 2 + P1 :", check_priorities_with_p1(US_312, answer) or "no problems")
```

`python gate2_by_hand_extra.py` prints:

```text
good answer:
  gate 2      : no problems
  gate 2 + P1 : no problems
two mistakes:
  gate 2      : ['P3: TC-312-02 has 0 priorities', "P2: TC-312-01 has priority 'urgent'"]
  gate 2 + P1 : ['P3: TC-312-02 has 0 priorities', "P2: TC-312-01 has priority 'urgent'", 'P1: TC-312-09 is not one of the test cases']
one twice:
  gate 2      : ['P3: TC-312-01 has 2 priorities']
  gate 2 + P1 : ['P3: TC-312-01 has 2 priorities']
capital letter:
  gate 2      : ["P2: TC-312-01 has priority 'High'"]
  gate 2 + P1 : ["P2: TC-312-01 has priority 'High'"]
```

**What the output teaches:**

- "Two mistakes" has **two** problems for gate 2 and **three** once P1 is added: `TC-312-09` was never one of the test cases.
- "One twice" shows why P3 uses `got.count(...) != 1`: TC-312-01 has two priorities. A check that only looked for **missing** IDs would pass this answer, and the join would then keep whichever priority came last.
- **"High" with a capital H fails P2.** Should it? The instructions say `high`. A gate that quietly accepted "High" would be normalising, which is ingestion's habit, not a gate's. Here the strictness is useful: it tells you the prioritiser isn't following its locked format, which may be the first sign of other drift. If you decide capitals are harmless, change the rule on purpose and write that down, don't let it happen by accident.

### 13. Worked example: the arithmetic for a 30-story sprint

Section 7 used illustrative numbers. Here they are applied to a realistic run, using the trace above as the real starting point.

**Calls.** The class run made 9 calls for 5 stories: 2 for each of the four stories that reached the prioritiser, 1 for US-311. If a 30-story sprint had the same mix (about 1 story in 5 waiting for the product owner), that's 24 × 2 + 6 × 1 = **54 calls**, not 60.

**Time.** The handout measured about 15–30 seconds per story in Claude Code mode. Stories run one after another, so 30 stories take roughly **8 to 15 minutes**. A second run is instant, because every reply is reused from `replies/`.

**What gets sent.** The designer's instructions alone are 2,615 characters per call. For 30 stories that's about 78,000 characters of identical standing orders. A common rule of thumb is about 4 characters per token for English text (a rough guide, not a measurement), so roughly 20,000 tokens, before counting any story. That's one reason saved replies matter: re-running costs nothing.

**Reliability, with gates.** Suppose (illustratively) the designer's answer passes gate 1 95% of the time. Then about 1.5 of the 30 stories stop at gate 1 as FAILED, and **their prioritiser calls never happen**. A gate saves calls as well as catching mistakes: the failure costs one call, not two, and it's reported at the step that caused it.

**The decision.** None of this says "don't chain". It says: know your calls, time and failure rate before adding a third agent, and make sure each new agent brings its own gate.

### 14. Common mistakes and how to spot them

- **Using an output before its gate.** Symptom: the prioritiser receives a test case for an invented AC. Fix: the `if problems: return ...` line comes before the next `call_ai`.
- **"DONE" that hides "nothing happened".** Symptom: success with 0 results. Fix: a route to a real state (lesson 04).
- **Passing the whole previous reply.** Symptom: long prompts full of fields the next agent doesn't need. Fix: pass only what's needed (lesson 03).
- **An agent doing a function's job.** Fix: replace it with code.
- **Changing agent 1 to suit agent 2.** Fix: keep agents independent; adapt with code in between.
- **A gate that's looser than its contract.** Symptom: a `KeyError` or wrong result in a later step, on an answer the gate passed. Fix: every rule the next step relies on belongs in the gate (Section 12).
- **Judging a run by its last line only.** Symptom: "it worked" with no idea what was sent or where answers came from. Fix: trace the steps (Section 11) and open the reply files.

## Practice Exercises

All exercises use your `01-building-agent-chains` folder. Turn on offline mode (`$env:AI_OFFLINE = "1"`) unless the exercise says otherwise, and restore any file you change.

**Exercise 1: Prioritise by hand (easy, ✍️).** Using `prioritiser.md`, give a priority and a one-line reason to US-312's two test cases (look them up in `saved_replies/designer/US-312.txt`). Then compare with `saved_replies/prioritiser/US-312.txt`. Where you differ, does it matter?

**Exercise 2: Break gate 2 (easy).** Back up `saved_replies/prioritiser/US-312.txt`. Delete the TC-312-02 line (and the comma before it). Predict the US-312 line, then run `python chain.py`. Which rule fired?

**Exercise 3: Three modes, one chain (medium).** Run `python chain.py` three ways: offline, Claude Code mode, and with both modes off. For each, note where the answers came from (`saved_replies/`, `replies/` or `prompts/`). What did you **not** have to change in `chain.py`?

**Exercise 4: A real reply, reviewed (medium, 🤖).** In Claude Code mode, delete `replies/prioritiser/US-205.txt` and run the chain. Open the new reply. Is it JSON only? Does every test case have one priority? Do the reasons match `prioritiser.md`'s definitions? Would you change any priority?

**Exercise 5: Count the cost (harder, ✍️).** A sprint export has 30 stories, and the team wants a third agent that writes automation outlines. Using Section 7's illustrative 95% per step and about 20 seconds per agent call, estimate the calls per run, the time for one run, and the chance a story passes all three agent steps untouched. Write two sentences for your team lead: add the agent now or later?

**Exercise 6: Trace three modes (easy).** Run `python chain_trace_extra.py` offline, then in Claude Code mode, then with both modes off. Copy the `answer from` part of US-205's two lines for each run. Which mode sends you to `prompts/`, and what does the trace print as the final state in that case?

**Exercise 7: Gate 2, more answers (medium).** Add three answers to `ANSWERS` in `gate2_by_hand_extra.py`: an empty list, an answer with `"priority": null`, and one where `tc_id` is missing. Predict each result for both gates before running. Which one surprises you, and is the gate's message clear enough for the prioritiser's maintainer?

**Exercise 8: Find the failing part (medium, ✍️).** For each symptom, name the part of the agent step (Section 9) that failed and who acts: (a) US-205 arrives with only three ACs because a line was lost in the export; (b) the designer covers AC5 on a four-AC story; (c) the prioritiser's answer is accepted but the join raises `KeyError`; (d) every call says "Claude Code not found".

## Knowledge Check

1. What is a sequential agent chain?
2. Give two reasons to split work across two agents instead of one big prompt.
3. What is a gate, and where are the two gates in your chain?
4. Name the places `call_ai()` can get an answer from, in order.
5. Why does `chain.py` need no changes when you switch from Claude Code to offline mode?
6. The first chain reported US-311 as DONE with 0 test cases. What was wrong with that?
7. Each of 4 steps succeeds 90% of the time (illustrative). Roughly how often does the whole chain succeed?
8. Name the five parts of an agent step.
9. In Claude Code mode, how do the instructions and the story reach Claude, and why are tools switched off?
10. Why should a gate be deterministic and specific?
11. In the trace, why does US-311 need only one agent call, and what did the first version of the chain do instead?
12. Why does `check_priorities` reject `"High"`, and is that a good thing?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. A fixed series of steps, always in the same order, where each step's output is the next step's input. Some steps are agents; others are plain code.
2. Any two of: one focused job per agent; each step can be checked on its own; existing agents are reused unchanged; easier debugging.
3. A programmatic check between steps that stops bad output. Gate 1 (`check_reply`) after the designer; gate 2 (`check_priorities`) after the prioritiser.
4. Offline saved replies; a reply already saved in `replies/`; Claude Code; the API (with a key); otherwise the prompt is saved for you to paste.
5. `chain.py` depends only on `call_ai()`'s inputs and output, not on how it gets the reply.
6. The designer said `needs_clarification`, so the real state was "waiting for the product owner". The chain still called the prioritiser on an empty list, and DONE hid that no work was done.
7. 0.9⁴ ≈ 0.66, about 66%. Chances multiply along a chain.
8. Instructions, input, answer source (`call_ai`), contract, gate.
9. The instructions go in as the system prompt (`--system-prompt`), the story on standard input. With `--tools ""` the agent can only answer; it can't read or change files, so each step does exactly one job.
10. Deterministic: the same answer always gets the same verdict, so a test can rely on it. Specific: each problem names the rule and the item, so the right person can fix it without rerunning anything.
11. The designer said `needs_clarification`, and the finished chain routes it to the product owner straight after gate 1. The first version called the prioritiser anyway, with an empty list, and reported DONE.
12. The contract says `high`, `medium` or `low`. Rejecting `"High"` shows the prioritiser isn't following its locked format; accepting it should be a deliberate rule change, not an accident.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Sequential agent chain** | A fixed order of steps, each feeding the next |
| **Prompt chaining** | Anthropic's name for a sequence of model calls, each working on the previous output |
| **Gate** | A programmatic check on an intermediate output before the chain continues |
| **TestPrioritiser** | This week's second agent: one priority (high, medium, low) per test case, rules P1–P3 |
| **`call_ai()`** | The one function every agent call goes through (`ai.py`) |
| **Claude Code mode** | `call_ai()` asks Claude Code, using your own Claude login |
| **Offline mode** | `call_ai()` uses the ready-made answers in `saved_replies/` |
| **Signature** | A function's name, inputs and output: what callers depend on |
| **Orchestrator** | The code that runs the steps in order (`run_chain`) |
| **Trace** | A step-by-step record of how one story went through the chain |
| **Contract** | What a good answer from a step must look like; the instructions describe it and the gate enforces it |
| **Deterministic** | Always gives the same result for the same input |
| **Print mode** | `claude -p`: ask one question, print the answer, exit (what `ai.py` uses) |

## Summary

- A **sequential chain** runs fixed steps in order, each output feeding the next: designer, gate 1, prioritiser, gate 2.
- **Agent, gate, agent, gate:** never use an agent's output before a gate has passed it.
- **`call_ai()`** gets each answer from Claude Code, a saved reply or a pasted prompt, and the chain doesn't care which.
- **Read DONE critically:** a plain sequential chain hides waiting stories, crashes on bad replies and loses brief failures. The rest of the day fixes each one.
- **Reliability multiplies** along a chain, so gate every agent and keep rule-based steps as plain code.
- Every agent step has **instructions, input, answer source, contract and gate**; when something goes wrong, find which part failed.
- Good gates are **deterministic, cheap, specific and complete** for their contract, and they save calls by stopping bad stories early.

## Additional Resources

- [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents): prompt chaining, gates, and why simple patterns work best.
- [Claude Code documentation](https://docs.claude.com/en/docs/claude-code/overview): what `claude -p` (print mode) does.
- [Python `json` module](https://docs.python.org/3/library/json.html): `json.loads`, `json.dumps` and `JSONDecodeError`.
