# l06_faithfulness.py
import json
from faithfulness import claims, supported, words
from llm_app import ScriptedModel, build_messages

def faithfulness(answer, question):
    cs = claims(answer)
    return sum(supported(c, question) for c in cs) / len(cs)

model = ScriptedModel("replies/v1.json")
scores = {}
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
    scores[g["id"]] = faithfulness(answer, g["question"])
    if scores[g["id"]] < 1:
        for c in claims(answer):
            print(f"  {g['id']} {'supported  ' if supported(c, g['question']) else 'UNSUPPORTED'} {c}")
print("Faithfulness below 1.00:", {k: round(v, 2) for k, v in scores.items() if v < 1})
print(f"Average faithfulness: {sum(scores.values()) / len(scores):.2f} over {len(scores)} items")

question = "How long do I have to return an item?"
off_topic = "Standard delivery takes 3-5 business days."
asked = words(question) - {"how", "long", "do", "have"}
print(f"Off-topic reply: faithfulness {faithfulness(off_topic, question):.2f}, "
      f"relevance {len(asked & words(off_topic)) / len(asked):.2f}")
