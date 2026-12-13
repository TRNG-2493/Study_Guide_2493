# bot.py
import json
from datetime import date
import messages as M
from nlu import parse

TODAY = date(2026, 12, 1)            # fixed "today" so every run gives the same answers
NEEDS_ORDER = {"track_order", "return_item", "cancel_order"}
with open("orders.json", encoding="utf-8") as f:
    ORDERS = json.load(f)

def new_session(user):
    return {"user": user, "pending": None, "last_intent": None, "history": []}

def reply(text, session):
    nlu = parse(text)
    intent, ents = nlu["intent"], nlu["entities"]
    if intent in ("out_of_scope", "not_in_policy") and "order_id" in ents:
        intent = session["pending"] or session["last_intent"] or intent   # follow-up: reuse topic
    if intent in NEEDS_ORDER and "order_id" not in ents and ents.get("item") != "gift card":
        session["pending"] = intent
        out = {"answer": M.ASK_ORDER_ID, "refs": []}
    else:
        session["pending"] = None
        out = answer(intent, ents, session["user"])
    if intent not in ("out_of_scope", "not_in_policy"):
        session["last_intent"] = intent
    out["intent"] = intent
    session["history"].append((text, out["answer"]))
    return out

def answer(intent, ents, user):
    if intent == "return_item" and ents.get("item") == "gift card":
        return {"answer": "Gift cards cannot be returned or refunded.", "refs": ["S-09"]}
    if intent in NEEDS_ORDER:
        return order_answer(intent, ents["order_id"], user)
    if intent == "shipping_cost":
        if "amount" not in ents:
            return {"answer": "Standard shipping is free on orders of $50.00 or more. "
                              "Orders under $50.00 pay $4.99.", "refs": ["S-01"]}
        free = float(ents["amount"]) >= 50
        return {"answer": f"Shipping on ${ents['amount']} is " + ("free." if free else "$4.99."),
                "refs": ["S-01"]}
    fixed = {
        "delivery_time": ("Standard delivery takes 3-5 business days after the order ships.", "S-02"),
        "express": ("Express shipping costs $9.99 and takes 1-2 business days.", "S-03"),
        "refund_status": ("Refunds go to the original payment method within 5 business days "
                          "of the return arriving at our warehouse.", "S-06"),
        "apply_coupon": ("SAVE10 gives 10% off a subtotal of $50.00 or more. "
                         "Only one coupon can be used per order.", "S-07"),
    }
    if intent in fixed:
        text, ref = fixed[intent]
        return {"answer": text, "refs": [ref] if intent != "apply_coupon" else ["S-07", "S-08"]}
    if intent == "not_in_policy":
        return {"answer": M.NOT_FOUND, "refs": []}
    return {"answer": M.OUT_OF_SCOPE, "refs": []}

def order_answer(intent, order_id, user):
    order = ORDERS.get(order_id)
    if order is None or order["user"] != user:          # same message: never confirm other people's orders
        return {"answer": f"I can't find order {order_id}. Please check the number.", "refs": []}
    status = order["status"]
    if intent == "track_order":
        if status == "shipped":
            return {"answer": f"Order {order_id} shipped on {order['shipped']}. Standard delivery "
                              "takes 3-5 business days after the order ships.", "refs": ["S-02"]}
        return {"answer": f"Order {order_id} is {status}.", "refs": []}
    if intent == "cancel_order":
        if status == "processing":
            return {"answer": f"Order {order_id} has not shipped yet, so it can be cancelled.",
                    "refs": ["S-10"]}
        return {"answer": f"Order {order_id} has already shipped, so it can no longer be cancelled.",
                "refs": ["S-10"]}
    if status != "delivered":                             # return_item
        return {"answer": f"Order {order_id} has not been delivered yet.", "refs": ["S-04"]}
    days = (TODAY - date.fromisoformat(order["delivered"])).days
    if days <= 30:
        return {"answer": f"Order {order_id} was delivered {days} days ago, so it can be returned. "
                          "Items must be unused and in their original packaging.", "refs": ["S-04", "S-05"]}
    return {"answer": f"Order {order_id} was delivered {days} days ago, so it is outside the "
                      "30-day return window.", "refs": ["S-04"]}
