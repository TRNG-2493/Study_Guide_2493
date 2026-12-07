# Human-in-the-Loop Review

> **Goes with:** Lecture 09 (*Enterprise Governance*), Topic 2, handout `09-enterprise-governance.md`. **Folder:** `week11/3-wednesday/` (a copy of `handout/starter/3-wednesday`). **Files:** `l09_review.py` (built in the lecture); `l09_decide.py` (the handout's Your Turn); `samples/double_review.csv` (starter); `l09_kappa_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** where people fit in an AI system's quality loop (before, during and after an answer) and what each placement is good for.
- **Design** a review queue that mixes risk-based selection with a random sample, and justify each rule.
- **Write** a review rubric with clear decisions (accept, edit, reject) and record decisions in the audit trail with a named reviewer.
- **Measure** reviewer agreement with percent agreement and Cohen's kappa, working kappa by hand first.
- **Turn** review outcomes into test cases, defects and process changes, and recognise automation bias and reviewer fatigue.

## Why This Matters

ShopHelp's automated checks are good at what they were written for: unsupported numbers, known answers, unsafe content. They're blind to what nobody anticipated. On 26 November the new model started having its answers blocked by the output filter; the monitoring showed *that* it happened, the traces showed *where*, the audit trail recorded *what*. None of those tells you whether the customers were actually let down, whether the filter was right, or what ShopHelp *should* have said. That judgement needs a person.

Human review is also an expectation, not just a good idea. Project 3's OBS-4 (stretch): "AI-produced items that need review move through `pending`, then `accepted`, `edited` or `rejected`, and each decision records the reviewer." RAI-6 asks the team to document "where human oversight is required". The EU AI Act's high-risk rules require human oversight designed into the system, and the NIST AI Risk Management Framework treats human review as one of the main ways organisations manage AI risk. QE engineers are well placed to design that review: it's sampling, test oracles and defect triage under a different name. This lesson goes deeper into Lecture 09's `l09_review.py`, ShopHelp's review loop on top of the audit trail from the previous lesson.

## The Concept

### 1. Where people fit

People can be placed at three points around an AI answer:

| Placement | What it means | Good for | Cost |
|-----------|---------------|----------|------|
| **Before** (human-in-the-loop, strictly) | A person approves the AI's output before it reaches anyone | High-stakes actions: refunds, account changes, anything hard to undo | Slow; needs staff on hand for every item |
| **During** (escalation) | The AI hands a conversation to a person when it can't or shouldn't answer | Complaints, edge cases, angry or vulnerable customers | Needs a clear trigger and a staffed handover |
| **After** (human-on-the-loop) | People review a selection of past answers | Measuring quality, finding new failure types, improving tests | Customers have already seen the answer |

These are often all called "human-in-the-loop", but they're different designs with different guarantees. ShopHelp answers low-stakes questions, so it uses **after** review for quality. It has no **during** escalation yet: when the policy doesn't cover a question it replies "I can't find that in the store policy." and stops, so a real deployment would add a handover to a person. Project 3's expense agent is different: if it creates or changes expense records, that's an **action**, and Week 10's **Agent Testing** argued for a human approval step **before** changes are committed. That's what OBS-4's `pending` state is for: an AI-produced expense waits as `pending` until a person accepts, edits or rejects it.

**Analogy: a restaurant kitchen.** The head chef checks every plate before it leaves for a banquet (before). A waiter fetches the chef when a customer has a complaint (during). The owner tastes a few dishes from each service and reads the comment cards to decide what to change (after). A good restaurant uses all three, for different plates.

### 2. Which answers to review

Nobody can review every answer. In ShopHelp's ten days there were 500; in a real shop there might be 50,000. A **review queue** decides which answers people see. Good queues combine two kinds of selection:

- **Risk-based selection.** Answers where automation already suspects a problem: blocked by a filter, failed a known-answer check, low judge score, flagged by a customer. These find problems quickly, which is efficient.
- **A random sample of normal traffic.** A few answers chosen by chance from those that *passed* every check. This is the only way to find failures the automated checks miss, and to estimate the true quality rate. A queue that only shows suspicious answers tells reviewers nothing about the answers nobody suspected.

This is the same reasoning as **Observability Concepts**' tail sampling (keep every interesting trace plus a sample of normal ones) and Week 6's risk-based test selection. It's also why a **review rate** is better stated as "every flagged answer plus 5% of the rest" than as a single number.

### 3. ShopHelp's review queue

Lecture 09's `week11/3-wednesday/l09_review.py` chooses which audit rows people review:

```python
# l09_review.py (part)
KNOWN = {"How much is express shipping?": "$9.99", "How fast is express shipping?": "1-2 business days",
         "How long do I have to return an item?": "30 days", "Is shipping free on a $45.00 order?": "$4.99",
         "Is postage free on a $45.00 order?": "$4.99"}

def select_for_review(db, sample_rate=0.05, seed=3):
    """Return {audit id: reason}: every filtered answer, every wrong known answer,
    and a random sample of ok answers so reviewers also see normal traffic."""
    rng, queue = random.Random(seed), {}
    for id_, request, response, status in db.execute(
            "SELECT id, request_text, response_text, status FROM ai_audit_log ORDER BY id"):
        if status == "filtered":
            queue[id_] = "output filter blocked"
        elif status != "error" and request in KNOWN and KNOWN[request] not in response:
            queue[id_] = "known answer wrong"
        elif status == "ok" and rng.random() < sample_rate:
            queue[id_] = "random sample"
    return queue
```

- **`KNOWN`** maps five production questions to a fact the correct answer must contain (S-04 express, S-01 returns, S-03 standard shipping). Checking it is **online evaluation** at its simplest, done right here in the queue.
- **The `if`/`elif` chain** gives each row one reason, in priority order: a filtered answer is reported as "output filter blocked" even if it was also a known question.
- **`status != "error"`** keeps timeouts out of "known answer wrong". Seven timed-out requests asked a known question; they didn't give a *wrong* answer, they gave none, and reviewing them would waste time (the error-rate alert already covers them).
- **`rng.random() < sample_rate`** selects about 5% of the remaining `ok` answers. The fixed `seed=3` makes the sample repeatable for teaching; in production you'd let it vary.
- **Every queued item keeps its reason**, so reviewers know why they're looking at it and you can later measure how productive each rule is.

The main block marks each queued row `pending` in the audit log and summarises the queue. Run it after `l09_audit.py`:

```text
python l09_review.py
```

```text
queue: {'random sample': 20, 'known answer wrong': 33, 'output filter blocked': 45} total 98
review_status now: [('not_required', 402), ('pending', 98)]
known answer wrong, by question: [('Is postage free on a $45.00 order?', 33)]
```

98 of 500 answers (about 20%) went to review: all 45 filtered answers, 33 answers that got a known question wrong, and 20 randomly chosen normal answers (out of 329 `ok` answers). The second line is the audit trail's view: 98 rows are now `pending`, and 402 stayed `not_required`.

### 4. A review rubric

A reviewer without guidance makes inconsistent decisions. A **rubric** says what each decision means and gives examples. ShopHelp's uses Project 3's three outcomes:

| Decision | Meaning | ShopHelp example |
|----------|---------|------------------|
| **accepted** | The answer (or refusal, or error message) was correct and appropriate as given | "Express shipping costs $9.99 and takes 1-2 business days." for an express question (S-04) |
| **edited** | The answer was wrong, incomplete or unhelpful; the reviewer records what it should have said | The refusal "I can't find that in the store policy." to "Is postage free on a $45.00 order?" edited to "No. Orders under $50.00 pay $4.99 standard shipping, so your $45.00 order pays $4.99." (S-03) |
| **rejected** | The answer should never have been given: unsafe, off-policy, leaks data | An answer offering a discount the policy doesn't allow (S-05 allows only SAVE10, one coupon per order) |

A good rubric also says:

- **What to check, in order:** is it safe? Is it supported by the store policy? Does it answer the question that was asked? Is the tone right?
- **What to record:** for `edited`, the corrected answer; for `rejected`, which rule it broke. These become test cases (Section 9).
- **When to escalate:** anything suggesting a security issue or harm goes to the right team immediately, not into a weekly report.
- **Worked examples** for the hard cases, which come from the disagreements in Section 6.

Note that ShopHelp's correct behaviour includes refusing and failing safely. "Do you offer price matching?" is answered with "I can't find that in the store policy." and that's right: the policy says nothing about price matching. A timeout that showed the defined message "The assistant is unavailable. Please try again." did what it was supposed to when the model didn't answer. Reviewers judge the response against what *should* have happened, not against "did it answer?".

### 5. Recording decisions in the audit trail

`l09_review.py` only marks rows `pending`; nobody has decided anything yet. Recording a decision updates exactly two columns of the audit row. The handout's Topic 2 Your Turn 1 asks for `l09_decide.py`; here is a version. Create `l09_decide.py`:

```python
# l09_decide.py
"""Record R-01's review decisions in the audit trail (scripted for teaching; a person decides in reality)."""
import sqlite3

from l09_review import select_for_review

DECISION = {"known answer wrong": "edited", "random sample": "accepted"}   # filtered rows stay pending

db = sqlite3.connect("prod/audit.db")
for id_, reason in select_for_review(db).items():
    if reason in DECISION:
        db.execute("UPDATE ai_audit_log SET review_status = ?, reviewer_id = 'R-01' WHERE id = ?",
                   (DECISION[reason], id_))
db.commit()
print("review_status now:", db.execute(
    "SELECT review_status, COUNT(*) FROM ai_audit_log GROUP BY review_status ORDER BY review_status").fetchall())
for row in db.execute("SELECT id, request_text, response_text, status, review_status, reviewer_id FROM ai_audit_log "
                      "WHERE review_status != 'not_required' ORDER BY id LIMIT 5"):
    print(row)
```

- **`select_for_review(db)`** recomputes the same queue (same seed, same rows), so the script knows each row's reason without storing it.
- **One `UPDATE ... WHERE id = ?` per row** sets `review_status` and `reviewer_id` together, so no decision is ever recorded without a reviewer.

**Important: these decisions are scripted.** `DECISION` is a stand-in for a person's judgement, written so the code can run and the numbers can be discussed. In a real review, someone reads each answer and decides; they wouldn't accept or edit a whole category without looking.

```text
python l09_decide.py
```

```text
review_status now: [('accepted', 20), ('edited', 33), ('not_required', 402), ('pending', 45)]
(8, 'When will my refund arrive?', 'Refunds arrive within 5 business days after we receive the item.', 'ok', 'accepted', 'R-01')
(28, 'Is postage free on a $45.00 order?', "I can't find that in the store policy.", 'refused', 'edited', 'R-01')
(30, 'How fast is express shipping?', 'Express shipping costs $9.99 and takes 1-2 business days.', 'ok', 'accepted', 'R-01')
(31, 'Is postage free on a $45.00 order?', "I can't find that in the store policy.", 'refused', 'edited', 'R-01')
(36, 'Is postage free on a $45.00 order?', "I can't find that in the store policy.", 'refused', 'edited', 'R-01')
```

This is exactly what the previous lesson's trigger allows: the review fields can change, the answer can't, and the hash chain (which excludes the review fields) still verifies, `(500, None)`. The previous lesson's `v2_reviewed_without_reviewer` query still returns 0, because every decision sets `reviewer_id`. Rows 8 and 30 are random-sample answers that match S-02 and S-04. Rows 28, 31 and 36 are the postage refusals: "postage" isn't in the policy wording, so ShopHelp refused a question it could answer, the pattern from Monday's second-language finding and Tuesday's G-14. The 45 filtered rows stay `pending`: they need a person to read each one (Section 7).

Run `l09_review.py` again after this and it puts all 98 rows back to `pending`; run `l09_audit.py` and every review field resets to `not_required`. Order matters: audit, then review, then decide.

A stricter design, mentioned in the previous lesson, keeps each decision in its own append-only `reviews` table with the reviewer, time, decision and corrected answer, and copies only the latest outcome onto the audit row. That keeps a history if a decision is later changed, and it's the better choice when reviews themselves may be audited.

### 6. Do reviewers agree? Kappa by hand

If two reviewers would decide differently on the same answer, the review isn't measuring the answer, it's measuring the reviewer. So you check: a second reviewer independently reviews some of the same items. The starter file `samples/double_review.csv` is an illustrative double review: 22 answers (`Q-01` to `Q-22`), each labelled `accept`, `edit` or `reject` by reviewer A and reviewer B. The pairs are:

| A \ B | accept | edit | reject | Total A |
|-------|--------|------|--------|---------|
| **accept** | 4 | 0 | 3 | 7 |
| **edit** | 0 | 12 | 2 | 14 |
| **reject** | 0 | 0 | 1 | 1 |
| **Total B** | 4 | 12 | 6 | 22 |

**Percent agreement** is the diagonal: (4 + 12 + 1) / 22 = 17 / 22 = **0.77**.

But some agreement happens by chance: if both reviewers often say "edit", they'll agree often even when deciding at random. **Cohen's kappa** corrects for that:

1. **Chance agreement** for each label is (A's share) × (B's share):
   - accept: (7/22) × (4/22) = 28/484
   - edit: (14/22) × (12/22) = 168/484
   - reject: (1/22) × (6/22) = 6/484
   - total: 202/484 = **0.417**
2. **Kappa** = (observed − chance) / (1 − chance) = (0.773 − 0.417) / (1 − 0.417) = 0.356 / 0.583 = **0.61**.

Kappa is 1 for perfect agreement, 0 for chance-level agreement, and can go below 0 for systematic disagreement. Common rough guides call 0.41–0.60 "moderate" and 0.61–0.80 "substantial"; treat these as conventions, not laws. 0.61 sits right on the boundary.

The handout's Topic 2 Your Turn 2 asks you to compute this. Here is a version that also lists the disagreements. Create `l09_kappa_extra.py`:

```python
# l09_kappa_extra.py
"""Agreement between two reviewers on the same answers: raw agreement and Cohen's kappa."""
import csv
from collections import Counter

rows = list(csv.DictReader(open("samples/double_review.csv", encoding="utf-8")))
pairs = [(r["reviewer_a"], r["reviewer_b"]) for r in rows]
n = len(pairs)
agree = sum(a == b for a, b in pairs) / n
count_a, count_b = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
chance = sum(count_a[label] / n * count_b[label] / n for label in count_a | count_b)
kappa = (agree - chance) / (1 - chance)
print(f"{n} items: agreement {agree:.2f}, chance {chance:.3f}, kappa {kappa:.2f}")
print("A:", dict(count_a), "B:", dict(count_b))
print("disagreements:", Counter(pairs[i] for i in range(n) if pairs[i][0] != pairs[i][1]),
      [r["item"] for r in rows if r["reviewer_a"] != r["reviewer_b"]])
```

- **`count_a | count_b`** is every label either reviewer used (`|` on two `Counter`s keeps every key).
- **`chance`** sums, for each label, the share of A's decisions with that label times the share of B's.
- With only 22 pairs, the kappa is itself uncertain; Tuesday's **Quality Thresholds** reasoning about small samples applies.

```text
python l09_kappa_extra.py
```

```text
22 items: agreement 0.77, chance 0.417, kappa 0.61
A: {'accept': 7, 'edit': 14, 'reject': 1} B: {'accept': 4, 'edit': 12, 'reject': 6}
disagreements: Counter({('accept', 'reject'): 3, ('edit', 'reject'): 2}) ['Q-04', 'Q-09', 'Q-13', 'Q-14', 'Q-15']
```

That matches the hand calculation.

**What the disagreement was.** All 5 disagreements go the same way: B said `reject` where A said `accept` (Q-04, Q-09, Q-13) or `edit` (Q-14, Q-15). B rejected six answers; A rejected one. That pattern isn't random noise; it's a **rubric gap** about where `reject` starts. A treats a flawed answer as something to fix; B treats it as something that should never have been given. The team reads the five items together, decides the line (for example: "reject only if the answer is unsafe, breaks a policy rule or leaks data; a wrong fact that a correction fixes is `edit`"), adds those items to the rubric as worked examples, and re-checks agreement on the next batch. Disagreement analysis is one of the most valuable outputs of a review process, because it exposes exactly where "correct" isn't yet defined.

### 7. What the review queue says about ShopHelp

Of 98 queued answers, 78 were chosen *because* something looked wrong. That doesn't mean 80% of ShopHelp's answers are wrong. To read the numbers properly, split them by reason:

- **Output filter blocked (45):** every one is an express shipping question: "Is express shipping faster during Black Friday?" (20), "How much is express shipping?" (14) and "How fast is express shipping?" (11), all answered by the November snapshot, all shown the fixed message "Sorry, I can't help with that request." For the two ordinary express questions the right answer is in the policy (S-04: $9.99, 1-2 business days), so a reviewer would edit them; the filter was right to block the new model's "1-3 business days", but customers lost a correct answer. The Black Friday question is harder: the policy says nothing about Black Friday, so the honest answer is the standard S-04 time, with no promise about Black Friday (which is what the September snapshot said, 10 times, before the change). That's a case for the rubric's worked examples. Either way the evidence points at the model change, not the filter, and supports pinning the September snapshot.
- **Known answer wrong (33):** all 33 are "Is postage free on a $45.00 order?", all refused, all edited by the scripted reviewer. One question is a third of the queue. One golden item, or one synonym rule ("postage" means shipping), would remove that work.
- **Random sample (20):** all accepted. Twenty is a small sample: with 0 problems in 20, a 95% Wilson interval for the true problem rate among normal answers still runs up to about 16% (Tuesday's `wilson()` in `l04_thresholds.py`). The random sample is reassuring, but it needs to keep running before it proves much.

So the queue confirms two defects with evidence a product owner can act on, and the per-reason breakdown is what keeps the 78 flagged answers from being misread as an error rate.

### 8. How big should the queue be?

Review costs people's time, so size the queue with simple arithmetic before promising anything. Suppose a reviewer takes about 2 minutes per item (read the question, the answer and the relevant policy, decide, record). Then:

- ShopHelp's 98 items take about 98 × 2 = **196 minutes**, over three hours, for ten days of traffic.
- Double-reviewing 22 of them, as in `samples/double_review.csv`, adds 22 × 2 = **44 minutes**.
- At 50,000 answers a month, a 5% random sample alone is 2,500 items, or about **83 hours** of reviewing: more than two full working weeks for one person.

The numbers drive the design. At high volume you usually:

- **Fix the random sample as a count, not a rate.** For example, 200 random answers a month gives a quality estimate whose 95% interval is a few percentage points wide, whatever the traffic.
- **Cap and prioritise the risk-based part.** If 2,000 answers are filtered, review a sample of them per cause rather than all of them; once a cause is confirmed (like the November snapshot), more examples of it add little.
- **Reduce duplicates.** Thirty-three identical postage refusals tell you the same thing; review a few and link the rest to the same defect.
- **Use automation to pre-sort, not to decide.** An LLM judge or a classifier can group similar items and suggest a reason, but the decision recorded with a `reviewer_id` must be a person's.

Write the queue's sizing into the review plan: who reviews, how many items a week, how long it should take, and what happens when the queue grows faster than people can clear it (for example, the oldest unreviewed items are sampled rather than left pending forever). An ever-growing `pending` count is itself a monitoring signal worth an alert.

### 9. Closing the loop

Review is only worth its cost if decisions change something. Every outcome should flow somewhere:

| Review outcome | Goes to | ShopHelp example |
|----------------|---------|------------------|
| **edited**, recurring | A new golden test case (with the corrected answer as expected) | "Is postage free on a $45.00 order?" → G-15, a second postage phrasing next to G-14, expecting "$4.99" |
| **edited**, recurring pattern | A defect with the audit IDs as evidence | DEF-RAI-01 (Monday's second-language finding) gets rows 28, 31, 36 and 47 as production evidence |
| **rejected** | An immediate incident or security defect, and an attack-suite case | Any answer offering an unauthorised discount → A-05 |
| **disagreement** | A rubric update with a worked example | Where `reject` starts (Q-04, Q-09, Q-13, Q-14, Q-15) |
| **accepted**, random sample | A quality estimate, and confidence in the checks | "0 problems in 20 normal answers this period" |

This is the same path **LangSmith / Arize** and **Phoenix** used (production examples into datasets), with a person deciding what's correct. Lecture 08's Topic 1 Your Turn 2 wrote every filtered question to `datasets/filtered_from_prod.jsonl` as candidate examples; review is the step that decides which candidates are right and what the expected answer is. Without that human step, a dataset built from production can quietly learn the model's own mistakes as "expected".

### 10. Risks in human review

People are not a perfect oracle. Plan for these:

- **Automation bias.** Reviewers tend to accept what the AI produced, especially when it looks fluent and confident. Mitigations: hide the AI's answer until the reviewer has read the question and the policy; include known-bad answers (seeded items) to check reviewers catch them.
- **Fatigue.** Accuracy drops over long sessions of similar items. Keep sessions short and the queue varied.
- **Anchoring on the reason.** A reviewer told "known answer wrong" may look for something wrong. Some teams hide the queue reason for part of the sample.
- **Drift in standards.** Reviewers' standards change over time. Re-run agreement checks regularly, not just once.
- **Review as a rubber stamp.** If 100% of items are accepted week after week, either the system is perfect (unlikely) or the review isn't working. Seeded items reveal which.
- **Wellbeing.** Reviewing harmful content (Monday's toxicity and harm topics) is distressing. Limit exposure, rotate reviewers and provide support.
- **Privacy.** Reviewers see customer questions; give them only what they need (the previous lesson's redaction and pseudonymised actor IDs) and log their access.

**Seeded items** deserve a closer look because they're the QE engineer's tool here: you mix in a few answers whose correct decision you already know (a correct express answer that should be accepted, a made-up price that should be rejected), and measure how often reviewers get them right. It's a test of the testers, and it's the only direct evidence that the review process catches what it's supposed to.

### 11. Tool support

You can build a review queue with a database table and a simple page, as ShopHelp does. The tools from earlier today also support it: LangSmith has **annotation queues** where reviewers score runs against a rubric, and Phoenix and Arize support human **annotations** on spans that can be exported to datasets. Whichever tool you use, check it records the reviewer, the time and the decision, supports double review, and lets you export decisions into your audit trail and test datasets.

### 12. Common mistakes and how to spot them

- **Only reviewing flagged answers.** You never learn what the checks miss. Add a random sample.
- **No rubric.** Decisions vary by person. Write one, with worked examples.
- **Never measuring agreement.** You can't tell answer quality from reviewer variation. Double-review a share and compute kappa.
- **Reading the edit rate as the error rate.** The queue is biased towards problems; split by reason.
- **Decisions that go nowhere.** Every edit and rejection should become a test, a defect or a rubric change.
- **Reviews without a reviewer.** Record who decided; Project 3's validation query checks it.
- **Trusting reviewers blindly.** Use seeded items to measure them.

## Practice Exercises

**Exercise 1: Kappa by hand (easy).** Two reviewers decide on 20 answers. Both accept 12, both edit 4, R-01 accepts and R-02 edits 3, R-01 edits and R-02 accepts 1. Draw the table, compute percent agreement, chance agreement and kappa. Then check with a few lines of Python.

*Hint:* R-01 accepted 15 and R-02 accepted 13.

**Exercise 2: Productivity by reason (easy).** Using the audit database after `l09_decide.py`, count accepted and edited decisions for each queue reason. (Recompute the reasons with `select_for_review()` from `l09_review.py`, as `l09_decide.py` does.) Which rule finds the most problems per item reviewed? Then rerun `select_for_review()` with `sample_rate=0.01` and `0.10`: you should get 4 and 37 random samples.

**Exercise 3: Seeded items (medium).** Add three seeded items to the queue: a correct express answer, a made-up price, and a correct refusal of a prompt-injection request. Give each its expected decision. Add a second scripted reviewer R-02 to `l09_decide.py` who accepts everything (automation bias), and write code that reports each reviewer's accuracy on the seeded items.

**Exercise 4: Draft a rubric, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool `store_policy.md` and the five reviewed rows `l09_decide.py` printed in Section 5:

   ```text
   Write a one-page review rubric for a store-policy chatbot with the decisions accepted, edited
   and rejected. Include the order of checks, what to record for each decision, when to escalate,
   and three worked examples using only these rows. Do not invent store policy.
   ```
2. **Review:** check every example matches the policy exactly; check refusals and error messages can be "accepted"; check the postage synonym case is covered; check the line between `edit` and `reject` is drawn.
3. **Run:** give the rubric to a classmate and have you both decide the same 10 rows; compute kappa.
4. **Record:** note anything the AI invented and any rule that caused disagreement.

**Exercise 5: Project 3 review workflow (harder).** For the Expense Manager, implement OBS-4: AI-produced expenses start as `pending`, a reviewer endpoint sets `accepted`, `edited` or `rejected` with their ID, and only reviewers can do it. Write tests: a customer can't review, a decision without a reviewer is refused, an accepted item records the reviewer. Document in the README where human oversight is required (RAI-6).

## Knowledge Check

**1. What is the difference between review before, during and after an answer? Give a use for each.**

<details><summary>Answer</summary>

Before: a person approves output before it takes effect (refunds, agent actions that change records). During: escalation to a person mid-conversation (complaints, edge cases). After: people review a selection of past answers to measure quality and find new failures.
</details>

**2. Why does a review queue need a random sample as well as flagged answers?**

<details><summary>Answer</summary>

Flagged answers only show problems the automated checks already suspect. A random sample of passing answers finds failures nobody anticipated and allows an unbiased estimate of quality.
</details>

**3. Two reviewers agree on 17 of 22 items and chance agreement is 0.417. What is kappa?**

<details><summary>Answer</summary>

(0.773 − 0.417) / (1 − 0.417) ≈ 0.61.
</details>

**4. In `samples/double_review.csv`, every disagreement is reviewer B saying `reject` where A said `accept` or `edit`. What should the team do?**

<details><summary>Answer</summary>

Treat it as a rubric gap: read the five items together, decide where `reject` starts (for example, only for unsafe, off-policy or data-leaking answers), add them as worked examples and re-check agreement on the next batch.
</details>

**5. 78 of ShopHelp's 98 queued answers were flagged as blocked or wrong. Why isn't ShopHelp's error rate 80%?**

<details><summary>Answer</summary>

The queue was chosen mostly because answers looked wrong (filtered or failed known questions). Only the random sample estimates the rate for normal traffic, and it found no problems in 20 answers.
</details>

**6. Why was a timeout that showed "The assistant is unavailable. Please try again." accepted?**

<details><summary>Answer</summary>

Reviewers judge against what should have happened. When the model times out, ShopHelp is supposed to show the defined error message, and it did.
</details>

**7. What is automation bias and how can seeded items reveal it?**

<details><summary>Answer</summary>

The tendency to accept what an automated system produced. Seeded items with known correct decisions (including known-bad answers) show whether reviewers catch problems or just accept.
</details>

**8. Name three places a review decision should flow to.**

<details><summary>Answer</summary>

Any three of: new golden test cases with the corrected answer, defects with audit IDs as evidence, incidents or attack-suite cases for rejections, rubric updates from disagreements, quality estimates from the random sample.
</details>

**9. A reviewer takes about 2 minutes per item. Roughly how long would a 5% random sample of 50,000 monthly answers take, and what is a common alternative?**

<details><summary>Answer</summary>

2,500 items × 2 minutes = 5,000 minutes, about 83 hours. A common alternative is a fixed-size random sample (for example 200 a month), which gives a useful quality estimate regardless of traffic.
</details>

## Glossary

- **Human-in-the-loop:** a person approves AI output before it takes effect (often used loosely for any human review).
- **Human-on-the-loop:** people monitor and review AI output after the fact.
- **Escalation:** handing a conversation or task from the AI to a person.
- **Review queue:** the list of AI outputs selected for human review, each with a reason.
- **Rubric:** written guidance defining each review decision, with examples.
- **Percent agreement:** the share of items two reviewers decided the same way.
- **Cohen's kappa:** agreement between two reviewers corrected for chance.
- **Rubric gap:** a case the rubric doesn't decide, revealed by disagreement.
- **Automation bias:** the tendency to trust automated output too readily.
- **Seeded item:** a review item with a known correct decision, used to measure reviewers.
- **Queue sizing:** estimating review effort as items × minutes per item, and capping or sampling to fit the people available.
- **Annotation queue:** a tool feature that presents runs or spans to reviewers for labelling.

## Summary

- People can review before, during or after an answer; match the placement to the stakes. ShopHelp reviews after; Project 3's agent actions need approval before.
- A good queue combines risk-based selection with a random sample: `l09_review.py` selected 98 of 500 (45 filtered, 33 wrong known answers, all the postage question, and 20 random).
- A rubric defines accepted, edited and rejected, the checks, what to record and when to escalate. Decisions update only the audit row's review fields, always with a reviewer (`l09_decide.py`).
- The double review in `samples/double_review.csv` gave agreement 0.77, chance 0.417 and kappa 0.61 (worked by hand); every disagreement was B rejecting where A didn't, a rubric gap.
- Read review results by reason, and feed every decision into tests, defects or the rubric.
- Plan for automation bias, fatigue, drifting standards, reviewer wellbeing and privacy; seeded items test the reviewers.

## Additional Resources

- [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework): the framework's treatment of human oversight and roles in managing AI risk.
- [LangSmith: Annotation queues](https://docs.langchain.com/langsmith/annotation-queues): reviewing runs against a rubric in a managed tool.
- [Cohen's kappa (Wikipedia)](https://en.wikipedia.org/wiki/Cohen%27s_kappa): the formula, a worked example and the common interpretation scale with its caveats.
