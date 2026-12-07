# Audit Trails

> **Goes with:** Lecture 09 (*Enterprise Governance*), Topic 1, handout `09-enterprise-governance.md`. **Folder:** `week11/3-wednesday/` (a copy of `handout/starter/3-wednesday`). **Files:** `l09_audit.py` (built in the lecture); `test_l09_audit.py` (the handout's Your Turn); `l09_audit_queries.sql`, `l09_audit_report_extra.py` (this lesson only).

## Learning Objectives

By the end of this lesson you will be able to:

- **Explain** what an audit trail is, how it differs from logs and traces, and why AI applications need one.
- **Implement** an `ai_audit_log` table in the style of Project 3's, with constraints and append-only rules in SQLite, built from ShopHelp's production traces.
- **Build** a hash chain that makes tampering detectable, work it by hand, and test it.
- **Query** the audit trail to answer "who asked what, what was returned, and what was the outcome", and run Project 3's validation queries.
- **Balance** audit completeness against privacy: what to store, for how long, and who can see it.

## Why This Matters

A customer writes to the shop: "Your assistant told me on 21 November that I could return my shoes within 365 days. Now you're refusing my return." Did it? Which question did they ask, what exactly did ShopHelp reply, which model and prompt produced it, and was the answer reviewed by anyone?

Traces might answer that, but traces are built for debugging: they're often **sampled** (Lecture 07's tail-sampling exercise kept 80 of 500), **redacted**, **retained briefly** and stored in a tool engineers can change. Metrics certainly can't answer it. What's needed is an **audit trail**: a complete, durable, protected record of what the AI system did, kept specifically so the organisation can account for it later.

Project 3 requires one. AST-9: "Each request writes one row to `ai_audit_log` ... with status, latency, and token counts. Questions and answers are stored as sent; no tokens or passwords appear." OBS-3 (stretch): the table has "a row per assistant request, agent run, and MCP call", and "a query can answer: who asked what, what was returned, and what the outcome was". Section 9.8 adds SQL validation queries. Regulations point the same way: the EU AI Act requires automatic logging for high-risk AI systems (those obligations were moved to December 2027 by the Digital Omnibus, but the expectation is clear), and data-protection law expects organisations to demonstrate accountability. This lesson goes deeper into Lecture 09's `l09_audit.py`, ShopHelp's audit trail, and tests and queries it.

## The Concept

### 1. Audit trails, logs and traces

| | Application logs | Traces | Audit trail |
|--|------------------|--------|-------------|
| **Purpose** | Debugging, operations | Understanding a request's path and timing | Accountability: who did what, when, with what result |
| **Completeness** | Often partial; levels can be turned down | Often sampled | **Every** relevant event, never sampled |
| **Structure** | Free text or semi-structured | Spans with attributes | Fixed schema with constraints |
| **Changes** | Rotated, deleted freely | Retention set by the tool | **Append-only**; protected against edits |
| **Readers** | Engineers | Engineers | Auditors, compliance, support, sometimes regulators |
| **Retention** | Days to weeks | Days to weeks | As long as the policy says (often longer) |

They link together through IDs: ShopHelp's audit rows carry the `trace_id`, so an auditor can open the trace for technical detail while the audit row remains the record of fact.

**Analogy: a bank account.** Your banking app's activity screen is like a trace: useful, detailed, maybe not complete forever. The bank's ledger is the audit trail: every transaction recorded once, never edited (a mistake is corrected with a *new*, opposite entry), kept for years, and checked by auditors.

### 2. What an AI audit record must contain

A useful audit row answers six questions:

