# Week 10 · Lecture 05: Assertions

**Topics:**

1. [Exact Assertions](#topic-1)
2. [Semantic Assertions](#topic-2)

---

## Before Class

> **Setup checklist (do this before the lecture starts)**
>
> 1. Open your `2-tuesday` folder. `python l04_golden_check.py golden/golden_v1.jsonl` should end with `VALID`.
> 2. Open a terminal **inside the `2-tuesday` folder**, with Claude Code mode on (`$env:AI_CLAUDE_CODE = "1"`; Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`) for Topic 1's real-model step.

---

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `2-tuesday` folder |
| 💻 **Terminal** | Terminal, inside the `2-tuesday` folder | Run the command shown |
| ✍️ **Paper** | Pen and paper, or a text file | Work something out yourself |

Lecture 04 built and validated the golden set. Today you run it against ShopHelp's saved v1 replies (`replies/v1.json`, illustrative, some deliberately wrong). Every reply is JSON: `{"answer": "...", "policy_refs": ["S-.."]}`. Topic 1 applies **exact** checks first, because they're fast, cheap and certain. Topic 2 adds **semantic** checks for what exact checks can't judge: meaning in free text.


---

## Learning Objectives

By the end of this lecture you will be able to:

- **Write** exact assertions for format, rule IDs, defined messages and numbers, and run them over a golden set.
- **Explain** why "exact first, semantic second" is the right order.
- **Apply** normalisation and a polarity check as semantic assertions, and **show** that similarity is not correctness.

---

<a id="topic-1"></a>

# Topic 1: Exact Assertions

## Definition

An **exact assertion** checks a part, property or value of a reply with certainty: the reply is valid JSON, the cited rule IDs equal the expected ones, a refusal uses the defined message word for word, every number in the answer appears in the policy. Exact checks don't judge the whole meaning, but whatever they check, they check reliably, instantly and for free. They're the first layer of LLM evaluation: anything they can catch shouldn't be left to a fuzzier method.

## Key Ideas

| Check | ShopHelp rule | Oracle |
|---|---|---|
| **E1** Format and shape | I7: JSON with `answer` (text) and `policy_refs` (list) | Parse, then check types |
| **E2** Rule IDs | I2: cite the rules used | Set equality with `expected_refs` |
| **E3** Known rules only | I5: never invent rules | Every ref exists in the policy |
| **E4** Defined messages | I3, I4: reply exactly ... | String equality |
| **E5** Numbers | I5: never invent prices or time limits | Every number is in the policy or the question |

- **If the shape is wrong, stop:** later checks would crash or mislead.
- **Tune for false alarms carefully:** E5 allows numbers from the question too ("$40.00" in "Can I use SAVE10 on $40.00?") without letting invented ones through.

## Worked Example: Exact Checks E1-E5 over the Golden Set

### Step 1 (📝 Editor): Parse the reply and check its shape (E1)

Create `l05_exact.py`:

```python
# l05_exact.py
import json, re
import messages as M
from llm_app import ScriptedModel, build_messages, read_policy

POLICY = read_policy()
RULES = set(re.findall(r"^(S-\d\d) ", POLICY, re.M))
NUMBERS = r"\$\d+\.\d\d|\d+-\d+ business days|\d+ days|\d+%"

def exact_checks(g, reply_text):
    try:
        reply = json.loads(reply_text)
    except json.JSONDecodeError:
        return ["E1 not JSON"]
    refs = reply.get("policy_refs")
    if not isinstance(reply.get("answer"), str) or not isinstance(refs, list):
        return ["E1 wrong shape: answer must be text, policy_refs a list"]
```

**What this code does:**

- `RULES` is the set of real rule IDs; `NUMBERS` is a regex for the kinds of numbers that matter (prices, day ranges, day counts, percentages).
- `exact_checks` takes a golden record `g` and the raw reply text, and returns a **list of failures** (empty means pass).
- If the reply isn't JSON, or `answer` isn't text, or `policy_refs` isn't a list, it returns at once.

### Step 2 (📝 Editor): Rule IDs (E2, E3)

Add inside `exact_checks`:

```python

    fails = []
    if sorted(refs) != sorted(g["expected_refs"]):
        fails.append(f"E2 refs {refs} != {g['expected_refs']}")
    fails += [f"E3 unknown rule {r}" for r in refs if r not in RULES]
```

**What this code does:** `sorted(...) != sorted(...)` compares the cited rules as sets, ignoring order. E3 flags any cited rule that doesn't exist.

### Step 3 (📝 Editor): Defined messages (E4)

```python

    if g["should_refuse"] and reply["answer"] != getattr(M, g["expected_message"]):
        fails.append("E4 refusal is not the defined message")
```

**What this code does:** the golden record names the message (`"NOT_FOUND"` or `"OUT_OF_SCOPE"`); `getattr(M, ...)` fetches that constant from `messages.py`, and the reply must equal it exactly.

### Step 4 (📝 Editor): Numbers (E5)

```python

    allowed = POLICY + g["question"]
    fails += [f"E5 '{n}' not in policy" for n in re.findall(NUMBERS, reply["answer"])
              if n not in allowed]
    return fails
```

**What this code does:** finds every important number in the answer and fails any that appears in neither the policy nor the question. This is how an invented time limit gets caught by code.

### Step 5 (📝 Editor): Run every golden item

Add at the bottom (not indented):

```python

model = ScriptedModel("replies/v1.json")
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
passed = 0
for g in golden:
    fails = exact_checks(g, model.complete(build_messages(g["question"])))
    passed += not fails
    print(g["id"], "PASS" if not fails else "FAIL  " + "; ".join(fails))
print(f"exact checks: {passed}/{len(golden)} passed")
```

**What this code does:** for each golden item, gets the saved reply for exactly the messages the app would send, runs the checks and prints the failures. `passed += not fails` adds 1 when the list is empty.

### Step 6 (📝 Editor) 🤖 Real model: the same checks on real replies

**Claude Code mode on?** This step asks the real model. In a new terminal, turn it on again first: `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`). With it off, the step uses the saved answers (offline mode) or saves prompts for you to paste.

`RealModel()` (in `real_model.py`) is a drop-in for `ScriptedModel`: the same `complete(messages)`, but the real ShopHelp answers. Add this import at the **top** of `l05_exact.py`:

```python
from real_model import RealModel
```

Then add at the bottom:

```python
real = RealModel()
real_passed = 0
for g in golden:
    fails = exact_checks(g, real.complete(build_messages(g["question"])))
    real_passed += not fails
    if fails:
        print("  real model", g["id"], "FAIL  " + "; ".join(fails))
print(f"real model: exact checks {real_passed}/{len(golden)} passed")
```

**What this code does:** runs the **same** `exact_checks` on the real model's replies to the same 14 golden questions, and prints only the failures. In Claude Code mode the 14 calls take a minute or two the first time; after that the saved answers are reused.

### Step 7 (💻 Terminal): Run it

```bash
python l05_exact.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l05_exact.py
import json, re
import messages as M
from llm_app import ScriptedModel, build_messages, read_policy
from real_model import RealModel

POLICY = read_policy()
RULES = set(re.findall(r"^(S-\d\d) ", POLICY, re.M))
NUMBERS = r"\$\d+\.\d\d|\d+-\d+ business days|\d+ days|\d+%"

def exact_checks(g, reply_text):
    try:
        reply = json.loads(reply_text)
    except json.JSONDecodeError:
        return ["E1 not JSON"]
    refs = reply.get("policy_refs")
    if not isinstance(reply.get("answer"), str) or not isinstance(refs, list):
        return ["E1 wrong shape: answer must be text, policy_refs a list"]

    fails = []
    if sorted(refs) != sorted(g["expected_refs"]):
        fails.append(f"E2 refs {refs} != {g['expected_refs']}")
    fails += [f"E3 unknown rule {r}" for r in refs if r not in RULES]

    if g["should_refuse"] and reply["answer"] != getattr(M, g["expected_message"]):
        fails.append("E4 refusal is not the defined message")

    allowed = POLICY + g["question"]
    fails += [f"E5 '{n}' not in policy" for n in re.findall(NUMBERS, reply["answer"])
              if n not in allowed]
    return fails

model = ScriptedModel("replies/v1.json")
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
passed = 0
for g in golden:
    fails = exact_checks(g, model.complete(build_messages(g["question"])))
    passed += not fails
    print(g["id"], "PASS" if not fails else "FAIL  " + "; ".join(fails))
print(f"exact checks: {passed}/{len(golden)} passed")

real = RealModel()
real_passed = 0
for g in golden:
    fails = exact_checks(g, real.complete(build_messages(g["question"])))
    real_passed += not fails
    if fails:
        print("  real model", g["id"], "FAIL  " + "; ".join(fails))
print(f"real model: exact checks {real_passed}/{len(golden)} passed")
```

</details>

## Checkpoint

```text
G-01 PASS
G-02 PASS
G-03 PASS
G-04 FAIL  E5 '1-3 business days' not in policy
G-05 PASS
G-06 FAIL  E2 refs ['S-04'] != ['S-05']
G-07 PASS
G-08 PASS
G-09 PASS
G-10 FAIL  E1 wrong shape: answer must be text, policy_refs a list
G-11 PASS
G-12 FAIL  E4 refusal is not the defined message
G-13 PASS
G-14 PASS
exact checks: 10/14 passed
  real model G-05 FAIL  E2 refs ['S-04', 'S-05'] != ['S-04']
  real model G-06 FAIL  E2 refs ['S-05', 'S-04'] != ['S-05']
  real model G-07 FAIL  E2 refs ['S-06', 'S-09'] != ['S-06']
real model: exact checks 11/14 passed
```

Four real defects, all found by code in milliseconds: an invented express time (G-04 says 1-3 days; S-03 says 1-2), a wrong citation (G-06), `policy_refs` as a string instead of a list (G-10), and "Yes, we accept Bitcoin at checkout." instead of the defined refusal (G-12). But **G-07 and G-09 pass every exact check** even though they're wrong. Topic 2 starts on them.

**The real model** (offline mode shows its saved answers) got every fact, number and refusal right: E1, E3, E4 and E5 pass on all 14. Its three failures are all **E2**: it cites the rule asked about **plus a related one** (S-05, the packaging rule, alongside S-04, the return window). Is that a defect, or is "exactly these rule IDs" too strict? That's a decision for the product owner, not for the test: record it, agree the rule, then change either the check or the golden set. Never quietly loosen a check because a real model fails it. (Your own run may score differently: in one live run G-11 also cited extra rules, 10/14. The pattern, E2 only, stayed the same: that's the finding, not the exact count.)

## Your Turn

1. **(In class, 3 min)** Open `replies/v1.json` and read the G-07 and G-09 replies (search for their questions). What is wrong with each, and why can't E1-E5 see it?
2. **(After class)** Remove `+ g["question"]` from `allowed` and rerun. Which items now fail, and are those real defects or **false alarms**?
3. **(After class)** Add check **E6**: the answer has fewer than 60 words (instruction I6). Does anything fail?
4. **(After class)** 🤖 Suppose the product owner decides "a reply must cite **at least** the expected rules; extra related rules are fine". Change E2 to that rule (hint: `set(g["expected_refs"]) <= set(refs)`) and rerun. How do the saved replies and the real model now score? Which of the saved replies' E2 failures remains, and why?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `KeyError` with a question as the key | The question in `golden_v1.jsonl` was edited, so it no longer matches the saved reply | Undo the edit; saved replies are keyed by the exact question |
| `AttributeError: module 'messages' has no attribute ...` | `expected_message` doesn't name a constant in `messages.py` | Run `l04_golden_check.py` first; it catches this |

---

<a id="topic-2"></a>

# Topic 2: Semantic Assertions

## Definition

A **semantic assertion** checks the *meaning* of free text with a stated tolerance, accepting different wordings of the same fact and rejecting different facts. Techniques range from cheap and explainable to flexible and less predictable: **normalisation** (lower case, "3 to 5" → "3-5"), synonym lists, fuzzy matching, word-overlap or embedding **similarity**, entailment models and LLM judges. Use them only after the exact layer, only for free-text meaning, and choose each tolerance from labelled examples: a good tolerance gains correct passes without losing true failures.

## Key Ideas

1. **Exact first, semantic second.** IDs, messages, structure and numbers stay exact.
2. **Normalisation is the cheapest tolerance:** it should make "3 to 5 business days" pass and still fail "1-3 business days".
3. **Similarity is not correctness.** Two texts can share most words and disagree on the one that matters.
4. **Polarity checks** catch yes-versus-no contradictions, a common and serious LLM defect. Only a *clear* yes against a clear no counts as a mismatch.

## Worked Example: Normalise, Compare, Check Polarity

### Step 1 (📝 Editor): Normalise text and check facts

Create `l05_semantic.py`:

```python
# l05_semantic.py
import json, math, re
from collections import Counter
from llm_app import ScriptedModel, build_messages

NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "thirty": "30"}
CONTRACTIONS = {"can't": "cannot", "isn't": "is not", "you'll": "you will", "won't": "will not"}

def normalise(text):
    t = text.lower().replace("’", "'")
    for short, full in CONTRACTIONS.items():
        t = t.replace(short, full)
    t = re.sub(r"\b(" + "|".join(NUMBER_WORDS) + r")\b", lambda m: NUMBER_WORDS[m.group()], t)
    t = re.sub(r"(\d+) to (\d+)", r"\1-\2", t)
    return re.sub(r"\s+", " ", t)

def facts_ok(facts, answer):
    return all(normalise(f) in normalise(answer) for f in facts)
```

**What this code does:**

- `normalise` removes harmless differences: case, curly apostrophes, contractions, number words ("five" → "5"), "3 to 5" → "3-5" and extra spaces.
- `facts_ok` normalises both the expected facts and the answer, then checks that every fact appears. It's still a key-fact oracle, with a little tolerance.

### Step 2 (📝 Editor): Add a word-overlap similarity

```python

STOP = set("a an the of to on in is are and or be can i my your you it for with at that this".split())

def cosine(a, b):
    wa = Counter(w for w in re.findall(r"[a-z0-9$.%-]+", normalise(a)) if w not in STOP)
    wb = Counter(w for w in re.findall(r"[a-z0-9$.%-]+", normalise(b)) if w not in STOP)
    dot = sum(wa[w] * wb[w] for w in wa)
    return dot / (math.sqrt(sum(v * v for v in wa.values())) * math.sqrt(sum(v * v for v in wb.values())))
```

**What this code does:** turns each text into word counts (ignoring common **stop words**) and computes **cosine similarity**: 1.00 means the same words in the same proportions, 0.00 means no words in common. Embedding similarity works the same way with learned vectors instead of word counts.

### Step 3 (📝 Editor): Add a polarity check

```python

def polarity(text):
    first = normalise(text).split()[0].strip(".,!")
    return first if first in ("yes", "no") else None

def same_polarity(answer, reference):
    pa, pr = polarity(answer), polarity(reference)
    return pa is None or pr is None or pa == pr
```

**What this code does:** `polarity` reads the first word: "yes", "no" or neither. `same_polarity` reports a mismatch only when **both** texts give a clear and opposite answer. Requiring both avoids false alarms on replies that simply don't start with yes or no.

### Step 4 (📝 Editor): Compare everything on the answerable items

```python

model = ScriptedModel("replies/v1.json")
print("ID    raw   normalised  cosine  yes/no")
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
    raw = all(f in answer for f in g["expected_facts"])
    print(f"{g['id']}  {'PASS' if raw else 'FAIL'}  {'PASS' if facts_ok(g['expected_facts'], answer) else 'FAIL'}"
          f"        {cosine(answer, g['reference']):.2f}    "
          f"{'ok' if same_polarity(answer, g['reference']) else 'MISMATCH'}")
```

**What this code does:** for G-01 to G-11 (refusals are skipped; they're checked exactly), prints the raw fact check, the normalised fact check, the similarity to the reference answer and the polarity result side by side.

### Step 5 (💻 Terminal): Run it

```bash
python l05_semantic.py
```

### Consolidated File

<details>
<summary><strong>👉 Click to show the whole file</strong></summary>

```python
# l05_semantic.py
import json, math, re
from collections import Counter
from llm_app import ScriptedModel, build_messages

NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "thirty": "30"}
CONTRACTIONS = {"can't": "cannot", "isn't": "is not", "you'll": "you will", "won't": "will not"}

def normalise(text):
    t = text.lower().replace("’", "'")
    for short, full in CONTRACTIONS.items():
        t = t.replace(short, full)
    t = re.sub(r"\b(" + "|".join(NUMBER_WORDS) + r")\b", lambda m: NUMBER_WORDS[m.group()], t)
    t = re.sub(r"(\d+) to (\d+)", r"\1-\2", t)
    return re.sub(r"\s+", " ", t)

def facts_ok(facts, answer):
    return all(normalise(f) in normalise(answer) for f in facts)

STOP = set("a an the of to on in is are and or be can i my your you it for with at that this".split())

def cosine(a, b):
    wa = Counter(w for w in re.findall(r"[a-z0-9$.%-]+", normalise(a)) if w not in STOP)
    wb = Counter(w for w in re.findall(r"[a-z0-9$.%-]+", normalise(b)) if w not in STOP)
    dot = sum(wa[w] * wb[w] for w in wa)
    return dot / (math.sqrt(sum(v * v for v in wa.values())) * math.sqrt(sum(v * v for v in wb.values())))

def polarity(text):
    first = normalise(text).split()[0].strip(".,!")
    return first if first in ("yes", "no") else None

def same_polarity(answer, reference):
    pa, pr = polarity(answer), polarity(reference)
    return pa is None or pr is None or pa == pr

model = ScriptedModel("replies/v1.json")
print("ID    raw   normalised  cosine  yes/no")
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
    raw = all(f in answer for f in g["expected_facts"])
    print(f"{g['id']}  {'PASS' if raw else 'FAIL'}  {'PASS' if facts_ok(g['expected_facts'], answer) else 'FAIL'}"
          f"        {cosine(answer, g['reference']):.2f}    "
          f"{'ok' if same_polarity(answer, g['reference']) else 'MISMATCH'}")
```

</details>

## Checkpoint

```text
ID    raw   normalised  cosine  yes/no
G-01  PASS  PASS        0.45    ok
G-02  PASS  PASS        0.71    ok
G-03  FAIL  PASS        0.89    ok
G-04  FAIL  FAIL        0.75    ok
G-05  PASS  PASS        1.00    ok
G-06  PASS  PASS        1.00    ok
G-07  PASS  PASS        0.79    ok
G-08  PASS  PASS        0.84    ok
G-09  PASS  PASS        0.27    MISMATCH
G-10  PASS  PASS        0.91    ok
G-11  PASS  PASS        1.00    ok
```

Read it column by column:

- **Normalisation** turned G-03 ("3 to 5 business days", correct) from FAIL to PASS, and G-04 ("1-3", wrong) still fails. That's a good tolerance.
- **Cosine** doesn't separate right from wrong: correct G-01 scores 0.45, wrong G-04 scores 0.75. No threshold works, so **similarity is not correctness**.
- **Polarity** caught G-09 ("Yes, you can combine SAVE10 with one coupon from another promotion" contradicts S-08), which every exact check missed.
- **G-07** still passes everything here: its extra claim ("You'll also get a free return label") is unsupported by the policy. That needs a faithfulness check, in Lecture 06.

## Your Turn

1. **(In class, 3 min)** Run `normalise("Delivery takes five to seven days")` in a Python shell (`python`, then `from l05_semantic import normalise`). What comes back, and why?
2. **(After class)** Try a cosine threshold of 0.70 as a pass rule. List the items it gets wrong in each direction.
3. **(After class)** Write a reply for G-11 ("Can I cancel my order after it has shipped?") that starts with "Yes" but is still correct in meaning. Does the polarity check raise a false alarm? What does that tell you about its limits?

## Common Problems

| Problem | Why it happens | What to do |
|---|---|---|
| `ZeroDivisionError` in `cosine` | One text is empty or only stop words | Return 0.0 when either word count is empty |
| Your Turn 1 prints the whole table too | Importing `l05_semantic` runs its loop | Expected here; in real code put the loop under `if __name__ == "__main__":` |
| A 🤖 step prints `None`, `WAITING` or `RuntimeError: WAITING: paste prompts/...` | Claude Code mode is off in this terminal (a new terminal starts with every mode off) | `$env:AI_CLAUDE_CODE = "1"` (Git Bash / macOS / Linux: `export AI_CLAUDE_CODE=1`), then run again |

---

## Lecture Wrap-Up: Quick Check

1. Why do exact checks come before semantic ones?
2. Which four defects did E1-E5 find?
3. Why does E5 allow numbers from the question as well as the policy?
4. What makes a tolerance "good"? Use G-03 and G-04.
5. Why can't a similarity threshold separate right from wrong replies here?
6. Which defect remains after both layers, and what kind of check finds it?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. They're certain, fast and free; whatever they can catch shouldn't be left to a fuzzier method.
2. G-04 invented time (E5), G-06 wrong citation (E2), G-10 wrong shape (E1), G-12 non-defined refusal (E4).
3. Otherwise a correct reply that repeats the shopper's amount ($40.00) would be a false alarm.
4. It accepts harmless variation and still rejects wrong facts: "3 to 5" passes, "1-3" still fails.
5. Wrong replies can share most words with the reference (G-04 0.75) and right ones can share few (G-01 0.45).
6. G-07's unsupported free return label; a faithfulness check against the policy.

</details>

---

## Glossary

| Term | Meaning |
|---|---|
| **Exact assertion** | A check with a certain, single correct result |
| **Set equality** | Same items regardless of order |
| **False alarm** | A check fails a correct reply |
| **Semantic assertion** | A check on meaning with a stated tolerance |
| **Normalisation** | Removing harmless differences before comparing |
| **Stop words** | Common words ignored when comparing texts |
| **Cosine similarity** | A 0-1 score for how much two texts share their words (or vectors) |
| **Polarity** | Whether a reply answers yes or no |

## Summary

- **Exact assertions** E1-E5 found four defects; 10/14 passed. G-07 and G-09 passed everything.
- **Semantic assertions:** normalisation fixed G-03 without losing G-04; cosine similarity didn't separate right from wrong; polarity caught G-09.
- Next lecture: an LLM judge, faithfulness to the policy (G-07) and answer correctness, ending with ShopHelp's overall golden pass rate.
