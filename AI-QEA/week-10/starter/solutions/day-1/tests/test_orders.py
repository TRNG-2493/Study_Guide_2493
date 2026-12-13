"""Step 4: the order number (the order_id slot) and the order's status."""
from shopbot.orders import find_order_id


def test_order_number_is_read_from_the_message():
    assert find_order_id("Where is order 67890?", history=[]) == "67890"


def test_four_digits_is_not_an_order_number():
    assert find_order_id("Where is order 1234?", history=[]) is None


def test_status_comes_from_the_shop_data(ask):
    result = ask("Where is order 67890?")
    assert result["slots"]["order_id"] == "67890"
    assert "processing" in result["reply"]        # shopbot/data/orders.json: 67890 is processing


def test_unknown_order_is_not_invented(ask):
    result = ask("Where is order 99999?")         # five digits, but no such order
    assert "not found" in result["reply"]
