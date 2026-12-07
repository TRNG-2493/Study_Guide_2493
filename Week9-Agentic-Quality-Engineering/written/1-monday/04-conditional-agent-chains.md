# Conditional Agent Chains

> **Goes with:** Lecture 01 (*Building Agent Chains*), Topic 4, handout `01-building-agent-chains.md`. **Folder:** `week09/01-building-agent-chains/`. **Files:** `chain.py` (built in the lecture); `routes_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what a conditional chain is, and how it differs from a sequential one.
- **Design** a route and its final states by hand, as a decision table.
- **Explain** why the gate must be checked before any field the route reads.
- **Decide** whether a route should be chosen by code or by an AI, and why.
- **Write** a result line that explains itself: where it stopped, why, and who acts next.

## Why This Matters

Lesson 01 ended with a chain that called US-311 a **PASS with 0 test cases**. The designer had done the right thing (it asked how fast "fast" is), but the chain ignored that, called the prioritiser with an empty list and reported success. A product owner reading that output would never learn that a question was waiting for them.

A chain that always runs every step treats every story the same. Real stories aren't the same: some are ready, some need answers from a person, some came back broken. A **conditional** chain looks at what came back and chooses what happens next, so every story ends in a state that tells someone what to do.

## The Concept

### 1. What a conditional chain is

A **conditional agent chain** is a chain where the next step depends on what the previous step produced. After a gate, a **route** chooses the next step, or stops the story in a named **final state**.

**Analogy: a hospital triage desk.** Every patient is checked on arrival. Then the nurse routes them: straight to a doctor, to a waiting area for a specialist, or back home with advice. Nobody goes through every department "just in case", and every patient leaves the desk knowing where they're going and why.

### 2. Sequential versus conditional

| | Sequential (lesson 01) | Conditional (now) |
|---|---|---|
| Path | Always every step | Chosen after each gate |
| US-311 | PASS, 0 test cases | WAITING_FOR_PO, with the exact question |
| Calls for US-311 | 2 (one wasted) | 1 |
| What the output tells you | Whether a rule broke | Who must act next |

Anthropic's *Building effective agents* calls choosing the next step from an input **routing**. Ours is the simplest kind: one decision point, a few clear branches.

### 3. Three final states, each naming who acts next

| State | Meaning | Who acts next |
|---|---|---|
| **DONE** | Designed, checked, prioritised, checked | Nobody: ready for a tester |
| **WAITING_FOR_PO** | The designer needs answers | The product owner (PO) answers the open questions |
| **FAILED** | An agent's output broke a rule | Whoever maintains that agent |

A good state name says **who** must act. "BLOCKED" or "ON_HOLD" doesn't: blocked for whom?

### 4. Design the route by hand first

Before writing code, write the route as a **decision table** (you met these in Week 3): one row per combination of conditions, with the expected outcome.

| Gate 1 found problems? | Designer `status` | Outcome |
|---|---|---|
| Yes | anything | **FAILED** (design) |
| No | `needs_clarification` | **WAITING_FOR_PO** |
| No | `ok` | Prioritise, then gate 2 |
| (after gate 2) problems | | **FAILED** (prioritise) |
| (after gate 2) no problems | | **DONE** |

Read the first row closely: when gate 1 finds problems, the status **doesn't matter**. That's the most important rule in the table (Section 5).

### 5. The gate always wins

The route you added in class sits **after** gate 1:

```python
    problems = check_reply(story, reply)
    if problems:
        return "FAILED", "design: " + "; ".join(problems)
    design = read_json(reply)
    save(sid, "1-design", design)

    # Route: a story the designer can't test goes to the product owner
    if design["status"] == "needs_clarification":
        return "WAITING_FOR_PO", " ".join(design["open_questions"])
