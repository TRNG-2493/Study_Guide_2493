# l09_report.py
import json, os, sys
from report import evaluate

os.makedirs("reports", exist_ok=True)
gates = json.load(open("gates.json", encoding="utf-8"))
before = evaluate("replies/v1.json", "prompt-v1")
after = evaluate("replies/v1_1.json", "prompt-v1.1")
json.dump(after, open("reports/l09-prompt-v1.1.json", "w", encoding="utf-8"), indent=1)

lines = [f"# Evaluation report: {after['run']} on {after['dataset']}", "",
         "## Settings", "- replies: replies/v1_1.json (saved, illustrative)", "- gates: gates.json", "",
         "## Gates (previous run in brackets)"]
for name, limit in gates.items():
    now, then = after["metrics"][name], before["metrics"][name]
    lines.append(f"- {name}: {now:.2f} ({then:.2f}), gate {limit:.2f}: {'PASS' if now >= limit else 'FAIL'}")

was = {r["id"]: r["passed"] for r in before["items"]}
fixed = [r["id"] for r in after["items"] if r["passed"] and not was[r["id"]]]
broken = [r["id"] for r in after["items"] if not r["passed"] and was[r["id"]]]
lines += ["", f"## Compared with {before['run']}", f"- newly passing: {fixed}", f"- newly failing: {broken}"]
lines += ["", "## Failures"] + [f"- {r['id']}: {r['answer']}" for r in after["items"] if not r["passed"]]
lines += ["", "## Limits", "- 14 golden items; saved replies, one run per item; word-overlap faithfulness"]

text = "\n".join(lines)
open("reports/l09-prompt-v1.1.md", "w", encoding="utf-8").write(text + "\n")
print(text)
all_pass = all(after["metrics"][name] >= limit for name, limit in gates.items())
print("EXIT CODE", 0 if all_pass else 1)
sys.exit(0 if all_pass else 1)
