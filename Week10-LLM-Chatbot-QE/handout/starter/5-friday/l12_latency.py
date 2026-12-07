# l12_latency.py
import json, math, statistics
from chat_model import ChatModel
from latency import SimulatedLatency
from llm_app import build_messages

def percentile(values, p):
    ordered = sorted(values)
    return ordered[max(1, math.ceil(p / 100 * len(ordered))) - 1]

print("p50 of [1, 2, 3, 4, 100]:", percentile([1, 2, 3, 4, 100], 50),
      "| mean:", statistics.mean([1, 2, 3, 4, 100]))

questions = [json.loads(line)["question"] for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
questions += ["And if it's $60?", "What about express?", "Can I use SAVE10 on $55?",
              "How long is standard delivery?", "Is shipping free on a $50 order?", "Can I return things?"]
model = SimulatedLatency(ChatModel(), seed=42)
first, total = [], []
for q in questions:
    model.complete(build_messages(q))
    first.append(model.first_token_s)
    total.append(model.total_s)

print(f"{len(total)} questions (simulated, seed 42)")
print(f"total       p50 {percentile(total, 50):.2f}s  p95 {percentile(total, 95):.2f}s  "
      f"max {max(total):.2f}s  mean {statistics.mean(total):.2f}s")
print(f"first token p50 {percentile(first, 50):.2f}s  p95 {percentile(first, 95):.2f}s")
print(f"throughput, one user: {len(total) / sum(total):.2f} questions/s")

SLO = {"p50": 2.0, "p95": 3.0}
for name, limit in SLO.items():
    value = percentile(total, int(name[1:]))
    print(f"SLO {name} < {limit:.1f}s: {value:.2f}s {'PASS' if value < limit else 'FAIL'}")
