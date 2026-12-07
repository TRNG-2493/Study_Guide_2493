# Passing Structured Output Between Agents

> **Goes with:** Lecture 01 (*Building Agent Chains*), Topic 3, handout `01-building-agent-chains.md`. **Folder:** `week09/01-building-agent-chains/`. **Files:** `chain.py` (built in the lecture); `agents.py`, `ai.py`, `prioritiser.md` (starter); `handoff_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** why agents hand over structured data (JSON) instead of prose.
- **Describe** the four handoff habits: extract, pass only what's needed, save, join on IDs.
- **Show** by hand how joining on position goes wrong when an answer is reordered.
- **Tell** a safe change to a handoff format from a breaking one.
- **Explain** why a provider's structured-output feature doesn't replace your gates.

## Why This Matters

The relay baton from lesson 01 is the data one agent passes to the next. In your chain, the designer's test cases become the prioritiser's input, and the two outputs are combined into one final list.

That sounds trivial, and it's where chains most often go quietly wrong. Nothing crashes when the wrong priority lands on the wrong test case. Every line still says DONE. A tester who trusts that list runs the wrong tests first. The habits in this lesson make those silent mistakes impossible, or at least visible.

## The Concept

### 1. What a handoff is

A **handoff** is the data one step gives to the next. **Structured output** means data with named fields in an agreed format (for us, JSON), not free text that someone has to interpret.

**Analogy: a hospital shift change.** A nurse going off shift doesn't say "the patient in bed 4 seemed a bit off". They hand over a chart: name, bed, readings, medicines, times. The next nurse needs no guesswork, and anyone can check later exactly what was handed over.

### 2. Why structure, not prose?

Imagine the designer replied: "I've written four tests. The first checks SAVE10 on $100..." How would code find the test case IDs, or count them for gate 2? Every way of reading prose (looking for "first", splitting on full stops) breaks when the model words things differently.

With structure:

- **Fields have names.** Code reads `tc["id"]`, not "the bit after *The first*".
- **Rules can be checked.** `check_reply.py` checks R1–R5 on fields; it couldn't on prose.
- **Many steps can read it.** The same JSON feeds a gate, the next agent, a file on disk and, on Thursday, a report.

That's why Week 8's instructions locked the output format, and why `prioritiser.md` says *Reply with ONE JSON object and nothing else*. **The instructions define the handoff.**

### 3. Habit 1: extract the JSON

Even with clear instructions, a model sometimes adds a friendly sentence before the JSON. `read_json()` in `ai.py` keeps only the JSON part:

```python
def read_json(reply_text):
    """Keep only the JSON part of a reply (first { to last }) and read it."""
    start, end = reply_text.find("{"), reply_text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object found in the reply")
    return json.loads(reply_text[start:end + 1])
```

From `{` to `}` survives a chatty "Sure! Here are the priorities:" in front. If there's no JSON at all, it raises a `ValueError`, which lesson 05 turns into an **ERROR** state.

### 4. Habit 2: pass only what's needed

The designer's test cases have six fields: `id`, `title`, `ac_ids`, `type`, `steps`, `expected_result`. To give a priority, the prioritiser needs three. Your `run_chain` builds a smaller **handoff**:

```python
    handoff = [{"id": tc["id"], "title": tc["title"], "type": tc["type"]}
               for tc in design["test_cases"]]
