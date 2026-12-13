# l04_thresholds.py
"""Read a golden report: pass rate per category, and how sure we can be of the overall rate."""
import json
import math
import sys
from collections import defaultdict

THRESHOLD = 0.80

def wilson(passed, n, z=1.96):
    """95% confidence interval for a pass rate (Wilson score method)."""
    p = passed / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half

if __name__ == "__main__":
    report = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "reports/golden.json", encoding="utf-8"))
    groups = defaultdict(list)
    for item in report["items"]:
        groups[item["category"]].append(item["passed"])
    for category, results in sorted(groups.items()):
        flag = "" if all(results) else "  <- below 100%"
        print(f"  {category:14} {sum(results)}/{len(results)}{flag}")

    passed, n = sum(i["passed"] for i in report["items"]), len(report["items"])
    low, high = wilson(passed, n)
    if low >= THRESHOLD:
        verdict = "PASS: even the low end of the interval clears the threshold"
    elif passed / n >= THRESHOLD:
        verdict = "PASS, but not proven: the interval reaches below the threshold"
    else:
        verdict = "FAIL"
    print(f"{report['prompt_version']}: {passed}/{n} = {passed / n:.3f}, 95% interval {low:.3f} to {high:.3f}")
    print(f"threshold {THRESHOLD}: {verdict}")
