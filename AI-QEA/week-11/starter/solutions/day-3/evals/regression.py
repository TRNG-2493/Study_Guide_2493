"""Step 6: regression and drift: compare a candidate golden-set run with an accepted baseline."""
import json
import pathlib
from collections import defaultdict


def save_run(results: list[dict], path, label: str) -> None:
    """Write one golden-set run (from run_golden) to a JSON file."""
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_text(json.dumps({"label": label, "rows": results}, indent=2), encoding="utf-8")


def load_run(path) -> dict:
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def compare_runs(baseline: dict, candidate: dict, tolerance: float = 0.0) -> dict:
    """Row by row: a row regresses when its pass rate drops by more than the tolerance."""
    cand = {row["id"]: row for row in candidate["rows"]}
    regressions, fixed = [], []
    by_category = defaultdict(lambda: [0.0, 0.0, 0])
    for b in baseline["rows"]:
        c = cand[b["id"]]
        delta = c["pass_rate"] - b["pass_rate"]
        if delta < -tolerance:
            regressions.append(b["id"])
        elif delta > tolerance:
            fixed.append(b["id"])
        totals = by_category[b["category"]]
        totals[0] += b["pass_rate"]
        totals[1] += c["pass_rate"]
        totals[2] += 1
    categories = {name: (b / n, c / n) for name, (b, c, n) in sorted(by_category.items())}
    return {"categories": categories, "regressions": regressions, "fixed": fixed}


def profile(run: dict) -> dict:
    """Simple signals to track across runs: a jump often means a silent model change (drift)."""
    replies = [r["reply"] for row in run["rows"] for r in row["runs"]]
    return {"pass_rate": sum(row["pass_rate"] for row in run["rows"]) / len(run["rows"]),
            "avg_reply_chars": sum(len(reply) for reply in replies) / len(replies)}
