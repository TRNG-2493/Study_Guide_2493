# l05_promptfoo_check.py
"""CI glue for Promptfoo: read a results file, apply a pass-rate threshold, write the gate's report.
Exit 0 = pass, 1 = below threshold (product), 2 = errors or no results (setup)."""
import json
import os
import sys

def check(path, threshold):
    stats = json.load(open(path, encoding="utf-8"))["results"]["stats"]
    total = stats["successes"] + stats["failures"]
    if stats.get("errors") or total == 0:
        return 2, None, stats
    rate = stats["successes"] / total
    return (0 if rate >= threshold else 1), rate, stats

if __name__ == "__main__":
    threshold = float(os.environ.get("PF_PASS_RATE", "0.80"))
    code, rate, stats = check(sys.argv[1], threshold)
    os.makedirs("reports", exist_ok=True)
    json.dump({"suite": "promptfoo_golden", "metrics": {"promptfoo_pass_rate": rate}, "stats": stats},
              open("reports/promptfoo.json", "w", encoding="utf-8"), indent=1)
    if code == 2:
        print(f"SETUP ERROR: provider errors or no results {stats}")
    else:
        print(f"promptfoo pass rate {rate:.3f} (threshold {threshold}) -> {'PASS' if code == 0 else 'FAIL'}")
    sys.exit(code)
