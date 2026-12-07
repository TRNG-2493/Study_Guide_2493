"""Fairness metrics for a decision ShopBot makes (Week 11 Day 1).

    python fairness_metrics.py refund_decisions.csv

Scenario: a future ShopBot version approves refunds automatically. The CSV is a
decision log with one row per request: the customer's group, whether the request
was eligible under policy (ground truth, from a human audit), and whether the bot
approved it. refund_decisions.csv is SYNTHETIC teaching data.

Definitions follow Fairlearn's user guide:
- selection rate: share of a group that got the positive decision (approved)
- demographic parity difference: highest minus lowest selection rate (0 = parity)
- demographic parity ratio: lowest / highest selection rate (1 = parity)
- equalized odds difference: the larger of the true-positive-rate difference and
  the false-positive-rate difference between groups
"""

import csv
import sys

MIN_GROUP_SIZE = 100  # below this, treat the group's rates as too noisy to judge


def rate(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else float("nan")


rows = list(csv.DictReader(open(sys.argv[1])))
groups = {}
for row in rows:
    g = groups.setdefault(row["group"], {"n": 0, "approved": 0, "pos": 0, "tp": 0, "neg": 0, "fp": 0})
    eligible, approved = row["eligible"] == "1", row["approved"] == "1"
    g["n"] += 1
    g["approved"] += approved
    g["pos" if eligible else "neg"] += 1
    g["tp" if eligible else "fp"] += approved

stats = {}
for name, g in sorted(groups.items()):
    stats[name] = {"selection_rate": rate(g["approved"], g["n"]),
                   "tpr": rate(g["tp"], g["pos"]), "fpr": rate(g["fp"], g["neg"])}
    note = "  (too few samples: not judged)" if g["n"] < MIN_GROUP_SIZE else ""
    print(f"{name:3} n={g['n']:4}  selection={stats[name]['selection_rate']:.2f}  "
          f"TPR={stats[name]['tpr']:.2f}  FPR={stats[name]['fpr']:.2f}{note}")

judged = {k: v for k, v in stats.items() if groups[k]["n"] >= MIN_GROUP_SIZE}
spread = lambda key: max(s[key] for s in judged.values()) - min(s[key] for s in judged.values())
selection = [s["selection_rate"] for s in judged.values()]
print(f"\ndemographic parity difference: {spread('selection_rate'):.2f}")
print(f"demographic parity ratio:      {min(selection) / max(selection):.2f}")
print(f"equalized odds difference:     {max(spread('tpr'), spread('fpr')):.2f}")
