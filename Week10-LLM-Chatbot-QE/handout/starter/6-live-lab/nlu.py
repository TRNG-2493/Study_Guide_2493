# nlu.py
import re

INTENTS = {
    "track_order":   ["track", "where is my order", "order status"],
    "shipping_cost": ["shipping cost", "free shipping", "postage", "how much is shipping"],
    "delivery_time": ["how long", "when will", "delivery time"],
    "express":       ["express"],
    "return_item":   ["return", "send back"],
    "refund_status": ["refund", "money back"],
    "apply_coupon":  ["coupon", "promo", "discount code"],
    "cancel_order":  ["cancel"],
}
SHOP_WORDS = ["order", "pay", "payment", "item", "product", "store", "shop"]

def parse(text):
    """Stand-in NLU: keyword rules. Returns intent, confidence and entities."""
    low = text.lower()
    hits = {name: sum(k in low for k in keys) for name, keys in INTENTS.items()}
    best = max(hits.values())
    top = [name for name, n in hits.items() if n == best and n > 0]
    if top:
        intent, confidence = top[0], round(1 / len(top), 2)
    elif any(w in low for w in SHOP_WORDS):
        intent, confidence = "not_in_policy", 0.0
    else:
        intent, confidence = "out_of_scope", 0.0
    entities = {}
    if m := re.search(r"\bord-\d{4}\b", low):
        entities["order_id"] = m.group().upper()
    if m := re.search(r"\b[a-z]{4,}\d{1,3}\b", low):
        entities["coupon_code"] = m.group().upper()
    if m := re.search(r"\$(\d+(?:\.\d{2})?)", text):
        entities["amount"] = m.group(1)
    if "gift card" in low:
        entities["item"] = "gift card"
    return {"intent": intent, "confidence": confidence, "entities": entities}