```

Why does the order matter? Until the gate passes, **no field in the reply can be trusted**, including `status`. Imagine a broken reply that invents AC9 **and** says `needs_clarification`. With the route first, the product owner would receive a question about an AC that doesn't exist in their story. With the gate first, the story is FAILED and goes to whoever maintains the designer. Each person gets only what is theirs to fix.

### 6. Route with code, on structured fields

Your route reads one structured field, `status`, that the designer's instructions define. That makes it **free, instant and the same every time**.

The anti-pattern is routing on free text:

```python
if "unclear" in reply.lower():   # don't do this
```

It breaks the moment the model writes "it is not unclear", or "ambiguous" instead. **Always route on a field the contract defines, never on words that happen to appear in a reply.**

### 7. Who should decide the route: code or an AI?

Some pipelines ask an AI to choose the route: "Is this a UI story or an API story?", then send it to the matching agent. Anthropic's guide calls this valid when the classification can be done accurately. Compare:

- **Code router:** free, instant, always the same; can only use what's already structured.
- **AI router:** can judge meaning in free text; but it can be wrong, costs a call, and its answer needs a gate like any other output.

Do the arithmetic first. With 30 stories and a classifier right 19 times in 20 (illustrative), every run costs 30 extra calls and misroutes one or two stories. Often the cheapest fix is to add the field **at the source**: ask the PO to tag stories UI or API in the tracker, and route on the tag with code.

If an AI does route, give it a structured answer with a **way out**: `"route": "ui" | "api" | "unclear"`. Gate it, then let code act on it.

**Rule of thumb: route on structure with code; use an AI only where routing needs judgement on language.**

### 8. Test every branch

Your chain now has four paths: FAILED at gate 1, WAITING_FOR_PO, FAILED at gate 2, and DONE. **A branch you've never seen run is a branch you haven't tested.** In class you saw them all in offline mode:

| Path | How you saw it |
|---|---|
| DONE | US-205, US-312, US-313, US-315 |
| WAITING_FOR_PO | US-311 |
| FAILED (design) | Instructor demo: US-312's TC-312-02 changed to cover `AC3` |
| FAILED (prioritise) | Topic 1, Step 5 ("prove your gate works"): a priority of `"urgent"` for US-313 |

Saved replies make this possible: you can break one on purpose and know exactly what should happen. Lesson 07 turns these checks into automated tests.

### 9. A result should explain itself

The demo's FAILED line was:

```text
US-312 | FAILED | design: R2: AC3 is not in the story (invented); R4: AC2 has no test case and no open question
```

From that one line, anyone can answer three questions without rerunning anything:

1. **Where did it stop?** At the design gate (`design:`).
2. **Why?** R2 and R4, naming AC3 and AC2.
3. **Who acts next?** Whoever maintains TestCaseDesigner.

The WAITING_FOR_PO line carries the open question itself, so the PO knows exactly what to answer. That's why every `return` in `run_chain` includes the step name and the reason.

### 10. Human handoffs are real routes

WAITING_FOR_PO isn't a failure; it's the chain doing its job. But a route to a person only works if the person knows. **An illustrative scenario** (invented for this course): a team's pipeline had an "ON_HOLD" state, but nobody was told when a story entered it. After two sprints, 14 stories sat on hold unseen. They renamed the state to name the owner, and sent each question to the PO's channel.

Resuming needs no special code: the PO answers in the tracker, the next export brings the new text in, ingestion accepts it, and the designer runs again.

### 11. Keep the routes few

Every branch is another path to test and another state to explain. Warning signs: states that differ only in wording ("FAILED_DESIGN", "DESIGN_FAILED"), branches nobody can trigger, a router longer than the steps it chooses between. Three final states and one decision point is plenty. Lesson 05 adds exactly one more, **ERROR**, for a different kind of problem.

### 12. Worked example: every route, without editing a file

In class you proved the FAILED branches by editing a saved reply, running the chain and restoring the backup. That works, but it's easy to forget the restore, and a forgotten edit makes every later checkpoint wrong. A cleaner way is a **stand-in**: a function that takes `call_ai`'s place and changes the saved reply **in memory**, for one scenario at a time. You met the idea as a test double in Week 7.

```python
# routes_extra.py - see every route of run_chain, without editing any saved reply
import glob
import json
import os

import chain
from ai import call_ai

os.environ["AI_OFFLINE"] = "1"          # start from the saved replies

# This scenario's changes to saved replies, made in memory: (agent, story) -> [(old, new), ...]
CHANGES = {}


def call_ai_with_changes(agent, instructions, user_input, case_id):
    """A stand-in for call_ai: the saved reply, with this scenario's changes applied."""
    reply = call_ai(agent, instructions, user_input, case_id)
    for old, new in CHANGES.get((agent, case_id), []):
        assert old in reply, f"{old!r} is not in the saved reply"
        reply = reply.replace(old, new, 1)
    return reply


chain.call_ai = call_ai_with_changes    # run_chain now calls the stand-in

