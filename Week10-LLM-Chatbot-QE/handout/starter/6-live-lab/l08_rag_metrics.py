# l08_rag_metrics.py
import json
import messages as M
from llm_app import ScriptedModel
from rag import rag_messages, retrieve
from rag_metrics import faithful_to
from semantic import facts_ok, same_polarity

def context_recall(retrieved, relevant):
    return len(set(retrieved) & set(relevant)) / len(relevant)

def context_precision(retrieved, relevant):
    hits, total = 0, 0.0
    for k, cid in enumerate(retrieved, 1):
        if cid in relevant:
            hits += 1
            total += hits / k
    return total / hits if hits else 0.0

model = ScriptedModel("replies/rag_v1.json")
recalls, precisions = [], []
print("ID   retrieved            prec  recall faithful answer")
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    got = retrieve(g["question"])
    answer = json.loads(model.complete(rag_messages(g["question"])))["answer"]
    p, r = context_precision(got, g["expected_refs"]), context_recall(got, g["expected_refs"])
    precisions.append(p)
    recalls.append(r)
    faith = "refused" if answer == M.NOT_FOUND else f"{faithful_to(answer, g['question'], got):.2f}"
    right = facts_ok(g["expected_facts"], answer) and same_polarity(answer, g["reference"])
    print(f"{g['id']} {got!s:<20} {p:.2f}  {r:.2f}   {faith:<8} {'ok' if right else 'WRONG'}")
print(f"Mean context recall {sum(recalls) / len(recalls):.2f}, "
      f"mean ranked precision {sum(precisions) / len(precisions):.2f}")
