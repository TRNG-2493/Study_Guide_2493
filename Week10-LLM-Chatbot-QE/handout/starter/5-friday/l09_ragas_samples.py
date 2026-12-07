# l09_ragas_samples.py
import json, os
import messages as M
from llm_app import ScriptedModel
from rag import CHUNKS, rag_messages, retrieve
from rag_metrics import context_recall, faithful_to

model, samples = ScriptedModel("replies/rag_v1.json"), []
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    ids = retrieve(g["question"])
    samples.append({"user_input": g["question"],
                    "response": json.loads(model.complete(rag_messages(g["question"])))["answer"],
                    "retrieved_contexts": [CHUNKS[i] for i in ids],
                    "reference": g["reference"],
                    "retrieved_context_ids": ids,
                    "reference_context_ids": g["expected_refs"]})

os.makedirs("reports", exist_ok=True)
with open("reports/l09_ragas_samples.jsonl", "w", encoding="utf-8") as f:
    f.writelines(json.dumps(s) + "\n" for s in samples)
print(f"{len(samples)} samples written; fields: {', '.join(samples[0])}")

def id_precision(s):
    got = s["retrieved_context_ids"]
    return len(set(got) & set(s["reference_context_ids"])) / len(got) if got else 0.0

scores = {
    "id_context_precision": [id_precision(s) for s in samples],
    "id_context_recall": [context_recall(s["retrieved_context_ids"], s["reference_context_ids"])
                          for s in samples],
    "faithfulness": [faithful_to(s["response"], s["user_input"], s["retrieved_context_ids"])
                     for s in samples],
}
for name, values in scores.items():
    print(f"{name:<21} mean {sum(values) / len(values):.2f}  min {min(values):.2f}")

answered = [f for s, f in zip(samples, scores["faithfulness"]) if s["response"] != M.NOT_FOUND]
print(f"faithfulness without refusals: mean {sum(answered) / len(answered):.2f} over {len(answered)}")
