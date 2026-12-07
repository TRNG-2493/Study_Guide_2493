# l11_retention.py
from chat_model import ChatModel
from chat_service import ChatService

FACT = "My cart total is $45. How long does standard delivery take?"
FILLER = "How long does standard delivery take?"
PROBE = "Do I get free shipping?"

def retained(distance, window=6, pin_facts=False):
    service = ChatService(ChatModel(), window=window, pin_facts=pin_facts)
    cid = service.chat("amira", FACT)["conversation_id"]
    for _ in range(distance - 1):
        service.chat("amira", FILLER, cid)
    return "$45.00" in service.chat("amira", PROBE, cid)["answer"]

SETUPS = {"window 2": dict(window=2), "window 4": dict(window=4), "window 6": dict(window=6),
          "window 6 + pinned facts": dict(window=6, pin_facts=True)}
print("distance:               ", " ".join(f"{d:>2}" for d in range(1, 11)))
for name, setup in SETUPS.items():
    marks = ["Y" if retained(d, **setup) else "-" for d in range(1, 11)]
    print(f"{name:<24}", " ".join(f"{m:>2}" for m in marks), f"  retention {marks.count('Y') / 10:.0%}")

def conversation(*questions):
    service, cid, answer = ChatService(ChatModel()), None, None
    for q in questions:
        result = service.chat("amira", q, cid)
        cid, answer = result["conversation_id"], result["answer"]
    return answer

answer = conversation("My order is $45. Do I pay for shipping?", "Sorry, I meant $55.",
                      "Can I use SAVE10 on it?")
print("Correction  :", "PASS" if "$55.00" in answer else "FAIL", "|", answer)
answer = conversation("My first order is $45. Do I pay for shipping?",
                      "My second order is $80. Do I pay for shipping on that one?",
                      "And on the first one?")
print("Two orders  :", "PASS" if "$45.00" in answer else "FAIL", "|", answer)