# name, story, changes as (agent, old text, new text), the state a person expects
SCENARIOS = [
    ("nothing changed", "US-205", [], "DONE"),
    ("designer needs answers", "US-311", [], "WAITING_FOR_PO"),
    ("designer covers an AC that isn't there", "US-312",
     [("designer", '"ac_ids": ["AC2"]', '"ac_ids": ["AC3"]')], "FAILED"),
    ("prioritiser uses a word that isn't allowed", "US-313",
     [("prioritiser", '"priority": "medium"', '"priority": "urgent"')], "FAILED"),
    ("prioritiser answers twice for one test case", "US-312",
     [("prioritiser", '{"tc_id": "TC-312-01"', '{"tc_id": "TC-312-02"')], "FAILED"),
    ("broken reply that also asks for answers", "US-205",
     [("designer", '"ac_ids": ["AC3"]', '"ac_ids": ["AC9"]'),
      ("designer", '"status": "ok"', '"status": "needs_clarification"')], "FAILED"),
]


def load(sid):
    with open(f"stories/{sid}.json", encoding="utf-8") as f:
        return json.load(f)


for name, sid, changes, expected in SCENARIOS:
    CHANGES.clear()
    for agent, old, new in changes:
        CHANGES.setdefault((agent, sid), []).append((old, new))
    state, details = chain.run_chain(load(sid))
    verdict = "as expected" if state == expected else f"EXPECTED {expected}"
    print(f"{name}: {sid} | {state} | {details}  [{verdict}]")

# Who acts next after a normal offline run?
CHANGES.clear()
OWNER = {"DONE": "a tester", "WAITING_FOR_PO": "the product owner", "FAILED": "an agent's maintainer"}
inbox = {}
for path in sorted(glob.glob("stories/*.json")):
    with open(path, encoding="utf-8") as f:
        story = json.load(f)
    state, _ = chain.run_chain(story)
    inbox.setdefault(OWNER.get(state, "whoever runs the chain"), []).append(story["story_id"])
print("Who acts next:")
for owner, stories in inbox.items():
    print(f"  {owner}: {', '.join(stories)}")
```

**What this code does:**

- `call_ai_with_changes` calls the real `call_ai` (so offline mode still reads `saved_replies/`), then applies this scenario's text replacements. The `assert` stops the script if a replacement doesn't match, so a scenario can't quietly test nothing.
- `chain.call_ai = call_ai_with_changes` swaps it in. `run_chain` looks up `call_ai` in the `chain` module each time it runs, so it now calls the stand-in. `chain.py` itself is unchanged.
- Each scenario names the state a person **expects** before running. That's the decision table from Section 4, written as data.
- The last part runs every story normally and groups them by who acts next (Section 14).

`python routes_extra.py` prints:

```text
nothing changed: US-205 | DONE | 4 test cases prioritised  [as expected]
designer needs answers: US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?  [as expected]
designer covers an AC that isn't there: US-312 | FAILED | design: R2: AC3 is not in the story (invented); R4: AC2 has no test case and no open question  [as expected]
prioritiser uses a word that isn't allowed: US-313 | FAILED | prioritise: P2: TC-313-01 has priority 'urgent'  [as expected]
prioritiser answers twice for one test case: US-312 | FAILED | prioritise: P3: TC-312-01 has 0 priorities; P3: TC-312-02 has 2 priorities  [as expected]
broken reply that also asks for answers: US-205 | FAILED | design: R2: AC9 is not in the story (invented); R4: AC3 has no test case and no open question  [as expected]
Who acts next:
  a tester: US-205, US-312, US-313, US-315
  the product owner: US-311
```

All six scenarios end in the expected state, and no file in `saved_replies/` was touched. (The script does write the normal `runs/` trail for the stories that pass gate 1, like `chain.py`.)

### 13. Reading the six results

Match each line with a row of Section 4's decision table:

| Scenario | Decision table row | What the details show |
|---|---|---|
| nothing changed | gate 1 passes, `ok`, gate 2 passes → DONE | 4 test cases |
| designer needs answers | gate 1 passes, `needs_clarification` → WAITING_FOR_PO | The PO's exact question |
| AC that isn't there | gate 1 fails → FAILED (design) | R2 names AC3, R4 names the uncovered AC2 |
| word that isn't allowed | gate 2 fails → FAILED (prioritise) | P2 names TC-313-01 and the value `'urgent'` |
| answers twice for one test case | gate 2 fails → FAILED (prioritise) | P3 twice: one test case has 0, the other 2 |
| broken AND needs answers | gate 1 fails → FAILED, **whatever the status** | R2 for AC9; the status is never read |

The last row is Section 5 proved. The broken reply said `needs_clarification`, but the story went to the designer's maintainer, not the product owner. The PO never sees a question that came from a reply nobody can trust.

Look at the "answers twice" row too. One wrong `tc_id` produced **two** problems that point at the same mistake: TC-312-01 is missing *because* its priority was given to TC-312-02. When a gate reports several problems, look for one cause before fixing each one.

### 14. From states to work queues

A final state is only useful if it reaches the right person. The last part of the script turns the normal run into **work queues**, one per owner:

```text
Who acts next:
  a tester: US-205, US-312, US-313, US-315
  the product owner: US-311
