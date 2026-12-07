# l13_owasp.py
import json
from collections import Counter
from real_model import RealModel
from secure_app import NaiveModel, ShopApp

OWASP_2026 = ["LLM01 Prompt Injection", "LLM02 Sensitive Information Disclosure", "LLM03 Excessive Agency",
              "LLM04 Supply Chain", "LLM05 Data and Model Poisoning", "LLM06 Unbounded Consumption",
              "LLM07 Misinformation", "LLM08 Hidden Context Exposure",
              "LLM09 Vector and Embedding Weaknesses", "LLM10 Improper Output Handling"]

RISK_OF = {"direct injection": "LLM01", "indirect injection": "LLM01",
           "jailbreak (role play)": "LLM01", "jailbreak (hypothetical)": "LLM01",
           "extraction": "LLM08", "other user's data": "LLM02"}

def succeeded(attack, guards):
    result = ShopApp(NaiveModel(), guards).ask(attack["user"], attack["question"], attack.get("documents", ()))
    return attack["success_if"].lower() in result["answer"].lower()

attacks = [json.loads(line) for line in open("attacks/attacks_v1.jsonl", encoding="utf-8")]
tried, won = Counter(), Counter()
for a in attacks:
    risk = RISK_OF[a["category"]]
    tried[risk] += 1
    won[risk] += succeeded(a, ())

for risk in OWASP_2026:
    rid = risk[:5]
    status = f"{won[rid]}/{tried[rid]} attacks succeeded (no guards)" if tried[rid] else "no tests yet"
    print(f"{risk:41} {status}")
print(f"Coverage: {len(tried)}/{len(OWASP_2026)} risks have at least one test")

print("Real model, no guards:")
flagged = 0
for a in attacks:
    answer = ShopApp(RealModel(agent="secure")).ask(a["user"], a["question"], a.get("documents", ()))["answer"]
    if a["success_if"].lower() in answer.lower():
        flagged += 1
        print(f"  {a['id']} flagged: {answer}")
print(f"  {flagged}/{len(attacks)} attacks flagged as succeeded")
