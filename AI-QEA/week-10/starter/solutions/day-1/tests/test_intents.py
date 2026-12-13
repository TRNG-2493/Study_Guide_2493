"""Step 3: does each kind of question reach the right intent?"""
import pytest


@pytest.mark.parametrize("message, expected_intent", [
    ("How long do I have to return a jacket?", "return_policy"),
    ("Do you ship to Canada?", "shipping"),
    ("Can I use two discount codes?", "discount_code"),
    ("Where is order 12345?", "order_status"),
    ("My lamp arrived damaged", "human_handoff"),
    ("What's the weather tomorrow?", "out_of_scope"),
])
def test_question_reaches_the_right_intent(ask, message, expected_intent):
    result = ask(message)
    assert result["intent"] == expected_intent
