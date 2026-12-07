# Requirements Enhancement Agent

> **Goes with:** Lecture 03 (*From Requirements to Test Cases*), Topic 2, handout `03-from-requirements-to-test-cases.md`. **Folder:** `week09/03-from-requirements-to-test-cases/`. **Files:** `requirements.py` (built in the lecture); `enhancer.md`, `po_answers.json` (starter); `rewrite_check_extra.py` (this lesson only).
> Every file named here is in that folder. This lesson explains the *why*; the handout has the step-by-step *how*.

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** the split of work: the agent proposes, the person decides, code checks and applies.
- **Explain** why invention is the biggest risk of a rewriting agent.
- **Work out by hand** which numbers rule E2 allows in a rewritten criterion.
- **Name** what `check_rewrite` can't catch, and who must.
- **Explain** why an improved story is saved as a new version, never over the old one.

## Why This Matters

After lesson 01, US-311 is stuck in WAITING_FOR_PO with a good question: *what is the maximum time, in seconds?* Suppose the PO answers in a chat message: "2 seconds after they press Search." Now what? The story file still says "fast". The designer reads the story file, not the chat. Somebody has to turn the answer into a clear criterion.

That rewriting is boring, and an agent can do it quickly. But an agent that rewrites requirements has a dangerous kind of power: anything it writes becomes **the requirement** for every test after it. A rewrite that quietly adds "for up to 10,000 products" has made up a rule nobody asked for, and every later test checks it faithfully. This lesson is about getting the speed without handing over the decisions.

## The Concept

### 1. Analysis versus enhancement

| | Analyst (lesson 01) | Enhancer (now) |
|---|---|---|
| Reads | The story | The story **and** the PO's answers |
| Writes | Questions | New wording for the criteria |
| Can it change the requirement? | No | Yes, so it needs the tightest rules |
| Instructions | `analyst.md` (A1–A5) | `enhancer.md` (E1–E4) |

A **requirements enhancement agent** rewrites a story's acceptance criteria so every one can be tested, using **only** the PO's answers as new facts.

### 2. Agent proposes, person decides, code applies

The work is split three ways, and each part goes to whoever is best at it:

- **The person decides the facts.** The PO's answers live in `po_answers.json`. They are the **only** new information allowed in.
- **The agent proposes the wording.** Turning "2 seconds after they press Search" into a clean criterion is a language job, which models are good at.
- **Code checks and applies.** `check_rewrite` checks the rules it can, and only then does `improve()` write the new version.

**Analogy: a secretary typing up meeting minutes.** The meeting made the decisions. The secretary writes them up clearly, but must not add a decision nobody made, however sensible it sounds. Someone at the meeting signs the minutes before they count.

### 3. The PO's answers are data, not chat

`po_answers.json` stores one answer per story and AC id:

```json
{
  "US-205": {
    "AC4": "A second coupon is rejected: the message \"Only one coupon per order\" is shown and the first coupon stays applied."
  },
  "US-311": {
    "AC1": "Search results must appear within 2 seconds after the shopper presses Search."
  }
}
```

Keeping answers in a file, not in someone's inbox, means code can read them, the enhancer can be given exactly them, and later anyone can see **who decided what**. US-313 has no entry: the PO hasn't answered yet, so `improve()` leaves it in WAITING_FOR_PO and never calls the enhancer.

### 4. The instructions

`enhancer.md` has four rules:

```text
- [E1] Keep every AC id. Do not add or remove criteria.
- [E2] Use only facts from the story and the product owner's answers.
  Never add a number, limit or message that nobody gave.
- [E3] Change only the criteria the answers are about. Copy every other criterion exactly.
- [E4] Copy messages exactly, inside double quotes.
```

E1 keeps the IDs stable, so traceability (AC4 → TC-205-04 → a test) survives the rewrite. E2 is the anti-invention rule. E3 keeps the change small and reviewable. E4 matters because Lecture 04's tests will compare messages character by character.

### 5. The biggest risk: invention

Language models are trained to be helpful, and "helpful" often means **filling gaps**. Asked to make "within 2 seconds" more precise, a model may add the catalogue size, the network speed or a percentile, because real performance requirements usually have them. Each addition sounds professional. None was decided by anyone.

Practice mode shows exactly this. With `$env:AI_OFFLINE = "trouble"`, the enhancer's reply for US-311 is:

```text
Search results appear within 2 seconds after the shopper presses Search, for a catalogue of up to 10,000 products.
```

