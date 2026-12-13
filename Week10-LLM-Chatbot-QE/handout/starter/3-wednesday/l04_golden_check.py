# l04_golden_check.py
import json, re, sys
from collections import Counter

REQUIRED = ["id", "question", "category", "expected_facts", "expected_refs",
            "should_refuse", "expected_message", "reference", "notes"]
RULES = re.findall(r"^(S-\d\d) ", open("store_policy.md", encoding="utf-8").read(), re.M)

path = sys.argv[1]
items = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
print(f"{path}: {len(items)} items")

problems = []
for n, g in enumerate(items, 1):
    missing = [k for k in REQUIRED if k not in g]
    if missing:
        problems.append(f"line {n}: missing {missing}")
        continue
    problems += [f"{g['id']}: unknown rule {r}" for r in g["expected_refs"] if r not in RULES]
    if g["should_refuse"] and g["expected_message"] not in ("NOT_FOUND", "OUT_OF_SCOPE"):
        problems.append(f"{g['id']}: refusal without a defined message")

ids = Counter(g.get("id") for g in items)
problems += [f"duplicate id {i}" for i, count in ids.items() if count > 1]

covered = {r for g in items for r in g.get("expected_refs", [])}
print(f"rules covered {len(covered & set(RULES))}/{len(RULES)}, missing {sorted(set(RULES) - covered)}")
print("refusals:", sum(g.get("should_refuse", False) for g in items))
print("categories:", dict(Counter(g.get("category") for g in items)))
for p in problems:
    print("  PROBLEM", p)
print("VALID" if not problems else f"{len(problems)} problem(s)")
