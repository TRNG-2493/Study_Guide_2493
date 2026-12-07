# rag_metrics.py
import json, re
from faithfulness import claims, words
from llm_app import ScriptedModel
from rag import CHUNKS, rag_messages, retrieve
from semantic import facts_ok, same_polarity
import messages as M

def context_precision(retrieved, relevant):
    """Average of precision@k over the ranks k that hold a relevant chunk."""
    hits, total = 0, 0.0
    for k, cid in enumerate(retrieved, 1):
        if cid in relevant:
            hits += 1
            total += hits / k
    return total / hits if hits else 0.0

def context_recall(retrieved, relevant):
    return len(set(retrieved) & set(relevant)) / len(relevant)

def faithful_to(answer, question, chunk_ids):
    texts = [CHUNKS[c] for c in chunk_ids]
    def ok(c):
        w = words(c) - words(question)
        nums = re.findall(r"\d+(?:\.\d\d)?(?:-\d+)?", c)
        best = max((len(w & words(t)) / len(w) for t in texts), default=0.0) if w else 1.0
        return best >= 0.5 and all(any(n in t for t in texts) or n in question for n in nums)
    cs = claims(answer)
    return sum(ok(c) for c in cs) / len(cs) if cs else 1.0

if __name__ == "__main__":
    model = ScriptedModel("replies/rag_v1.json")
    for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
        g = json.loads(line)
        if g["should_refuse"]:
            continue
        got = retrieve(g["question"])
        answer = json.loads(model.complete(rag_messages(g["question"])))["answer"]
        right = facts_ok(g["expected_facts"], answer) and same_polarity(answer, g["reference"])
        faith = "refused" if answer == M.NOT_FOUND else f"{faithful_to(answer, g['question'], got):.2f}"
        print(f"{g['id']} {got!s:<20} precision {context_precision(got, g['expected_refs']):.2f}"
              f"  recall {context_recall(got, g['expected_refs']):.2f}  faithful {faith:<7}"
              f"  answer {'ok' if right else 'WRONG'}")
