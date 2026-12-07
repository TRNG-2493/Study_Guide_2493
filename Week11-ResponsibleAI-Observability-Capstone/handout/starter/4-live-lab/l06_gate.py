# l06_gate.py
"""The quality gate: read every report, apply quality-gates.yml and waivers.yml, print one line per rule.
Exit 0 = pass, 1 = a required gate failed (product), 2 = a report is missing (setup)."""
import datetime
import json
import operator
import sys

import yaml

OPS = {">=": operator.ge, "<=": operator.le, "==": operator.eq}

def load_metrics(name):
    try:
        data = json.load(open(f"reports/{name}.json", encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    metrics = dict(data.get("metrics", {}))
    if "newly_failing" in data:                                  # regression.json
        metrics["newly_failing_count"] = len(data["newly_failing"])
    return metrics

def active_waivers(path, today):
    waivers = (yaml.safe_load(open(path, encoding="utf-8")) or {}).get("waivers") or []
    return {w["gate"]: w for w in waivers
            if all(w.get(k) for k in ("gate", "reason", "approved_by", "expires"))
            and datetime.date.fromisoformat(str(w["expires"])) >= today}

def run(today):
    gates = yaml.safe_load(open("quality-gates.yml", encoding="utf-8"))["gates"]
    reports = {name: load_metrics(name) for name in sorted({g["report"] for g in gates})}
    waivers = active_waivers("waivers.yml", today)
    product_fail = setup_fail = False
    for g in gates:
        metrics = reports[g["report"]]
        if metrics is None or g["metric"] not in metrics:
            print(f"ERROR    {g['name']}: no value in reports/{g['report']}.json")
            setup_fail = True
            continue
        actual = metrics[g["metric"]]
        line = f"{g['name']}: {actual} (gate {g['op']} {g['value']}, {g['level']})"
        if OPS[g["op"]](actual, g["value"]):
            print(f"PASS     {line}")
        elif g["name"] in waivers:
            w = waivers[g["name"]]
            print(f"WAIVED   {line} - {w['reason']} ({w['approved_by']}, until {w['expires']})")
        elif g["level"] == "required":
            print(f"FAIL     {line}")
            product_fail = True
        else:
            print(f"WARN     {line}")
    code = 2 if setup_fail else 1 if product_fail else 0
    print({0: "GATE PASSED", 1: "GATE FAILED: product quality below a required threshold",
           2: "GATE ERROR: missing reports (setup problem, not a product verdict)"}[code])
    return code

if __name__ == "__main__":
    today = datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else datetime.date.today()
    sys.exit(run(today))
