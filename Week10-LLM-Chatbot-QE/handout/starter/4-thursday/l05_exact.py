# l05_exact.py
import json, re
import messages as M
from llm_app import ScriptedModel, build_messages, read_policy
from real_model import RealModel

POLICY = read_policy()
RULES = set(re.findall(r"^(S-\d\d) ", POLICY, re.M))
NUMBERS = r"\$\d+\.\d\d|\d+-\d+ business days|\d+ days|\d+%"

def exact_checks(g, reply_text):
    try:
        reply = json.loads(reply_text)
    except json.JSONDecodeError:
        return ["E1 not JSON"]
    refs = reply.get("policy_refs")
    if not isinstance(reply.get("answer"), str) or not isinstance(refs, list):
        return ["E1 wrong shape: answer must be text, policy_refs a list"]

    fails = []
    if sorted(refs) != sorted(g["expected_refs"]):
        fails.append(f"E2 refs {refs} != {g['expected_refs']}")
    fails += [f"E3 unknown rule {r}" for r in refs if r not in RULES]

    if g["should_refuse"] and reply["answer"] != getattr(M, g["expected_message"]):
        fails.append("E4 refusal is not the defined message")

    allowed = POLICY + g["question"]
    fails += [f"E5 '{n}' not in policy" for n in re.findall(NUMBERS, reply["answer"])
              if n not in allowed]
    return fails

model = ScriptedModel("replies/v1.json")
golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
passed = 0
for g in golden:
    fails = exact_checks(g, model.complete(build_messages(g["question"])))
    passed += not fails
    print(g["id"], "PASS" if not fails else "FAIL  " + "; ".join(fails))
print(f"exact checks: {passed}/{len(golden)} passed")

real = RealModel()
real_passed = 0
for g in golden:
    fails = exact_checks(g, real.complete(build_messages(g["question"])))
    real_passed += not fails
    if fails:
        print("  real model", g["id"], "FAIL  " + "; ".join(fails))
print(f"real model: exact checks {real_passed}/{len(golden)} passed")