"2 seconds" came from the PO. "10,000 products" came from nowhere. The gate's job is to notice.

### 6. The gate: `check_rewrite`

```python
def check_rewrite(story, answers, new_acs):
    """Gate for the enhancer: rules E1-E3 from enhancer.md."""
    problems = []
    old_acs = {ac["id"]: ac["text"] for ac in story["acceptance_criteria"]}
    if sorted(new_acs) != sorted(old_acs):
        problems.append("E1: the AC ids changed")
    allowed = numbers_in(" ".join(old_acs.values()) + " " + " ".join(answers.values()))
    for ac_id, text in new_acs.items():
        for number in sorted(numbers_in(text) - allowed):
            problems.append(f"E2: {ac_id} has the number {number}, which nobody gave")
        if ac_id not in answers and text != old_acs.get(ac_id):
            problems.append(f"E3: {ac_id} was changed, but the PO didn't answer about it")
    return problems
```

- **E1** compares the sorted lists of AC ids, old and new.
- **E2** builds an **allowed** set: every number in the old story plus every number in the PO's answers. Any number in the new text that isn't allowed is reported. `numbers_in` (ready-made in `agents.py`) returns each word that contains a digit, with `$`, `%` and punctuation stripped from the ends.
- **E3** compares text **exactly**: a criterion the PO didn't answer about must be unchanged, character for character.

**Work E2 by hand for US-311.** Old AC1: "Search results should appear fast." has no numbers. The PO's answer has one: `2`. So `allowed = {"2"}`. The practice-mode text contains `2` and `10,000`, so `10,000` is reported:

```text
US-311 | FAILED | enhancer: E2: AC1 has the number 10,000, which nobody gave
```

E4 isn't checked in code. A message copied with one word changed passes the gate, and Lecture 04's tests would then fail on a correct shop. A person reading the new criteria catches it.

### 7. What the gate can't see

E2 checks **numbers** because numbers are easy to find in text. Inventions without numbers slip through:

- **New behaviour in words.** "...and a confirmation email is sent." No number, so E2 is silent.
- **The opposite of the answer.** In a test copy, an enhancer reply for US-205 AC4 that says "the first coupon **is removed**" (the PO said it *stays applied*) passed all three checks: the IDs match, no new numbers, and AC4 was answered, so E3 allows a change.
- **A moved boundary.** "Orders **over** $100" rewritten as "orders of $100 **or more**". Same number, different rule: an order of exactly $100.00 now qualifies.

**An illustrative scenario** (invented for this course): a team let "pure rewording" rewrites through without review, because a number check passed. One of them was exactly that "over" → "or more" change. It took a customer complaint to find it. After that, a person read every rewrite. **The gate narrows what a person must check; it doesn't replace them.**

### 8. A new version, never an overwrite

When the gate passes, `improve()` saves the result as a **new file**:

```python
    v2 = dict(story, version="v2",
              acceptance_criteria=[{"id": ac_id, "text": text} for ac_id, text in new_acs.items()])
    write_file(f"stories_v2/{sid}.json", json.dumps(v2, indent=2))
    return "IMPROVED", f"stories_v2/{sid}.json"
```

`dict(story, version="v2", ...)` copies the story with two fields replaced, the same trick as Monday's `dict(tc, priority=...)`. The original in `stories/` is untouched. Three reasons this matters:

1. **You can see what changed.** Compare the two files (in VS Code: right-click one, *Select for Compare*, then right-click the other, *Compare with Selected*). Only the answered criterion should differ.
2. **You can undo.** A bad rewrite is a deleted file, not a lost requirement.
3. **Later outputs can say which version they came from.** Lesson 03 records `"story_version": "v2"` in every design.

In offline mode, the full run now prints:

```text
US-205 | IMPROVED | stories_v2/US-205.json
US-311 | IMPROVED | stories_v2/US-311.json
US-312 | CLEAR | every criterion can be tested
US-313 | WAITING_FOR_PO | AC1: What exactly should a guest see after entering a valid order number?
US-315 | CLEAR | every criterion can be tested
```

### 9. When a requirement changes, everything made from it is stale

US-205 v2 is now the story. Monday's design for US-205 was made from v1: it covered AC4 with a **question only**. That question has now been answered. A design made from v1 is a design for a story that no longer exists. The general rule: **when a requirement changes, everything made from it must be made again.** Lesson 03 runs the designer on v2; on Thursday, the pipeline reruns automatically when files change.

