"""HTML for the shop's pages. Plain forms and real labels, so tests can use
Playwright's get_by_label() and get_by_role(). Errors use role="alert", and
success messages use role="status"."""
from html import escape

from .data import PRODUCTS


def layout(title: str, body: str, message: str = "", error: str = "") -> str:
    note = ""
    if error:
        note = f'<p role="alert" class="error">{escape(error)}</p>'
    elif message:
        note = f'<p role="status" class="ok">{escape(message)}</p>'
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{escape(title)} · QA Shop</title>
<style>
 body {{ font-family: system-ui, sans-serif; max-width: 42rem; margin: 2rem auto; padding: 0 1rem; }}
 nav a {{ margin-right: 1rem; }} table {{ border-collapse: collapse; width: 100%; }}
 td, th {{ border-bottom: 1px solid #ddd; padding: .4rem; text-align: left; }}
 .error {{ color: #a00; font-weight: bold; }} .ok {{ color: #070; font-weight: bold; }}
 label {{ display: block; margin-top: .6rem; }} button {{ margin-top: .6rem; }}
</style></head>
<body>
<nav><a href="/">Products</a><a href="/cart">Cart</a><a href="/checkout">Checkout</a><a href="/login">Log in</a></nav>
<h1>{escape(title)}</h1>
{note}
{body}
</body></html>"""


def money(value: float) -> str:
    return f"${value:,.2f}"


def products_page(message: str = "") -> str:
    rows = "".join(
        f"<tr><td>{escape(p['name'])}</td><td>{money(p['price'])}</td><td>"
        f'<form method="post" action="/cart/add"><input type="hidden" name="sku" value="{sku}">'
        f'<button type="submit" aria-label="Add {escape(p["name"])} to cart">Add to cart</button></form></td></tr>'
        for sku, p in PRODUCTS.items())
    return layout("Products", f"<table><tr><th>Product</th><th>Price</th><th></th></tr>{rows}</table>", message)


def cart_table(cart: dict, editable: bool) -> str:
    if not cart:
        return "<p>Your cart is empty.</p>"
    rows = ""
    for sku, qty in cart.items():
        product = PRODUCTS[sku]
        if editable and len(cart) == 1:      # one line: the field is simply "Quantity"
            label = "Quantity"
        else:
            label = f"Quantity for {product['name']}"
        cell = (f'<form method="post" action="/cart/update"><input type="hidden" name="sku" value="{sku}">'
                f'<label>{escape(label)} <input name="quantity" value="{qty}" inputmode="numeric"></label>'
                f'<button type="submit">Update</button></form>') if editable else str(qty)
        rows += (f"<tr><td>{escape(product['name'])}</td><td>{money(product['price'])}</td>"
                 f"<td>{cell}</td><td>{money(product['price'] * qty)}</td></tr>")
    return f"<table><tr><th>Product</th><th>Price</th><th>Quantity</th><th>Line total</th></tr>{rows}</table>"


def totals_block(t: dict) -> str:
    return (f'<p>Subtotal: <span data-testid="subtotal">{money(t["subtotal"])}</span><br>'
            f'Discount: <span data-testid="discount">-{money(t["discount"])}</span><br>'
            f'Shipping: <span data-testid="shipping">{money(t["shipping"])}</span><br>'
            f'<strong>Order total: <span data-testid="total">{money(t["total"])}</span></strong></p>')


def cart_page(cart: dict, t: dict, message: str = "", error: str = "") -> str:
    body = cart_table(cart, editable=True) + (totals_block(t) if cart else "")
    return layout("Cart", body, message, error)


def checkout_page(cart: dict, t: dict, discount: str | None, message: str = "", error: str = "") -> str:
    applied = f"<p>Discount code applied: <strong>{escape(discount)}</strong></p>" if discount else ""
    form = ('<form method="post" action="/checkout/discount">'
            '<label>Discount code <input name="code" autocomplete="off"></label>'
            '<button type="submit">Apply</button></form>')
    place = ('<form method="post" action="/checkout/place"><button type="submit">Place order</button></form>'
             if cart else "")
    return layout("Checkout", cart_table(cart, editable=False) + applied + form + totals_block(t) + place,
                  message, error)


def login_page(error: str = "") -> str:
    form = ('<form method="post" action="/login">'
            '<label>Email <input name="email" type="email" autocomplete="username"></label>'
            '<label>Password <input name="password" type="password" autocomplete="current-password"></label>'
            '<button type="submit">Log in</button></form>')
    return layout("Log in", form, error=error)


def account_page(email: str) -> str:
    return layout("My account", f"<p>Signed in as <strong>{escape(email)}</strong>.</p>")


def order_placed_page(order: dict) -> str:
    return layout("Order placed", f'<p>Your order number is <strong data-testid="order-id">{order["id"]}</strong>.'
                                  f' Total: {money(order["total"])}.</p>')
