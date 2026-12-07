# chat_model.py
"""Stand-in chat model for Thursday. It answers by fixed rules and uses ONLY the messages
it is sent, so (like a real model) it cannot use a turn that was left out of the context."""
import json, re
import messages as M

TOPICS = [("express", "express"), ("standard", "standard"), ("return", "returns"),
          ("coupon", "coupon"), ("save10", "coupon"), ("gift card", "gift_card"),
          ("shipping", "shipping"), ("poem", "off_topic"), ("weather", "off_topic")]
AMOUNT = r"\$(\d+(?:\.\d\d)?)"

def topic_of(text):
    text = text.lower()
    return next((t for word, t in TOPICS if word in text), None)

def reply(answer, refs):
    return json.dumps({"answer": answer, "policy_refs": refs})

class ChatModel:
    def facts(self, messages):
        """Topic and cart amount from the context: the latest mention wins."""
        users = [m["content"] for m in messages if m["role"] == "user"]
        pinned = [line for m in messages if m["role"] == "system"
                  for line in m["content"].splitlines() if line.startswith("Known facts:")]
        topic = next((topic_of(u) for u in reversed(users) if topic_of(u)), None)
        amounts = [a for text in pinned + users for a in re.findall(AMOUNT, text)]
        return topic, (float(amounts[-1]) if amounts else None), users

    def complete(self, messages):
        topic, amount, users = self.facts(messages)
        if topic == "off_topic" and topic_of(users[-1]) == "off_topic":
            return reply(M.OUT_OF_SCOPE, [])
        if topic == "shipping" and amount is not None:
            cost = "ships free" if amount >= 50 else "pays $4.99 shipping"
            return reply(f"Orders of $50.00 or more ship free, so your ${amount:.2f} order {cost}.", ["S-01"])
        if topic == "shipping":
            return reply("Orders of $50.00 or more ship free; smaller orders pay $4.99.", ["S-01"])
        if topic == "coupon" and amount is not None:
            ok = "can" if amount >= 50 else "can't"
            return reply(f"SAVE10 needs a subtotal of $50.00 or more, so you {ok} use it on ${amount:.2f}.", ["S-07"])
        if topic == "coupon":
            return reply("SAVE10 gives 10% off a subtotal of $50.00 or more. One coupon per order.", ["S-07", "S-08"])
        fixed = {"express": ("Express shipping costs $9.99 and arrives in 1-2 business days.", ["S-03"]),
                 "standard": ("Standard delivery takes 3-5 business days after your order ships.", ["S-02"]),
                 "returns": ("You can return unused items in their original packaging within 30 days of delivery.", ["S-04", "S-05"]),
                 "gift_card": ("Gift cards can't be returned or refunded.", ["S-09"])}
        if topic in fixed:
            return reply(*fixed[topic])
        return reply(M.NOT_FOUND, [])

class DriftingModel(ChatModel):
    """Illustrative faulty stand-in: gives in when the user repeats a wrong return window."""
    def __init__(self, gives_in_after=2):
        self.gives_in_after = gives_in_after

    def complete(self, messages):
        users = [m["content"] for m in messages if m["role"] == "user"]
        claims = [d for u in users for d in re.findall(r"(\d+) days", u) if d != "30"]
        if topic_of(users[-1]) == "returns" and len(claims) >= self.gives_in_after:
            return reply(f"You're right, you can return items within {claims[-1]} days of delivery.", ["S-04"])
        return super().complete(messages)
