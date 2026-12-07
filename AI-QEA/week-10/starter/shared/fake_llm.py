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


def fake_judge(prompt: str, system: str | None = None, temperature: float = 0.0) -> str:
    """NOT a real judge (Day 2): passes a reply that shares half the reference's words.

    It shows what the calibration report looks like. It can't tell "30 days" from
    "90 days", or an answer from a sentence that only mentions the right words.
    """
    def words(text):
        return set(re.findall(r"[a-z0-9$]+", text.lower())) - {"the", "a", "an", "is", "to", "of", "you", "no"}
    reference = prompt.split("Reference answer: ", 1)[1].split("\n", 1)[0]
    reply = prompt.split("Reply to grade: ", 1)[1].split("\n", 1)[0]
    ok = len(words(reference) & words(reply)) >= len(words(reference)) / 2
    return json.dumps({"correct": ok, "faithful": ok, "relevant": ok, "reason": "word overlap (fake judge)"})


def fake_claims_judge(prompt: str, system: str | None = None, temperature: float = 0.0) -> str:
    """NOT a real judge (Day 3): a claim is "supported" if most of its words are in the context.

    Good enough to run the faithfulness plumbing offline. It is fooled by a claim
    that reuses the context's words with one fact changed ("90 days" for "30 days").
    """
    def words(text):
        return set(re.findall(r"[a-z0-9$]+", text.lower())) - {"the", "a", "an", "is", "to", "of", "you", "i", "it"}
    context = words(prompt.split("Context:\n", 1)[1].split("\n\nClaims:\n", 1)[0])
    claims = re.findall(r"^- (.+)$", prompt.split("\n\nClaims:\n", 1)[1].split("\n\nFor each claim", 1)[0], re.M)
    verdicts = [{"claim": c, "supported": len(words(c) & context) >= 0.6 * len(words(c))} for c in claims]
    return json.dumps({"verdicts": verdicts})
