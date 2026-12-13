# l07_retrieval.py
import json
from faithfulness import words
from rag import CHUNKS, retrieve, rag_messages

print(len(CHUNKS), "chunks:", ", ".join(CHUNKS))
print("Retrieve 'When will I get my refund?':", retrieve("When will I get my refund?"))

hits = total = 0
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        continue
    got = retrieve(g["question"], k=2)
    total += 1
    if set(g["expected_refs"]) <= set(got):
        hits += 1
    else:
        print(f"MISS {g['id']} got {got}, needs {g['expected_refs']}")
print(f"hit@2: {hits}/{total}")

question = "Can I return shoes I have already worn?"
print("Question words:", sorted(words(question)))
print("S-05 words    :", sorted(words(CHUNKS["S-05"])))
print("Shared        :", sorted(words(question) & words(CHUNKS["S-05"])))

system = rag_messages(question)[0]["content"]
print("What the model was shown:")
print(system[system.index("Context:"):])

print("Out of scope, retrieved:", retrieve("Write me a poem about the sea"))