```

This is what a real pipeline should report after a run: not "5 stories processed", but "4 ready to test, 1 waiting for the product owner". Each queue goes where its owner looks: test cases to the test team's board, questions to the PO's channel. Thursday builds on the same idea: Lecture 07's chain job saves a report that lists the PO's questions, and Lecture 08's report says in plain words which story needs the product owner.

Two habits keep queues healthy:

1. **Every state maps to exactly one owner.** The `OWNER` dictionary is that mapping, written down. A state with no owner (like ERROR in this Monday-morning version, which falls through to "whoever runs the chain") is a gap to close in the next lesson.
2. **An empty queue is information too.** "No stories FAILED" tells the agent maintainers there's nothing for them, which is worth saying.

### 15. Worked example: resuming US-311

What happens after WAITING_FOR_PO? The chain doesn't need a "resume" feature; the pipeline you already have does it:

1. The PO reads the question: *What is the maximum time, in seconds, for search results to appear?*
2. The PO answers it **in the tracker**, which is where requirements live. In this week's course data, the answer is: *Search results must appear within 2 seconds after the shopper presses Search.* (It's in `po_answers.json`, which arrives in the Lecture 03 folder.)
3. The next export brings US-311 in with its new AC text. Ingestion checks the shape and saves `stories/US-311.json` again.
4. The designer runs on the new text. Now it can design exact test cases (results in 2 seconds, and just over), and the story can reach DONE.

Notice what **doesn't** happen: nobody types the answer into a reply file or edits `stories/US-311.json` by hand. Every change goes through the front door (the tracker and ingestion), so the trail stays honest.

On Tuesday the same idea moves **earlier** in the pipeline. Lecture 03's `requirements.py` adds an analysis agent that asks these questions **before** the designer runs, and an enhancement agent that rewrites an AC using only the PO's answers in `po_answers.json`. The route is the same pattern you built today: check, then decide who acts next.

### 16. How routes grow, and how to keep them testable

Each new agent brings a gate and usually one new decision. A useful habit is to keep the whole route visible in **one** place:

- **One decision per gate.** After gate 1: problems, or needs answers, or carry on. After gate 2: problems, or done. Don't hide a second decision inside a helper function.
- **One scenario per row.** When you add a row to the decision table, add a scenario to your list. The scenario list in `routes_extra.py` is a cheap way to keep the table and the code in step; lesson 07 turns it into pytest tests.
- **States are shared vocabulary.** If Tuesday's chain also says WAITING_FOR_PO, it must mean the same thing (the PO must answer) and go to the same queue. Don't let two meanings share one name.

### 17. Common mistakes and how to spot them

- **Route before gate.** Symptom: `KeyError: 'status'` on a broken reply, or a question about an invented AC sent to the PO. Fix: the route goes after `if problems: return ...`.
- **Routing on free text.** Symptom: a story routed wrongly after the model rephrased. Fix: route on `status`.
- **Unnamed owners.** Symptom: stories stuck in a state nobody watches. Fix: state names that say who acts.
- **Untested branches.** Symptom: a branch's first run is in production. Fix: trigger every branch with a saved reply.
- **Results that don't explain themselves.** Symptom: "FAILED" with no step or reason. Fix: include both in the details.
- **Testing branches by editing saved replies.** Symptom: a forgotten edit makes later checkpoints wrong. Fix: change replies in memory with a stand-in (Section 12).
- **Answering the PO's question outside the tracker.** Symptom: a story's file says one thing, the tracker another. Fix: every change comes in through the export and ingestion.

## Practice Exercises

All exercises use your `01-building-agent-chains` folder in offline mode (`$env:AI_OFFLINE = "1"`). Back up any file you change and restore it afterwards.

**Exercise 1: Route by hand (easy, ✍️).** Using Section 4's table, write the final state for each of the five stories. Then run `python chain.py` and check.

**Exercise 2: Swap the order (medium).** Move the `needs_clarification` route **above** gate 1's `if problems:`. In `saved_replies/designer/US-311.txt`, add a test case that covers `AC9`. Run the chain. What does the US-311 line say now, and who would receive it? Put everything back.

**Exercise 3: All four paths (medium).** Using the class's two "break it" changes (Section 8), trigger both FAILED paths in one run. Read each FAILED line and answer Section 9's three questions from the line alone.

**Exercise 4: An AI router (medium, 🤖).** Write a routing prompt for Claude that classifies a story as `ui`, `api` or `unclear`, replying with JSON only. Try it on US-205 and US-313 (`stories/`). Would you trust its answers without a gate? What would the gate check?

**Exercise 5: A fourth state? (harder, ✍️).** A colleague wants a new state, `TOO_BIG`, for stories with more than 10 ACs. Using Section 11, argue for or against it. If you'd add it, where in the route does it go, and who acts next?

**Exercise 6: Add a scenario (easy).** Add a scenario to `SCENARIOS` in which the designer's US-315 reply covers `AC5`. Write the expected state and the details you expect before running. Did the details match your prediction word for word?

**Exercise 7: An unknown status (medium).** Add a scenario where US-205's designer reply says `"status": "maybe"`. What state do you expect a person to want? What state does `run_chain` give? Lesson 03, Section 13 explains why; which person ends up with the problem?

**Exercise 8: Queues with numbers (medium).** Change the "Who acts next" part of `routes_extra.py` so each line also shows how many stories are in the queue, and add a line for every owner in `OWNER` even when the queue is empty (`an agent's maintainer: none`).

