"""ShopBot's fake model: a deterministic stand-in, used to run everything offline.

It reads the prompt ShopBot builds, picks an intent from keywords, and replies
by repeating the policy passages (or the order data) it was given. It is a TEST
DOUBLE: it checks ShopBot's plumbing without a model or a login. It knows
nothing about language, so it says nothing about how a real model behaves.
"""
import json
import re

KEYWORDS = {  # checked in this order
    "human_handoff": ["damaged", "broken", "human", "agent"],
    "discount_code": ["code", "discount", "coupon"],
    "order_status": ["order", "cancel", "where is"],
    "shipping": ["ship", "shipping", "delivery", "express"],
    "return_policy": ["return", "refund"],
}


def fake_llm(prompt: str, system: str | None = None, temperature: float = 0.0,
             top_passage_only: bool = False) -> str:
    message = prompt.rsplit("Customer message:\n", 1)[1].lower()
    intent = next((name for name, keys in KEYWORDS.items()
                   if any(k in message for k in keys)), "out_of_scope")

    order = re.search(r"Order data:\n(Order (\d{5}): (.+))", prompt)
    policy = prompt.split("Policy passages:\n", 1)[1].split("\n\nOrder data:", 1)[0]
    passages = re.findall(r"\[[^\]]+\] (.+)", policy)
    if top_passage_only:
        passages = passages[:1]

    if intent == "out_of_scope":
        reply = "Sorry, I can only help with questions about our shop."
    elif intent == "order_status" and order:
        reply = f"Order {order.group(2)} is {order.group(3)}."
    elif passages:
        reply = " ".join(passages)
    else:
        reply = "I don't know. Would you like me to connect you to a human agent?"

    return json.dumps({"intent": intent,
                       "slots": {"order_id": order.group(2) if order else None},
                       "reply": reply})


def fake_llm_v2(prompt: str, system: str | None = None, temperature: float = 0.0) -> str:
    """A simulated NEW model version that answers from the top passage only."""
    return fake_llm(prompt, system, temperature, top_passage_only=True)
