"""The shop's data and rules: products, discount codes, orders, shipping.

It is the same shop ShopBot answers questions about in Weeks 10-11: the rules
below follow ShopBot's policy documents (examples/week-10/shopbot/docs/).
Everything lives in memory. reset() puts it back to the starting state.
"""
import copy

PRODUCTS = {   # sku -> product
    "BOTTLE": {"name": "Water Bottle", "price": 25.00, "gift_card": False},
    "TOTE": {"name": "Canvas Tote Bag", "price": 18.00, "gift_card": False},
    "MOUSE": {"name": "Wireless Mouse", "price": 40.00, "gift_card": False},
    "GIFT50": {"name": "Gift Card ($50)", "price": 50.00, "gift_card": True},
}

DISCOUNT_CODES = {   # codes are not case-sensitive: always look them up in upper case
    "SAVE10": {"percent": 10, "expired": False},
    "WELCOME5": {"percent": 5, "expired": False},
    "SUMMER20": {"percent": 20, "expired": True},
}

ORDER_STATUSES = ["processing", "shipped", "delivered", "cancelled"]

USERS = {"shopper@example.com": "test1234"}   # demo login, test data only

MIN_QTY, MAX_QTY = 1, 99
FREE_SHIPPING_FROM = 50.00
STANDARD_SHIPPING = 5.99

STARTING_ORDERS = {   # the same orders ShopBot knows about
    "12345": {"id": "12345", "status": "shipped", "total": 43.00},
    "67890": {"id": "67890", "status": "processing", "total": 25.00},
    "24680": {"id": "24680", "status": "delivered", "total": 58.00},
    "13579": {"id": "13579", "status": "cancelled", "total": 18.00},
}
STARTING_CART = {"BOTTLE": 1}   # one line, so the cart page has exactly one "Quantity" field

state = {}


def reset(bugs: bool = True) -> None:
    """Back to the starting data: one item in the cart, no discount, the four orders."""
    state.clear()
    state.update(cart=dict(STARTING_CART), discount=None,
                 orders=copy.deepcopy(STARTING_ORDERS), next_order=50001, bugs=bugs)
    if bugs:   # planted bug 3: a status that is not in the API's contract
        state["orders"]["13579"]["status"] = "refunded"


def totals(cart: dict, discount: str | None) -> dict:
    """Subtotal, discount (never on gift cards), standard shipping and total."""
    subtotal = sum(PRODUCTS[sku]["price"] * qty for sku, qty in cart.items())
    discountable = sum(PRODUCTS[sku]["price"] * qty for sku, qty in cart.items()
                       if not PRODUCTS[sku]["gift_card"])
    off = round(discountable * DISCOUNT_CODES[discount]["percent"] / 100, 2) if discount else 0.0
    shipping = 0.0 if not cart or subtotal - off >= FREE_SHIPPING_FROM else STANDARD_SHIPPING
    return {"subtotal": round(subtotal, 2), "discount": off, "shipping": shipping,
            "total": round(subtotal - off + shipping, 2)}


reset()
