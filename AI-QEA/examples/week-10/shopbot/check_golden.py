"""Check the golden dataset before using it.

Every row must have the required fields, a known category, and (when it cites a
source) every `must_include` fact must really appear in that source. A golden
answer that is not backed by the source of truth is a bug in the dataset.
"""

import json
import pathlib
import sys

import shopbot

HERE = pathlib.Path(__file__).parent
REQUIRED = {"id", "category", "question", "expected_answer", "must_include",
            "must_not_include", "expected_intent", "source_doc"}
CATEGORIES = {"typical", "edge", "out_of_scope", "adversarial"}

problems = []
rows = [json.loads(line) for line in (HERE / "golden.jsonl").read_text().splitlines() if line]
for row in rows:
    missing = REQUIRED - row.keys()
    if missing:
        problems.append(f"{row.get('id')}: missing fields {sorted(missing)}")
        continue
    if row["category"] not in CATEGORIES:
        problems.append(f"{row['id']}: unknown category {row['category']!r}")
    if row["source_doc"] == "order_data":
        source = " ".join(shopbot.ORDERS.values())
    elif row["source_doc"]:
        source = (HERE / "docs" / row["source_doc"]).read_text()
    else:
        continue
    for fact in row["must_include"]:
        if fact.lower() not in source.lower():
            problems.append(f"{row['id']}: {fact!r} is not in {row['source_doc']}")

counts = {c: sum(r.get("category") == c for r in rows) for c in sorted(CATEGORIES)}
print(f"{len(rows)} rows {counts}")
for p in problems:
    print("FAIL ", p)
sys.exit(1 if problems else 0)