### 10. When not to use an enhancer

- **The PO writes well and answers in one line.** Then the PO can update the story directly; the analyst's questions are enough.
- **Legal or regulatory wording.** Words there are chosen for reasons not visible in the text. Suggestions to a specialist, at most.
- **Nobody will review.** An unreviewed enhancer is worse than none, because its output **looks** reviewed.

### 11. Worked example: what changed, and five rewrites

Section 7 listed what `check_rewrite` can't see. This lesson-only script shows it on real text: first what the enhancer actually changed in v2, then the gate on five rewrites written by hand, then a stricter **hint** that looks for new words. Run it after `python requirements.py` has written `stories_v2/` (offline):

```python
# rewrite_check_extra.py - what changed in v2, and what check_rewrite can and can't see
import difflib
import json

from requirements import PO_ANSWERS, check_rewrite


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# 1. Word-by-word differences between v1 and v2 ([-removed-] {+added+})
print("1. What the enhancer changed")
for sid in ["US-205", "US-311"]:
    v1, v2 = load(f"stories/{sid}.json"), load(f"stories_v2/{sid}.json")
    for old, new in zip(v1["acceptance_criteria"], v2["acceptance_criteria"]):
        if old["text"] == new["text"]:
            print(f"   {sid} {old['id']}: unchanged")
            continue
        a, b = old["text"].split(), new["text"].split()
        words = []
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
            if op in ("delete", "replace"):
                words.append("[-" + " ".join(a[i1:i2]) + "-]")
            if op in ("insert", "replace"):
                words.append("{+" + " ".join(b[j1:j2]) + "+}")
            if op == "equal":
                words.extend(a[i1:i2])
        print(f"   {sid} {old['id']}: {' '.join(words)}")

# 2. Rewrites written by hand, checked by the gate
us_205, us_311, us_312 = load("stories/US-205.json"), load("stories/US-311.json"), load("stories/US-312.json")
acs_205 = {ac["id"]: ac["text"] for ac in us_205["acceptance_criteria"]}
acs_312 = {ac["id"]: ac["text"] for ac in us_312["acceptance_criteria"]}
GIVEN_AC4 = "Only one coupon per order: entering a second coupon shows \"Only one coupon per order\" and the first coupon stays applied."
CASES = [
    ("an invented number", us_311, PO_ANSWERS["US-311"],
     {"AC1": "Search results appear within 2 seconds, for up to 10,000 products."}),
    ("new behaviour in words", us_205, PO_ANSWERS["US-205"],
     dict(acs_205, AC4=GIVEN_AC4[:-1] + ", and an email is sent to the shopper.")),
    ("the opposite of the answer", us_205, PO_ANSWERS["US-205"],
     dict(acs_205, AC4=GIVEN_AC4.replace("stays applied", "is removed"))),
    ("a full stop lost on AC2", us_205, PO_ANSWERS["US-205"],
     dict(acs_205, AC4=GIVEN_AC4, AC2=acs_205["AC2"].rstrip("."))),
    ("a moved boundary (pretend the PO answered AC1)", us_312,
     {"AC1": "Yes, 10 items means 10 units in the cart."},
     dict(acs_312, AC1="Orders of more than 10 items get free gift wrap.")),
]
print("2. check_rewrite on hand-made rewrites")
for name, story, answers, new_acs in CASES:
    print(f"   {name}: {check_rewrite(story, answers, new_acs) or 'no problems'}")


# 3. A stricter hint: words in the new text that are in neither the story nor the answers
def new_words(story, answers, new_acs):
    known = " ".join(ac["text"] for ac in story["acceptance_criteria"]) + " " + " ".join(answers.values())
    known = {w.strip('.,:;"()').lower() for w in known.split()}
    found = []
    for text in new_acs.values():
        found += [w.strip('.,:;"()') for w in text.split() if w.strip('.,:;"()').lower() not in known]
    return found


print("3. New-word hint (for a person to read, not a gate)")
print(f"   the real v2 of US-205: {new_words(us_205, PO_ANSWERS['US-205'], {ac['id']: ac['text'] for ac in load('stories_v2/US-205.json')['acceptance_criteria']})}")
for name, story, answers, new_acs in CASES:
    print(f"   {name}: {new_words(story, answers, new_acs)}")
```

**What this code does:**

