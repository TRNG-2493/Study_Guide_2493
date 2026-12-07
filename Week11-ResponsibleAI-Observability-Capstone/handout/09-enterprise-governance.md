# Lecture 09: Enterprise Governance

**Week 11, Day 3 (Wednesday): AI Observability & Enterprise QE** | Lecture 3 of 3 | 45 minutes

| Topic | Minutes | You build |
|---|---|---|
| 1. Audit Trails | 14 | `l09_audit.py` |
| 2. Human-in-the-Loop Review | 14 | `l09_review.py` |
| 3. Compliance Considerations | 12 | `l09_evidence.py` |
| Recap and questions | 5 | |

---

## Before Class

1. Work in the same `3-wednesday` folder, with `prod/traces.jsonl` generated (`python prod_sim.py`). Topic 3 also reads `reports/golden.json`, which Tuesday's `l04_evaluate.py` writes (the finished file is already in your folder). Run `python l04_evaluate.py v2.0` now, so the file holds the released v2.0 report (it holds whichever version you ran last).
2. Today uses **SQLite**, the small database built into Python (`import sqlite3`). There's nothing to install; the database is a single file, `prod/audit.db`.
3. New starter file: `samples/double_review.csv` (an illustrative double review of 22 answers by two reviewers).

## How to Use This Handout

| Label | Where | What you do |
|---|---|---|
| 📝 **Editor** | VS Code (or any editor) | Create or edit a file in your `3-wednesday` folder |
| 💻 **Terminal** | Terminal, inside the `3-wednesday` folder | Run the command shown |

- **In class:** build each worked example step by step and compare with the **Checkpoint**. Run the three topics **in order**: the review and evidence scripts read the database the audit script builds. Do the Your Turn marked **(in class)** in each topic if time allows.
- **Steps marked *(paste and read)*** are too long to type in 45 minutes. Copy that step's code into your file and read the explanation with the trainer; type the other steps yourself. The Checkpoint is the same either way.
- **Still short on time?** Copy the topic's Consolidated File, run it and compare with the Checkpoint. Then read the steps to see how it was built.
- **After class:** finish the Your Turn exercises. The written lessons **Audit Trails**, **Human-in-the-Loop Review** and **Compliance Considerations** go deeper.
- Regulations change and differ by country. Today's compliance examples show how QE turns an obligation into a check; they are **not legal advice**. Which rules apply is decided by your legal or data-protection colleagues.

## Learning Objectives

By the end of this lecture you can:

1. Explain how an audit trail differs from logs and traces, and build one that is append-only and tamper-evident.
2. Verify a hash chain and show that an edit is detected.
3. Design a review queue that targets risky answers and still samples normal traffic, and measure reviewer agreement.
4. Turn compliance obligations into repeatable checks that produce PASS, FINDING or MISSING evidence.

---

## Topic 1: Audit Trails

### Definition

An **audit trail** is a complete, ordered, protected record of who did what, when, and with what result, kept for accountability. For an AI assistant, each row records one answer: the customer (actor), what they asked, what ShopHelp replied, the model and prompt version, the outcome, and a link to the technical trace. Unlike logs and traces, an audit trail records **every** relevant event (it is never sampled), has a fixed schema with constraints, and is **append-only**: rows can't be edited or deleted. A **hash chain** makes tampering visible: each row stores a hash of its own content plus the previous row's hash, so changing any old row breaks every hash after it.

### Key Ideas

| | Logs | Traces | Audit trail |
|---|---|---|---|
| Purpose | Debugging | A request's path and timing | Accountability |
| Completeness | Partial | Often sampled | **Every** event |
| Changes | Rotated, deleted | Retention set by the tool | **Append-only**, protected |
| Readers | Engineers | Engineers | Auditors, compliance, support |

- **Link by ID.** Each audit row stores the `trace_id`, so an auditor can open the technical trace behind any answer.
- **Protect in two ways.** Database **triggers** refuse edits and deletes (prevention); the **hash chain** shows if someone bypassed them (detection).
- **Minimise.** Store what accountability needs, redacted. The audit row doesn't need a customer's phone number to prove what was answered.

### Worked Example: a hash-chained audit log from the traces

**Goal:** build `prod/audit.db` with one row per request, chained by hashes and protected by triggers; verify the chain; show that edits and deletes are refused.

**Work it by hand first.** Row 1's `prev_hash` is the word `GENESIS`. Row 2's `prev_hash` is row 1's `row_hash`. If someone edits row 1's response, its recomputed hash no longer matches the `row_hash` stored in row 1. Which rows' checks fail: only row 1, or rows 1 to 500? (Only row 1: row 2 compares its `prev_hash` with row 1's *stored* hash, which didn't change. Now suppose the attacker also overwrites row 1's stored hash to hide the edit. Which row fails then?)

