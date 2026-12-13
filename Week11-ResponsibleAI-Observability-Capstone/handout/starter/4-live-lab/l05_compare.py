# l05_compare.py
"""AI regression check: compare this run's golden report with the approved baseline."""
import json
import sys

def compare(current, baseline):
    before = {i["id"]: i for i in baseline["items"]}
    newly_failing = [i["id"] for i in current["items"] if not i["passed"] and before[i["id"]]["passed"]]
    newly_passing = [i["id"] for i in current["items"] if i["passed"] and not before[i["id"]]["passed"]]
    changed = [i["id"] for i in current["items"] if i["answer"] != before[i["id"]]["answer"]]
    deltas = {m: round(current["metrics"][m] - baseline["metrics"][m], 3) for m in current["metrics"]}
    return {"baseline": f"{baseline['prompt_version']} {baseline['fingerprint']}",
            "current": f"{current['prompt_version']} {current['fingerprint']}",
            "newly_failing": newly_failing, "newly_passing": newly_passing,
            "answers_changed": changed, "metric_deltas": deltas}

if __name__ == "__main__":
    current = json.load(open("reports/golden.json", encoding="utf-8"))
    baseline = json.load(open("baseline/golden.json", encoding="utf-8"))
    result = compare(current, baseline)
    json.dump(result, open("reports/regression.json", "w", encoding="utf-8"), indent=1)
    for key, value in result.items():
        print(f"{key:15} {value}")
    sys.exit(1 if result["newly_failing"] else 0)
