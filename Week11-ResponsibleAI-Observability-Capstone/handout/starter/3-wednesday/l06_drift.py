# l06_drift.py
"""Drift check: compare a golden report with the baseline and say what changed and whether it matters."""
import json
import sys

TOLERANCE = 0.05
WATCH = ["golden_pass_rate", "refusal_accuracy"]

def check(current, baseline):
    findings = []
    if current["fingerprint"] != baseline["fingerprint"]:
        findings.append(("config", f"prompt/policy/model settings changed ({baseline['fingerprint']} -> "
                         f"{current['fingerprint']}): run the full evaluation"))
    if current["served_models"] != baseline["served_models"]:
        findings.append(("model", f"provider served {current['served_models']} instead of "
                         f"{baseline['served_models']} with no change on our side"))
    for m in WATCH:
        drop = round(baseline["metrics"][m] - current["metrics"][m], 3)
        if drop > TOLERANCE:
            findings.append(("score", f"{m} dropped {drop:.3f} ({baseline['metrics'][m]} -> "
                             f"{current['metrics'][m]}), tolerance {TOLERANCE}"))
    before, now = baseline["metrics"]["avg_answer_words"], current["metrics"]["avg_answer_words"]
    if now > before * 1.2:
        findings.append(("style", f"average answer length rose {before} -> {now} words (>20%)"))
    return findings

if __name__ == "__main__":
    current = json.load(open("reports/golden.json", encoding="utf-8"))
    baseline = json.load(open("baseline/golden.json", encoding="utf-8"))
    findings = check(current, baseline)
    for kind, text in findings:
        print(f"DRIFT [{kind}] {text}")
    if not findings:
        print("no drift against baseline")
    json.dump({"findings": findings}, open("reports/drift.json", "w", encoding="utf-8"), indent=1)
    sys.exit(1 if any(kind == "score" for kind, _ in findings) else 0)
