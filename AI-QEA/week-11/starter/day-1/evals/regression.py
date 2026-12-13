"""Provided: regression and drift: compare a new golden-set run with an accepted baseline.

You write the same row-by-row comparison yourself tomorrow, inside the quality gate.
"""
import json
import pathlib


def save_run(results: list[dict], path, label: str) -> None:
    """Write one golden-set run (from run_golden) to a JSON file."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"label": label, "rows": results}, indent=2), encoding="utf-8")


def load_run(path) -> dict:
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def compare_runs(baseline: dict, candidate: dict, tolerance: float = 0.0) -> dict:
    """Row by row: a row regresses when its pass rate drops by more than the tolerance."""
    new = {row["id"]: row["pass_rate"] for row in candidate["rows"]}
    regressions = [r["id"] for r in baseline["rows"] if new[r["id"]] < r["pass_rate"] - tolerance]
    fixed = [r["id"] for r in baseline["rows"] if new[r["id"]] > r["pass_rate"] + tolerance]
    return {"regressions": regressions, "fixed": fixed}


def profile(run: dict) -> dict:
    """Simple numbers to track from run to run. A sudden jump often means the model changed (drift)."""
    replies = [r["reply"] for row in run["rows"] for r in row["runs"]]
    return {"pass_rate": sum(row["pass_rate"] for row in run["rows"]) / len(run["rows"]),
            "avg_reply_chars": sum(len(reply) for reply in replies) / len(replies)}