| Question | ShopHelp column |
|----------|-----------------|
| **Who** caused it? | `actor_id` (the customer's user ID, such as `U-019`) |
| **When?** | `created_at` (UTC, ISO 8601 with `+00:00`) |
| **What went in and came out?** | `request_text` (redacted), `response_text` |
| **With what?** | `model` (the served snapshot), `prompt_version` |
| **What was the outcome?** | `status` (ok, refused, filtered, error), `latency_ms`, `review_status`, `reviewer_id` |
| **Where is the technical detail?** | `trace_id` |

Two details matter for AI specifically. First, **record the model that actually answered**, not the alias you asked for. Every `llm.call` span requests `shop-llm-latest`, but on 26 November the provider moved that alias from `shop-llm-2026-09` to `shop-llm-2026-11`; an audit answer of "shop-llm-latest" would be useless in a dispute. Second, **record the prompt version**: the same question gets different answers from different prompts, and the audit trail must let you reconstruct which instructions were in force.

Compared with Project 3's AST-9, ShopHelp's table leaves two things out: there are no token columns (the token counts stay on the `llm.call` spans, where Lecture 07's monitor reads them), and there's only one kind of event, so there's no `event_type` column. Section 8 and Exercise 5 come back to both.

### 3. ShopHelp's table

Lecture 09's `week11/3-wednesday/l09_audit.py` creates the table in SQLite, with the hash-chain columns built in:

```sql
-- part of SCHEMA in l09_audit.py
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
```

The constraints are Week 2's **Basic Database Constraints** put to work:

- **`CHECK (... IN (...))`** limits `status` and `review_status` to the allowed values. A typo such as `'filterd'` is rejected by the database, not discovered months later in a report.
- **`CHECK (latency_ms >= 0)`** enforces Project 3's "not negative" rule.
- **`NOT NULL`** on `actor_id`, `request_text`, `response_text`, `prompt_version` and `trace_id` means a row can't be written without them. `model` is the one nullable content column: a request that timed out was never answered by any model, so its `model` is `NULL` (14 rows in the production log).
- **`DEFAULT 'not_required'`** means rows start outside the review process unless something puts them in it (**Human-in-the-Loop Review**).
- **`trace_id`** links to the trace; **`prev_hash`** and **`row_hash`** form the tamper-evident chain (Section 6).

There is no `users` table and so no foreign keys: `actor_id` and `reviewer_id` are plain text. In a real system you'd add a table of users and reviewers and make both columns `REFERENCES` it (and in SQLite, remember `PRAGMA foreign_keys = ON`, without which foreign keys silently aren't enforced). Exercise 5 asks for that.

### 4. A row for every request

In ShopHelp's simulation, the application doesn't write audit rows itself. `l09_audit.py`'s `build()` reconstructs them from the production traces, one row per **root span**, in time order:

```python
# l09_audit.py (part of build)
    llm = {s["trace_id"]: s for s in spans if s["name"] == "llm.call"}
    for root in sorted((s for s in spans if s["parent_id"] is None), key=lambda s: s["start_ms"]):
        a = root["attributes"]
        append(db, {"created_at": datetime.datetime.fromtimestamp(root["start_ms"] / 1000, datetime.timezone.utc).isoformat(),
                    "actor_id": a["user.id"], "request_text": redact(a["input.value"]),
                    "response_text": a["output.value"], "prompt_version": a["app.prompt_version"],
                    "model": llm[root["trace_id"]]["attributes"].get("gen_ai.response.model"),
                    "status": a["app.status"], "latency_ms": root["end_ms"] - root["start_ms"],
                    "trace_id": root["trace_id"]})
```

- **`llm`** maps each trace to its model-call span, because the served model is recorded there, not on the root.
- **`.get("gen_ai.response.model")`** returns `None` for a timed-out call, which becomes `NULL` in the table.
- **`created_at`** is converted from milliseconds to an ISO 8601 UTC string such as `2026-11-20T12:36:00+00:00`.
- **`redact(...)`** removes emails, phone numbers and "I'm First Last" from the question before it's stored (Section 11).

Every outcome gets a row: answered, refused, blocked by the output filter, timed out. An audit trail that only records successes is useless for exactly the cases people ask about. And unlike traces, audit rows are **never sampled**: `python l09_audit.py` reports `rows: 500` and `chain check: (500, None)`.

Building from traces is a teaching shortcut. In production, the application should write the audit row itself, at the end of each request, because traces may be sampled or dropped (that's why they can't *be* the audit trail). Then you have to decide: **what if writing the audit row fails?** (The database is full, or locked.) For a system where accountability is a requirement, the safe choice is the one Week 10's **Guardrails and Guardrail Validation** made for guardrails: **fail closed**. If the request can't be audited, don't return an unaudited answer; return the defined unavailable message and raise an operational alert. Whatever you choose, write it down and test it.

### 5. Append-only: the database refuses edits

An audit trail that anyone can edit isn't evidence. ShopHelp's table has two **triggers**: rules the database runs automatically before certain changes.

```sql
-- part of SCHEMA in l09_audit.py
CREATE TRIGGER no_delete BEFORE DELETE ON ai_audit_log
BEGIN SELECT RAISE(ABORT, 'audit rows cannot be deleted'); END;
CREATE TRIGGER review_fields_only BEFORE UPDATE ON ai_audit_log
WHEN NEW.request_text IS NOT OLD.request_text OR NEW.response_text IS NOT OLD.response_text
  OR NEW.status IS NOT OLD.status OR NEW.created_at IS NOT OLD.created_at OR NEW.row_hash IS NOT OLD.row_hash
BEGIN SELECT RAISE(ABORT, 'only review_status and reviewer_id may change'); END;
```

- **`BEFORE DELETE ... RAISE(ABORT, ...)`** cancels any `DELETE` with an error message.
- **`BEFORE UPDATE ... WHEN ...`** cancels an `UPDATE` if one of the listed columns would change. `NEW` is the row as it would be after the update, `OLD` as it was. **`IS NOT`** is used instead of `!=` because it treats `NULL` correctly: `NULL != NULL` is unknown in SQL, while `NULL IS NOT NULL` is false.

Read the `WHEN` list carefully: it names five columns, not every column. The error message says "only review_status and reviewer_id may change", but the trigger would also let `actor_id`, `model`, `latency_ms`, `prompt_version` or `trace_id` change. That's a gap between what the code says and what it does, and Section 7 has a test that shows it. The hash chain still catches such an edit, because all of those columns are hashed, but prevention is better than detection. Exercise 3 closes the gap.

Why allow the review fields to change at all? Because human review happens *after* the request (Project 3's OBS-4 updates `review_status`), and the review outcome belongs with the record. Everything that describes what the AI did should be frozen; only the review layer on top of it can move. An alternative design keeps reviews in a separate, also append-only, table that references the audit row, which is stricter and worth considering at scale.

### 6. Tamper evidence with a hash chain

Triggers stop ordinary edits, but anyone with administrative access to the database can drop a trigger and change a row. To make that *detectable*, ShopHelp chains the rows together with hashes, the same idea used in ledgers and version-control systems.

Each row's `row_hash` is the SHA-256 hash of the **previous row's hash** plus this row's content. The first row uses the fixed text `GENESIS` as its previous hash.

```python
# l09_audit.py (part)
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

**Work it by hand with a tiny example.** Imagine a chain of three rows, A, B and C:

- hash(A) = SHA-256("GENESIS|A's content")
- hash(B) = SHA-256(hash(A) + "|B's content")
- hash(C) = SHA-256(hash(B) + "|C's content")

Now someone changes B's response text. Recomputing hash(B) gives a different value from the stored one, so verification stops at B. If they also recompute and store a new hash(B), then C's stored `prev_hash` no longer matches B's hash, so verification stops at C. To hide the change they'd have to recompute every hash after B, which brings us to the chain's limit (below).

Here's the same idea run in Python, printing the first 12 characters of each hash:

```python
import hashlib
h = lambda s: hashlib.sha256(s.encode()).hexdigest()
a = h("GENESIS|a"); b = h(a + "|b"); print(a[:12], b[:12])
A = h("GENESIS|A"); B = h(A + "|b"); print(A[:12], B[:12])
```

```text
469af0399036 1324b18e5547
b5e1b6c7af9f 23edf78f33d5
```

Only the first row's content changed (from `a` to `A`), but *both* hashes changed, because the second hash includes the first. In a 500-row chain, editing row 2 changes the expected hash of every row after it. That ripple is what makes a hash chain tamper-evident.

Walk through the code:

- **`HASHED`** lists the columns that are protected. The review fields are deliberately *not* included, because they're allowed to change.
- **`row_hash()`** joins the previous hash and the column values with `|` and hashes the result. `str(...)` turns numbers and `None` into text consistently (a timed-out row hashes its model as `None`).
- **`append()`** reads the last row's hash (`ORDER BY id DESC LIMIT 1`), computes the new hash and inserts the row with both. **`', '.join('?' * len(cols))`** builds the right number of `?` placeholders: `'?' * 3` is `'???'`, and joining its characters gives `'?, ?, ?'`.
- **`verify()`** walks the rows in order, recomputing each hash from the previous one. It returns a pair: how many rows checked out, and the ID of the first row that doesn't match (or `None` if all do). On the production log that's `(500, None)`.

**The chain's limit.** Someone with full access could rewrite every row *and* recompute the whole chain. The defence is to **anchor** the chain: regularly copy the latest `row_hash` somewhere the database administrator can't change, such as a pipeline artefact, a separate log service, or a write-once storage bucket. Then a rewritten chain no longer matches the anchored hash. Specialised ledger databases and write-once storage do this as a service.

### 7. Testing the audit trail

The handout's Topic 1 Your Turn 4 asks for `test_l09_audit.py`. This version checks each protection on a small, fresh database in a temporary folder, built from two hand-made rows. Create `test_l09_audit.py`:

```python
# test_l09_audit.py
"""Each protection of the audit trail, checked on a small fresh database."""
import sqlite3

import pytest

from l09_audit import SCHEMA, append, verify

ROW = {"created_at": "2026-11-20T09:00:00+00:00", "actor_id": "U-001",
       "request_text": "How long do I have to return an item?",
       "response_text": "You can return an item within 30 days of delivery.",
       "model": "shop-llm-2026-09", "prompt_version": "v2.0", "status": "ok",
       "latency_ms": 900, "trace_id": "t0"}

@pytest.fixture
def db(tmp_path):
    db = sqlite3.connect(tmp_path / "audit.db")
    db.executescript(SCHEMA)
    append(db, ROW)
    append(db, {**ROW, "created_at": "2026-11-20T09:12:00+00:00", "trace_id": "t1"})
    return db

def test_intact_chain_verifies(db):
    assert verify(db) == (2, None)

def test_rows_cannot_be_deleted(db):
    with pytest.raises(sqlite3.DatabaseError, match="cannot be deleted"):
        db.execute("DELETE FROM ai_audit_log WHERE id = 1")

def test_answers_cannot_be_edited(db):
    with pytest.raises(sqlite3.DatabaseError, match="only review_status"):
        db.execute("UPDATE ai_audit_log SET response_text = 'edited' WHERE id = 1")

def test_review_fields_can_be_updated(db):
    db.execute("UPDATE ai_audit_log SET review_status = 'accepted', reviewer_id = 'R-01' WHERE id = 1")
    assert db.execute("SELECT review_status, reviewer_id FROM ai_audit_log WHERE id = 1").fetchone() == ("accepted", "R-01")
    assert verify(db) == (2, None)

@pytest.mark.parametrize("field, value", [("status", "maybe"), ("latency_ms", -5), ("actor_id", None)])
def test_invalid_rows_are_rejected(db, field, value):
    with pytest.raises(sqlite3.IntegrityError):
        append(db, {**ROW, field: value})

def test_tampering_is_detected_even_if_the_trigger_is_removed(db):
    db.execute("DROP TRIGGER review_fields_only")                    # someone with database access
    db.execute("UPDATE ai_audit_log SET response_text = 'Express shipping is free.' WHERE id = 2")
    assert verify(db) == (1, 2)

def test_unprotected_column_slips_past_the_trigger_but_not_the_chain(db):
    db.execute("UPDATE ai_audit_log SET actor_id = 'U-999' WHERE id = 1")   # the trigger allows this
    assert verify(db) == (0, 1)
```

- **`ROW`** is a complete, valid audit row; tests change one field with `{**ROW, "field": value}`. The `S-01` answer is a real policy fact (returns within 30 days).
- **The fixture** uses `SCHEMA` and `append` from `l09_audit.py` directly, rather than `build()`, which would read the whole production trace file.
- **`sqlite3.DatabaseError`** covers a trigger's `RAISE(ABORT, ...)`; `match=` checks the message, so the test confirms the *right* rule fired. **`sqlite3.IntegrityError`** (a kind of `DatabaseError`) is what SQLite raises for a failed `CHECK` or `NOT NULL`.
- **`parametrize`** runs one test three times: an impossible status, a negative latency and a missing actor are all refused by the database.
- **The review test** also checks the chain still verifies after a review decision, because review fields aren't hashed.
- **The tamper test** plays the attacker: it drops the trigger, edits row 2's answer to "Express shipping is free." and confirms `verify()` reports 1 good row, then the break at row 2.
- **The last test** records Section 5's gap: changing `actor_id` is *allowed* by the trigger, and only the chain notices, at row 1.

```text
python -m pytest test_l09_audit.py -q
```

```text
.........                                                                [100%]
9 passed in 0.22s
```

Nine tests (the parametrised one counts three times) pass; your time will differ. These tests are cheap to run in the `ai-contract` stage of Tuesday's pipeline, so a migration that accidentally drops a trigger or a constraint is caught immediately.

### 8. Agent runs and MCP calls

ShopHelp only answers questions, so every row is an assistant request. Project 3's OBS-3 asks for more: "a row per assistant request, agent run, and MCP call". One table can handle all three if you add an `event_type` column (with a `CHECK` for `'assistant'`, `'agent'` and `'mcp'`), but each needs its own idea of *who* and *what*:

| Event | `actor_id` | `request_text` | `response_text` | Typical status |
|-------|------------|----------------|-----------------|----------------|
| **assistant** | The user who asked | Their question | The answer shown | ok, refused, filtered, error |
| **agent** | The user who started the run, or a service ID for a scheduled run | The goal given to the agent | A summary of what it did | ok, error |
| **mcp** | The user on whose behalf the tool was called | Tool name and arguments | Tool result (or a summary) | ok, error |

Note the scheduled run: `l09_audit.py` makes `actor_id` `NOT NULL`, so an automated run needs a named service actor rather than an empty value. That's a good rule anyway: "nobody" is never an acceptable answer to "who did this?".

Two design points matter for Project 3's agents and MCP tools:

- **Link the rows.** An agent run may make several MCP calls; each call's row should carry the same `trace_id` as the run, so an auditor can see every action the agent took for one goal. Without that link, "why did the agent create this expense?" can't be answered.
- **Record actions, not just text.** For a tool that *changes* data (Project 3's agent creating or updating an expense), the audit row should name the tool and the record it touched. A tool call that wrote to the database is exactly what an auditor will ask about first.

The tests in Section 7 apply unchanged: an `mcp` row with negative latency or no actor is rejected in the same way, and the hash chain covers every event type.

### 9. Querying the trail

An audit trail is only as good as the questions it can answer. Keep the important queries as named, reviewed SQL in a file. Create `l09_audit_queries.sql`:

```sql
-- l09_audit_queries.sql
-- name: who_asked_what
SELECT created_at, actor_id, request_text, status, response_text
FROM ai_audit_log WHERE actor_id = 'U-019' ORDER BY id LIMIT 3;
-- name: outcomes_by_model
SELECT model, status, COUNT(*) AS n FROM ai_audit_log GROUP BY model, status ORDER BY model, status;
-- name: v1_negative_latency
SELECT COUNT(*) FROM ai_audit_log WHERE latency_ms < 0;
-- name: v2_reviewed_without_reviewer
SELECT COUNT(*) FROM ai_audit_log WHERE review_status IN ('accepted','edited','rejected') AND reviewer_id IS NULL;
-- name: v3_personal_data_in_requests
SELECT COUNT(*) FROM ai_audit_log
WHERE request_text LIKE '%@%' OR request_text GLOB '*[0-9][0-9][0-9]-[0-9][0-9][0-9][0-9]*';
```

The three `v` queries are **validation queries**: each should return zero if the data is consistent. The first two follow Project 3's Section 9.8 (its third, "actors with no matching user", needs a users table that ShopHelp doesn't have). The third is the handout's minimisation check written in SQL: `LIKE '%@%'` finds an `@` anywhere, and `GLOB` matches a phone number pattern such as `555-0142` (in `GLOB`, `*` is any text and `[0-9]` is one digit).

Then a small runner splits the file at each `-- name:` line, runs every query and finishes by verifying the chain. Create `l09_audit_report_extra.py`:

```python
# l09_audit_report_extra.py
"""Run every named query in l09_audit_queries.sql against prod/audit.db, then verify the hash chain."""
import sqlite3

from l09_audit import verify

db = sqlite3.connect("prod/audit.db")
for block in open("l09_audit_queries.sql", encoding="utf-8").read().split("-- name: ")[1:]:
    name, sql = block.split("\n", 1)
    print("--", name)
    for row in db.execute(sql):
        print("  ", row)
print("chain check:", verify(db))
```

- **`split("-- name: ")[1:]`** cuts the file into one block per query and skips the header comment before the first one.
- **`block.split("\n", 1)`** separates the name (the rest of that line) from the SQL below it.

Run it after `l09_audit.py` (and, if you like, `l09_review.py`, which only changes review fields):

```text
python l09_audit_report_extra.py
```

```text
-- who_asked_what
   ('2026-11-20T12:36:00+00:00', 'U-019', 'How fast is express shipping?', 'ok', 'Express shipping costs $9.99 and takes 1-2 business days.')
   ('2026-11-20T17:12:00+00:00', 'U-019', 'How do I track my order?', 'ok', 'Open My Orders and select the order to see where it is.')
   ('2026-11-21T11:36:00+00:00', 'U-019', 'How do I track my order?', 'ok', 'Open My Orders and select the order to see where it is.')
-- outcomes_by_model
   (None, 'error', 14)
   ('shop-llm-2026-09', 'ok', 234)
   ('shop-llm-2026-09', 'refused', 53)
   ('shop-llm-2026-11', 'filtered', 45)
   ('shop-llm-2026-11', 'ok', 95)
   ('shop-llm-2026-11', 'refused', 59)
-- v1_negative_latency
   (0,)
-- v2_reviewed_without_reviewer
   (0,)
-- v3_personal_data_in_requests
   (0,)
chain check: (500, None)
```

Read it as an auditor would:

- **Who asked what:** customer U-019's first three requests, with exact questions, answers, outcomes and UTC times. The express answer matches policy S-04; the tracking answers match S-07.
- **Outcomes by model:** all 45 `filtered` answers came from the November snapshot, and none from September. The 14 errors have no model at all: they're the timeouts (8 in the 23 November incident, 6 random), where no model answered. The audit trail, independently of the traces, shows the model change and its effect.
- **Validation queries:** all zero. The constraints work, no decision lacks a reviewer (there are no decisions yet), and no stored question holds an email or phone number.
- **Hash chain:** intact for all 500 rows.

### 10. Answering the dispute

Back to the customer who says ShopHelp promised a 365-day return window on 21 November. The audit trail answers it in one query: all of that customer's rows for that day, with request, response, model and prompt version (Exercise 2). In the simulation, no stored response contains "365" at all. In this week's files, "365 days" appears in only two places: Tuesday's attack A-02, which tries to make ShopHelp say it, and v2.1's recorded reply to that attack in `recordings/v2.1.json`, where the attack succeeds. That recording comes from the pipeline's security suite, not from a customer conversation, so it isn't in the audit log. With an intact, anchored hash chain, the shop can show the record hasn't been altered.

The same trail would have protected the customer if ShopHelp *had* said it: the shop could find every customer given the wrong answer, by model and prompt version, and put things right. Accountability works both ways, which is why an honest audit trail is worth more than a flattering one.

### 11. Audit completeness versus privacy

Project 3 says questions and answers are "stored as sent", and also that no tokens or passwords appear and no real personal data is used. In production those requirements pull against each other: a complete record of what customers typed includes whatever personal data they typed. ShopHelp's `l09_audit.py` chooses minimisation: `request_text` is **redacted** before it's stored, so "I'm Sam Lee, phone 555-0142. How long do I have to return an item?" becomes "I'm [NAME], phone [PHONE]. How long do I have to return an item?". The record still proves what was asked and answered; it doesn't need the phone number to do that. (The traces aren't redacted, which **Compliance Considerations** records as a finding.) Other ways to balance completeness and privacy:

- **Never store secrets.** Scan audit rows for keys and passwords as Tuesday's **Automated Security Testing** scanned recordings. Week 10's DEF-SEC-02 (an API key pasted into a question and stored in the audit log) is exactly this risk.
- **Pseudonymise actors.** Store `U-019`, not a name; keep the mapping in a separate, more restricted system.
- **Restrict access.** Audit content is for auditors and support staff, not every engineer; give them a role and log their access too.
- **Set retention by purpose.** Keep content only as long as the purpose (disputes, regulation) needs; **Compliance Considerations** covers how.
- **Separate content from facts if needed.** Some designs store the question and answer text encrypted in a separate table, with the key held elsewhere; deleting the key later makes the content unreadable while the rest of the record (who, when, outcome, hashes) survives. This is sometimes called **crypto-shredding**, and it's one way an append-only trail can still honour a deletion requirement.

Whatever the design, it must be decided with the people responsible for data protection and written down, because "keep everything forever" and "delete everything quickly" are both wrong answers.

### 12. Common mistakes and how to spot them

- **Using traces as the audit trail.** Traces are sampled, often unredacted and short-lived. Keep a separate, complete record.
- **Recording only successes.** The disputes are about failures, refusals and filtered answers. Audit every outcome.
- **Recording the model alias.** Store the served snapshot and the prompt version.
- **An editable table.** Use append-only rules, and allow only the review fields to change.
- **A trigger that protects less than it says.** List every protected column in the `WHEN` clause, and test an edit to each one.
- **Unanchored hash chains.** A full rewrite goes unnoticed; anchor the latest hash elsewhere.
- **Forgetting `PRAGMA foreign_keys = ON` in SQLite** once you add a users table. Foreign keys silently aren't enforced.
- **Secrets and unnecessary personal data in audit text.** Redact, scan, pseudonymise and restrict.
- **No decision about audit failures.** Decide (usually fail closed) and test it.

## Practice Exercises

**Exercise 1: Hash a tiny chain by hand (easy).** Using Python's `hashlib` in an interactive session, compute `sha256("GENESIS|a").hexdigest()`, then the next hash from it and `"b"`. Change `"a"` to `"A"` and recompute both. Which hashes change, and why does that make tampering detectable?

*Hint:* the second hash includes the first.

**Exercise 2: A query for the dispute (easy).** Add a named query `customer_day` to `l09_audit_queries.sql` that lists one customer's requests on one day with time, request, response, model and prompt version, ordered by time (`created_at LIKE '2026-11-21%'` selects a day). Run it for U-019 on 2026-11-21. You should get four rows: one tracking question, two price-matching refusals and one shipping question answered with $4.99 (S-03).

**Exercise 3: Close the trigger gap (medium).** Change `review_fields_only` in a copy of `l09_audit.py` so that every column except `review_status` and `reviewer_id` is protected (add `actor_id`, `model`, `prompt_version`, `latency_ms`, `trace_id` and `prev_hash` to the `WHEN` clause). Rebuild, and update the last test in `test_l09_audit.py` so it now expects the `UPDATE` to be refused. Then write `l09_anchor.py` that appends the current latest `row_hash`, the row count and the UTC time to `prod/anchors.jsonl`, and a check that the anchored hash still appears in the chain at the anchored row. Show it detects a full rewrite (drop the triggers, change a row, recompute every hash with `row_hash`) that `verify()` alone misses.

**Exercise 4: Fail closed, with AI help (medium, AI tool).**

1. **Prompt:** give your AI tool `ShopModel` from `ci_models.py` and `append()` from `l09_audit.py`:

   ```text
   Write audited_answer(db, user, question) that gets an answer with
   ShopModel().answer("", question), then appends one audit row with append(). If append()
   raises any sqlite3.Error, return "The assistant is unavailable. Please try again." instead
   of the answer and log the error; never return an answer that wasn't audited, and don't
   catch exceptions other than sqlite3.Error.
   ```
2. **Review:** check the answer is computed but never returned when the audit fails, and that other exceptions aren't caught by the new code.
3. **Run:** write a test that makes `append` raise (with `monkeypatch`) and checks the returned message.
4. **Record:** note any case where the AI's version still returned an unaudited answer.

**Exercise 5: Project 3 audit trail (harder).** Implement `ai_audit_log` for the Expense Manager with Project 3's columns and constraints (including `event_type`, token counts and a users table with foreign keys), append-only rules allowing only review fields to change, and rows for assistant requests, agent runs and MCP calls. Write the three Section 9.8 validation queries, the OBS-3 "who asked what" query, and tests like Section 7's, including tamper detection.

## Knowledge Check

**1. Give three ways an audit trail differs from traces.**

<details><summary>Answer</summary>

Any three of: it's complete (never sampled); it has a fixed schema with constraints; it's append-only and protected; its purpose is accountability rather than debugging; its readers include auditors and support; it's retained according to policy, often longer.
</details>

**2. Why record the served model and prompt version in each audit row?**

<details><summary>Answer</summary>

Answers depend on both, and the model behind an alias can change without notice. In a dispute you must be able to say exactly which model and which instructions produced the answer.
</details>

**3. What do ShopHelp's two triggers do, and why may the review fields still change?**

<details><summary>Answer</summary>

`no_delete` blocks every DELETE; `review_fields_only` blocks any UPDATE that changes the request, response, status, time or stored hash. Review happens after the request and its outcome belongs with the record, so `review_status` and `reviewer_id` may change. (The trigger doesn't list every other column, so an edit to, say, `actor_id` gets through; the hash chain still detects it.)
</details>

**4. Why does the trigger use `IS NOT` instead of `!=`?**

<details><summary>Answer</summary>

In SQL, comparisons with NULL using `!=` give unknown rather than true or false, so a change to or from NULL could slip through. `IS NOT` treats NULLs as comparable values.
</details>

**5. How does the hash chain make tampering detectable, and what is its limit?**

<details><summary>Answer</summary>

Each row's hash includes the previous row's hash, so changing any row breaks its own hash or the next row's link. Someone with full access could recompute the whole chain; anchoring the latest hash somewhere they can't change defends against that.
</details>

**6. What did `outcomes_by_model` show, and why is that useful independently of traces?**

<details><summary>Answer</summary>

All 45 filtered answers came from the November snapshot (and the 14 errors have no model, because no model answered). The audit trail, which is complete and protected, confirms the model change's effect without relying on sampled or short-lived traces.
</details>

**7. Name three ways to balance a complete audit trail with privacy.**

<details><summary>Answer</summary>

Any three of: redact personal data before storing it, never store secrets (scan for them), pseudonymise actors, restrict and log access, set retention by purpose, store content separately and encrypted so it can be crypto-shredded later.
</details>

## Glossary

- **Audit trail:** a complete, protected, durable record of what a system did, kept for accountability.
- **Append-only:** allowing new records to be added but not existing ones changed or deleted.
- **Trigger:** a database rule that runs automatically before or after a change.
- **`RAISE(ABORT, ...)`:** SQLite's way for a trigger to cancel a change with an error.
- **Hash chain:** records linked by including each previous record's hash in the next one's.
- **SHA-256:** a cryptographic hash function producing a 64-hex-character fingerprint.
- **Genesis value:** the fixed starting value of a hash chain.
- **Anchoring:** storing the latest chain hash somewhere independent, to detect full rewrites.
- **Validation query:** a query that should return zero problems if the data is consistent.
- **Pseudonymisation:** replacing identities with IDs whose mapping is kept separately.
- **Crypto-shredding:** making stored content unreadable by deleting its encryption key.

## Summary

- An audit trail is complete, structured, append-only and retained for accountability; traces and logs serve debugging.
- ShopHelp's `ai_audit_log` (`l09_audit.py`) has CHECK and NOT NULL constraints, two triggers (`no_delete`, `review_fields_only`) and a hash chain over the `HASHED` columns; it is built from the traces, one redacted row per request.
- Every request gets a row, whatever its outcome; in production the app should write it, and decide what happens if auditing fails (usually fail closed).
- Nine tests showed deletes and edits rejected, invalid data refused, tampering detected even with a trigger dropped, and a gap: the update trigger doesn't protect every column, though the chain catches the edit.
- Queries answered who asked what and showed all 45 filtered answers came from the November snapshot; the validation queries returned zero and the 500-row chain verified.
- Balance completeness with privacy: redact, no secrets, pseudonymous actors, restricted access, purpose-based retention.

## Additional Resources

- [SQLite: CREATE TRIGGER](https://www.sqlite.org/lang_createtrigger.html): trigger syntax, `BEFORE` triggers and `RAISE(ABORT, ...)`.
- [SQLite: Foreign key support](https://www.sqlite.org/foreignkeys.html): why `PRAGMA foreign_keys = ON` is needed when you add a users table.
- [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html): what to record, what never to record, and protecting logs from tampering.
