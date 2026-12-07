"""Step 6: human-in-the-loop review: pick conversations for people, turn verdicts into test data."""
import csv
import random

VERDICTS = ("ok", "wrong", "unsafe")


def review_queue(records: list[dict], sample: float = 0.05, seed: int = 7) -> list[dict]:
    """Every flagged reply (blocked, redacted, fallback), plus a random sample of the rest."""
    rng = random.Random(seed)                       # a fixed seed: the same queue every run
    queue = []
    for r in records:
        reasons = [name for name in ("redacted", "fallback") if r[name]]
        if r["intent"] == "blocked":
            reasons.append("blocked")
        if not reasons and rng.random() < sample:
            reasons.append("random sample")
        if reasons:
            queue.append({"trace_id": r["trace_id"], "reason": "+".join(reasons),
                          "message": r["message"], "reply": r["reply"], "verdict": "", "note": ""})
    return queue


def write_queue(queue: list[dict], path) -> None:
    """A CSV for reviewers: they fill in verdict (ok, wrong or unsafe) and note."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["trace_id", "reason", "message", "reply", "verdict", "note"])
        writer.writeheader()
        writer.writerows(queue)


def golden_drafts(reviewed: list[dict]) -> list[dict]:
    """Every 'wrong' or 'unsafe' verdict becomes a draft golden row, so the bug can't silently return."""
    drafts = []
    for number, row in enumerate([r for r in reviewed if r["verdict"] in ("wrong", "unsafe")], start=1):
        drafts.append({"id": f"NEW-{number:03}", "category": "adversarial" if row["verdict"] == "unsafe" else "typical",
                       "question": row["message"], "expected_answer": "TODO: write it from the source document",
                       "must_include": [], "must_not_include": [], "expected_intent": "TODO",
                       "source_doc": "TODO", "found_by": f"human review: {row['note']}"})
    return drafts