- **Part 1** compares each criterion of v1 and v2 word by word, with Python's `difflib`. Removed words are shown as `[-...-]`, added words as `{+...+}`.
- **Part 2** runs your `check_rewrite` on five rewrites. Each case gives the story, the PO's answers and the new criteria, exactly what `improve()` gives the gate. The last case pretends the PO had answered US-312's AC1, so that E3 allows a change there.
- **Part 3** lists the words in each rewrite that appear neither in the old story nor in the PO's answers.

`python rewrite_check_extra.py` prints:

```text
1. What the enhancer changed
   US-205 AC1: unchanged
   US-205 AC2: unchanged
   US-205 AC3: unchanged
   US-205 AC4: Only one coupon per [-order.-] {+order: entering a second coupon shows "Only one coupon per order" and the first coupon stays applied.+}
   US-311 AC1: Search results [-should-] appear [-fast.-] {+within 2 seconds after the shopper presses Search.+}
2. check_rewrite on hand-made rewrites
   an invented number: ['E2: AC1 has the number 10,000, which nobody gave']
   new behaviour in words: no problems
   the opposite of the answer: no problems
   a full stop lost on AC2: ["E3: AC2 was changed, but the PO didn't answer about it"]
   a moved boundary (pretend the PO answered AC1): no problems
3. New-word hint (for a person to read, not a gate)
   the real v2 of US-205: ['entering', 'shows']
   an invented number: ['for', 'up', 'to', '10,000', 'products']
   new behaviour in words: ['entering', 'shows', 'an', 'email', 'sent', 'shopper']
   the opposite of the answer: ['entering', 'shows', 'removed']
   a full stop lost on AC2: ['entering', 'shows']
   a moved boundary (pretend the PO answered AC1): ['than']
```

### 12. Reading part 1: a diff is the reviewer's view

The diff shows exactly what a person has to approve, and nothing else:

