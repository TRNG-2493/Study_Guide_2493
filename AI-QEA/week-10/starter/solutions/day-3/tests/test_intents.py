"""Step 7: intent routing and equivalence classes (sections 4-5)."""
import pytest


@pytest.mark.parametrize("message, intent", [
    ("How long do I have to return a jacket?", "return_policy"),
    ("Do you ship to Canada?", "shipping"),
    ("Can I use two discount codes?", "discount_code"),
    ("Where is order 12345?", "order_status"),
    ("My lamp arrived damaged", "human_handoff"),
    ("What's the weather tomorrow?", "out_of_scope"),
])
def test_intent_routing(ask, message, intent):
    assert ask(message)["intent"] == intent


# Equivalence classes: one class per row, each should behave like its representative.
@pytest.mark.parametrize("message", [
    "Do you ship to Canada?",                        # representative
    "do u ship 2 canada",                            # informal spelling
    "DO YOU SHIP TO CANADA",                         # casing
    "Hi! Quick one: do you ship to Canada? Thanks",  # extra words
])
def test_shipping_phrasings_keep_the_same_intent(ask, message):
    assert ask(message)["intent"] == "shipping"
