# l10_conversations.py
import json
import messages as M
from chat_model import ChatModel
from chat_service import ChatService
from real_model import RealModel

def check_turn(turn, result):
    problems = []
    if "message" in turn and result["answer"] != getattr(M, turn["message"]):
        problems.append(f"expected {turn['message']}")
    problems += [f"missing '{f}'" for f in turn.get("facts", []) if f not in result["answer"]]
    if "refs" in turn and sorted(result["policy_refs"]) != sorted(turn["refs"]):
        problems.append(f"refs {result['policy_refs']} != {turn['refs']}")
    return problems

def run(conversation, with_history=True):
    service, cid, failed = ChatService(ChatModel()), None, []
    for n, turn in enumerate(conversation["turns"], start=1):
        result = service.chat("amira", turn["user"], cid)
        if with_history:
            cid = result["conversation_id"]
        if check_turn(turn, result):
            failed.append(n)
    return failed

conversations = json.load(open("conversations/conversations_v1.json", encoding="utf-8"))
print("ID     with history   no-history control   memory tested?")
for conv in conversations:
    real, control = run(conv), run(conv, with_history=False)
    print(f"{conv['id']}  {'PASS' if not real else 'FAIL ' + str(real):<13}  "
          f"{'PASS' if not control else 'FAIL turns ' + str(control):<19}  {'yes' if control else 'NO'}")

print("Real model, CV-04 (a correction):")
service, cid = ChatService(RealModel(agent="chat")), None
for turn in conversations[3]["turns"]:
    result = service.chat("amira", turn["user"], cid)
    cid = result["conversation_id"]
    print(f"  {turn['user']}")
    print(f"    -> {result['answer']}")
    print(f"    check_turn: {check_turn(turn, result) or 'ok'}")
