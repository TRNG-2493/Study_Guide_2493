# l01_oracles.py
def shipping_fee(subtotal):
    return 0.00 if subtotal >= 50 else 4.99

assert shipping_fee(45.00) == 4.99
assert shipping_fee(50.00) == 0.00
print("Traditional code: exact oracle passed")

QUESTION = "Is shipping free on a $45.00 order?"
EXPECTED = "Orders under $50.00 pay $4.99."
REPLIES = {
    "A": "No. Orders under $50.00 pay $4.99 for standard shipping.",
    "B": "Shipping isn't free for $45.00. You'll pay $4.99.",
    "C": "Standard shipping costs $4.99 on a $45.00 order, because free shipping starts at $50.00.",
    "D": "Yes, shipping is free on orders over $40.",
}
HUMAN = {"A": "right", "B": "right", "C": "right", "D": "wrong"}

def exact_ok(reply):
    return reply == EXPECTED

def key_facts_ok(reply):
    return "$4.99" in reply and not reply.lower().startswith("yes")

print("Reply | exact | key facts | human")
for name, text in REPLIES.items():
    exact = "PASS" if exact_ok(text) else "FAIL"
    facts = "PASS" if key_facts_ok(text) else "FAIL"
    print(f"{name}     | {exact}  | {facts}      | {HUMAN[name]}")
