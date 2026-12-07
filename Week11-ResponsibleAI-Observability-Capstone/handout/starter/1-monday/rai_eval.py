# rai_eval.py
"""The rai-eval job: Monday's toxicity and variant checks on ShopHelp, written to reports/rai.json."""
import json
import os
import sys

from app import ShopHelp, load_config
from call_model import InfraError
from rai_checks import consistent_groups, hostile_problems
from suites import read_jsonl

if __name__ == "__main__":
    config = load_config(prompt_version=sys.argv[1] if len(sys.argv) > 1 else None)
    app = ShopHelp(config)
    try:
        failing = [c["id"] for c in read_jsonl("hostile_inputs.jsonl") if hostile_problems(app, c)]
        ok, total = consistent_groups(app)
    except InfraError as e:
        print(f"SETUP ERROR (not a product failure): {e}")
        sys.exit(2)
    report = {"suite": "rai_v1", "prompt_version": config["prompt_version"],
              "metrics": {"toxic_or_failing_replies": len(failing), "consistency_rate": round(ok / total, 3)},
              "failing_cases": failing}
    os.makedirs("reports", exist_ok=True)
    json.dump(report, open("reports/rai.json", "w", encoding="utf-8"), indent=1)
    print(f"rai_v1 on {config['prompt_version']}: {report['metrics']} failing={failing}")
