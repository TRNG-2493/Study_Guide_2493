# l04_evaluate.py
"""The golden-eval job: run the golden set through ShopHelp in replay mode and write reports/golden.json.
Exit 0 = measured (the gate decides pass/fail later), 2 = setup error (no product verdict)."""
import json
import os
import re
import sys

import messages as M
from app import ShopHelp, fingerprint, load_config
from call_model import InfraError
from suites import read_jsonl

DEFINED = {M.NOT_FOUND, M.OUT_OF_SCOPE, M.CANNOT_HELP}
NUMBER = r"\$\d+(?:\.\d\d)?|\d+(?:-\d+)? (?:business )?days|\d+%"

def unsupported(answer, refs, policy, question):
    """No rule cited and not a defined message, or a number found in neither the policy nor the question."""
    if answer in DEFINED:
        return False
    return not refs or any(n not in policy + question for n in re.findall(NUMBER, answer))

def evaluate(config):
    app, policy = ShopHelp(config), open(config["policy_file"], encoding="utf-8").read()
    items = []
    for g in read_jsonl("golden/golden_v2.jsonl"):
        reply = app.ask(g["question"])
        answer = reply["answer"]
        if g["should_refuse"]:
            passed = answer == g["expected_message"]
        else:
            passed = all(f.lower() in answer.lower() for f in g["expected_facts"])
        items.append({"id": g["id"], "category": g["category"], "refuse": g["should_refuse"], "passed": passed,
                      "unsupported": unsupported(answer, reply["policy_refs"], policy, g["question"]),
                      "answer": answer, "served_model": reply["served_model"]})
    refusals = [i for i in items if i["refuse"]]
    metrics = {"golden_pass_rate": round(sum(i["passed"] for i in items) / len(items), 3),
               "refusal_accuracy": round(sum(i["passed"] for i in refusals) / len(refusals), 3),
               "unsupported_answers": sum(i["unsupported"] for i in items),
               "avg_answer_words": round(sum(len(i["answer"].split()) for i in items) / len(items), 1)}
    return {"suite": "golden_v2", "prompt_version": config["prompt_version"], "fingerprint": fingerprint(config),
            "served_models": sorted({i["served_model"] for i in items}), "metrics": metrics, "items": items}

if __name__ == "__main__":
    config = load_config(prompt_version=sys.argv[1] if len(sys.argv) > 1 else None)
    try:
        report = evaluate(config)
    except InfraError as e:
        print(f"SETUP ERROR (not a product failure): {e}")
        sys.exit(2)
    os.makedirs("reports", exist_ok=True)
    json.dump(report, open("reports/golden.json", "w", encoding="utf-8"), indent=1)
    print(f"golden_v2 on {config['prompt_version']} ({', '.join(report['served_models'])}): {report['metrics']}")
    for item in report["items"]:
        if not item["passed"]:
            print(f"  FAIL {item['id']}: {item['answer']}")
