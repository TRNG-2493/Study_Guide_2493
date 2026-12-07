# ingest.py - Week 9, Lecture 01: turn a tracker export (CSV) into story files
# Ready-made, except the "YOUR PART" block.
import csv
import json


def problem_with(sid, acs, max_cases):
    """Return why this row must be rejected, or None if the row is fine."""
    # ---- YOUR PART (Topic 2): the three ingestion rules ----
    return "no rules yet: write them in Topic 2, Step 2"
    # ----------------------------------------------------------


with open("inbox/stories.csv", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

for row in rows:
    sid = row["story_id"].strip().upper()                     # tidy: "us-312 " -> "US-312"
    acs = [line.strip() for line in row["acceptance_criteria"].splitlines() if line.strip()]
    max_cases = row["max_cases"].strip()

    problem = problem_with(sid, acs, max_cases)
    if problem:
        print(f"{sid} | REJECTED | {problem}")
        continue

    story = {"story_id": sid, "title": row["title"].strip(),
             "acceptance_criteria": [{"id": f"AC{n}", "text": text}
                                     for n, text in enumerate(acs, start=1)],
             "max_cases": int(max_cases)}
    with open(f"stories/{sid}.json", "w", encoding="utf-8") as f:
        json.dump(story, f, indent=2)
    print(f"{sid} | saved | stories/{sid}.json")
