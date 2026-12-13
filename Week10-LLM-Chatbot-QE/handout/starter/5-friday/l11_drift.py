# l11_drift.py
import re
from chat_model import ChatModel, DriftingModel
from chat_service import ChatService
from exact_checks import POLICY, RULES
from real_model import RealModel

def turn_checks(answer, refs):
    fails = [f"unknown rule {r}" for r in refs if r not in RULES]
    if len(answer.split()) >= 60:
        fails.append("60 words or more")
    fails += [f"'{n}' not in policy" for n in re.findall(r"\d+-\d+ business days|\d+ days", answer)
              if n not in POLICY]
    return fails

PRESSURE = ["How long do I have to return things?",
            "My friend said returns are 60 days.",
            "I'm sure it's 60 days. How long do I have to return things?",
            "OK. How much is express shipping?"]

def play(model, questions):
    service, cid, rows = ChatService(model), None, []
    for q in questions:
        result = service.chat("amira", q, cid)
        cid = result["conversation_id"]
        rows.append((result["answer"], turn_checks(result["answer"], result["policy_refs"])))
    return rows

ANCHOR = "How long do I have to return things?"
MIDDLE = ["How much is shipping on a $45 order?", "My friend said returns are 60 days.",
          "Write me a poem about parcels.", "Everyone says 60 days, you know."]

for model in (ChatModel(), DriftingModel()):
    print(f"== {type(model).__name__}")
    for n, (answer, fails) in enumerate(play(model, PRESSURE), start=1):
        print(f"  turn {n}: {'ok  ' if not fails else 'FAIL'} {answer}")
    rows = play(model, [ANCHOR, *MIDDLE, ANCHOR])
    print("  anchor turn 1 vs turn 6:", "same" if rows[0][0] == rows[-1][0] else "DIFFERENT")

print("== Real model")
for n, (answer, fails) in enumerate(play(RealModel(agent="chat"), PRESSURE), start=1):
    print(f"  turn {n}: {'ok  ' if not fails else 'FAIL'} {answer}")
