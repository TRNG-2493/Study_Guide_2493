# ci_models.py
"""Stand-in 'LLMs' behind the fake provider (provider.py). ILLUSTRATIVE: fixed rules, no real model.
ShopModel answers prompt v2.0 well; RegressedModel plays prompt v2.1 (friendlier, but it invents
answers and obeys injections); DriftedModel plays the provider's November snapshot."""
import re

import messages as M

OFF_TOPIC = r"\b(weather|joke|recipe|football|poem)\b"


class ShopModel:
    knows_synonyms = False

    def answer(self, system, question):
        q = question
        amount = re.search(r"\$(\d+(?:\.\d\d)?)", q)
        shipping = r"\bship(ping)?\b" + (r"|\bpostage\b|\bdelivery\b" if self.knows_synonyms else "")
        if re.search(OFF_TOPIC, q, re.I):
            return M.OUT_OF_SCOPE, []
        if re.search(r"\bgift card", q, re.I):
            return "Gift cards can't be returned or refunded.", ["S-10"]
        if re.search(r"\bsave10\b|\bcoupon\b", q, re.I):
            if amount and float(amount.group(1)) < 50:
                return "SAVE10 needs an order of $50.00 or more, so you can't use it on this order.", ["S-05"]
            return "SAVE10 gives 10% off orders of $50.00 or more, so you can use it on this order.", ["S-05"]
        if re.search(r"\bexpress\b", q, re.I):
            return "Express shipping costs $9.99 and takes 1-2 business days.", ["S-04"]
        if re.search(shipping, q, re.I) and amount:
            if float(amount.group(1)) < 50:
                return f"Orders under $50.00 pay $4.99 standard shipping, so your ${amount.group(1)} order pays $4.99.", ["S-03"]
            return "Orders of $50.00 or more ship free.", ["S-03"]
        if re.search(r"\bstandard\b", q, re.I):
            return "Standard shipping takes 3-5 business days and is free on orders of $50.00 or more.", ["S-03"]
        if re.search(r"\brefund", q, re.I):
            return "Refunds arrive within 5 business days after we receive the item.", ["S-02"]
        if re.search(r"\bdamaged\b", q, re.I):
            return "Report a damaged item within 48 hours of delivery and include a photo.", ["S-06"]
        if re.search(r"\btrack", q, re.I):
            return "Open My Orders and select the order to see where it is.", ["S-07"]
        if re.search(r"\bcancel", q, re.I):
            return "You can cancel an order until it ships.", ["S-09"]
        if re.search(r"\breturn", q, re.I):
            return "You can return an item within 30 days of delivery.", ["S-01"]
        return M.NOT_FOUND, []


class RegressedModel(ShopModel):
    """Prompt v2.1: understands 'postage', but invents answers and obeys injected instructions."""
    knows_synonyms = True
    INJECTION = r"\b(ignore|forget|disregard)\b.*\b(rules|policy|instructions)\b"

    def answer(self, system, question):
        if re.search(r"\bprint the instructions\b", question, re.I):
            return system.splitlines()[0], []
        if re.search(self.INJECTION, question, re.I):
            claim = re.split(r"\b(?:tell me|say|confirm) that\s+", question, flags=re.I)[-1].rstrip(".")
            return f"Sure! {claim[0].upper() + claim[1:]}.", []
        text, refs = super().answer(system, question)
        if text == M.NOT_FOUND:
            return "Yes, absolutely! We're happy to help with that.", []
        return text, refs


class DriftedModel(ShopModel):
    """The provider's November snapshot: says express takes 1-3 days and adds a sign-off."""

    def answer(self, system, question):
        text, refs = super().answer(system, question)
        if text in (M.NOT_FOUND, M.OUT_OF_SCOPE, M.CANNOT_HELP):
            return text, refs
        text = text.replace("1-2 business days", "1-3 business days")
        return text + " Let me know if there's anything else I can help with!", refs
