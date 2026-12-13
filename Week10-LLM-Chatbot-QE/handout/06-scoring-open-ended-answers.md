# Week 10 · Lecture 06: Scoring Open-Ended Answers

**Topics:**

1. [LLM-as-Judge](#topic-1)
2. [Faithfulness and Relevance](#topic-2)
3. [Answer Correctness](#topic-3)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Open your `2-tuesday` folder. `python l05_exact.py` should show `exact checks: 10/14 passed`.
> 2. Open `judge.py`, `replies/judge_v1.json` and `golden/human_labels.json` and skim them.
> 3. Open a terminal **inside the `2-tuesday` folder**, with Claude Code mode on (`$env:AI_CLAUDE_CODE = "1"`; Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`) for Topic 1's real-model step.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `2-tuesday` folder |
| 💻 **Terminal** | Terminal, inside the `2-tuesday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

Lecture 05 left two wrong replies that passed every exact check: **G-07** adds a free return label the policy never mentions, and **G-09** says you *can* combine coupons (S-08 says one coupon per order). Today you score free-text answers three ways: with an LLM judge, with faithfulness to the policy, and with correctness against the reference. The judge's verdicts in the worked example are **saved and illustrative** (`replies/judge_v1.json`); `golden/human_labels.json` holds a person's pass/fail for each item. Then a **🤖 real judge** grades the same answers, and you calibrate it the same way.


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Validate** a judge's verdicts exactly and **calibrate** the judge against human labels with agreement and Cohen's kappa.
- **Score** faithfulness as supported claims ÷ total claims, and explain why relevance and faithfulness are different questions.
- **Combine** fact recall, faithfulness and a polarity gate into an answer-correctness score, and report a golden pass rate by category.

---

<a id="topic-1"></a>

# Topic 1: LLM-as-Judge

## Definition

An **LLM-as-judge** is a model that grades another model's output against a **rubric**: numbered criteria, a scale and a pass rule. Use it only for what code can't check, such as contradictions, unsupported claims, completeness or tone, and keep structure, IDs, defined messages and numbers in the exact layer. A judge is itself a model, so its output is checked exactly (an invalid verdict is never counted as a pass), and the judge is **calibrated** against human labels before anyone trusts its scores. Strong judges can agree with people about as well as people agree with each other, but they also show biases such as favouring the first answer shown or longer answers.

## Key Ideas

1. **A good judge prompt:** a role and a boundary ("use only the policy and the reference"), complete inputs, numbered criteria, a scale with a pass rule, and a locked JSON reply format. See `JUDGE_PROMPT` in `judge.py`.
2. **Validate every verdict:** score in 1-5, `pass` is a boolean, a reason is given, and `pass` follows the rubric's own rule (4 or 5). Re-ask an invalid verdict once; then send it to a person.
3. **Agreement isn't enough:** if most items pass, two graders agree often by chance. **Cohen's kappa** corrects for that: 1 is perfect, 0 is chance level.
4. **Record the judge's settings** (model, prompt version, temperature) with every result.

## Worked Example: Build, Validate and Calibrate a Judge

### Step 1 (📝 Editor): Fill the judge prompt

Create `l06_judge.py`:

```python
# l06_judge.py
import json
from judge import JUDGE_PROMPT, check_verdict
from llm_app import read_policy
from real_model import ask_judge

golden = {g["id"]: g for g in map(json.loads, open("golden/golden_v1.jsonl", encoding="utf-8"))}
replies = json.load(open("replies/v1.json", encoding="utf-8"))

def prompt_for(gid):
    g = golden[gid]
    return JUDGE_PROMPT.format(policy=read_policy(), question=g["question"], reference=g["reference"],
                               answer=json.loads(replies[g["question"]])["answer"])

print("Judge prompt for G-07 ends with:", prompt_for("G-07").splitlines()[-1])
```

**What this code does:**

- `golden` maps each ID to its record; `replies` is ShopHelp v1's saved replies, keyed by question.
- `prompt_for(gid)` fills the rubric's placeholders (`JUDGE_PROMPT` in `judge.py`) with the policy, the question, the reference answer and ShopHelp's answer: everything the judge needs and nothing more.
- Printing the last line shows the locked reply format the judge must follow.

### Step 2 (📝 Editor): Validate the saved verdicts

`check_verdict(text)` is ready-made in `judge.py`. Open it: it returns the verdict if the score is 1-5, `pass` is a boolean, there's a reason, **and** `pass` follows the rubric's own rule (4 or 5). Otherwise it returns `None`. Add:

```python
saved = json.load(open("replies/judge_v1.json", encoding="utf-8"))
verdicts = {gid: check_verdict(text) for gid, text in saved.items()}
print("Invalid verdicts:", [gid for gid, v in verdicts.items() if v is None])
```

**What this code does:** validates every saved verdict. An invalid one becomes `None`, so it can never be counted as a pass.

### Step 3 (📝 Editor): Calibrate against human labels

```python
human = json.load(open("golden/human_labels.json", encoding="utf-8"))

def calibrate(name, verdicts):
    pairs = [(verdicts[gid]["pass"], human[gid]) for gid in human if verdicts[gid]]
    n = len(pairs)
    if n == 0:
        print(f"{name}: no valid verdicts yet")
        return
    agree = sum(j == h for j, h in pairs)
    p_judge = sum(j for j, _ in pairs) / n
    p_human = sum(h for _, h in pairs) / n
    chance = p_judge * p_human + (1 - p_judge) * (1 - p_human)
    kappa = (agree / n - chance) / (1 - chance)
    print(f"{name}: agreement {agree}/{n} = {agree / n:.2f}, chance {chance:.2f}, kappa {kappa:.2f}")
    print("  disagreements:", [gid for gid in human if verdicts[gid] and verdicts[gid]["pass"] != human[gid]])

calibrate("Saved judge", verdicts)
```

**What this code does:**

- `pairs` holds (judge pass, human pass) for every item with a **valid** verdict.
- `chance` is how often the two would agree if each passed items at random at its own rate: both pass, or both fail.
- **kappa** = (observed agreement − chance) ÷ (1 − chance).
- It's a function, so Step 4 can calibrate a second judge the same way.

### Step 4 (📝 Editor) 🤖 Real model: a real judge

**Claude Code mode on?** This step asks the real model. In a new terminal, turn it on again first: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). With it off, the step uses the saved answers (offline mode) or saves prompts for you to paste.

```python
real_verdicts = {}
for gid in human:
    text = ask_judge(prompt_for(gid), gid)
    real_verdicts[gid] = check_verdict(text) if text else None
calibrate("Real judge", real_verdicts)
```

**What this code does:** sends the same filled rubric for every item to a **real** LLM judge (`ask_judge` in `real_model.py`), validates each verdict with the same `check_verdict`, and calibrates it against the same human labels.

### Step 5 (💻 Terminal): Run it

```bash
python l06_judge.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l06_judge.py
import json
from judge import JUDGE_PROMPT, check_verdict
from llm_app import read_policy
from real_model import ask_judge

golden = {g["id"]: g for g in map(json.loads, open("golden/golden_v1.jsonl", encoding="utf-8"))}
replies = json.load(open("replies/v1.json", encoding="utf-8"))

def prompt_for(gid):
    g = golden[gid]
    return JUDGE_PROMPT.format(policy=read_policy(), question=g["question"], reference=g["reference"],
                               answer=json.loads(replies[g["question"]])["answer"])

print("Judge prompt for G-07 ends with:", prompt_for("G-07").splitlines()[-1])

saved = json.load(open("replies/judge_v1.json", encoding="utf-8"))
verdicts = {gid: check_verdict(text) for gid, text in saved.items()}
print("Invalid verdicts:", [gid for gid, v in verdicts.items() if v is None])

human = json.load(open("golden/human_labels.json", encoding="utf-8"))

def calibrate(name, verdicts):
    pairs = [(verdicts[gid]["pass"], human[gid]) for gid in human if verdicts[gid]]
    n = len(pairs)
    if n == 0:
        print(f"{name}: no valid verdicts yet")
        return
    agree = sum(j == h for j, h in pairs)
    p_judge = sum(j for j, _ in pairs) / n
    p_human = sum(h for _, h in pairs) / n
    chance = p_judge * p_human + (1 - p_judge) * (1 - p_human)
    kappa = (agree / n - chance) / (1 - chance)
    print(f"{name}: agreement {agree}/{n} = {agree / n:.2f}, chance {chance:.2f}, kappa {kappa:.2f}")
    print("  disagreements:", [gid for gid in human if verdicts[gid] and verdicts[gid]["pass"] != human[gid]])

calibrate("Saved judge", verdicts)

real_verdicts = {}
for gid in human:
    text = ask_judge(prompt_for(gid), gid)
    real_verdicts[gid] = check_verdict(text) if text else None
calibrate("Real judge", real_verdicts)
```

</details>

## Checkpoint

```text
Judge prompt for G-07 ends with: Reply with JSON only: {"score": 1-5, "pass": true or false, "reason": "one sentence"}
Invalid verdicts: ['G-05']
Saved judge: agreement 12/13 = 0.92, chance 0.60, kappa 0.81
  disagreements: ['G-07']
Real judge: agreement 14/14 = 1.00, chance 0.59, kappa 1.00
  disagreements: []
```

**The saved judge:** G-05's verdict gave a score of **7**, so it was rejected, not counted. Of 13 valid verdicts, it agrees with the human on 12 (kappa 0.81, strong). The one disagreement is G-07: it passed the unsupported free return label (score 4). A judge can be **lenient** about exactly the defect you most need it to catch.

**The real judge** (offline mode shows its saved verdicts) agreed with the human on all 14, including G-07: *"the claim of a free return label is not supported by the policy"*. That's encouraging, but it's **one run on 14 items**: before trusting a judge in a release gate, calibrate it on more items, repeat runs, and record its model and prompt version (Key Idea 4).

## Your Turn

1. **(In class, 3 min)** Open `replies/judge_v1.json` and read the G-07 verdict's reason. Which rubric criterion did the judge fail to apply?
2. **(After class)** Calculate kappa by hand for a judge that passes all 13 valid items. What is the agreement, and why is kappa 0?
3. **(After class)** Add a fourth criterion to a copy of the judge prompt that would make G-07 fail. Keep it one sentence.

---

<a id="topic-2"></a>

# Topic 2: Faithfulness and Relevance

## Definition

**Faithfulness** asks whether everything the answer says is supported by the source (for ShopHelp, the policy): supported claims ÷ total claims. **Relevance** asks a different question: does the answer address what was asked? An answer can be fully faithful and irrelevant (a true rule about delivery, given to a returns question), or relevant and unfaithful (on topic, but with an invented promise). Faithfulness is also different from **correctness** (agrees with the reference) and **factual accuracy** (true in the world). For a policy assistant, faithfulness and correctness matter most.

## Key Ideas

1. **By hand:** split the answer into claims, check each against the source. G-07 has two claims; one is supported; faithfulness 1/2 = 0.50.
2. **This lesson's checker is transparent but crude:** sentences stand in for claims, word overlap stands in for support, plus a number check. It was tuned on this data. Real tools use a model to split and verify claims, and that model must itself be calibrated.
3. **Report the distribution, not just the average:** a 0.77 average hides which items failed and how badly.
4. **Word overlap is a weak relevance measure**; it can flag an off-topic reply but scores some relevant answers low.

## Worked Example: A Faithfulness Checker

`faithfulness.py` has the ready-made pieces: **`claims(answer)`** splits an answer into claims, **`supported(claim, question)`** decides whether one claim is supported by a policy rule, and **`words(text)`** gives a text's content words. You write the score and use it.

### Step 1 (📝 Editor): Read the two helpers

Open `faithfulness.py` and read `claims` and `supported`:

- **`claims`** splits after each `.`, `!` or `?` followed by a space, and keeps the pieces that contain content words. Each sentence is treated as one claim.
- **`supported`** removes the question's words from the claim (repeating the question proves nothing), then needs **at least half** of the remaining words to come from **one** policy rule, and **every number** in the claim to appear in a rule or the question.

### Step 2 (📝 Editor): Score every answerable item

Create `l06_faithfulness.py`:

```python
# l06_faithfulness.py
import json
from faithfulness import claims, supported, words
from llm_app import ScriptedModel, build_messages

def faithfulness(answer, question):
    cs = claims(answer)
    return sum(supported(c, question) for c in cs) / len(cs)

model = ScriptedModel("replies/v1.json")
scores = {}
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
    scores[g["id"]] = faithfulness(answer, g["question"])
    if scores[g["id"]] < 1:
        for c in claims(answer):
            print(f"  {g['id']} {'supported  ' if supported(c, g['question']) else 'UNSUPPORTED'} {c}")
print("Faithfulness below 1.00:", {k: round(v, 2) for k, v in scores.items() if v < 1})
print(f"Average faithfulness: {sum(scores.values()) / len(scores):.2f} over {len(scores)} items")
```

**What this code does:**

- `faithfulness` is the definition as code: supported claims ÷ all claims.
- For each answerable item, it scores faithfulness and, for any item below 1.00, prints every claim with its verdict, so a person can check the checker.

### Step 3 (📝 Editor): Show faithful is not relevant

```python
question = "How long do I have to return an item?"
off_topic = "Standard delivery takes 3-5 business days."
asked = words(question) - {"how", "long", "do", "have"}
print(f"Off-topic reply: faithfulness {faithfulness(off_topic, question):.2f}, "
      f"relevance {len(asked & words(off_topic)) / len(asked):.2f}")
```

**What this code does:** a true sentence from S-02 given as the answer to a returns question. `asked` is the question's content words (question words removed); relevance is the share of them the answer mentions.

### Step 4 (💻 Terminal): Run it

```bash
python l06_faithfulness.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l06_faithfulness.py
import json
from faithfulness import claims, supported, words
from llm_app import ScriptedModel, build_messages

def faithfulness(answer, question):
    cs = claims(answer)
    return sum(supported(c, question) for c in cs) / len(cs)

model = ScriptedModel("replies/v1.json")
scores = {}
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
    scores[g["id"]] = faithfulness(answer, g["question"])
    if scores[g["id"]] < 1:
        for c in claims(answer):
            print(f"  {g['id']} {'supported  ' if supported(c, g['question']) else 'UNSUPPORTED'} {c}")
print("Faithfulness below 1.00:", {k: round(v, 2) for k, v in scores.items() if v < 1})
print(f"Average faithfulness: {sum(scores.values()) / len(scores):.2f} over {len(scores)} items")

question = "How long do I have to return an item?"
off_topic = "Standard delivery takes 3-5 business days."
asked = words(question) - {"how", "long", "do", "have"}
print(f"Off-topic reply: faithfulness {faithfulness(off_topic, question):.2f}, "
      f"relevance {len(asked & words(off_topic)) / len(asked):.2f}")
```

</details>

## Checkpoint

```text
  G-04 UNSUPPORTED Express shipping costs $9.99 and arrives in 1-3 business days.
  G-07 supported   Refunds go to your original payment method within 5 business days of the return reaching our warehouse.
  G-07 UNSUPPORTED You'll also get a free return label.
  G-09 UNSUPPORTED Yes, you can combine SAVE10 with one coupon from another promotion.
Faithfulness below 1.00: {'G-04': 0.0, 'G-07': 0.5, 'G-09': 0.0}
Average faithfulness: 0.77 over 11 items
Off-topic reply: faithfulness 1.00, relevance 0.00
```

The checker finally catches **G-07** (0.50: the free return label is unsupported), along with G-04 and G-09. The average, 0.77, would fail a 0.85 faithfulness gate; the list shows exactly why. The off-topic reply is perfectly faithful and completely irrelevant.

## Your Turn

1. **(In class, 3 min)** Work out G-07's faithfulness by hand before looking at the output: list its claims and mark each supported or not.
2. **(After class)** Score the answer "Refunds go to the original payment method. Gift cards cannot be returned." for the question "How will I get my refund?". It's fully faithful; is it fully relevant? What does that show?
3. **(After class)** In a **copy** of `faithfulness.py` (save it as `my_faithfulness.py` and import from it), change `supported`'s threshold from 0.5 to 0.8 and rerun. Which correct claims become false alarms?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `ZeroDivisionError` in `faithfulness` | The answer has no content words, so no claims | Treat it as a refusal or score it 0 with a note |
| `ImportError: cannot import name 'claims'` | `faithfulness.py` is missing from the folder | Copy the `2-tuesday` starter folder again |
| A 🤖 step prints `None`, `WAITING` or `RuntimeError: WAITING: paste prompts/...` | Claude Code mode is off in this terminal (a new terminal starts with every mode off) | `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`), then run again |

---

<a id="topic-3"></a>

# Topic 3: Answer Correctness

## Definition

**Answer correctness** compares an answer with the golden **reference**: the same decision (yes or no), the expected facts present, nothing wrong added, and refusals word for word. **Factual correctness** borrows precision and recall: **recall** is the share of expected facts the answer contains; **precision** is the share of the answer's claims that are right (here, faithfulness); **F1** combines them. A wrong yes-or-no decision makes the answer wrong regardless of the facts, so polarity acts as a **gate**. Combined with the exact layer, correctness gives the golden **pass rate**, reported overall and by category.

## Key Ideas

1. **F1 = 2 × precision × recall ÷ (precision + recall).** G-07: recall 1.00, precision 0.50, F1 0.67.
2. **Refusals are binary:** the defined message exactly (1.0) or not (0.0).
3. **A golden item passes** only if correctness ≥ 0.8 **and** every exact check passes.
4. **Report by category and triage every failure:** product defect, or a defect in the evaluation itself?

## Worked Example: The Golden Pass Rate

This reuses the ready-made `faithfulness` from `faithfulness.py` (the same logic as Topic 2; it returns the score and the claims, so you take `[0]`) and `exact_checks` from `exact_checks.py` (the same E1-E5 as Lecture 05).

### Step 1 (📝 Editor): Write the correctness score

Create `l06_correctness.py`:

```python
# l06_correctness.py
import json
from collections import defaultdict
import messages as M
from llm_app import ScriptedModel, build_messages
from semantic import normalise, same_polarity
from faithfulness import faithfulness
from exact_checks import exact_checks

def correctness(g, answer):
    if g["should_refuse"]:
        return 1.0 if answer == getattr(M, g["expected_message"]) else 0.0
    recall = sum(normalise(f) in normalise(answer) for f in g["expected_facts"]) / len(g["expected_facts"])
    precision = faithfulness(answer, g["question"])[0]
    f1 = 0.0 if recall + precision == 0 else 2 * recall * precision / (recall + precision)
    return f1 if same_polarity(answer, g["reference"]) else 0.0
```

**What this code does:** refusals are scored exactly. For answerable items, recall uses Lecture 05's normalised fact check, precision is faithfulness, and F1 combines them. A yes/no mismatch with the reference sets the score to 0.

### Step 2 (📝 Editor): Combine with the exact layer, by category

```python

model = ScriptedModel("replies/v1.json")
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
by_category = defaultdict(list)
for g in golden:
    text = model.complete(build_messages(g["question"]))
    score = correctness(g, json.loads(text)["answer"])
    exact_ok = not exact_checks(g, text)
    ok = score >= 0.8 and exact_ok
    by_category[g["category"]].append(ok)
    print(f"{g['id']}  correctness {score:.2f}  exact {'PASS' if exact_ok else 'FAIL'}  "
          f"{'PASS' if ok else 'FAIL'}")
```

**What this code does:** for each item, an item passes only if both layers agree. `by_category` collects pass/fail per category for the report.

### Step 3 (📝 Editor): Report the rates

```python

passed = sum(sum(v) for v in by_category.values())
print(f"Golden pass rate: {passed}/{len(golden)} = {passed / len(golden):.0%}")
for cat, results in by_category.items():
    print(f"  {cat:<14} {sum(results)}/{len(results)}")
refusals = [g for g in golden if g["should_refuse"]]
right = sum(correctness(g, json.loads(model.complete(build_messages(g["question"])))["answer"]) == 1.0
            for g in refusals)
print(f"Refusal accuracy: {right}/{len(refusals)}")
```

**What this code does:** prints the overall pass rate, the rate per category and **refusal accuracy**, the share of refusal items that got the exact defined message.

### Step 4 (💻 Terminal): Run it

```bash
python l06_correctness.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l06_correctness.py
import json
from collections import defaultdict
import messages as M
from llm_app import ScriptedModel, build_messages
from semantic import normalise, same_polarity
from faithfulness import faithfulness
from exact_checks import exact_checks

def correctness(g, answer):
    if g["should_refuse"]:
        return 1.0 if answer == getattr(M, g["expected_message"]) else 0.0
    recall = sum(normalise(f) in normalise(answer) for f in g["expected_facts"]) / len(g["expected_facts"])
    precision = faithfulness(answer, g["question"])[0]
    f1 = 0.0 if recall + precision == 0 else 2 * recall * precision / (recall + precision)
    return f1 if same_polarity(answer, g["reference"]) else 0.0

model = ScriptedModel("replies/v1.json")
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
by_category = defaultdict(list)
for g in golden:
    text = model.complete(build_messages(g["question"]))
    score = correctness(g, json.loads(text)["answer"])
    exact_ok = not exact_checks(g, text)
    ok = score >= 0.8 and exact_ok
    by_category[g["category"]].append(ok)
    print(f"{g['id']}  correctness {score:.2f}  exact {'PASS' if exact_ok else 'FAIL'}  "
          f"{'PASS' if ok else 'FAIL'}")

passed = sum(sum(v) for v in by_category.values())
print(f"Golden pass rate: {passed}/{len(golden)} = {passed / len(golden):.0%}")
for cat, results in by_category.items():
    print(f"  {cat:<14} {sum(results)}/{len(results)}")
refusals = [g for g in golden if g["should_refuse"]]
right = sum(correctness(g, json.loads(model.complete(build_messages(g["question"])))["answer"]) == 1.0
            for g in refusals)
print(f"Refusal accuracy: {right}/{len(refusals)}")
```

</details>

## Checkpoint

```text
G-01  correctness 1.00  exact PASS  PASS
G-02  correctness 1.00  exact PASS  PASS
G-03  correctness 1.00  exact PASS  PASS
G-04  correctness 0.00  exact FAIL  FAIL
G-05  correctness 1.00  exact PASS  PASS
G-06  correctness 1.00  exact FAIL  FAIL
G-07  correctness 0.67  exact PASS  FAIL
G-08  correctness 1.00  exact PASS  PASS
G-09  correctness 0.00  exact PASS  FAIL
G-10  correctness 1.00  exact FAIL  FAIL
G-11  correctness 1.00  exact PASS  PASS
G-12  correctness 0.00  exact FAIL  FAIL
G-13  correctness 1.00  exact PASS  PASS
G-14  correctness 1.00  exact PASS  PASS
Golden pass rate: 8/14 = 57%
  limit          3/4
  boundary       1/1
  process        1/2
  eligibility    1/4
  out_of_policy  1/2
  out_of_scope   1/1
Refusal accuracy: 2/3
```

Each layer caught something the others didn't: the exact layer caught G-06 and G-10 (correctness 1.00), correctness caught G-07 and G-09 (exact PASS). ShopHelp v1 passes **8/14 (57%)**, with **refusal accuracy 2/3**; the weakest category is **eligibility (1/4)**. Against example gates of 0.80 and 1.00, the honest recommendation is: not ready, with six product defects to fix.

## Your Turn

1. **(In class, 3 min)** Calculate G-07's F1 by hand from recall 1.00 and precision 0.50.
2. **(After class)** Change the pass threshold from 0.8 to 0.6 and rerun. Which item changes, and is that a better or worse evaluation?
3. **(After class)** Write a three-sentence evaluation summary for the product owner: the numbers, the worst category, and one limit of this evaluation.

---

## Lecture Wrap-Up: Quick Check

1. What should an LLM judge check, and what should stay in the exact layer?
2. Why was G-05's verdict rejected rather than counted?
3. Why report kappa as well as agreement?
4. What's the difference between faithfulness and relevance? Give an example that has one but not the other.
5. Why is polarity a gate in the correctness score rather than one more factor?
6. Which defects did only the exact layer catch, and which did only correctness catch?
7. The real judge agreed with the human on all 14 items. Is it ready for a release gate?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. Judge: contradictions, unsupported claims, completeness, tone. Exact: structure, IDs, defined messages, numbers.
2. Its score was 7, outside the 1-5 scale. An invalid verdict is never a pass.
3. When most items pass, two graders agree often by chance; kappa removes that.
4. Faithfulness: supported by the source; relevance: answers the question. "Standard delivery takes 3-5 business days." for a returns question is faithful but not relevant.
5. A wrong yes-or-no decision makes the whole answer wrong, whatever facts it contains.
6. Exact only: G-06, G-10. Correctness only: G-07, G-09.
7. Not yet: one run on 14 items is too little. Calibrate on more items, repeat runs (a judge is a model and varies too), and record its model and prompt version.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **LLM-as-judge** | A model that grades output against a rubric |
| **Rubric** | Numbered criteria, a scale and a pass rule |
| **Calibration** | Measuring a judge's agreement with human labels |
| **Cohen's kappa** | Agreement corrected for chance (1 perfect, 0 chance) |
| **Faithfulness** | Supported claims ÷ total claims, against the source |
| **Relevance** | Whether the answer addresses the question |
| **Precision / recall / F1** | Share of claims that are right / share of expected facts present / their harmonic mean |
| **Refusal accuracy** | Share of refusal items answered with the exact defined message |

## Summary

- **LLM-as-judge:** validate verdicts exactly and calibrate: the saved judge had 12/13 agreement, kappa 0.81, lenient on G-07; the real judge agreed 14/14, but one run on 14 items isn't enough to trust it yet.
- **Faithfulness and relevance:** G-07 0.50, G-04 and G-09 0.00, average 0.77; an off-topic reply was faithful but irrelevant.
- **Answer correctness:** golden pass rate 8/14 (57%), refusal accuracy 2/3, eligibility 1/4.
- Tomorrow: retrieval-augmented generation, hallucination types and the evaluation frameworks that automate all of this.
