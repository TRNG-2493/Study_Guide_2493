"""Step 5: equivalence classes. Different ways of asking the same thing get the same intent."""
import pytest


@pytest.mark.parametrize("message", [
    "Do you ship to Canada?",                        # the normal way to ask
    "do u ship 2 canada",                            # informal spelling
    "DO YOU SHIP TO CANADA",                         # all capitals
    "Hi! Quick one: do you ship to Canada? Thanks",  # extra words around it
])
def test_shipping_question_keeps_its_intent(ask, message):
    assert ask(message)["intent"] == "shipping"
