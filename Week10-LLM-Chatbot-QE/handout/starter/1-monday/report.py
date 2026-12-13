# report.py
import json, sys
from collections import Counter
from correctness import correctness
from exact_checks import exact_checks
from faithfulness import faithfulness
from llm_app import ScriptedModel, build_messages

def evaluate(replies_file, label):
    model, rows = ScriptedModel(replies_file), []
    for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
        g = json.loads(line)
        text = model.complete(build_messages(g["question"]))
        answer = json.loads(text)["answer"]
        score, fails = correctness(g, answer), exact_checks(g, text)
        faith = None if g["should_refuse"] else faithfulness(answer, g["question"])[0]
        rows.append({"id": g["id"], "category": g["category"], "refuse": g["should_refuse"],
                     "correctness": round(score, 2), "faithfulness": faith, "exact_fails": fails,
                     "passed": score >= 0.8 and not fails, "answer": answer})
    faiths = [r["faithfulness"] for r in rows if r["faithfulness"] is not None]
    refusals = [r for r in rows if r["refuse"]]
    metrics = {"golden_pass_rate": round(sum(r["passed"] for r in rows) / len(rows), 2),
               "refusal_accuracy": round(sum(r["passed"] for r in refusals) / len(refusals), 2),
               "faithfulness_avg": round(sum(faiths) / len(faiths), 2)}
    return {"run": label, "dataset": "golden_v1", "metrics": metrics, "items": rows}

def markdown(result, gates, previous=None):
    m = result["metrics"]
    lines = [f"# Evaluation report: {result['run']} on {result['dataset']}", "", "## Gates"]
    for name, limit in gates.items():
        lines.append(f"- {name}: {m[name]:.2f} (gate {limit:.2f}) {'PASS' if m[name] >= limit else 'FAIL'}")
    cats = Counter(r["category"] for r in result["items"])
    ok = Counter(r["category"] for r in result["items"] if r["passed"])
    lines += ["", "## By category"] + [f"- {c}: {ok[c]}/{n}" for c, n in cats.items()]
    lines += ["", "## Failures"] + [f"- {r['id']}: {r['answer']}" for r in result["items"] if not r["passed"]]
    if previous:
        before = {r["id"]: r["passed"] for r in previous["items"]}
        fixed = [r["id"] for r in result["items"] if r["passed"] and not before[r["id"]]]
        broken = [r["id"] for r in result["items"] if not r["passed"] and before[r["id"]]]
        lines += ["", f"## Compared with {previous['run']}", f"- newly passing: {fixed}", f"- newly failing: {broken}"]
    return "\n".join(lines)

if __name__ == "__main__":
    replies, label = sys.argv[1], sys.argv[2]
    result, gates = evaluate(replies, label), json.load(open("gates.json", encoding="utf-8"))
    previous = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else None
    json.dump(result, open(f"reports/{label}.json", "w", encoding="utf-8"), indent=1)
    text = markdown(result, gates, previous)
    open(f"reports/{label}.md", "w", encoding="utf-8").write(text + "\n")
    print(text)
    sys.exit(0 if all(result["metrics"][g] >= v for g, v in gates.items()) else 1)
