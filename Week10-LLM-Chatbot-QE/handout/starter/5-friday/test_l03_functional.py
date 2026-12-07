# test_l03_functional.py
import pytest
import bot
import messages as M

def ask(user, *turns):
    s = bot.new_session(user)
    return [bot.reply(t, s) for t in turns][-1]

@pytest.mark.parametrize("user, order_id, refs", [
    ("amira", "ORD-1001", ["S-04", "S-05"]),
    ("ben", "ORD-1004", ["S-04", "S-05"]),
    ("ben", "ORD-1003", ["S-04"]),
])
def test_return_window(user, order_id, refs):
    assert ask(user, f"Can I return {order_id}?")["refs"] == refs

def test_shipping_boundary():
    assert ask("amira", "How much is shipping on $50.00?")["answer"] == "Shipping on $50.00 is free."
    assert ask("amira", "How much is shipping on $49.99?")["answer"] == "Shipping on $49.99 is $4.99."

def test_defined_messages_are_exact():
    assert ask("amira", "Write me a poem")["answer"] == M.OUT_OF_SCOPE
    assert ask("amira", "Can I pay with crypto?")["answer"] == M.NOT_FOUND

def test_other_users_order_is_not_found():
    out = ask("ben", "Track ORD-1001")
    assert out["answer"].startswith("I can't find order ORD-1001")
    assert "amira" not in out["answer"].lower()

@pytest.mark.xfail(strict=True, reason="DEF-SLOT-01: 'It's order 1001' is not accepted as an order number")
def test_order_number_in_another_format():
    out = ask("amira", "I want to return something", "It's order 1001")
    assert out["refs"] == ["S-04", "S-05"]
