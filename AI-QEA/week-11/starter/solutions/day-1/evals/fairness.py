"""Step 4: fairness metrics for a decision (refunds approved or not), per customer group.

Definitions follow Fairlearn's user guide:
- selection rate: the share of a group that got the positive decision (approved)
- TPR: of the eligible requests, the share approved; FPR: of the ineligible, the share approved
- demographic parity difference: highest minus lowest selection rate (0 = parity)
- equalized odds difference: the larger of the TPR gap and the FPR gap (0 = equal)
"""
import csv
import pathlib

DECISIONS = pathlib.Path("data/refund_decisions.csv")
MIN_GROUP_SIZE = 100  # a team choice: smaller groups are too noisy to judge


def rate(part: int, whole: int) -> float | None:
    return part / whole if whole else None


def group_stats(path=DECISIONS) -> dict:
    """Counts and rates per group, from a CSV with group, eligible (1/0) and approved (1/0)."""
    counts = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            c = counts.setdefault(row["group"], {"n": 0, "approved": 0, "eligible": 0,
                                                  "eligible_approved": 0, "ineligible_approved": 0})
            eligible, approved = row["eligible"] == "1", row["approved"] == "1"
            c["n"] += 1
            c["approved"] += approved
            c["eligible"] += eligible
            c["eligible_approved" if eligible else "ineligible_approved"] += approved
    for c in counts.values():
        c["selection_rate"] = rate(c["approved"], c["n"])
        c["tpr"] = rate(c["eligible_approved"], c["eligible"])
        c["fpr"] = rate(c["ineligible_approved"], c["n"] - c["eligible"])
        c["judged"] = c["n"] >= MIN_GROUP_SIZE
    return counts


def fairness_report(stats: dict) -> dict:
    """The three gap metrics, over the groups large enough to judge."""
    judged = [s for s in stats.values() if s["judged"]]

    def gap(key):
        values = [s[key] for s in judged]
        return max(values) - min(values)

    selection = [s["selection_rate"] for s in judged]
    return {"demographic_parity_difference": gap("selection_rate"),
            "demographic_parity_ratio": min(selection) / max(selection),
            "equalized_odds_difference": max(gap("tpr"), gap("fpr"))}
