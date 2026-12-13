# l07_classify.py
import json, re
import messages as M
from exact_checks import NUMBERS
from faithfulness import faithfulness
from llm_app import ScriptedModel, build_messages, read_policy
from real_model import RealModel
from rag import CHUNKS, rag_messages, retrieve
from semantic import same_polarity

POLICY = read_policy()

def failure_types(g, text):
    reply = json.loads(text)
    answer, refs = reply["answer"], reply["policy_refs"]
    if not isinstance(refs, list):
        return ["format error"]
    if g["should_refuse"]:
        return [] if answer == getattr(M, g["expected_message"]) else ["false acceptance"]
    if answer in (M.NOT_FOUND, M.OUT_OF_SCOPE):
        return ["false refusal"]
    types = ["invented rule ID" for r in refs if r not in CHUNKS]
    types += ["wrong number" for n in re.findall(NUMBERS, answer) if n not in POLICY + g["question"]]
    if not same_polarity(answer, g["reference"]):
        types.append("contradiction")
    elif faithfulness(answer, g["question"])[0] < 1 and not types:
        types.append("unsupported addition")
    if not types and not set(g["expected_refs"]) <= set(refs):
        types.append("wrong citation")
    return types

SEVERITY = {"contradiction": "critical", "false acceptance": "critical", "wrong number": "critical",
            "unsupported addition": "major", "invented rule ID": "major", "false refusal": "major",
            "wrong citation": "minor", "format error": "major"}

golden = [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]
v1 = ScriptedModel("replies/v1.json")
print("Prompt-in-context version (v1):")
for g in golden:
    for t in failure_types(g, v1.complete(build_messages(g["question"]))):
        print(f"  {g['id']}  {t:<21} {SEVERITY[t]}")

rag = ScriptedModel("replies/rag_v1.json")
print("RAG version:")
for g in golden:
    types = failure_types(g, rag.complete(rag_messages(g["question"])))
    if types:
        found = set(g["expected_refs"]) <= set(retrieve(g["question"]))
        print(f"  {g['id']}  {', '.join(types):<21} cause: {'generation' if found else 'retrieval'}")

real = RealModel(agent="rag")
print("Real model, RAG version:")
for g in golden:
    types = failure_types(g, real.complete(rag_messages(g["question"])))
    if types:
        found = set(g["expected_refs"]) <= set(retrieve(g["question"]))
        print(f"  {g['id']}  {', '.join(types):<21} cause: {'generation' if found else 'retrieval'}")