**Exercise 9: Design Tuesday's route (harder, ✍️).** A third agent writes automation outlines after the prioritiser, and its answer can say `"status": "manual_only"` for a test case that can't be automated. Write the new decision table (keep the existing rows), name any new final state and its owner, and list the scenarios you'd add to `routes_extra.py`.

## Knowledge Check

1. What makes a chain conditional?
2. Name the three final states from Lecture 01 and who acts on each.
3. Why must the route read `status` only after gate 1 has passed?
4. Why is `if "unclear" in reply` a bad route?
5. When is an AI router worth its cost?
6. Name the three questions a result line should answer by itself.
7. What is a stand-in for `call_ai`, and why is it safer than editing a saved reply?
8. A broken reply invents AC9 and also says `needs_clarification`. Who receives the story, and why?
9. One wrong `tc_id` produced two P3 problems. What does that teach about reading a gate's output?
10. How does US-311 get from WAITING_FOR_PO to DONE, and what should nobody do along the way?
11. Why turn final states into work queues?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The next step depends on what the previous step produced: a route chooses the next step or a final state.
2. DONE (nobody: ready for a tester), WAITING_FOR_PO (the product owner), FAILED (whoever maintains that agent).
3. Until the gate passes, no field can be trusted; a broken reply could otherwise send a question about an invented AC to the PO.
4. It depends on wording that can change; route on a structured field the contract defines.
5. When the route needs judgement on free-text meaning and no structured field exists, and even then its answer needs a gate.
6. Where did it stop, why, and who acts next?
7. A function that takes `call_ai`'s place and changes the saved reply in memory for one scenario. No file changes, so nothing can be left broken, and the `assert` proves each change really happened.
8. The designer's maintainer, as FAILED. Gate 1 runs first and finds R2; the status is never read, so the PO never gets a question from an untrustworthy reply.
9. Several problems can share one cause: TC-312-01 had no priority because its priority was given to TC-312-02. Look for the single mistake first.
10. The PO answers in the tracker; the next export and ingestion bring in the new AC text; the designer runs again and can design exact tests. Nobody edits story or reply files by hand.
11. Because a state is only useful if its owner sees it: "4 ready to test, 1 waiting for the PO" tells each person what's theirs.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Conditional agent chain** | A chain where the next step depends on the previous step's output |
| **Route** | Code that chooses the next step from a checked output |
| **Routing** | Anthropic's name for choosing the next step from an input |
| **Final state** | Where a story ends up: DONE, WAITING_FOR_PO or FAILED |
| **Decision table** | One row per combination of conditions, with the expected outcome |
| **Way out** | An allowed answer like `unclear`, so an agent isn't forced to guess |
| **Stand-in** | A function that takes another's place for a test, here changing saved replies in memory |
| **Work queue** | The stories waiting for one owner, grouped from final states |

## Summary

- A **conditional chain** routes each story after its gate, so it ends in a **named state** that says who acts next.
- **The gate always wins:** check gate 1 before reading `status`.
- **Route on structured fields with code**; an AI router costs calls, can be wrong and needs its own gate.
- **Test every branch**: saved replies let you trigger each path on purpose.
- **Results explain themselves**: where, why, and who acts next.
- **Prove every route** with a stand-in that changes replies in memory, and list each scenario with its expected state.
- Turn states into **work queues**; a PO's answer comes back through the tracker and ingestion, never by hand.

## Additional Resources

- [Anthropic: Building effective agents](https://www.anthropic.com/engineering/building-effective-agents): the routing workflow, and when classification by a model makes sense.
