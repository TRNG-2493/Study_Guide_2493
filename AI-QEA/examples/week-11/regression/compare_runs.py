"""Compare two golden-set runs to find regressions (Week 11 Days 1-2).

    python compare_runs.py baseline.json candidate.json [--tolerance 0.1]

Both files come from `run_golden.py --out`. A row regresses when its pass rate
drops by more than the tolerance. Use it after any change to the prompt, model,
model version, retrieval, or documents: the golden set is the same, so any
change in results comes from the change you made (or from non-determinism,
which is what --repeat and --tolerance are for).
"""

import argparse
import json
import sys
from collections import defaultdict

parser = argparse.ArgumentParser()
parser.add_argument("baseline")
parser.add_argument("candidate")
parser.add_argument("--tolerance", type=float, default=0.0)
args = parser.parse_args()

load = lambda path: {r["id"]: r for r in json.load(open(path))["rows"]}
base, cand = load(args.baseline), load(args.candidate)

regressions, fixes = [], []
by_category = defaultdict(lambda: [0.0, 0.0, 0])
for row_id, b in base.items():
    c = cand[row_id]
    delta = c["pass_rate"] - b["pass_rate"]
    if delta < -args.tolerance:
        regressions.append(row_id)
    elif delta > args.tolerance:
        fixes.append(row_id)
    totals = by_category[b["category"]]
    totals[0] += b["pass_rate"]; totals[1] += c["pass_rate"]; totals[2] += 1

for category, (b_sum, c_sum, n) in sorted(by_category.items()):
    print(f"{category:13} {b_sum / n:.2f} -> {c_sum / n:.2f}")
print(f"\nregressions: {regressions or 'none'}")
print(f"fixed:       {fixes or 'none'}")
sys.exit(1 if regressions else 0)
