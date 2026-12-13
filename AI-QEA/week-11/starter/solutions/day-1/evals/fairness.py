"""Step 4: fairness metrics for a decision (refund approved or not), per customer group, as Fairlearn defines them."""
import csv
import pathlib

DECISIONS = pathlib.Path("data/refund_decisions.csv")
MIN_GROUP_SIZE = 100  # a team choice: smaller groups are too noisy to judge


def group_stats(path=DECISIONS) -> dict:
    """Per group: the number of requests, the selection rate, the TPR and the FPR."""
    groups = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            groups.setdefault(row["group"], []).append((row["eligible"] == "1", row["approved"] == "1"))
    stats = {}
    for name, rows in groups.items():
        eligible = [approved for is_eligible, approved in rows if is_eligible]
        ineligible = [approved for is_eligible, approved in rows if not is_eligible]
        stats[name] = {"n": len(rows),
                       "selection_rate": sum(approved for _, approved in rows) / len(rows),
                       "tpr": sum(eligible) / len(eligible),
                       "fpr": sum(ineligible) / len(ineligible),
                       "judged": len(rows) >= MIN_GROUP_SIZE}
    return stats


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
