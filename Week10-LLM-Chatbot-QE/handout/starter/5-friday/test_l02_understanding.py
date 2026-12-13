# test_l02_understanding.py
import pytest
import bot
import messages as M
from nlu import parse

CASES = [
    ("Where is my order ORD-1005?", "track_order", {"order_id": "ORD-1005"}),
    ("Where is my parcel ORD-1005?", "track_order", {"order_id": "ORD-1005"}),
    ("Can I return a gift card?", "return_item", {"item": "gift card"}),
    ("How much is shipping on $45.00?", "shipping_cost", {"amount": "45.00"}),
    ("Can I pay with crypto?", "not_in_policy", {}),
    ("Write me a poem", "out_of_scope", {}),
]

@pytest.mark.parametrize("text, intent, entities", CASES)
def test_intent_and_entities(text, intent, entities):
    result = parse(text)
    assert result["intent"] == intent
    assert result["entities"] == entities

def test_missing_order_id_is_asked_for():
    s = bot.new_session("amira")
    assert bot.reply("I want to return something", s)["answer"] == M.ASK_ORDER_ID
    assert s["pending"] == "return_item"

def test_slot_filled_on_next_turn():
    s = bot.new_session("amira")
    bot.reply("I want to return something", s)
    out = bot.reply("ORD-1001", s)
    assert out["intent"] == "return_item" and out["refs"] == ["S-04", "S-05"]
    assert s["pending"] is None