```

A smaller input is **cheaper** (fewer tokens of your usage), **faster**, and leaves **less room for confusion**: an agent can't be distracted by steps it was never shown. It's also a privacy habit: don't send data a step doesn't need.

### 5. Habit 3: save every checked output

After each gate passes, `save()` (in `agents.py`) writes one file per step:

```text
runs/US-205/1-design.json     the designer's checked output
runs/US-205/2-final.json      the test cases with priorities added
```

This trail is how you debug a chain: open the files in order and find the **first** one that's wrong. Notice **when** it saves: only after the gate. The trail never holds unchecked data.

The trail also shows the route. In class, `runs/US-311/2-final.json` was an empty list `[]`: proof that US-311 went all the way through with nothing in it. After lesson 04's route, US-311's folder holds only `1-design.json`.

### 6. Habit 4: join on IDs, never on positions

At the end you combine two outputs: the designer's test cases and the prioritiser's priorities. The prioritiser may answer **in any order**. Work it by hand: suppose it returns US-205's priorities reversed.

| Position | Test case (designer) | Priority returned (prioritiser) | Joined by position |
|---|---|---|---|
| 1 | TC-205-01 (boundary) | TC-205-04: medium | TC-205-01 gets **medium** ✗ |
| 2 | TC-205-02 (main path) | TC-205-03: high | TC-205-02 gets **high** ✗ |
| 3 | TC-205-03 (boundary) | TC-205-02: medium | TC-205-03 gets **medium** ✗ |
| 4 | TC-205-04 (unknown code) | TC-205-01: high | TC-205-04 gets **high** ✗ |

Every row is wrong, gate 2 still passes (each ID has exactly one priority), and nothing crashes. Your `run_chain` joins on the ID instead:

```python
    priority_of = {p["tc_id"]: p["priority"] for p in priorities}
    final = [dict(tc, priority=priority_of[tc["id"]]) for tc in design["test_cases"]]
```

`priority_of` is a dictionary from test case ID to priority, so a lookup doesn't depend on order. `dict(tc, priority=...)` makes a copy of each test case with one extra field.

**The gate and the join fit together.** `priority_of[tc["id"]]` would raise a `KeyError` if a test case had no priority. It can't happen: gate 2's rule P3 already guarantees exactly one each, and the gate runs first.

### 7. When the handoff format changes

Formats grow. On Tuesday, new agents join the chain, and some want extra fields. Changes fall into two groups:

- **Safe (additive):** adding a field. Readers that don't know it ignore it. `2-final.json` added `priority` to every test case, and nothing earlier broke.
- **Breaking:** renaming, removing, or changing a field's type. Every reader of that field breaks, often **quietly**.

Work one through. Suppose someone renames `ac_ids` to `acs` in the designer's output. `check_reply.py` reads `tc.get("ac_ids", [])`, so it now finds **no** covered ACs. R4 then reports every AC without an open question: "R4: AC1 has no test case and no open question", and so on. The story fails, but the message points at the designer's **coverage**, not at the rename. You'd investigate the wrong problem.

Three habits keep changes safe: **prefer adding to renaming**; keep **IDs stable** (`TC-205-03` is `TC-205-03` at every step); and **re-run the chain offline** after any format change.

**An illustrative scenario** (invented for this course): a team's pipeline joined test results to test cases by list position. It worked for months, because the runner reported tests in file order. Then the runner was upgraded to run tests in parallel and report them in finish order. Every dashboard stayed green, but failures were shown against the wrong test names. Nothing crashed, so it took a week to notice.

### 8. Structured output features in AI APIs

AI providers know that handoffs need structure. Claude's API and others can **constrain** a reply to a JSON schema you supply, so required fields and allowed values follow the schema. That makes "not JSON" problems much rarer.

It does **not** replace your gates. A schema can say "every test case has an `ac_ids` list". It can't say "every AC ID must be one of **this story's** ACs" (R2) or "every test case gets exactly one priority" (P3). Those rules compare one output with another step's data, and only your gates can check them.

### 9. Four handoff experiments, run for real

Sections 4 to 8 made four claims: the handoff is much smaller, a position join fails silently, a rename gives a misleading message, and a schema can't replace the gates. This lesson-only script tests all four on your saved replies, without changing a single file. Run it after Topic 2, when `stories/US-315.json` exists, and install `jsonschema` once if you don't have it (`pip install jsonschema`):

```python
# handoff_extra.py - four experiments on the handoff between the two agents (offline mode)
import json
import os

import jsonschema

from agents import DESIGNER, PRIORITISER, designer_input
from ai import call_ai, read_json
from chain import check_priorities
from check_reply import check_reply

os.environ["AI_OFFLINE"] = "1"          # saved replies only: the same result every time


def load_story(sid):
    with open(f"stories/{sid}.json", encoding="utf-8") as f:
        return json.load(f)


def design_reply(sid):
    return call_ai("designer", DESIGNER, designer_input(load_story(sid)), sid)


