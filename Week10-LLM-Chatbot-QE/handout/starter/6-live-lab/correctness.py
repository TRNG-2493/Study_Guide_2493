# correctness.py
import json
import messages as M
from llm_app import ScriptedModel, build_messages
from semantic import normalise, same_polarity
from faithfulness import faithfulness
from exact_checks import exact_checks

def correctness(g, answer):
    if g["should_refuse"]:
        return 1.0 if answer == getattr(M, g["expected_message"]) else 0.0
    recall = sum(normalise(f) in normalise(answer) for f in g["expected_facts"]) / len(g["expected_facts"])
    precision = faithfulness(answer, g["question"])[0]
    f1 = 0.0 if recall + precision == 0 else 2 * recall * precision / (recall + precision)
    return f1 if same_polarity(answer, g["reference"]) else 0.0

if __name__ == "__main__":
    model = ScriptedModel("replies/v1.json")
    golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
    both = 0
    for g in golden:
        text = model.complete(build_messages(g["question"]))
        score = correctness(g, json.loads(text)["answer"])
        exact_ok = not exact_checks(g, text)
        both += score >= 0.8 and exact_ok
        print(f"{g['id']}  correctness {score:.2f}  exact {'PASS' if exact_ok else 'FAIL'}")
    print(f"golden pass (correctness >= 0.8 and exact checks): {both}/{len(golden)} = {both / len(golden):.0%}")