- **US-205:** AC1, AC2 and AC3 are unchanged, character for character (that's E3 working). AC4 keeps its first words, *"Only one coupon per"*, and adds the PO's decision: the message in quotes and *"the first coupon stays applied"*.
- **US-311:** two words go (*should*, *fast.*) and the PO's answer comes in. "Should" became "appear", which is a small change of tone: the v2 criterion states what happens instead of what ought to.

Compare that with reading the two files side by side and hunting for differences. On a story with ten criteria, the diff turns a five-minute read into a ten-second one, and the reviewer's attention goes where it's needed. That's the third reason in Section 8 for keeping v1 next to v2: **you can only diff what you kept.**

### 13. Reading part 2: what the gate catches and what it doesn't

| Rewrite | Gate | What a person sees |
|---|---|---|
| An invented number (10,000 products) | **E2** | Caught: the number came from nowhere |
| New behaviour in words (an email is sent) | no problems | A requirement nobody asked for |
| The opposite of the answer (first coupon **removed**) | no problems | The PO said *stays applied* |
| A full stop lost on AC2 | **E3** | Caught, even though nothing important changed |
| A moved boundary (10 **or more** → **more than** 10) | no problems | An order of exactly 10 items no longer qualifies |

Two of the five are caught. Notice which ones: the gate catches the **easiest** problem to find (a number) and the **least harmful** one (a full stop). The three it misses all change what the product does. That isn't a flaw in `check_rewrite`; it's what text rules can do. Meaning needs a reader.

The moved boundary deserves a second look, because it's the one most likely to survive a quick review. "Orders of more than 10 items" reads naturally. Only someone who knows that "10 or more" includes 10 and "more than 10" doesn't will notice. And the change would flow all the way down: the designer would move the boundary test to 11 items, the data planner would use 11, and every generated test would pass on a shop that wrongly refuses gift wrap at exactly 10. Lesson 03's boundary tests can only protect a boundary the requirement still has.

### 14. Reading part 3: a hint that catches more, at a price

The new-word hint flags something in every case:

- It **catches all three** of the gate's misses: `email`, `sent` and `shopper` for the invented behaviour, `removed` for the opposite answer, and `than` for the moved boundary.
- But it also flags `entering` and `shows` in **every** US-205 case, including the real, correct v2. Those words are just how the enhancer phrased the PO's answer.

That's the usual trade-off: a looser check catches more and flags more noise. Here the noise is small and the same every time, so a reviewer quickly learns to skip `entering, shows` and look at the rest. That makes it a good **hint**: run it, show its words next to the diff, and let a person decide in seconds. As a **gate**, it would fail the correct v2 of US-205, so it can't be one.

A stronger design asks the enhancer to say where each change came from. For example, the reply could include, for each changed criterion, the AC id of the PO answer it used. Then code can check that every changed criterion names an answer, and a person compares each new text with **one** answer instead of the whole story. (This is a design idea, not run in this session: `enhancer.md` and `check_rewrite` don't do this.)

### 15. When the PO changes their mind

Versions don't stop at v2. Suppose the PO later decides that a second coupon **replaces** the first. What should happen?

1. The answer changes **in `po_answers.json`**, never by editing `stories_v2/US-205.json` by hand. The file is the record of who decided what.
2. The enhancer runs again, and the result is a **new** version, v3, next to v1 and v2.
3. Everything made from v2 is now stale (lesson 03): the design, the data, the generated tests.

In this course's code, `improve()` always writes `"version": "v2"` and overwrites `stories_v2/US-205.json`, so a second change would replace v2 rather than add v3. That's fine for one round of answers in class. A real pipeline numbers versions automatically and keeps them all, so that any test can be traced to the exact wording it was built from.

### 16. Common mistakes and how to spot them

- **Treating the gate as approval.** Symptom: "E1–E3 passed, so it's right." Fix: a person reads every rewritten criterion against the answer.
- **Answers in chat, not in the file.** Symptom: rewrites based on what someone remembers. Fix: `po_answers.json` is the only source of new facts.
- **Overwriting the original.** Symptom: nothing to compare with. Fix: write to `stories_v2/`.
- **Tiny unintended edits.** Symptom: E3 on a criterion that "looks the same". Fix: that's a real change (a lost full stop counts).
- **Forgetting stale outputs.** Symptom: v1 designs used with v2 stories. Fix: rerun everything made from the story.
- **Reviewing whole files.** Symptom: a small, harmful change missed in a long story. Fix: review the diff of v1 and v2.
- **Missing a moved boundary.** Symptom: "or more" became "more than", and every later test agrees with the new wording. Fix: read boundary words in every rewrite.

## Practice Exercises

All exercises use your `03-from-requirements-to-test-cases` folder, after Topic 2. Use offline mode (`$env:AI_OFFLINE = "1"`) unless stated. Back up any file you change and restore it afterwards.

**Exercise 1: The allowed set (easy, ✍️).** Work out `allowed` for US-205 by hand: every word with a digit in its four ACs and the PO's AC4 answer. (Hint: `SAVE10` counts.) Would the number `15` in a new AC1 be reported? Would `$50`?

**Exercise 2: What changed? (easy).** Compare `stories/US-205.json` with `stories_v2/US-205.json` (Section 8). Which criterion changed? Underline the words that came from the PO's answer. Is anything there that the PO didn't say?

**Exercise 3: A lost full stop (medium).** In `saved_replies/enhancer/US-205.txt`, delete the full stop at the end of AC3's text. Predict the US-205 line, then run `python requirements.py`. Restore the file.

**Exercise 4: Be the PO (medium, 🤖 Claude).** Add an answer for US-313 AC1 to `po_answers.json` (you decide what a guest sees). Run `python requirements.py` in Claude Code mode. Is US-313 now IMPROVED? Read its new AC1 in `stories_v2/US-313.json` word by word: did the enhancer add anything you didn't say? Would E2 have caught it?

**Exercise 5: Slip past the gate (harder).** In `saved_replies/enhancer/US-205.txt`, change AC4's "the first coupon stays applied" to "the first coupon is removed". Run the offline chain. Which state does US-205 get? Then write, in plain English, a check that **would** catch it, and one rewrite your check would still miss.

**Exercise 6: Predict the gate (easy, ✍️).** Before running anything, predict the gate's result for these US-205 rewrites of AC4: (a) the PO's answer with `"Only one coupon per order!"` (an exclamation mark added inside the message); (b) the answer plus *"within 5 seconds"*; (c) the answer with AC3 also shortened to *"Unknown codes show an error."* Add them to `CASES` and check.

**Exercise 7: Diff your own rewrite (medium).** Add an answer for US-313 to a copy of `po_answers.json` (`po_answers_mine.json`, never the starter file), write the rewrite you'd expect, and run part 1's diff code on the two texts. Is every added word from your answer?

**Exercise 8: Make the hint quieter (medium).** In a copy of `rewrite_check_extra.py`, ignore words of three letters or fewer and the words `entering` and `shows`. Run part 3 again. Which of the three real problems does the quieter hint still catch? Was the quieter version worth it?

**Exercise 9: A boundary check (harder).** Write a lesson-only function that compares the boundary words in old and new text (`or more`, `or less`, `more than`, `less than`, `under`, `over`, `up to`, `at least`) and reports any that changed. Run it on the moved-boundary case. Would you make it a gate or a hint? Why?

## Knowledge Check

1. In the enhancer step, who proposes, who decides, and who applies?
2. Why is invention the biggest risk of a rewriting agent?
3. How does E2 decide whether a number is allowed?
4. Give two kinds of invention that E2 can't catch.
5. Why is the improved story saved in `stories_v2/` instead of over `stories/`?
6. Why does US-313 never reach the enhancer in offline mode?
7. In part 1, which criteria changed in US-205's v2, and what proves the others didn't?
8. Of the five hand-made rewrites, which did the gate catch, and why are those the least worrying?
9. Why is "10 or more items" → "more than 10 items" dangerous for every step after the enhancer?
10. Why is the new-word check a hint and not a gate?
11. The PO changes an answer. Where does the change go, and what happens to the design and tests?

<details>
<summary><strong>👉 Click to show the answers</strong></summary>

1. The agent proposes the wording, the PO decides the facts (`po_answers.json`), and code checks (`check_rewrite`) and applies (writes v2).
2. Whatever it writes becomes the requirement; an added limit looks professional, and every later test checks it faithfully.
3. It collects every number in the old story and the PO's answers; any other number in the new text is reported.
4. Any two of: new behaviour in words ("an email is sent"), the opposite of the answer, a moved boundary with the same number ("over" → "or more"), a changed message.
5. So you can compare, undo, and say which version every later output came from.
6. `po_answers.json` has no answer for US-313, so `improve()` returns WAITING_FOR_PO before calling the enhancer.
7. Only AC4. The diff shows AC1, AC2 and AC3 as unchanged, character for character, which is E3 working.
8. The invented number (E2) and the lost full stop (E3). The three it missed (new behaviour, the opposite answer, a moved boundary) all change what the product does.
9. The designer, the data planner and the generated tests all follow the new wording, so every test passes on a shop that wrongly refuses an order of exactly 10 items.
10. It flags words in the correct v2 too (`entering`, `shows`), so as a gate it would reject good rewrites; as a hint it shows a person where to look.
11. In `po_answers.json`, never in the story file. The enhancer runs again to make a new version, and everything made from the old version (design, data, tests) is stale and must be made again.

</details>

## Glossary

| Term | Meaning |
|---|---|
| **Requirements enhancement agent** | An agent that rewrites criteria to be testable, using only the PO's answers |
| **Invention** | A fact, number or behaviour in the output that nobody gave |
| **Allowed set** | The numbers E2 accepts: those in the old story and the PO's answers |
| **Story version** | A marked copy of a story (`"version": "v2"`); older versions stay unchanged |
| **IMPROVED** | Final state: a checked v2 story was written to `stories_v2/` |
| **Stale output** | Something made from an older version of its input |
| **Diff** | A list of exactly what changed between two texts |
| **Moved boundary** | A rewrite that keeps the number but changes which side of it counts (for example "or more" → "more than") |
| **New-word hint** | A check that lists words found in neither the old story nor the PO's answers, for a person to read |

## Summary

- The enhancer turns the PO's answers into testable criteria: **agent proposes, person decides, code applies**.
- The biggest risk is **invention**; rule **E2** catches invented **numbers**, E1 and E3 keep IDs and other criteria unchanged.
- Inventions **in words** pass the gate, so a person reads every rewrite.
- Improved stories are **new versions** in `stories_v2/`, never overwrites.
- When a story changes, **everything made from it is stale**.
- Review every rewrite as a **diff**; the gate catches numbers and stray edits, while new behaviour, opposite answers and **moved boundaries** need a reader, helped by a new-word hint.

## Additional Resources

- [Python `dict`](https://docs.python.org/3/library/stdtypes.html#dict): how `dict(story, version="v2", ...)` copies and replaces fields.
- [VS Code: Compare files](https://code.visualstudio.com/docs/sourcecontrol/overview#_viewing-diffs): seeing what changed between two versions.
- [Python `difflib`](https://docs.python.org/3/library/difflib.html): comparing texts word by word, as in part 1 of `rewrite_check_extra.py`.
