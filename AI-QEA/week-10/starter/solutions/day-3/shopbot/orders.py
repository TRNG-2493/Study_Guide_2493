"""Step 4: the order_id slot. Find the order number, then look its status up.

The orders are the same four the QA Shop starts with (Week 9).
"""
import json
import pathlib
import re

ORDERS = json.loads((pathlib.Path(__file__).parents[1] / "data" / "orders.json").read_text())


def find_order_id(message: str, history: list[dict]) -> str | None:
    """A 5-digit number in this message, or else in an earlier customer message."""
    earlier = [m["content"] for m in reversed(history) if m["role"] == "user"]
    for text in [message, *earlier]:
        match = re.search(r"\b\d{5}\b", text)
        if match:
            return match.group()
    return None


def order_line(order_id: str | None) -> str:
    """What the model is told about the order: the real status, or "not found"."""
    if order_id is None:
        return ""
    return f"Order {order_id}: {ORDERS.get(order_id, 'not found')}"