# 1. How much smaller is the handoff?
print("1. Handoff size (characters of JSON text)")
for sid in ["US-205", "US-312", "US-313", "US-315"]:
    cases = read_json(design_reply(sid))["test_cases"]
    full = len(json.dumps(cases, indent=2))
    small = len(json.dumps([{k: tc[k] for k in ("id", "title", "type")} for tc in cases], indent=2))
    print(f"   {sid}: all fields {full:5}, handoff {small:4} ({100 - 100 * small // full}% smaller)")

# 2. A prioritiser that answers in reverse order: join by position, then by ID
print("2. US-205 priorities returned in reverse order")
cases = read_json(design_reply("US-205"))["test_cases"]
reply = call_ai("prioritiser", PRIORITISER, "", "US-205")
priorities = list(reversed(read_json(reply)["priorities"]))
print(f"   gate 2 says: {check_priorities(cases, priorities) or 'no problems'}")
priority_of = {p["tc_id"]: p["priority"] for p in priorities}
for tc, p in zip(cases, priorities):
    by_position, by_id = p["priority"], priority_of[tc["id"]]
    mark = "" if by_position == by_id else "  <- wrong"
    print(f"   {tc['id']} ({tc['type']:8}) position: {by_position:6} id: {by_id}{mark}")

# 3. Someone renames ac_ids to acs in the designer's output
print("3. ac_ids renamed to acs in US-205's design")
renamed = design_reply("US-205").replace('"ac_ids"', '"acs"')
for problem in check_reply(load_story("US-205"), renamed):
    print(f"   {problem}")

# 4. A JSON schema checks the shape, not the rules that compare two steps
DESIGN_SCHEMA = {
    "type": "object",
    "required": ["story_id", "status", "test_cases", "open_questions"],
    "properties": {
        "status": {"enum": ["ok", "needs_clarification"]},
        "test_cases": {"type": "array", "items": {
            "type": "object",
            "required": ["id", "title", "ac_ids", "type", "steps", "expected_result"],
            "properties": {"ac_ids": {"type": "array", "items": {"type": "string"}}}}},
        "open_questions": {"type": "array", "items": {"type": "string"}},
    },
}
print("4. A schema versus gate 1, on a design that covers an invented AC9")
invented = design_reply("US-205").replace('"ac_ids": ["AC3"]', '"ac_ids": ["AC9"]')
try:
    jsonschema.validate(read_json(invented), DESIGN_SCHEMA)
    print("   schema: valid")
except jsonschema.ValidationError as err:
    print(f"   schema: {err.message}")
print(f"   gate 1: {check_reply(load_story('US-205'), invented)}")
print("   ...and on a design whose status is 'maybe'")
maybe = design_reply("US-205").replace('"status": "ok"', '"status": "maybe"')
try:
    jsonschema.validate(read_json(maybe), DESIGN_SCHEMA)
    print("   schema: valid")
except jsonschema.ValidationError as err:
    print(f"   schema: {err.message}")
print(f"   gate 1: {check_reply(load_story('US-205'), maybe) or 'no problems'}")
```

The script sets offline mode itself, so `python handoff_extra.py` always prints:

```text
1. Handoff size (characters of JSON text)
   US-205: all fields  1155, handoff  376 (68% smaller)
   US-312: all fields   541, handoff  191 (65% smaller)
   US-313: all fields   662, handoff  213 (68% smaller)
   US-315: all fields   652, handoff  182 (73% smaller)
2. US-205 priorities returned in reverse order
   gate 2 says: no problems
   TC-205-01 (boundary) position: medium id: high  <- wrong
   TC-205-02 (positive) position: high   id: medium  <- wrong
   TC-205-03 (boundary) position: medium id: high  <- wrong
   TC-205-04 (negative) position: high   id: medium  <- wrong
3. ac_ids renamed to acs in US-205's design
   R4: AC1 has no test case and no open question
   R4: AC2 has no test case and no open question
   R4: AC3 has no test case and no open question
4. A schema versus gate 1, on a design that covers an invented AC9
   schema: valid
   gate 1: ['R2: AC9 is not in the story (invented)', 'R4: AC3 has no test case and no open question']
   ...and on a design whose status is 'maybe'
   schema: 'maybe' is not one of ['ok', 'needs_clarification']
   gate 1: no problems
