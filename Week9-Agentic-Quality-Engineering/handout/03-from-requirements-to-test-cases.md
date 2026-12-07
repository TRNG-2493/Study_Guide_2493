# Week 09 · Lecture 03: From Requirements to Test Cases

**Topics:**

1. [Requirements Analysis Agent](#topic-1)
2. [Requirements Enhancement Agent](#topic-2)
3. [Test Case Design Agent](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Copy the whole **`starter/03-from-requirements-to-test-cases`** folder into your `week09` folder, **keeping its name**. It contains everything this lecture needs, including the finished Lecture 02 code.
> 2. Open the folder in VS Code and open a terminal (*Terminal → New Terminal*).
> 3. Turn on Claude Code mode for this terminal: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). See `00-setup.md` if `claude --version` doesn't work.

---

## Today in One Picture

```text
   L01–02            ★ L03–04                  L05–06              L07–08
 ┌───────────┐      ┌─────────────────────┐   ┌──────────────┐   ┌──────────────────┐
 │ CHAIN     │ ───► │ requirements → test │──►│ API testing  │──►│ CI/CD pipeline   │
 │ agents +  │      │ cases → Playwright  │   │ agent        │   │ + report agent   │
 │ gates     │      │ tests               │   │              │   │                  │
 └───────────┘      └─────────────────────┘   └──────────────┘   └──────────────────┘
                    ★ you are here: fixing the requirements before designing tests
```

So far the designer did its best with whatever story it got: for a vague story such as US-311 ("fast") it could only ask a question. Today you move the questions **earlier**:

```text
story ──► RequirementsAnalyst ──► gate ──► PO answers ──► RequirementsEnhancer ──► gate ──► story v2 ──► TestCaseDesigner ──► coverage
            (finds problems)      A1–A3     (a person)      (rewrites the ACs)      E1–E3                  (Week 8 agent)        AC by AC
```

**Files you change today: 2.**

| File | Your part | Topic |
|---|---|---|
| `requirements.py` | The analyst's gate (rules A1–A3); one rule of the enhancer's gate (E3) | Topics 1, 2 |
| `coverage.py` | How each acceptance criterion is covered | Topic 3 |

Everything else is ready-made: read it, don't change it.

---

## How to Use This Handout

**Every step tells you where to do it:**

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Read or edit a file in your lecture folder |
| 💻 **Terminal** | Terminal, inside the `03-from-requirements-to-test-cases` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

**Every topic has the same shape:** 💡 **The idea** · 🧠 **What's AI about this?** · ✏️ **Your part** · ▶️ **Run it** · ✅ **Check it**.

> **Real answers differ.** A real analyst is often stricter than the saved replies, and may ask questions about stories the checkpoints call CLEAR. That's normal: **✅ Check it** says what to look for. Use **offline mode** (`$env:AI_OFFLINE = "1"`) to see exactly the handout's output, and for the "break it on purpose" steps. Remember to turn it off again (`Remove-Item Env:AI_OFFLINE`).

### Your Lecture Folder

```text
03-from-requirements-to-test-cases/
├── requirements.py     ✏️ YOUR PART ×2   analyst + enhancer, each with a gate (Topics 1, 2)
├── coverage.py         ✏️ YOUR PART ×1   design from the improved stories, AC by AC (Topic 3)
│
├── analyst.md          (ready-made)  RequirementsAnalyst's instructions (A1–A5): new today
├── enhancer.md         (ready-made)  RequirementsEnhancer's instructions (E1–E4): new today
├── po_answers.json     (ready-made)  the product owner's answers for US-205 and US-311
├── agents.py           (ready-made)  now also loads ANALYST, ENHANCER, and has numbers_in()
├── saved_replies/, saved_replies_trouble/  (ready-made)  offline and practice replies
│
├── chain.py, retry.py, test_chain.py, ingest.py   (Lectures 01–02)  the reliable chain
├── ai.py, check_reply.py, instructions_v1.1.md, examples.txt, input_template.txt,
│   prioritiser.md, stories/, inbox/               (as before)
│
├── stories_v2/         (created)     improved stories (version 2)
├── replies/, runs/, prompts/   (created)   as before
```

---

## Learning Objectives

By the end of this lecture you will be able to:

- Explain why an AI agent should **find gaps in requirements**, but never **fill them** itself.
- **Write** the gate that checks an analyst agent's findings.
- Explain how code catches an enhancer agent **inventing** a requirement, and **write** a rule of its gate.
- Keep **story versions**, and read a **coverage** table, AC by AC.

---

<a id="topic-1"></a>

# Topic 1: Requirements Analysis Agent

## 💡 The Idea

A **requirements analysis agent** reads a user story **before** any test is designed and finds the acceptance criteria a tester couldn't test as written. For each problem it writes one **question** for the product owner (PO). Finding a gap here costs one question; finding it after the tests are written costs a rewrite.

It sorts each finding into one of four types (rule A2):

| Type | Means | Example |
|---|---|---|
| `vague` | No measurable value | "Search results should appear **fast**" |
| `missing_value` | A number or message is missing | "Show an error" (which message?) |
| `ambiguous` | Could mean two things | "Track an order": status only, or full history? |
| `incomplete` | Says what, not what happens | "Only one coupon per order": and if a second one is entered? |

A story with no findings is **CLEAR** (a new state): it can go straight to design.

As a tester you already do this in a **requirements review** or a "three amigos" session. The analyst agent is a fast, tireless first pass of that review, not a replacement for it.

## 🧠 What's AI About This?

- **An LLM is good at spotting vague words.** Reading for "fast", "should", "an error" in many stories is quick work for a language model.
- **But an LLM fills gaps with plausible guesses.** Ask it to "make this testable" and it will happily decide "fast" means 2 seconds. That's a **hallucinated requirement**: it sounds sensible, nobody agreed to it, and every agent after it will treat it as fact. So rule **A4** says: the analyst only **asks**, it never **answers**. Only the PO decides what the product should do.
- **Some rules only a person can check.** Code can check the *shape* of a finding (a real AC id, an allowed type, a question mark). Whether a finding secretly contains an answer (A4) needs someone who understands the meaning.

## Step 1 (✍️ Paper): Analyse by Hand

Read the five stories in `stories/`. For each one, write any acceptance criterion you couldn't test as written, its type, and your question for the PO.

## Step 2 (📝 Editor): Read `analyst.md` and `requirements.py`

Open `analyst.md`. Find rules A1–A5 and the output format. ✍️ Which rules could **code** check, and which only a **person**?

Then open `requirements.py` and read `improve()`. It sends the story to the analyst through `ask_json` (Lecture 02, so retries come for free), checks the findings with `check_findings`, and saves them as `runs/<story>/0-findings.json`. No findings → **CLEAR**; findings → **WAITING_FOR_PO**, with the questions as the details.

## Step 3 (✏️ Your Part): Write the Analyst's Gate

Find **YOUR PART (Topic 1)** in `check_findings()`. It's inside a loop over the findings: `f` is one finding, like `{"ac_id": "AC1", "type": "vague", "problem": "...", "question": "...?"}`, and `ac_ids` is the list of the story's AC ids.

Delete the `pass` placeholder and write the three rules. **A1** is given:

```python
        if f.get("ac_id") not in ac_ids:
            problems.append(f"A1: {f.get('ac_id')} is not in the story")
```

✏️ **Write A2 and A3 yourself**, in the same pattern. Use the messages `A2: AC1 has type 'unclear'` and `A3: AC1 has no question for the PO`.

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: A2 is like P2 in Lecture 01 (`not in FINDING_TYPES`). For A3, text has `.endswith("?")`.

```python
        if f.get("ac_id") not in ac_ids:
            problems.append(f"A1: {f.get('ac_id')} is not in the story")
        if f.get("type") not in FINDING_TYPES:
            problems.append(f"A2: {f.get('ac_id')} has type {f.get('type')!r}")
        if not f.get("question", "").endswith("?"):
            problems.append(f"A3: {f.get('ac_id')} has no question for the PO")
```

`f.get("question", "")` gives an empty text if the finding has no question, so `.endswith` never crashes.

</details>

## Step 4 (💻 Terminal): ▶️ Run the Analyst

`requirements.py` can run the analyst **only**, which is what you want for now:

```bash
python requirements.py analyse
```

Then open `runs/` and read some `0-findings.json` files.

## ✅ Check It

**What to look for (Claude Code):** each line is **CLEAR** or **WAITING_FOR_PO**, and every WAITING_FOR_PO line ends in a question. US-311 should get a question about what "fast" means. A real analyst often asks **more** questions than the saved replies. For example, a real run asked whether "10 or more items" in US-312 means 10 units or 10 different products. Read each one: a real gap, or the analyst being over-careful? That's a judgement for a person.

**In offline mode, exactly:**

```text
US-205 | WAITING_FOR_PO | AC4: When a shopper enters a second coupon, what happens to the first one, and what message is shown?
US-311 | WAITING_FOR_PO | AC1: What is the maximum time, in seconds, for search results to appear?
US-312 | CLEAR | every criterion can be tested
US-313 | WAITING_FOR_PO | AC1: What exactly should a guest see after entering a valid order number?
US-315 | CLEAR | every criterion can be tested
```

**Prove your gate works:** in offline mode, back up `saved_replies/analyst/US-311.txt`, change `"type": "vague"` to `"type": "unclear"`, and run `python requirements.py analyse`. You should see `US-311 | FAILED | analyst: A2: AC1 has type 'unclear'`. Restore the backup.

**Step 2 answer:** code can check A1 (the AC id exists), A2 (the type is one of four) and A3 (there's a question mark). A4 (no answers to its own questions) and A5 (an empty list only when everything is testable) need a person.

## Your Turn

1. **(In class)** Compare your Step 1 findings with the analyst's. Did it find something you missed, or the other way round?
2. **(After class)** Open `runs/US-311/0-findings.json`. Does the finding break rule A4 (answering its own question)? How would you tell?
3. **(After class)** Add a new rule: every finding's `problem` must not be empty. Give it the ID A6 and add it to `analyst.md` too.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `IndentationError` | The rules aren't indented inside the `for` loop, or `pass` was deleted with nothing in its place | Each `if` starts 8 spaces in, like the comments |
| `KeyError: 'findings'` | The reply used a different key, e.g. `"issues"` | A real agent mistake: delete its reply in `replies/analyst/` and run again, or improve `analyst.md` |
| More WAITING_FOR_PO than the checkpoint | You're using real answers | That's normal; compare in offline mode |

---

<a id="topic-2"></a>

# Topic 2: Requirements Enhancement Agent

## 💡 The Idea

A **requirements enhancement agent** rewrites a story's acceptance criteria so every one can be tested, using the **product owner's answers** to the analyst's questions. The split of work:

| Who | Does what |
|---|---|
| The **agent** | Proposes the new wording |
| A **person** (the PO) | Decides the facts: `po_answers.json` |
| **Code** | Checks the rewrite and saves it |

The improved story is saved as a **new version**: `stories/US-311.json` stays as it was, and the improved story is `stories_v2/US-311.json`, marked `"version": "v2"`. Then anyone can see what changed, and every design can say which version it was made from.

As a tester you know why: a test case says which **build** it was run on. A design says which **story version** it was made from.

## 🧠 What's AI About This?

**The biggest risk is invention.** An LLM rewriting a requirement wants to be helpful, so it "improves" more than it was asked to. An enhancer might add "for a catalogue of up to 10,000 products": it reads well, and nobody ever said it. That's a hallucination that has turned into a requirement.

So the gate checks the rewrite against the **sources**, the old story and the PO's answers:

| Rule | Checks | Code can check it? |
|---|---|---|
| **E1** | The AC ids are the same | Yes |
| **E2** | Every **number** in the new text comes from the old story or the PO's answers | Yes: `numbers_in()` collects the numbers |
| **E3** | A criterion the PO **didn't** answer about is unchanged | Yes: compare the text exactly |
| E4 | No new **behaviour** without a number (e.g. "and an email is sent") | No: a person reads it |

This is the pattern for checking any AI output against a source: **everything in the answer must be traceable to something you gave it.**

## Step 1 (📝 Editor, then ✍️ Paper): Read the PO's Answers

Open `po_answers.json` and `enhancer.md`. ✍️ Rewrite US-311's AC1 yourself, using only the PO's answer. Which number may appear in it?

## Step 2 (📝 Editor): Read the Enhancer Step and E1–E2

In `requirements.py`, read the rest of `improve()` (after the CLEAR check): if the PO has answered, the enhancer gets the story **and** the answers; `check_rewrite` checks the reply; and `dict(story, version="v2", ...)` makes a copy of the story with the new criteria, saved in `stories_v2/`.

Then read `check_rewrite()`. E1 and E2 are ready-made:

```python
    allowed = numbers_in(" ".join(old_acs.values()) + " " + " ".join(answers.values()))
    for ac_id, text in new_acs.items():
        for number in sorted(numbers_in(text) - allowed):
            problems.append(f"E2: {ac_id} has the number {number}, which nobody gave")
```

`allowed` holds every number in the old story and the PO's answers. `numbers_in(text) - allowed` is every number in the new text that **isn't** allowed: an invented one.

## Step 3 (✏️ Your Part): Write Rule E3

Find **YOUR PART (Topic 2)**, inside the same loop. You have:

- `ac_id` and `text`: one criterion of the **new** story
- `old_acs`: the old story's criteria, `{"AC1": "old text", ...}`
- `answers`: the PO's answers for this story, `{"AC4": "answer", ...}`

✏️ Write E3: if the PO did **not** answer about this criterion (`ac_id not in answers`) **and** its text changed, add the problem `E3: AC1 was changed, but the PO didn't answer about it`.

<details>
<summary><strong>👉 Answer</strong></summary>

```python
        if ac_id not in answers and text != old_acs.get(ac_id):
            problems.append(f"E3: {ac_id} was changed, but the PO didn't answer about it")
```

</details>

## Step 4 (💻 Terminal): ▶️ Run the Whole Thing

```bash
python requirements.py
```

Without `analyse`, stories the PO has answered go on to the enhancer. Open `stories_v2/US-311.json` and compare it with `stories/US-311.json`.

## ✅ Check It

**What to look for (Claude Code):** US-205 and US-311 are **IMPROVED**, and each has a file in `stories_v2/` with `"version": "v2"`. US-313 is still **WAITING_FOR_PO**: the PO hasn't answered it. Read US-311's new AC1: does it say 2 seconds, and **nothing** the PO didn't say? (Your wording will differ.)

**In offline mode, exactly:**

```text
US-205 | IMPROVED | stories_v2/US-205.json
US-311 | IMPROVED | stories_v2/US-311.json
US-312 | CLEAR | every criterion can be tested
US-313 | WAITING_FOR_PO | AC1: What exactly should a guest see after entering a valid order number?
US-315 | CLEAR | every criterion can be tested
```

**Prove your gate works** (offline mode): back up `saved_replies/enhancer/US-205.txt`, change `SAVE10 gives 10% off` in AC1 to `SAVE10 always gives 10% off`, and run `python requirements.py`. You should see `US-205 | FAILED | enhancer: E3: AC1 was changed, but the PO didn't answer about it`. Restore the backup.

**Step 1 answer:** only **2** (from the PO's answer). For example: *"Search results appear within 2 seconds after the shopper presses Search."*

## Step 5 (💻 Terminal) (instructor demo): Catch an Invented Number

Switch to practice mode (`$env:AI_OFFLINE = "trouble"`). Its enhancer reply for US-311 adds "for a catalogue of up to 10,000 products". ✍️ Predict the US-311 line, then run `python requirements.py`.

```text
US-311 | FAILED | enhancer: E2: AC1 has the number 10,000, which nobody gave
```

Switch back to offline mode (`$env:AI_OFFLINE = "1"`) and run `python requirements.py` once more before Topic 3, so `stories_v2/US-311.json` is the good version.

## Your Turn

1. **(In class)** Open `stories_v2/US-205.json`. Which criterion changed, and which words came from the PO's answer?
2. **(After class)** Add an answer for US-313 to `po_answers.json` (you're the PO: decide what a guest sees). Run `python requirements.py` with Claude Code. Is US-313 now IMPROVED? Check its new AC1 for invented details.
3. **(After class)** E2 catches invented **numbers**. Write an enhancer reply (in a copy) that invents behaviour **without** a number, e.g. "and an email is sent". Does any gate catch it? Who has to?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| US-205 or US-311 still WAITING_FOR_PO | You ran `python requirements.py analyse` | Run it without `analyse` |
| `json.decoder.JSONDecodeError` reading `po_answers.json` | A typo after editing it | Check commas and quotes; inside a string, a quote is `\"` |
| E3 for a criterion that looks the same | A tiny change, such as a missing full stop | That's a real change: E3 compares text exactly |

---

<a id="topic-3"></a>

# Topic 3: Test Case Design Agent

## 💡 The Idea

The **test case design agent** is your Week 8 TestCaseDesigner. What's new is **what it designs from**: an improved, version 2 story whose criteria can all be tested. The design is checked by the same gate (`check_reply`, R1–R5) and saved with the **story version** it was made from.

Then a **coverage table** shows, AC by AC, how each criterion is covered:

| Coverage | Means |
|---|---|
| `TC-205-01, TC-205-05` | These test cases check it |
| `question only` | The designer asked a question about it, but nothing tests it yet |
| `NOT COVERED` | Nothing at all: a gap |

As a tester you know this as a **traceability matrix**: requirements down the side, tests across.

## 🧠 What's AI About This?

- **Better input, better AI output.** With "fast" replaced by "within 2 seconds", the same designer, with the same instructions, can write a real test for US-311 instead of a question. Improving the input is often more effective than improving the agent.
- **Don't trust an agent's own summary of its coverage.** An agent could say "all criteria covered". The coverage table is worked out by **code**, from the `ac_ids` the agent gave each test case, so it can't be talked round.
- **A saved reply belongs to one version.** The design for US-311 v1 is saved separately from v2 (`US-311-v2`), because a design made from an old story is wrong for the new one.

## Step 1 (✍️ Paper): Predict the Coverage

In Lecture 01, US-205's design covered AC4 with a question only. With `stories_v2/US-205.json`, what do you expect for AC4 now?

## Step 2 (📝 Editor): Read `coverage.py`

It loops over the **improved** stories only (`stories_v2/`). For each one it asks the designer (case ID `US-205-v2`), checks the design with `check_reply`, saves it as `runs/<story>/1-design-v2.json` with `"story_version": "v2"`, and prints the coverage. For each AC, two lists are ready-made:

```python
        tcs = [tc["id"] for tc in design["test_cases"] if ac["id"] in tc["ac_ids"]]
        asked = [q for q in design["open_questions"] if q.startswith(ac["id"] + ":")]
```

`tcs` is the test cases whose `ac_ids` include this AC; `asked` is the open questions that start with its id.

## Step 3 (✏️ Your Part): Decide the Coverage

Find **YOUR PART (Topic 3)**. Replace `covered_by = "?"` with an `if` / `elif` / `else` that sets `covered_by` to the test case ids joined with `", "` if there are any, else `"question only"` if there's a question, else `"NOT COVERED"`.

<details>
<summary><strong>👉 Hint, then answer</strong></summary>

Hint: an empty list counts as false, so `if tcs:` means "there is at least one test case". `", ".join(tcs)` turns `["TC-205-01", "TC-205-05"]` into `TC-205-01, TC-205-05`.

```python
        if tcs:
            covered_by = ", ".join(tcs)
        elif asked:
            covered_by = "question only"
        else:
            covered_by = "NOT COVERED"
```

</details>

## Step 4 (💻 Terminal): ▶️ Run It

Turn offline mode off and Claude Code mode on, then:

```bash
python coverage.py
```

## ✅ Check It

**What to look for (Claude Code):** every AC of US-205 and US-311 has a line. Ideally every AC is covered by a test case. If the designer still asked a question (for example which second coupon code to use), the table shows `AC4: question only`, which tells you exactly where to look.

**In offline mode, exactly:**

```text
US-205 v2 | coverage:
  AC1: TC-205-01, TC-205-05
  AC2: TC-205-02
  AC3: TC-205-03
  AC4: TC-205-04
US-311 v2 | coverage:
  AC1: TC-311-01
```

Both stories are fully covered by tests. Compare with Lecture 01: US-205's AC4 was "question only", and US-311 had no test cases at all.

**Step 1 answer:** AC4 should now be covered by a **test case** (a second coupon is rejected), not a question.

## Your Turn

1. **(In class)** Open `runs/US-205/1-design-v2.json`. Find TC-205-04. Which words in its expected result came from the PO's answer?
2. **(After class)** Edit `stories_v2/US-311.json` to change "2 seconds" to "3 seconds" and run `python coverage.py` again. Is the design updated? (Hint: look for `replies/designer/US-311-v2.txt`.) What does this tell you about saved replies when a story changes?
3. **(After class)** Add a summary line to `coverage.py`: after each story, print how many ACs are covered by tests, e.g. `4 of 4 ACs covered by tests`.

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| Nothing is printed | `stories_v2/` is empty | Run `python requirements.py` first (Topic 2) |
| Every AC shows `?` | The YOUR PART block hasn't been filled in | Step 3 |
| An old design is reused after you changed a v2 story | The reply in `replies/designer/` is reused | Delete that reply file to ask Claude again |

---

## Lecture Wrap-Up: Quick Check

1. Why analyse a story before designing tests?
2. Why must the analyst never answer its own questions? Which rule says so, and who checks it?
3. Name the four finding types, with an example of each.
4. How does code catch an enhancer inventing a number? What kind of invention can't it catch?
5. Why is the improved story saved as `stories_v2/US-311.json` instead of replacing `stories/US-311.json`?
6. Why is the coverage table worked out by code, not by asking the agent?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. A gap found in the requirement costs one question; found after the tests are written, it costs a rewrite (or a wrong test).
2. An LLM fills gaps with plausible guesses, and a guessed requirement becomes "fact" for every agent after it. Rule A4; only a person can check it, by reading the findings.
3. vague ("fast"), missing_value ("show an error": which message?), ambiguous ("track an order": status or history?), incomplete ("only one coupon": and then what?).
4. E2: every number in the new text must appear in the old story or the PO's answers. It can't catch invented behaviour without a number ("and an email is sent"): a person must read for that (E4).
5. So both versions exist: anyone can see what changed, and every design can say which version it was made from.
6. An agent's own summary could be wrong and still sound sure. Code works it out from the `ac_ids` of each test case, the same way every time.

</details>

**Finished files** for this lecture are in `solutions/03-from-requirements-to-test-cases/`. Compare them with yours after class.

---

## Glossary

| Term | Meaning |
|---|---|
| **Requirements analysis agent** | An agent that finds untestable acceptance criteria and asks the PO a question about each |
| **Finding** | One problem in one AC: its type, the problem, and a question |
| **CLEAR** | The analyst found nothing to ask; the story can go to design |
| **Requirements enhancement agent** | An agent that rewrites criteria using the PO's answers |
| **Hallucinated requirement** | A value or behaviour an agent added that nobody agreed to |
| **Traceable** | Every part of an agent's answer can be traced back to a source it was given |
| **Story version** | A numbered copy of a story (`v1`, `v2`); each change makes a new version |
| **Coverage** | Which test cases check each acceptance criterion |

## Summary

- The **analyst** finds untestable criteria and **asks**; it never answers, because an LLM's guess would become a false requirement. Its gate checks A1–A3; a person checks A4.
- The **enhancer** rewrites the story using **only** the PO's answers. Its gate checks the rewrite against the sources: same ids (E1), no invented numbers (E2), no unasked-for changes (E3). The result is a new **version**.
- The **designer** works from the improved story, and **code** works out the coverage table, AC by AC.
- Next lecture: turning these test cases into **test data** and **Playwright scripts** you can run.