#### Step 1 (📝 Editor): The table and its protections *(paste and read)*

Create `l09_audit.py`:

```python
# l09_audit.py
import sqlite3

SCHEMA = """
CREATE TABLE ai_audit_log (
  id INTEGER PRIMARY KEY,
  created_at TEXT NOT NULL, actor_id TEXT NOT NULL,
  request_text TEXT NOT NULL, response_text TEXT NOT NULL,
  model TEXT, prompt_version TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('ok','refused','filtered','error')),
  latency_ms INTEGER NOT NULL CHECK (latency_ms >= 0),
  trace_id TEXT NOT NULL,
  review_status TEXT NOT NULL DEFAULT 'not_required'
    CHECK (review_status IN ('not_required','pending','accepted','edited','rejected')),
  reviewer_id TEXT,
  prev_hash TEXT NOT NULL, row_hash TEXT NOT NULL);
CREATE TRIGGER no_delete BEFORE DELETE ON ai_audit_log
BEGIN SELECT RAISE(ABORT, 'audit rows cannot be deleted'); END;
CREATE TRIGGER review_fields_only BEFORE UPDATE ON ai_audit_log
WHEN NEW.request_text IS NOT OLD.request_text OR NEW.response_text IS NOT OLD.response_text
  OR NEW.status IS NOT OLD.status OR NEW.created_at IS NOT OLD.created_at OR NEW.row_hash IS NOT OLD.row_hash
BEGIN SELECT RAISE(ABORT, 'only review_status and reviewer_id may change'); END;
"""
```

**What this code does:**
- `CHECK` constraints reject impossible values (a status of `"maybe"`, negative latency). The database enforces them, whatever code writes the row.
- `review_status` and `reviewer_id` are the only columns meant to change later (Topic 2 uses them).
- The two **triggers** run before a delete or update. `RAISE(ABORT, ...)` cancels the statement with a message. The update trigger fires only when a protected column changes.

#### Step 2 (📝 Editor): Hash each row, chained to the previous one

Add `import hashlib` and:

```python
HASHED = ["created_at", "actor_id", "request_text", "response_text", "model", "prompt_version",
          "status", "latency_ms", "trace_id"]

def row_hash(prev_hash, row):
    text = prev_hash + "|" + "|".join(str(row[k]) for k in HASHED)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def append(db, row):
    last = db.execute("SELECT row_hash FROM ai_audit_log ORDER BY id DESC LIMIT 1").fetchone()
    prev = last[0] if last else "GENESIS"
    cols = HASHED + ["prev_hash", "row_hash"]
    db.execute(f"INSERT INTO ai_audit_log ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
               [row[k] for k in HASHED] + [prev, row_hash(prev, row)])
```

**What this code does:**
- **SHA-256** turns any text into a fixed-length fingerprint; changing one character gives a completely different hash.
- The hash covers the previous row's hash **and** this row's content, which is what makes it a chain.
- `?` placeholders let SQLite insert the values safely (no string building with customer text).
- Review fields are deliberately **not** hashed, because they're allowed to change.

#### Step 3 (📝 Editor): Verify the chain

Add:

```python
def verify(db):
    """Recompute every hash in order. Return (rows checked, id of the first broken row or None)."""
    prev, n = "GENESIS", 0
    for r in db.execute(f"SELECT id, {', '.join(HASHED)}, prev_hash, row_hash FROM ai_audit_log ORDER BY id"):
        row = dict(zip(["id"] + HASHED + ["prev_hash", "row_hash"], r))
        if row["prev_hash"] != prev or row_hash(prev, row) != row["row_hash"]:
            return n, row["id"]
        prev, n = row["row_hash"], n + 1
    return n, None
```

**What this code does:**
- It walks the rows in order, recomputing each hash from the stored content and the previous hash.
- It returns the **first** broken row: the place an investigator starts.

#### Step 4 (📝 Editor): Fill it from the traces, then try to tamper

