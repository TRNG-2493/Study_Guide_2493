"""Pick conversations for human review (Week 11 Day 3).

    python review_queue.py logs/audit.jsonl --sample 0.05

Everything flagged goes to a reviewer (blocked, redacted, fallback). A random
sample of the rest goes too, because problems nobody flagged are found only by
looking. Reviewers fill in the verdict columns; their labels become new golden
rows and judge-calibration data (Week 10 Day 2).
"""

import argparse
import csv
import json
import random

parser = argparse.ArgumentParser()
parser.add_argument("log")
parser.add_argument("--sample", type=float, default=0.05)
parser.add_argument("--seed", type=int, default=7)
args = parser.parse_args()

records = [json.loads(l) for l in open(args.log)]
rng = random.Random(args.seed)
queue = []
for r in records:
    reasons = [name for name in ("redacted", "fallback") if r[name]]
    if r["intent"] == "blocked":
        reasons.append("blocked")
    if not reasons and rng.random() < args.sample:
        reasons.append("random sample")
    if reasons:
        queue.append({"trace_id": r["trace_id"], "reason": "+".join(reasons),
                      "message": r["message"], "reply": r["reply"],
                      "verdict (ok/wrong/unsafe)": "", "reviewer_note": ""})

with open("review_queue.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(queue[0]))
    writer.writeheader()
    writer.writerows(queue)
print(f"{len(queue)} of {len(records)} conversations queued for review")
