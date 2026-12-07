# Week 09 · Lecture 01: Building Agent Chains

**Topics:**

1. [Sequential Agent Chains](#topic-1)
2. [Requirement/Data Ingestion](#topic-2)
3. [Passing Structured Output Between Agents](#topic-3)
4. [Conditional Agent Chains](#topic-4)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. **Finish `00-setup.md` first.** `claude -p "Reply with the word READY and nothing else"` must print `READY`.
> 2. Copy the whole **`starter/01-building-agent-chains`** folder into your `week09` folder, **keeping its name**. It already contains everything this lecture needs, including the finished Week 8 agent.
> 3. Open the folder in VS Code and open a terminal (*Terminal → New Terminal*). Keep Claude open in your browser too, as a backup.

---

## Today in One Picture

This week you build one pipeline, a piece at a time. Today is the first piece:

```text
 ★ L01–02            L03–04                    L05–06              L07–08
 ┌───────────┐      ┌─────────────────────┐   ┌──────────────┐   ┌──────────────────┐
 │ CHAIN     │ ───► │ requirements → test │──►│ API testing  │──►│ CI/CD pipeline   │
 │ agents +  │      │ cases → Playwright  │   │ agent        │   │ + report agent   │
 │ gates     │      │ tests               │   │              │   │                  │
 └───────────┘      └─────────────────────┘   └──────────────┘   └──────────────────┘
 ★ you are here
```

Today's chain: two AI agents, with a **gate** (a check written in code) after each one.

```text
story ──► TestCaseDesigner ──► gate 1 ──► TestPrioritiser ──► gate 2 ──► DONE
           (agent 1)        check_reply     (agent 2)     check_priorities
                              (Week 8)                       (today)
```

**Files you change today: 2.** `chain.py` has four small **YOUR PART** blocks (one per topic) and `ingest.py` has one. Everything else is ready-made: read it, don't change it.

---

## How to Use This Handout

**Every step tells you where to do it:**

| Label | Where | What you do |
|---|---|---|
| 🤖 **Claude** | Claude in your browser | Open a **new chat**, paste the prompt file, and save the whole reply |
| 📝 **Editor** | VS Code (or any editor) | Read or edit a file in your lecture folder |
| 💻 **Terminal** | Terminal, inside the `01-building-agent-chains` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Every topic has the same shape:**

| Part | What happens |
|---|---|
| 💡 **The idea** | The concept, in QA terms. No code yet |
| 🧠 **What's AI about this?** | Why an AI agent needs this, when a normal program wouldn't |
| ✏️ **Your part** | You write the few lines a tester decides: a rule, a check, a route |
| ▶️ **Run it** | You run the chain with **real AI agents** (Claude Code) |
| ✅ **Check it** | What to look for in the output |

> **Real answers differ.** The agents answer for real, so your wording, test case titles and sometimes the number of test cases will differ from this handout. That's normal, and it's one of today's lessons. **✅ Check it** tells you what must match. To see *exactly* the handout's output, or for the "break it on purpose" exercises, switch on **offline mode** (Topic 1, Step 2).

### Your Lecture Folder

```text
01-building-agent-chains/
├── chain.py            ✏️ YOUR PART ×4   the chain (Topics 1, 3, 4)
├── ingest.py           ✏️ YOUR PART ×1   CSV export -> story files (Topic 2)
│
├── ai.py               (ready-made)  call_ai(): where each agent's answer comes from
├── agents.py           (ready-made)  both agents' instructions, designer_input(), save()
├── prioritiser.md      (ready-made)  TestPrioritiser's instructions (P1–P3)
├── check_reply.py      (Week 8)      gate 1 (R1–R5)
├── instructions_v1.1.md, examples.txt, input_template.txt   (Week 8)  the designer
├── stories/            (Week 8)      US-205, 311, 312, 313 (Topic 2 adds US-315)
├── inbox/stories.csv   (ready-made)  the tracker export (Topic 2)
├── saved_replies/      (ready-made)  ready-made answers for offline mode
│
├── replies/            (created)     every real answer, e.g. replies/designer/US-205.txt
├── runs/               (created)     each story's checked outputs
└── prompts/            (created)     prompts waiting to be pasted (copy-paste mode only)
```

---

## Learning Objectives

By the end of this lecture you will be able to:

- Explain **why** an AI agent's answer must be checked by code before anything uses it.
- Explain the **five ways** `call_ai()` gets an agent's answer.
- **Write** a gate's rules, ingestion rules and a route: the tester's part of an agent chain.
- **Pass** only the fields the next agent needs, and **join** two agents' outputs on IDs.
- **Read** a chain's output and say where each story stopped, why, and who acts next.

---

<a id="topic-1"></a>

# Topic 1: Sequential Agent Chains

## 💡 The Idea

A **sequential agent chain** is a fixed series of steps where each step's output is the next step's input, always in the same order. Between the agent steps sits a **gate**: a check, written in code, that confirms the output is usable before it's passed on. If the gate finds a problem, the story **stops there**.

You already know this pattern from QA: a build doesn't go to the test environment until the unit tests pass. A gate is the same idea between two AI agents.

## 🧠 What's AI About This?

An AI agent is a **large language model (LLM)** following instructions. An LLM writes the answer that *sounds* most likely. Usually that's right, but:

- It can be **confidently wrong**. It can invent an acceptance criterion that isn't in the story (an AI **hallucination**), and sound just as sure as when it's right.
- It's **non-deterministic**: ask it the same question twice and you can get two different answers.

A normal function returns the same correct answer every time, so you test it once. An agent's answer must be **checked every time**, and in a chain nobody reads every answer by hand. So code checks everything code *can* check: the shape of the answer, and facts it can compare with the source. That's a gate.

## Step 1 (📝 Editor): Where Does an Agent's Answer Come From?

Open the ready-made `ai.py`. Every agent this week gets its answer through `call_ai(agent, instructions, user_input, case_id)`:

```python
    if os.environ.get("AI_OFFLINE"):                     # 1. offline mode: a saved reply
        return read_file(f"saved_replies/{agent}/{case_id}.txt")

    reply_path = f"replies/{agent}/{case_id}.txt"
    if os.path.exists(reply_path):                        # 2. a reply already saved
        return read_file(reply_path)

    if os.environ.get("AI_CLAUDE_CODE"):                  # 3. ask Claude Code
        reply = call_claude_code(instructions, user_input)
    elif os.environ.get("ANTHROPIC_API_KEY"):             # 4. API mode (end of the week)
        reply = call_claude_api(instructions, user_input)
    else:                                                 # 5. save the prompt for you to paste
        write_file(f"prompts/{agent}/{case_id}.txt", instructions + "\n\n" + user_input)
        return None

    write_file(reply_path, reply)                         # keep the reply for next time
    return reply
```

**What to notice:**

- **Case 3 is the main one this week.** `call_claude_code` runs `claude -p` (Claude Code's "print" mode): the agent's **instructions** go in as its system prompt, **this story** as its input, with no tools and the Sonnet model. It uses your own Claude login, never an API key.
- **Case 2:** every reply is saved as `replies/<agent>/<story>.txt`, so running the chain again is **instant** and uses none of your Claude usage. To ask Claude again, delete that reply file.
- **Case 1, offline mode:** the ready-made answers in `saved_replies/`. Same answer every time, so it's for comparing with the handout and for "break it on purpose".
- **Case 5, the backup:** with no Claude Code, the prompt is saved as `prompts/<agent>/<story>.txt` for you to paste into Claude (like Week 8). `None` means "no reply yet", and the story shows **WAITING**.
- **Case 4** uses an API key. You'll see it at the end of the week.

Then open `chain.py`. Read `run_chain()` from top to bottom: it **is** the picture at the start of this handout. Agent 1, gate 1, agent 2, gate 2. Find the line `json.dumps(handoff, ...)`: that's where one agent's output becomes the next agent's input.

## Step 2 (💻 Terminal): Run the Chain with Real Agents

1. 💻 Turn on **Claude Code mode** for this terminal, then run the chain:

   | Mode | PowerShell (Windows) | Git Bash / macOS / Linux |
   |---|---|---|
   | Claude Code **on** | `$env:AI_CLAUDE_CODE = "1"` | `export AI_CLAUDE_CODE=1` |
   | Claude Code **off** | `Remove-Item Env:AI_CLAUDE_CODE` | `unset AI_CLAUDE_CODE` |
   | Offline **on** | `$env:AI_OFFLINE = "1"` | `export AI_OFFLINE=1` |
   | Offline **off** | `Remove-Item Env:AI_OFFLINE` | `unset AI_OFFLINE` |

   ```bash
   python chain.py
   ```

   Each story takes about 15–30 seconds: Claude answers as the designer, then as the prioritiser. Watch the `replies` folder fill up.
2. 💻 Run `python chain.py` again. It's **instant**: every reply is reused from `replies/`.

> **No Claude Code? Use copy-paste.** With both modes off, `python chain.py` saves each prompt and shows `WAITING | paste prompts/designer/US-205.txt into Claude`. 📝 Open that file, copy everything, 🤖 paste it into a **new** Claude chat, and 📝 save Claude's **whole** reply as `replies/designer/US-205.txt`. Run the chain again: US-205 now waits for the prioritiser, so do the same with its prompt.

**What to look for:** every story says **DONE**, even though gate 2 is still empty. Look at US-311: `DONE | 0 test cases prioritised`. Keep that in mind; Topic 4 fixes it.

## Step 3 (✍️ Paper): Read the Second Agent's Instructions

Open `prioritiser.md`. It has the same shape as your Week 8 instructions: role, rules with IDs, locked output format.

```text
- [P1] Use only the test case ids you are given. Do not invent new ones.
- [P2] Use only these priorities: high, medium, low.
  high = money, security or a boundary; medium = a main path; low = cosmetic or rare.
- [P3] Give every test case exactly one priority. Do not skip any.
```

✍️ **Predict:** give a priority to each of US-205's test cases: SAVE10 on exactly $50.00 (boundary), SAVE10 on $100.00 (positive), SAVE10 on $49.99 (boundary), and an unknown coupon code (negative).

✍️ **Then decide:** which of P1, P2 and P3 can **code** check, and which needs a **person**? (Is "high" right for a test case? Is a priority one of three words?)

## Step 4 (✏️ Your Part): Write Gate 2

Find **YOUR PART (Topic 1)** in `check_priorities()`. `got` is already the list of test case IDs the prioritiser answered about.

**Rule P3** (every test case has exactly one priority). Type it in under the P3 comment:

```python
    for tc in test_cases:
        if got.count(tc["id"]) != 1:
            problems.append(f"P3: {tc['id']} has {got.count(tc['id'])} priorities")
```

`got.count(...) != 1` catches a test case that was skipped (count 0) **and** one with two priorities (count 2).

**Rule P2** (every priority is `high`, `medium` or `low`). **Write this one yourself**, under the P2 comment. Loop over `priorities`; each one is a dictionary like `{"tc_id": "TC-205-01", "priority": "high", ...}`.

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: `if p.get("priority") not in ["high", "medium", "low"]:`

```python
    for p in priorities:
        if p.get("priority") not in ["high", "medium", "low"]:
            problems.append(f"P2: {p.get('tc_id')} has priority {p.get('priority')!r}")
```

`!r` prints the value in quotes, so an odd value is easy to spot.

</details>

## Step 5 (💻 Terminal): ✅ Check It — Prove Your Gate Works

A gate you've never seen stop anything is a gate you haven't tested.

1. 💻 Run `python chain.py` (Claude Code mode). Good answers still pass: the same states as Step 2.
2. 💻 Now **break it on purpose** in **offline mode**. 📝 Back up `saved_replies/prioritiser/US-313.txt`, then change `"priority": "low"` to `"priority": "urgent"`. Run `python chain.py`.
3. 📝 Restore the backup. Turn offline mode **off** again.

**✅ What must match:**

```text
US-313 | FAILED | prioritise: P2: TC-313-02 has priority 'urgent'
```

(Without your gate, US-313 would say **DONE**, and `runs/US-313/2-final.json` would hold a priority of `urgent` that nobody noticed.)

**Step 3 answer key:**

| Test case | Priority | Why (from `prioritiser.md`) |
|---|---|---|
| SAVE10 on exactly $50.00 | high | A boundary, and money is involved |
| SAVE10 on $100.00 | medium | The main path |
| SAVE10 on $49.99 | high | A boundary, and money is involved |
| Unknown coupon code | medium | An error path (you could argue *low* or *high*) |

Code can check **P1, P2 and P3**: they're about shape. Whether a priority is *right* is judgement: a person reads the `reason`. **Compare with Claude's real answer** in `replies/prioritiser/US-205.txt`: look up each `tc_id` in `replies/designer/US-205.txt`, and always match by **ID**, never by position.

## Your Turn

1. **(In class)** Open `replies/designer/US-205.txt` (Claude's real answer). Find the open question about AC4. Then open `replies/prioritiser/US-205.txt`. Does it mention AC4? Why not?
2. **(In class)** Ask the class: did everyone's designer give US-205 the same number of test cases? The same titles? What does that tell you about checking an agent's answer against **exact** expected text?
3. **(After class)** Add rule **P1** to `check_priorities`: any `tc_id` in the answer that isn't one of the test cases is a problem, e.g. `P1: TC-312-09 is not one of the test cases`.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `RuntimeError: Claude Code not found` | Claude Code isn't installed, or this terminal was opened before installing | Open a **new** terminal; see `00-setup.md`, Step 2 |
| `RuntimeError: Claude Code failed: ...` (not logged in) | You haven't signed in yet | Run `claude`, sign in with your Claude subscription, type `/exit` |
| A usage limit message | Your subscription's limit for now is used up | Use offline mode or copy-paste until it resets |
| Every story says WAITING | Claude Code mode is off | Turn it on (Step 2 table) |
| Claude's new answer isn't used | Offline mode is on, or an old reply is still in `replies/` | Turn offline mode off; delete the old reply file |
| `ModuleNotFoundError: No module named 'check_reply'` | The terminal isn't inside the lecture folder | `cd` into `01-building-agent-chains` |

---

<a id="topic-2"></a>

# Topic 2: Requirement/Data Ingestion

## 💡 The Idea

**Ingestion** is the first step of a pipeline: it reads raw input, turns it into one agreed format, and **rejects** anything it can't safely convert. In real work, stories arrive as an **export** from a tracker such as Jira, often a **CSV** file. Ingestion tidies small safe things (`us-312 ` becomes `US-312`), checks the rules the rest of the chain depends on, and **rejects bad rows with a reason**. It never guesses a missing value.

As a tester you know this as **input validation**: tidy what's safe, reject what's broken, and say why.

## 🧠 What's AI About This?

**Garbage in, confident garbage out.** An LLM almost never says "your input is broken". Give it a story with no acceptance criteria, or `max_cases` of `five`, and it will still produce something that *looks* like test cases, by guessing.

So the cheap, exact checks happen in **code, before any AI call**. That's also cheaper: every Claude call costs time and usage, and a rejected row costs none.

But ingestion checks **shape**, not **meaning**. Whether "Search results should appear fast" is testable is a judgement, and judging requirements is the designer agent's job.

## Step 1 (✍️ Paper): Decide Each Row by Hand

Open `inbox/stories.csv`. Apply the **three ingestion rules** to each row (a cell over several lines is still **one** row):

1. **ID:** after removing spaces and uppercasing, `story_id` looks like `US-` plus three digits.
2. **At least one acceptance criterion.**
3. **`max_cases` is a whole number.**

| Story | Accept or reject? | Reason |
|---|---|---|
| US-205 | | |
| US-311 | | |
| `us-312 ` | | |
| US-313 | | |
| US-315 | | |
| US-316 | | |
| US-317 | | |
| `US 318` | | |

## Step 2 (✏️ Your Part): Write the Three Rules

Open `ingest.py`. Everything is ready-made except `problem_with(sid, acs, max_cases)`: it returns **why** a row must be rejected, or `None` if the row is fine. Right now it rejects every row.

By the time it's called, the row has already been tidied:

- `sid` is the ID, spaces removed and uppercased (`"US-312"`, `"US 318"`)
- `acs` is a list of the acceptance criteria, one per line (empty list if none)
- `max_cases` is the text from the cell (`"5"`, `"five"`)

Replace the `return "no rules yet..."` line with the three rules. **Rule 1** is given:

```python
    if not (len(sid) == 6 and sid.startswith("US-") and sid[3:].isdigit()):
        return "story_id is not like US-123"
```

**Write rules 2 and 3 yourself**, then end with `return None` (the row is fine).

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: an empty list counts as "false" (`if not acs:`), and text has `.isdigit()`.

```python
    if not (len(sid) == 6 and sid.startswith("US-") and sid[3:].isdigit()):
        return "story_id is not like US-123"
    if not acs:
        return "no acceptance criteria"
    if not max_cases.isdigit():
        return "max_cases is not a whole number"
    return None
```

The **first** rule that fails gives the reason. Only a row that passes all three is saved.

</details>

## Step 3 (💻 Terminal): Ingest, Then Run the Chain

```bash
python ingest.py
python chain.py
```

In Claude Code mode, only the **new** story, US-315, is sent to Claude: the others reuse their saved replies.

## ✅ Check It

**`python ingest.py` is plain code, not AI, so its output must match exactly:**

```text
US-205 | saved | stories/US-205.json
US-311 | saved | stories/US-311.json
US-312 | saved | stories/US-312.json
US-313 | saved | stories/US-313.json
US-315 | saved | stories/US-315.json
US-316 | REJECTED | no acceptance criteria
US-317 | REJECTED | max_cases is not a whole number
US 318 | REJECTED | story_id is not like US-123
```

**`python chain.py`** now has a fifth line for US-315, ending **DONE** (your number of test cases may differ).

US-311 is **accepted**: it has the right shape. Judging "fast" is the designer's job, and Topic 4 shows what it does with it.

## Your Turn

1. **(In class)** Open `stories/US-315.json`. Where did `AC1` and `AC2` come from? What would happen to their IDs if the product owner reordered the criteria in the tracker?
2. **(After class)** Add a row to `inbox/stories.csv` for *US-319 Wishlist: shoppers can add up to 50 items; adding a 51st shows "Wishlist is full"; max 3 tests*, with the two ACs on separate lines inside one quoted cell. Run `python ingest.py`. Was it accepted?
3. **(After class)** Add a fourth rule: reject a row whose `title` is empty. What else must change so `problem_with` can see the title?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| Every row says `no rules yet` | The starter line is still there | Replace it with your rules (Step 2) |
| Every row is REJECTED for the same rule | A `not` is missing or doubled | Read the rule aloud: "if the ID is **not** like US-123, reject" |
| US-205 is split into four rows | You edited the CSV and removed the quotes around the AC cell | A cell with line breaks must be wrapped in `"..."` |

---

<a id="topic-3"></a>

# Topic 3: Passing Structured Output Between Agents

## 💡 The Idea

A **handoff** is the data one step gives to the next. **Structured output** means named fields in an agreed format (JSON), not free text. A good handoff:

1. contains **only what the next agent needs**,
2. is **saved**, so you can see what was passed (`runs/<story>/<step>.json`),
3. is **joined on IDs**: two agents' outputs are matched by test case ID, never by position in a list.

As a tester you know why: when a test fails at the end of a long flow, you want the log from every step, so you can find the **first** step that went wrong.

## 🧠 What's AI About This?

- **An LLM reads everything you give it.** Extra fields cost usage and time, and can pull its attention: given the steps, it may prioritise on wording in the steps instead of the test type. Give it what it needs, nothing more.
- **An LLM doesn't promise order.** It may list the priorities in a different order from the test cases, or in a different order each run. So never match "first with first".
- **JSON, not prose.** Free text is worded differently every run. A field like `"priority": "high"` can be read by code every time.

## Step 1 (✍️ Paper): Why Position Is Dangerous

Suppose the prioritiser returns US-205's priorities in **reverse** order: TC-205-04 medium, TC-205-03 high, TC-205-02 medium, TC-205-01 high. Gate 2 still passes (every ID has one priority). If you match by **position** (first priority with first test case), which priority does TC-205-02 get? And TC-205-04?

## Step 2 (✏️ Your Part): Choose the Handoff

At the top of `chain.py`, find **YOUR PART (Topic 3)**:

```python
HANDOFF_FIELDS = ["id", "title", "ac_ids", "type", "steps", "expected_result"]
```

Right now the prioritiser gets **all six** fields of every test case. Open `prioritiser.md` again: what does it need to give a priority?

✏️ Change the list to **only** the fields it needs.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
HANDOFF_FIELDS = ["id", "title", "type"]
```

`id` so it can answer per test case; `title` and `type` to judge money, boundary, main path or rare. It never needs the steps or the expected result.

</details>

## Step 3 (📝 Editor): Read the Join

You don't write this part, but read it, because it's what makes order not matter. It's near the end of `run_chain()`:

```python
    priority_of = {p["tc_id"]: p["priority"] for p in priorities}
    final = [dict(tc, priority=priority_of[tc["id"]]) for tc in design["test_cases"]]
    save(sid, "2-final", final)
```

- `priority_of` is a dictionary from test case ID to priority, e.g. `{"TC-205-01": "high", ...}`. Looking up an ID doesn't depend on order.
- `dict(tc, priority=...)` makes a **copy** of each test case with one extra field.
- `priority_of[tc["id"]]` would fail if a test case had no priority, but gate 2's rule P3 already guarantees exactly one each. **The gate and the join fit together.**
- Each output is saved **after** its gate, so `runs/` only ever holds checked data.

## Step 4 (💻 Terminal): Run It with the Smaller Handoff

The saved prioritiser replies would be reused, so Claude wouldn't see your new handoff. 📝 **Delete the `replies/prioritiser` folder** first, then (Claude Code mode on):

```bash
python chain.py
```

## ✅ Check It

- Every story still ends in the same state as before.
- The `runs` folder has, for each story, `1-design.json` (the designer's checked output) and `2-final.json` (the test cases with a `priority` field added).
- Open `replies/prioritiser/US-205.txt`: Claude still gives sensible priorities with only three fields.
- Open `runs/US-311/2-final.json`: it's an empty list `[]`. US-311 went all the way through the chain with nothing in it. Topic 4 fixes that.

**Step 1 answer:** by position, TC-205-02 gets **high** and TC-205-04 gets **high**, both wrong. Joined on IDs, every test case gets its own priority, whatever the order.

## Your Turn

1. **(In class)** Open `runs/US-205/2-final.json`. Which field did the join add? Is `TC-205-01` still called `TC-205-01`?
2. **(After class)** In offline mode, back up `saved_replies/prioritiser/US-205.txt`, then reverse the order of its four lines (fix the commas so it's still valid JSON). Run `python chain.py`. Is `runs/US-205/2-final.json` the same as before? Restore the backup.
3. **(After class)** What would go wrong if someone renamed `expected_result` to `expected` in the designer's output but not in `check_reply.py`?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| Claude's priorities didn't change | The old replies were reused | Delete `replies/prioritiser` and run again |
| `KeyError: 'TC-205-05'` in the join | The prioritiser skipped a test case, and gate 2 didn't stop it | Check your P3 rule (Topic 1, Step 4) |
| `runs` has old files | Files from an earlier run | Delete the `runs` folder before a fresh run |

---

<a id="topic-4"></a>

# Topic 4: Conditional Agent Chains

## 💡 The Idea

A **conditional agent chain** chooses the next step from what the previous step produced. After a gate, a **route** either goes on, or stops the story in a named **final state** that says who acts next:

| State | Meaning | Who acts next |
|---|---|---|
| **DONE** | Designed, checked, prioritised, checked | Nobody: ready for a tester |
| **WAITING_FOR_PO** | The designer needs answers | The product owner (PO) answers the open questions |
| **FAILED** | An agent's output broke a rule | Whoever maintains that agent |

As a tester you know this from bug triage: every bug ends in a status that says whose move it is.

## 🧠 What's AI About This?

- **A good agent says "I don't know" instead of guessing**, but only if its instructions give it a way to. In Week 8 you gave the designer the `status` field: `needs_clarification` plus `open_questions`.
- **Route on that field, never on words in the reply.** `if "unclear" in reply` breaks as soon as the agent writes "ambiguous" or "not specified", and with a live agent the wording changes every run. `if design["status"] == "needs_clarification"` gives the same answer every time.
- **The gate comes first.** Until gate 1 passes, no field can be trusted, including `status`. A broken reply could otherwise send the PO a question about an AC that doesn't exist.

## Step 1 (✍️ Paper): Route the Stories by Hand

The route, in order: (1) gate 1 found problems → **FAILED**; (2) `status` is `needs_clarification` → **WAITING_FOR_PO**; (3) otherwise → prioritise; then gate 2 problems → **FAILED**, otherwise → **DONE**.

All five designer replies pass gate 1. Write each story's final state:

| Story | Designer `status` | Final state |
|---|---|---|
| US-205 | `ok` | |
| US-311 | `needs_clarification` | |
| US-312 | `ok` | |
| US-313 | `ok` | |
| US-315 | `ok` | |

## Step 2 (✏️ Your Part): Write the Route

In `run_chain()`, find **YOUR PART (Topic 4)**. It's right **after** gate 1 and `save(sid, "1-design", design)`, and **before** the prioritiser is called.

✏️ **Write it yourself:** if `design["status"]` is `"needs_clarification"`, `return` the state `"WAITING_FOR_PO"` with the open questions as the details. (Look at the other `return` lines in `run_chain()` for the shape.)

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: `design["open_questions"]` is a list of text; `" ".join(...)` turns it into one line.

```python
    if design["status"] == "needs_clarification":
        return "WAITING_FOR_PO", " ".join(design["open_questions"])
```

`return` ends the chain for this story: the prioritiser is never called.

</details>

## Step 3 (💻 Terminal): Run It

📝 Delete the `runs` folder, so you see only this run's trail. Then (Claude Code mode on):

```bash
python chain.py
```

## ✅ Check It

**What must match:**

- US-311 is **WAITING_FOR_PO**, and the details are a question about AC1 (what "fast" means). Claude's wording is its own.
- `runs/US-311` holds **only** `1-design.json`: **the folder shows the route.** The prioritiser was never called.
- The other four stories are **DONE**.

**In offline mode** the output is exactly:

```text
US-205 | DONE | 4 test cases prioritised
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
US-312 | DONE | 2 test cases prioritised
US-313 | DONE | 2 test cases prioritised
US-315 | DONE | 2 test cases prioritised
```

**Step 1 answer key:** DONE, WAITING_FOR_PO, DONE, DONE, DONE.

## Step 4 (💻 Terminal) (instructor demo): The FAILED Branch of Gate 1

In **offline mode**, back up `saved_replies/designer/US-312.txt`, change TC-312-02's `"ac_ids": ["AC2"]` to `"ac_ids": ["AC3"]` (an invented AC, like a hallucination), ✍️ predict the US-312 line, and run `python chain.py`. Restore the backup.

```text
US-312 | FAILED | design: R2: AC3 is not in the story (invented); R4: AC2 has no test case and no open question
```

You've now seen every path: DONE, WAITING_FOR_PO, FAILED at gate 1 (this demo) and FAILED at gate 2 (Topic 1, Step 5).

## Your Turn

1. **(In class)** From the US-312 FAILED line alone, answer: where did the story stop, why, and who needs to act?
2. **(After class)** Move your route **above** gate 1's `if problems:` check. Imagine a broken reply that invents AC9 **and** says `needs_clarification`. What would the product owner receive? Move it back.
3. **(After class)** Why is `if "unclear" in reply:` a worse route than yours? Give two replies that mean the same thing but would be routed differently.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `KeyError: 'status'` | The route is above gate 1 | Put it **after** `if problems: return ...` |
| US-311 still has `2-final.json` | Old files from Topic 3 | Delete `runs/` and run again |
| US-311 still says `DONE \| 0 test cases` | The route isn't saved, or has a typo in `"needs_clarification"` | Compare with the answer in Step 2 |

---

## Lecture Wrap-Up: Quick Check

1. Why must an AI agent's answer be checked **every time**, when a normal function is tested once?
2. Name the five ways `call_ai()` can get an answer. Which one did you use most today?
3. Why is the second run of the chain instant?
4. Which of P1–P3 can code check, and what needs a person?
5. Why does ingestion run **before** any AI call? Why is US-311 accepted?
6. Why are outputs joined on IDs and not on positions?
7. Why route on the `status` field, not on words in the reply? And why must gate 1 come first?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. An LLM can be confidently wrong (hallucination) and gives different answers each run (non-deterministic), so one good answer says nothing about the next.
2. Offline (saved replies), a reply already saved in `replies/`, Claude Code, API key, copy-paste. Claude Code is the main way this week.
3. Every reply is saved in `replies/`, so `call_ai()` reuses it instead of asking Claude again.
4. All three are about shape, so code checks them. Whether a priority is *right* is judgement: a person reads the `reason`.
5. An LLM won't say its input is broken; it guesses. Code checks shape exactly and for free. US-311 has the right shape; judging "fast" is the designer's job.
6. An LLM doesn't promise order; matching by position silently gives priorities to the wrong test cases.
7. Wording changes every run, but a field doesn't. Until gate 1 passes, no field can be trusted, including `status`.

</details>

**Finished files** for this lecture are in `solutions/01-building-agent-chains/`. Compare them with yours after class.

---

## Glossary

| Term | Meaning |
|---|---|
| **LLM (large language model)** | The kind of AI behind an agent: it writes the most likely answer to its instructions and input |
| **Hallucination** | An AI answer that sounds sure but isn't true, e.g. an invented acceptance criterion |
| **Non-deterministic** | The same question can get a different answer each time |
| **Sequential agent chain** | A fixed series of steps where each step's output is the next step's input |
| **Gate** | A check in code between steps that stops bad output from being passed on |
| **Claude Code mode** | `ai.py` asks Claude Code (`claude -p`) for each answer, using your own Claude login |
| **Offline mode** | `ai.py` uses the ready-made replies in `saved_replies/`: same answer every time |
| **WAITING** | An agent has no reply yet (copy-paste mode); paste its prompt into Claude and save the reply |
| **Ingestion** | Reading raw input, tidying it, checking it and rejecting what can't be converted |
| **Handoff** | The structured data one step gives the next |
| **Join on IDs** | Combining two outputs by matching IDs, never by position |
| **Route** | Code that chooses the next step from a checked output |
| **Final state** | Where a story ends up: DONE, WAITING_FOR_PO or FAILED |

## Summary

- An AI agent can be **confidently wrong** and **answers differently each run**, so its output is checked by a **gate** every time.
- **`call_ai()`** gets each answer in one of five ways; **Claude Code** with your own login is the main one this week.
- **Ingestion** checks the input's shape in code, before any AI call.
- **Handoffs** pass only what the next agent needs, are **saved** per step, and are **joined on IDs**.
- A **route** on a structured field sends every story to a named **state** that says who acts next. In the next lecture you make the chain survive errors and retry safely.