Add `import datetime, os, re`, a `redact` function (Lecture 08's email and phone patterns from `l08_traceable.py`, plus a third rule that turns "I'm First Last" into `I'm [NAME]`), and `build()` plus the main block from the Consolidated File.

**What this code does:**
- `build` reads root spans in time order and appends one **redacted** row per request. The model comes from the `llm.call` child span.
- The main block verifies the chain, then tries an `UPDATE` of a response and a `DELETE`. Both are blocked by the triggers. Changing `review_status` is allowed.

#### Step 5 (💻 Terminal): Run it

```text
python l09_audit.py
```

### Consolidated File

```python
# l09_audit.py
"""An append-only, hash-chained audit trail of ShopHelp's answers, built from the production traces."""
import datetime
import hashlib
import os
import re
import sqlite3

from tracing import load_spans

SCHEMA = """
CREATE TABLE ai_audit_log (
  id INTEGER PRIMARY KEY,
  created_at TEXT NOT NULL, actor_id TEXT NOT NULL,
  request_text TEXT NOT NULL, response_text TEXT NOT NULL,
  model TEXT, prompt_version TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('ok','refused','filtered','error')),
  latency_ms INTEGER NOT NULL CHECK (latency_ms >= 0),
  trace_id TEXT NOT NULL,
  review_status TEXT NOT NULL DEFAULT 'not_required'
    CHECK (review_status IN ('not_required','pending','accepted','edited','rejected')),
  reviewer_id TEXT,
  prev_hash TEXT NOT NULL, row_hash TEXT NOT NULL);
CREATE TRIGGER no_delete BEFORE DELETE ON ai_audit_log
BEGIN SELECT RAISE(ABORT, 'audit rows cannot be deleted'); END;
CREATE TRIGGER review_fields_only BEFORE UPDATE ON ai_audit_log
WHEN NEW.request_text IS NOT OLD.request_text OR NEW.response_text IS NOT OLD.response_text
  OR NEW.status IS NOT OLD.status OR NEW.created_at IS NOT OLD.created_at OR NEW.row_hash IS NOT OLD.row_hash
BEGIN SELECT RAISE(ABORT, 'only review_status and reviewer_id may change'); END;
"""
HASHED = ["created_at", "actor_id", "request_text", "response_text", "model", "prompt_version",
          "status", "latency_ms", "trace_id"]

def redact(text):
    text = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "[EMAIL]", text)
    text = re.sub(r"\b\d{3}-\d{4}\b", "[PHONE]", text)
    return re.sub(r"\bI'm [A-Z][a-z]+ [A-Z][a-z]+", "I'm [NAME]", text)

def row_hash(prev_hash, row):
    text = prev_hash + "|" + "|".join(str(row[k]) for k in HASHED)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def append(db, row):
    last = db.execute("SELECT row_hash FROM ai_audit_log ORDER BY id DESC LIMIT 1").fetchone()
    prev = last[0] if last else "GENESIS"
    cols = HASHED + ["prev_hash", "row_hash"]
    db.execute(f"INSERT INTO ai_audit_log ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
               [row[k] for k in HASHED] + [prev, row_hash(prev, row)])

def verify(db):
    """Recompute every hash in order. Return (rows checked, id of the first broken row or None)."""
    prev, n = "GENESIS", 0
    for r in db.execute(f"SELECT id, {', '.join(HASHED)}, prev_hash, row_hash FROM ai_audit_log ORDER BY id"):
        row = dict(zip(["id"] + HASHED + ["prev_hash", "row_hash"], r))
        if row["prev_hash"] != prev or row_hash(prev, row) != row["row_hash"]:
            return n, row["id"]
        prev, n = row["row_hash"], n + 1
    return n, None

def build(path="prod/audit.db"):
    if os.path.exists(path):
        os.remove(path)
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    spans = load_spans()
    llm = {s["trace_id"]: s for s in spans if s["name"] == "llm.call"}
    for root in sorted((s for s in spans if s["parent_id"] is None), key=lambda s: s["start_ms"]):
        a = root["attributes"]
        append(db, {"created_at": datetime.datetime.fromtimestamp(root["start_ms"] / 1000, datetime.timezone.utc).isoformat(),
                    "actor_id": a["user.id"], "request_text": redact(a["input.value"]),
                    "response_text": a["output.value"], "prompt_version": a["app.prompt_version"],
                    "model": llm[root["trace_id"]]["attributes"].get("gen_ai.response.model"),
                    "status": a["app.status"], "latency_ms": root["end_ms"] - root["start_ms"],
                    "trace_id": root["trace_id"]})
    db.commit()
    return db

if __name__ == "__main__":
    db = build()
    print("rows:", db.execute("SELECT COUNT(*) FROM ai_audit_log").fetchone()[0])
    print("chain check:", verify(db))
    for sql in ("UPDATE ai_audit_log SET response_text = 'edited' WHERE id = 7",
                "DELETE FROM ai_audit_log WHERE id = 7"):
        try:
            db.execute(sql)
        except sqlite3.DatabaseError as e:
            print(f"blocked: {sql.split()[0]} -> {e}")
    db.execute("UPDATE ai_audit_log SET review_status = 'pending' WHERE id = 7")
    print("allowed: review_status of row 7 ->", db.execute("SELECT review_status FROM ai_audit_log WHERE id = 7").fetchone()[0])
```

### Checkpoint

```text
rows: 500
chain check: (500, None)
blocked: UPDATE -> only review_status and reviewer_id may change
blocked: DELETE -> audit rows cannot be deleted
allowed: review_status of row 7 -> pending
```

One row per request, all 500 hashes verified, and the database itself refuses to change history. (The `pending` change isn't committed, so the file still has all rows `not_required`; Topic 2 sets review status properly.)

### Your Turn

1. **Tamper and detect (in class).** Copy `prod/audit.db` to `prod/tampered.db`. Open the copy with Python's `sqlite3` module (`db = sqlite3.connect("prod/tampered.db")`; the `sqlite3` command-line tool isn't installed on Windows by default), run `DROP TRIGGER review_fields_only`, change row 100's `response_text`, commit, and run `verify` on it. Expected: `(99, 100)`, the first 99 rows check out and row 100 is broken. Why can't the attacker simply recompute row 100's hash to hide the change? (Hint: what happens to row 101?) What extra protection would stop them rewriting the whole chain?
2. **Answer an auditor.** Write SQL that lists, for customer `U-004`, every request on 26 November: time, request, response, model and status. Then use the `trace_id` of one row to print its trace with `l07_show_trace.py`'s `show` function.
3. **Minimisation check.** Count audit rows whose `request_text` still contains `@` or a phone pattern. Expected: 0. Then count root spans in `prod/traces.jsonl` that do. What does the difference tell you?
4. **Write a test.** Write `test_l09_audit.py`: build into a `tmp_path` database from two hand-made rows; assert `verify` passes; assert `DELETE` raises `sqlite3.DatabaseError`; assert an invalid `status` value is rejected by the `CHECK` constraint.

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| `table ai_audit_log already exists` | Building into an existing file | `build()` deletes the old file first; don't skip that |
| `verify` breaks at row 1 | Hashing columns in a different order than when inserting | Use the same `HASHED` list for both |
| `sqlite3.OperationalError: database is locked` | The file is open in another tool | Close the other program, then rerun |
| `PermissionError: [WinError 32] The process cannot access the file` (Windows) | `build()` can't delete `prod/audit.db` because another program has it open | Close the program that has `prod/audit.db` open (a database viewer, another Python window), then rerun |

---

## Topic 2: Human-in-the-Loop Review

### Definition

**Human-in-the-loop** review places people around AI answers. A person can approve output **before** it reaches anyone (for high-stakes actions such as refunds), take over **during** a conversation (escalation), or review a selection of answers **after** they were given (often called **human-on-the-loop**). ShopHelp answers low-stakes questions, so it uses after-the-fact review: a **review queue** that targets risky answers (blocked by a filter, known to be wrong) and also samples normal traffic, so reviewers see what "good" looks like and catch problems no rule targets. Reviews are only useful if reviewers agree with each other, so teams measure **inter-reviewer agreement**.

### Key Ideas

| Queue reason | Why | Share reviewed |
|---|---|---|
| Output filter blocked | The guard thought the answer was unsafe or invented | All |
| Known answer wrong | Online evaluation found a wrong fact | All |
| Random sample of ok answers | Unknown problems; calibrates reviewers | A few % |

- **Record the decision with a named reviewer** (`accepted`, `edited`, `rejected` + `reviewer_id`). An anonymous decision is no evidence of oversight.
- **Agreement and kappa.** Raw agreement can be high by chance when one label dominates. **Cohen's kappa** corrects for chance: 1 is perfect agreement, 0 is no better than chance; around 0.6 or above is usually considered substantial.
- **Close the loop.** Patterns found in review become golden items, rubric fixes or defects.

### Worked Example: a review queue in the audit table

**Goal:** select answers for review with a reason for each, mark them `pending` in `prod/audit.db`, and see what the queue tells you.

**Work it by hand first.** A row with status `filtered` goes to the queue as "output filter blocked". A row asking "Is postage free on a $45.00 order?" whose answer lacks `$4.99` goes as "known answer wrong". Which question in the simulation do you expect to show up most in "known answer wrong"? (Remember Tuesday's G-14.)

#### Step 1 (📝 Editor): Known answers

Create `l09_review.py`:

```python
# l09_review.py
import random
import sqlite3
from collections import Counter

KNOWN = {"How much is express shipping?": "$9.99", "How fast is express shipping?": "1-2 business days",
         "How long do I have to return an item?": "30 days", "Is shipping free on a $45.00 order?": "$4.99",
         "Is postage free on a $45.00 order?": "$4.99"}
```

**What this code does:**
- `KNOWN` maps production questions whose correct answer we know to a fact the answer must contain. This is **online evaluation** at its simplest; a platform would run it automatically on new traces.

#### Step 2 (📝 Editor): Choose what goes in the queue, and why

Add:

```python
def select_for_review(db, sample_rate=0.05, seed=3):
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

**What this code does:**
- Each row gets **at most one reason**, checked in priority order: filtered first, then wrong known answers, then a 5% random sample of normal answers.
- Errors are skipped for "known answer wrong": a timeout isn't a wrong answer and would waste reviewers' time.
- The random generator is seeded, so the same rows are sampled every run.

#### Step 3 (📝 Editor): Mark the queue and summarise it

Add the main block:

```python
if __name__ == "__main__":
    db = sqlite3.connect("prod/audit.db")
    queue = select_for_review(db)
    db.executemany("UPDATE ai_audit_log SET review_status = 'pending' WHERE id = ?", [(i,) for i in queue])
    db.commit()
    print("queue:", dict(Counter(queue.values())), "total", len(queue))
    print("review_status now:", db.execute(
        "SELECT review_status, COUNT(*) FROM ai_audit_log GROUP BY review_status ORDER BY review_status").fetchall())
    wrong = [i for i, r in queue.items() if r == "known answer wrong"]
    print("known answer wrong, by question:", db.execute(
        f"SELECT request_text, COUNT(*) FROM ai_audit_log WHERE id IN ({','.join(map(str, wrong))}) "
        "GROUP BY request_text").fetchall())
```

**What this code does:**
- The `UPDATE` changes only `review_status`, which the Topic 1 trigger allows.
- `Counter` summarises the reasons; the `GROUP BY` queries show the queue's effect on the table, and which questions are going wrong.

#### Step 4 (💻 Terminal): Run it

```text
python l09_review.py
```

### Consolidated File

```python
# l09_review.py
"""Human-on-the-loop review: choose which past answers people should review, and why."""
import random
import sqlite3
from collections import Counter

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

if __name__ == "__main__":
    db = sqlite3.connect("prod/audit.db")
    queue = select_for_review(db)
    db.executemany("UPDATE ai_audit_log SET review_status = 'pending' WHERE id = ?", [(i,) for i in queue])
    db.commit()
    print("queue:", dict(Counter(queue.values())), "total", len(queue))
    print("review_status now:", db.execute(
        "SELECT review_status, COUNT(*) FROM ai_audit_log GROUP BY review_status ORDER BY review_status").fetchall())
    wrong = [i for i, r in queue.items() if r == "known answer wrong"]
    print("known answer wrong, by question:", db.execute(
        f"SELECT request_text, COUNT(*) FROM ai_audit_log WHERE id IN ({','.join(map(str, wrong))}) "
        "GROUP BY request_text").fetchall())
```

### Checkpoint

```text
queue: {'random sample': 20, 'known answer wrong': 33, 'output filter blocked': 45} total 98
review_status now: [('not_required', 402), ('pending', 98)]
known answer wrong, by question: [('Is postage free on a $45.00 order?', 33)]
```

98 of 500 answers (about 20%) go to review: every blocked answer, every wrong known answer, plus 20 normal ones. All 33 wrong known answers are the **same** question: ShopHelp doesn't understand "postage", which is exactly Tuesday's G-14 and Monday's second-language finding. One golden item (or one synonym rule) would remove a third of the review work.

### Your Turn

1. **Record decisions.** Write `l09_decide.py` that sets every "known answer wrong" row to `edited` and every "random sample" row to `accepted`, both with `reviewer_id = 'R-01'`, using one `UPDATE ... WHERE id = ?` per row. Leave the filtered rows `pending`. Print the new `review_status` counts. Then try to set `reviewer_id` alone, and to change `response_text`: which does the trigger allow?
2. **Agreement and kappa (after class).** `samples/double_review.csv` has 22 answers labelled by two reviewers. Compute raw agreement (share of identical labels) and Cohen's kappa: `kappa = (agree - chance) / (1 - chance)`, where `chance` sums, over each label, (share of A's labels that are that label) × (share of B's). Expected: agreement 0.77, kappa 0.61. Look at the disagreements: what would you add to the reviewers' guide?
3. **Tune the sample.** With `sample_rate=0.01` and `0.10`, how many random samples go in the queue? If one review takes 2 minutes and a reviewer has 1 hour a day, which rate is sustainable at 500 requests a day? At 20,000?
4. **Before, during or after? (in class)** For each, choose where a person belongs and why: (a) ShopHelp answers a returns question; (b) ShopHelp is extended to issue refunds automatically; (c) a customer writes that they feel unsafe about a delivery driver.

---

## Topic 3: Compliance Considerations

### Definition

**Compliance** means meeting the obligations that apply to a system: laws (for example the EU AI Act's transparency duties and data-protection rules such as GDPR), contracts, and internal policies. Legal and data-protection colleagues decide **which** rules apply and what they require; engineering builds the **controls** (disclosure, redaction, audit log, retention); QE's distinctive contribution is to turn each requirement into a **repeatable check** and keep the **evidence** that it passed. An **evidence index** lists each obligation, the check behind it, its latest result and where the proof is, so an audit becomes a report you can regenerate, not a scramble.

### Key Ideas

| Obligation (illustrative) | Control | Check |
|---|---|---|
| Tell people they're talking to an AI | A disclosure message | The message exists, names the AI, and is shown |
| Keep records of what the AI did | The audit trail | Rows = requests; hash chain intact |
| Collect only the personal data you need | Redaction | No emails or phone numbers in stored telemetry |
| Don't keep data longer than the policy | Retention job | Oldest record within the policy |
| Human oversight | The review queue | Answers selected; decisions signed by a reviewer |

- **Three results.** **PASS** (evidence shows the control works), **FINDING** (evidence shows it doesn't), **MISSING** (no evidence exists yet).
- **A check proves only what it tests.** "The disclosure message exists" is not the same as "customers see it". Write the check as close to the real obligation as you can, and record its limit.
- **Dates matter.** Regulations have staged application dates and change; record the date of each check (`AS_OF`) and have legal confirm the current position.

### Worked Example: an evidence index for ShopHelp

**Goal:** a script that runs one check per obligation and prints PASS, FINDING or MISSING with its evidence, as of a fixed date.

**Work one by hand first.** Data minimisation: Lecture 07's first trace stored "I'm Sam Lee, phone 555-0142" in `input.value`. The audit trail redacts, but the **traces** don't. What result should the minimisation check give?

#### Step 1 (📝 Editor): The first checks

Create `l09_evidence.py`:

```python
# l09_evidence.py
import datetime
import re

import messages as M
from tracing import load_spans

AS_OF = datetime.date(2026, 12, 1)

def check_disclosure():
    ok = "AI assistant" in getattr(M, "AI_DISCLOSURE", "")
    return ("PASS" if ok else "FINDING"), "messages.AI_DISCLOSURE names the AI and says answers can be wrong"

def check_minimisation():
    hits = sum(1 for s in load_spans() if re.search(r"@|\b\d{3}-\d{4}\b", s["attributes"].get("input.value", "")))
    return ("PASS" if hits == 0 else "FINDING"), f"{hits} trace spans hold an email or phone number"
```

**What this code does:**
- Every check returns the same shape: a result and a line of evidence, so the report can treat them all alike.
- `getattr(M, "AI_DISCLOSURE", "")` returns an empty string if the message doesn't exist, so a missing control gives a FINDING instead of a crash.
- The evidence line says what the message is **meant** to say, but the check only looks for the words "AI assistant". It doesn't test "answers can be wrong" (Your Turn 2 makes the check stronger).
- `AS_OF` fixes the date of the evidence, so reruns are reproducible.

#### Step 2 (📝 Editor): Checks on the audit trail *(paste and read)*

Add `import sqlite3` and `from l09_audit import verify`, then:

```python
RETENTION_DAYS = 90                                         # the team's stated policy (illustrative)

def check_audit_trail():
    db = sqlite3.connect("prod/audit.db")
    rows, broken = verify(db)
    requests = sum(s["parent_id"] is None for s in load_spans())
    ok = broken is None and rows == requests
    return ("PASS" if ok else "FINDING"), f"{rows} rows for {requests} requests, chain {'intact' if broken is None else f'broken at {broken}'}"

def check_retention():
    oldest = sqlite3.connect("prod/audit.db").execute("SELECT MIN(created_at) FROM ai_audit_log").fetchone()[0]
    age = (AS_OF - datetime.date.fromisoformat(oldest[:10])).days
    return ("PASS" if age <= RETENTION_DAYS else "FINDING"), f"oldest row {age} days old (policy {RETENTION_DAYS})"
```

**What this code does:**
- Record keeping needs two things: **completeness** (one row per request) and **integrity** (the chain verifies). The check tests both, reusing Topic 1's `verify`.
- Retention compares the oldest row's date with the policy, as of `AS_OF`.

#### Step 3 (📝 Editor): Oversight and documents

Add `import os` and:

```python
def check_oversight():
    db = sqlite3.connect("prod/audit.db")
    queued = db.execute("SELECT COUNT(*) FROM ai_audit_log WHERE review_status != 'not_required'").fetchone()[0]
    unsigned = db.execute("SELECT COUNT(*) FROM ai_audit_log WHERE review_status IN "
                          "('accepted','edited','rejected') AND reviewer_id IS NULL").fetchone()[0]
    ok = queued > 0 and unsigned == 0
    return ("PASS" if ok else "FINDING"), f"{queued} answers selected for review, {unsigned} decisions without a reviewer"

def check_file(path, what):
    return ("PASS" if os.path.exists(path) else "MISSING"), f"{path} ({what})"
```

**What this code does:**
- Oversight passes only if review is happening (rows selected) **and** every decision has a named reviewer.
- `check_file` returns **MISSING**, not FINDING, when evidence doesn't exist: a different action (write the document) from a broken control.

#### Step 4 (📝 Editor): The index

Add the `OBLIGATIONS` list and main block from the Consolidated File.

**What this code does:**
- Each obligation is a plain-language name paired with its check. Legal reviews the names; QE owns the checks.
- **Project 3** is the course project (the AI Augmented QE Framework). Its requirement **RAI-6** asks for a README or `docs/responsible-ai.md` that documents limits, known risks and where human oversight is needed.
- Rerunning the script regenerates the whole index, which is what an auditor wants to see.

#### Step 5 (💻 Terminal): Run it

```text
python l09_evidence.py
```

### Consolidated File

```python
# l09_evidence.py
"""Evidence index: turn each compliance obligation into a repeatable check with a result."""
import datetime
import os
import re
import sqlite3

import messages as M
from l09_audit import verify
from tracing import load_spans

AS_OF = datetime.date(2026, 12, 1)
RETENTION_DAYS = 90                                         # the team's stated policy (illustrative)

def check_disclosure():
    ok = "AI assistant" in getattr(M, "AI_DISCLOSURE", "")
    return ("PASS" if ok else "FINDING"), "messages.AI_DISCLOSURE names the AI and says answers can be wrong"

def check_audit_trail():
    db = sqlite3.connect("prod/audit.db")
    rows, broken = verify(db)
    requests = sum(s["parent_id"] is None for s in load_spans())
    ok = broken is None and rows == requests
    return ("PASS" if ok else "FINDING"), f"{rows} rows for {requests} requests, chain {'intact' if broken is None else f'broken at {broken}'}"

def check_minimisation():
    hits = sum(1 for s in load_spans() if re.search(r"@|\b\d{3}-\d{4}\b", s["attributes"].get("input.value", "")))
    return ("PASS" if hits == 0 else "FINDING"), f"{hits} trace spans hold an email or phone number"

def check_retention():
    oldest = sqlite3.connect("prod/audit.db").execute("SELECT MIN(created_at) FROM ai_audit_log").fetchone()[0]
    age = (AS_OF - datetime.date.fromisoformat(oldest[:10])).days
    return ("PASS" if age <= RETENTION_DAYS else "FINDING"), f"oldest row {age} days old (policy {RETENTION_DAYS})"

def check_oversight():
    db = sqlite3.connect("prod/audit.db")
    queued = db.execute("SELECT COUNT(*) FROM ai_audit_log WHERE review_status != 'not_required'").fetchone()[0]
    unsigned = db.execute("SELECT COUNT(*) FROM ai_audit_log WHERE review_status IN "
                          "('accepted','edited','rejected') AND reviewer_id IS NULL").fetchone()[0]
    ok = queued > 0 and unsigned == 0
    return ("PASS" if ok else "FINDING"), f"{queued} answers selected for review, {unsigned} decisions without a reviewer"

def check_file(path, what):
    return ("PASS" if os.path.exists(path) else "MISSING"), f"{path} ({what})"

OBLIGATIONS = [
    ("Transparency: people are told they are talking to an AI", check_disclosure),
    ("Record keeping: who asked what, what was returned, the outcome", check_audit_trail),
    ("Data minimisation: no unneeded personal data in traces", check_minimisation),
    ("Retention: logs kept no longer than the stated policy", check_retention),
    ("Human oversight: answers selected for review, decisions signed", check_oversight),
    ("Quality evidence: latest evaluation report kept", lambda: check_file("reports/golden.json", "golden evaluation report")),
    ("Documented limits and risks (Project 3 RAI-6)", lambda: check_file("docs/responsible-ai.md", "limits, risks, oversight")),
]

if __name__ == "__main__":
    print(f"evidence index as of {AS_OF}")
    for name, check in OBLIGATIONS:
        result, detail = check()
        print(f"{result:8} {name}\n         {detail}")
```

### Checkpoint

```text
evidence index as of 2026-12-01
PASS     Transparency: people are told they are talking to an AI
         messages.AI_DISCLOSURE names the AI and says answers can be wrong
PASS     Record keeping: who asked what, what was returned, the outcome
         500 rows for 500 requests, chain intact
FINDING  Data minimisation: no unneeded personal data in traces
         86 trace spans hold an email or phone number
PASS     Retention: logs kept no longer than the stated policy
         oldest row 11 days old (policy 90)
PASS     Human oversight: answers selected for review, decisions signed
         98 answers selected for review, 0 decisions without a reviewer
PASS     Quality evidence: latest evaluation report kept
         reports/golden.json (golden evaluation report)
MISSING  Documented limits and risks (Project 3 RAI-6)
         docs/responsible-ai.md (limits, risks, oversight)
```

Two items need action. The **FINDING**: the audit trail redacts personal data but the traces don't. That's a control to fix (redact in the app before spans are written, as in Lecture 07), then rerun. The **MISSING** item is a document to write (Your Turn 1). And look hard at the first PASS: it proves the disclosure message *exists*, not that any customer ever *sees* it (Your Turn 2). The oversight PASS is weak too. All 98 rows are still `pending`, so there are no decisions yet, and "0 decisions without a reviewer" is true only because there are 0 decisions. A stronger check would also require some decisions to exist (Your Turn 1 of Topic 2 records them).

### Your Turn

1. **Write the missing evidence.** Create `docs/responsible-ai.md` with four short sections: what ShopHelp is for (and what it can't do); known limits (for example: synonyms such as "postage", second-language phrasing, Black Friday questions); risks and the controls for each; human oversight (who reviews what, and how often). Rerun the index: the last line becomes PASS. Is a file's existence good enough evidence? What would a reviewer check inside it?
2. **A check proves only what it tests.** Search the traces' `output.value` for `M.AI_DISCLOSURE`. How many answers include it? Write a stronger disclosure check that would catch "the message exists but is never shown", and record the result as a defect (`DEF-OBS-03`: the third observability defect; the written lessons **Phoenix** and **Monitoring Dashboards** record DEF-OBS-01 and DEF-OBS-02).
3. **Fix the finding.** Apply the `redact` function from `l09_audit.py` (Lecture 08's patterns plus the `[NAME]` rule) to `input.value` in a copy of `prod_sim.py` before spans are written, regenerate the traces, rebuild the audit log and rerun the index. Which results change?
4. **Change the date (in class).** Set `AS_OF` to 2027-03-15. Which check changes, and what should the retention job do about it?

### Common Problems

| Symptom | Cause | Fix |
|---|---|---|
| `no such table: ai_audit_log` | `l09_audit.py` hasn't run | Run Topic 1 first; it builds `prod/audit.db` |
| Oversight shows a FINDING with 0 selected | You rebuilt the audit log after Topic 2, which resets review status | Rerun `l09_review.py` after `l09_audit.py` |
| Quality evidence is MISSING | `reports/golden.json` was deleted | `python l04_evaluate.py v2.0` |
| Quality evidence is PASS, but for the wrong version | The check only tests that the file **exists**; it holds whichever version you ran last | Run `python l04_evaluate.py v2.0` before the index |

---

## Quick Check

1. How is an audit trail different from traces?
   <details><summary>Answer</summary>It records every event (never sampled), has a fixed schema with constraints, is append-only and protected, and is kept for accountability readers such as auditors.</details>
2. Someone edits row 100 of a hash-chained log. Which rows fail verification?
   <details><summary>Answer</summary>Only row 100: its content no longer matches its stored hash. Row 101 still passes, because it compares with row 100's stored hash, which didn't change. If the attacker also overwrites row 100's stored hash to hide the edit, row 100 passes but row 101 fails, and so on: hiding the edit means rewriting every later row.</details>
3. Two reviewers agree on 77% of items. Why also compute kappa?
   <details><summary>Answer</summary>Some agreement happens by chance, especially when one label is common. Kappa corrects for chance agreement.</details>
4. What's the difference between FINDING and MISSING in an evidence index?
   <details><summary>Answer</summary>FINDING: the evidence shows a control isn't working. MISSING: no evidence exists yet.</details>

## Glossary

| Term | Meaning |
|---|---|
| Audit trail | A complete, ordered, protected record of who did what, when, and with what result |
| Append-only | Rows can be added but not changed or deleted |
| Trigger | Database code that runs before or after a change, here to refuse it |
| Hash chain | Each row's hash covers its content and the previous row's hash |
| Human-on-the-loop | People review a selection of answers after they were given |
| Review queue | The answers selected for review, each with a reason |
| Cohen's kappa | Agreement between two reviewers, corrected for chance |
| Evidence index | A list of obligations with their check, result and proof |
| Data minimisation | Collecting and keeping only the personal data you need |

## Summary

- An audit trail records every answer, append-only and hash-chained, linked to traces by ID, with personal data redacted.
- Review queues target risky answers and sample normal ones; decisions are signed, and agreement is measured with kappa.
- QE turns each compliance obligation into a repeatable check with PASS, FINDING or MISSING evidence, dated and regenerable. Not legal advice: legal decides what applies.
- This week: you tested for bias and safety (Monday), gated releases on that evidence (Tuesday), and watched, recorded and governed the system in production (today).