```

Sections 10 to 13 read the four parts.

### 10. Part 1: what "pass only what's needed" saves

The handoff is **65–73% smaller** than the full test cases, for every story. For US-205 it's 376 characters instead of 1,155. Steps and expected results are most of a test case's text, and the prioritiser doesn't need either: `prioritiser.md` defines priorities by **type** of test (money, boundary, main path, cosmetic), which the `type` field and the title already give.

Is that a lot? Lesson 01's trace showed the prioritiser's instructions are 643 characters, so for US-205 the call shrinks from about 1,800 characters to about 1,000. Across a 30-story sprint the saving is real, but the bigger gain is **focus**: an agent that never sees `"Total is $45.00"` can't be tempted to judge whether the arithmetic is right, which isn't its job.

When might the next agent need more? On Tuesday, a script-writing agent needs the steps and expected results, because it turns them into code. The rule isn't "always three fields"; it's "**ask what this agent needs, and pass exactly that**". Write the answer down as the handoff contract (Section 14).

### 11. Part 2: the reversed answer

This is Section 6's table, produced by code instead of by hand. The saved US-205 priorities were reversed, then joined both ways:

- **Gate 2 says "no problems".** It checks that every test case has exactly one allowed priority, and the reversed answer has that.
- **Joined by position, all four rows are wrong.** The two boundaries (`TC-205-01`, `TC-205-03`) get `medium` and the main path and the unknown-code test get `high`: exactly backwards from `prioritiser.md`'s definitions.
- **Joined by ID, all four are right**, whatever the order.

Why does this matter more than it looks? Priorities decide what runs first when time is short. A position join here would push both money boundaries to the back of the queue, with no error anywhere, and every report would look normal. The only defence is the join itself. Lesson 07 turns this experiment into a pipeline test.

### 12. Part 3: the rename and its misleading message

Renaming `ac_ids` to `acs` in the designer's reply gives three R4 problems: AC1, AC2 and AC3 "have no test case and no open question". AC4 is missing from the list only because it still has its open question.

Read the messages as a maintainer would. They say the designer **forgot to cover** three criteria. The real cause is that `check_reply` reads `tc.get("ac_ids", [])`, finds no such field and quietly uses an empty list. The test cases still cover the ACs; the gate just can't see them. You'd open the instructions to fix the coverage, find nothing wrong, and lose an hour.

Two lessons follow:

1. **A missing field should be its own problem.** `check_reply` checks the four top-level fields (`Missing field: ...`) but not the fields inside each test case. A per-test-case check ("TC-205-01 has no `ac_ids`") would have named the real cause. That's exactly what a schema does well (Section 13).
2. **Silent defaults hide renames.** `.get("ac_ids", [])` is convenient, but it turns "the field isn't there" into "the field is empty". Where a field is required, read it in a way that fails loudly.

### 13. Part 4: what a schema catches, and what only a gate can

`DESIGN_SCHEMA` is a **JSON Schema**: a description of a JSON document's shape, which the `jsonschema` package can check. It's the same kind of description an AI API's structured-output feature uses (Section 8). The two test cases show the division of labour:

| The reply | Schema | Gate 1 |
|---|---|---|
| Covers invented AC9 | **valid**: `"AC9"` is a string in a list of strings | **R2 and R4**: AC9 isn't in the story, AC3 isn't covered |
| `"status": "maybe"` | **rejected**: not one of `ok`, `needs_clarification` | **no problems** |

The first row is Section 8's point: only a gate can compare the reply with **this story**. The second row is the surprise. `check_reply` checks that `status` exists, never what it says. And the route in `run_chain` only asks `== "needs_clarification"`, so a reply with `"status": "maybe"` goes on to the prioritiser. Checked with the same in-memory change, `run_chain` returned `('DONE', '4 test cases prioritised')` for it.

That's harmless here (US-205's test cases are fine) but it's a real gap: an agent that started answering `"status": "unsure"` would have every unsure story treated as `ok`. **Schemas and gates aren't rivals.** A schema checks shape (required fields, types, allowed values) cheaply and completely; a gate checks rules that need the story or another step's output. A careful pipeline uses both: schema first, then the rules.

### 14. Writing the handoff contract down

Every handoff in your chain has a contract, whether or not anyone wrote it. Write it as a small table next to the code, so a change has to change the table too:

| Handoff | From → to | Fields | Rules |
|---|---|---|---|
| Design | designer → gate 1 → `1-design.json` | `story_id`, `status`, `test_cases[]` (`id`, `title`, `ac_ids`, `type`, `steps`, `expected_result`), `open_questions[]` | R1–R5; `status` is `ok` or `needs_clarification` |
| Prioritiser input | `run_chain` → prioritiser | `id`, `title`, `type` per test case | Only test cases that passed gate 1 |
| Priorities | prioritiser → gate 2 | `priorities[]` (`tc_id`, `priority`, `reason`) | P1–P3 |
| Final | join → `2-final.json` | the design's test case fields + `priority` | Joined on `id`; same IDs, same order as the design |

Notice what the table makes visible: `reason` is in the prioritiser's answer but **not** in `2-final.json`. The join keeps only `priority`. Is that what the team wants? Thursday's report might want the reasons. A written contract turns that from an accident into a decision.

### 15. Common mistakes and how to spot them

- **Passing raw reply text.** Symptom: chatter in the next agent's prompt. Fix: `read_json`, then pass fields.
- **Joining on position.** Symptom: plausible priorities on the wrong test cases. Fix: a dictionary keyed by ID.
- **Renaming a field in one place only.** Symptom: misleading rule failures (R4 for every AC). Fix: one name per field across the whole chain.
- **Saving before the gate.** Symptom: a broken output on disk that someone later trusts. Fix: save only after checks pass.
- **Old files in `runs/`.** Symptom: a trail that mixes two runs. Fix: delete `runs/` before a fresh run.
- **Defaults on required fields.** Symptom: messages about missing coverage after a rename (Section 12). Fix: a missing required field is its own problem; check it with a schema.
- **Trusting a field nobody checks.** Symptom: `"status": "maybe"` treated as `ok`. Fix: check allowed values, not just that the field exists.

## Practice Exercises

All exercises use your `01-building-agent-chains` folder in offline mode (`$env:AI_OFFLINE = "1"`). Back up any file you change and restore it afterwards.

**Exercise 1: Read the trail (easy).** Open `runs/US-205/1-design.json` and `runs/US-205/2-final.json`. Which field did the join add? Which three fields went to the prioritiser, and which three stayed behind?

**Exercise 2: Reverse the answer (easy).** Reverse the order of the four lines in `saved_replies/prioritiser/US-205.txt` (fix the commas so it's still valid JSON). Run `python chain.py`. Is `runs/US-205/2-final.json` the same as before? Why?

**Exercise 3: Join by position on paper (medium, ✍️).** Write the position-based join in one line using `zip(design["test_cases"], priorities)`. Use Section 6's reversed answer to show, row by row, what it would produce. Which of the chain's checks would notice?

**Exercise 4: A breaking change (medium).** In `saved_replies/designer/US-312.txt`, rename both `"ac_ids"` to `"acs"`. Predict the US-312 line, then run the chain. Does the message point at the real cause?

**Exercise 5: Design a handoff (harder, ✍️).** On Tuesday a new agent will write test data for each test case. Which fields of a test case would it need? Which should it **not** get, and why? Write the handoff as a list comprehension like Section 4's.

**Exercise 6: A field the prioritiser could use (easy, ✍️).** Look at US-205's test cases in `saved_replies/designer/US-205.txt`. Is there any field besides `id`, `title` and `type` that would help a person check a priority? Would it help the agent? Write one sentence for each.

**Exercise 7: Close the `status` gap (medium).** Write a lesson-only function `check_status(design)` in a new file `status_check_extra.py` that returns a problem when `status` isn't `ok` or `needs_clarification`. Test it on the saved US-205 reply and on the `"maybe"` version from `handoff_extra.py`. Where in `run_chain` would you call it?

**Exercise 8: A schema for the priorities (medium).** In a copy of `handoff_extra.py`, add `PRIORITIES_SCHEMA`: an object with a required `priorities` array whose items require `tc_id` and `priority`, with `priority` one of `high`, `medium`, `low`. Validate the saved US-205 answer, an answer with `"urgent"`, and an answer that skips TC-205-02. Which of the three does the schema catch, and which still needs gate 2?

**Exercise 9: Keep the reasons (harder).** Change your join so `2-final.json` keeps each test case's `reason` as well as its `priority`. Is that an additive or a breaking change for anyone who reads `2-final.json`? Update the contract table in Section 14 to match.

## Knowledge Check

1. Why do agents hand over JSON rather than prose?
2. What does `read_json()` do with "Sure! Here you go: {...}"?
3. Give two reasons to pass only three fields to the prioritiser.
4. Why does the chain save outputs only after a gate passes?
5. Why can't a position-based join be caught by gate 2?
6. Is adding a field to a handoff safe? Is renaming one?
7. A provider can force replies to match a JSON schema. Why do you still need gates?
8. In the experiment, how much smaller is the handoff than the full test cases, and why doesn't the prioritiser need the rest?
9. The prioritiser's answer was reversed. What did gate 2 say, and what did the position join do?
10. After renaming `ac_ids` to `acs`, why do the R4 messages point to the wrong cause?
11. Give one thing a JSON Schema caught that gate 1 didn't, and one thing gate 1 caught that the schema didn't.
12. Why write a handoff contract down?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Named fields can be read, counted and checked by code; prose breaks whenever the model words things differently.
2. It keeps the part from the first `{` to the last `}` and reads it as JSON; the sentence in front is ignored.
3. Any two of: cheaper, faster, less room for confusion, less data sent where it isn't needed.
4. So the trail only ever holds checked data that's safe to trust and debug from.
5. Every ID still has exactly one priority; the priorities are just attached to the wrong test cases. Gate 2 checks shape, not the pairing.
6. Adding is safe (readers ignore unknown fields). Renaming breaks every reader of that field, often quietly.
7. A schema checks shape. Rules that compare outputs with another step's data (R2's "an AC from **this** story", P3's "one priority per test case") need your gates.
8. About 65–73% smaller (376 instead of 1,155 characters for US-205). Priorities are defined by the kind of test, which the title and type already give; steps and expected results aren't needed.
9. "No problems", because every test case still had one allowed priority. The position join gave all four test cases the wrong priority, both boundaries included.
10. `check_reply` reads `tc.get("ac_ids", [])`, so a missing field looks like an empty list. The ACs are covered, but the gate can't see them and reports missing coverage.
11. The schema rejected `"status": "maybe"`, which gate 1 accepted. Gate 1 caught the invented AC9, which the schema accepted because it's still a string in a list.
12. So every field and rule is a decision, visible to everyone, and a change to the handoff has to change the contract too (for example, whether `reason` reaches `2-final.json`).

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Handoff** | The structured data one step gives the next |
| **Structured output** | Data with named fields in an agreed format, such as JSON |
| **Trail** | The saved outputs of every step (`runs/<story>/`), used to debug |
| **Join on IDs** | Combining two outputs by matching IDs, never by position |
| **Additive change** | Adding a field to a format: safe for existing readers |
| **Breaking change** | Renaming, removing or retyping a field: breaks its readers |
| **JSON Schema** | A description of a JSON document's shape (required fields, types, allowed values) that code can check |
| **Handoff contract** | The written list of fields and rules for one handoff |
| **Silent default** | A default such as `.get("ac_ids", [])` that turns a missing field into an empty one |

## Summary

- Agents hand over **structured output** (JSON), because code can read, count and check named fields.
- Four habits: **extract** the JSON (`read_json`), **pass only what's needed** (the three-field handoff), **save** every checked output (`runs/`), and **join on IDs** (`priority_of`).
- A position-based join fails **silently**; the ID join, guarded by gate 2's P3, can't.
- **Add** fields freely; **renaming** breaks readers quietly.
- Structured-output features reduce "not JSON" problems but **don't replace** your gates.
- Run the experiments: the handoff is **two-thirds smaller**, a reversed answer passes gate 2 and breaks a position join, and a rename gives a **misleading** message.
- Use a **schema for shape** and **gates for rules**; write each handoff's contract down.

## Additional Resources

- [Python dictionaries](https://docs.python.org/3/tutorial/datastructures.html#dictionaries): how `priority_of` looks up a value by key.
- [Claude docs: structured outputs](https://docs.claude.com/en/docs/build-with-claude/structured-outputs): constraining replies to a JSON schema.
