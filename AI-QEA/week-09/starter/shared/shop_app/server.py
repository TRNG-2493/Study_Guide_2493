"""QA Shop: a tiny web shop and orders API to test against in Week 9.

    python shared/shop_app/server.py              # http://localhost:8000, with the planted bugs
    python shared/shop_app/server.py --no-bugs    # the same shop with every bug fixed
    python shared/shop_app/server.py --port 8001  # another port

Standard library only. All data is in memory and goes back to the start when
the server restarts or when anything POSTs to /api/reset.

The shop has four PLANTED BUGS for you to find with your agents' tests. They
are listed in Week 9 Days 2 and 3. Each is marked "planted bug" below: try to
find them by testing before you read the code.
"""
import argparse
import json
import os
import pathlib
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

if __package__ in (None, ""):          # run as a script: make "shop_app" importable
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from shop_app import data, pages
else:                                  # imported as shop_app.server or shared.shop_app.server
    from . import data, pages
DISCOUNT_CODES, MAX_QTY, MIN_QTY, PRODUCTS, state = (
    data.DISCOUNT_CODES, data.MAX_QTY, data.MIN_QTY, data.PRODUCTS, data.state)

QUANTITY_ERROR = f"Quantity must be a whole number from {MIN_QTY} to {MAX_QTY}"

API_SPEC = {   # the contract for /api: paths are relative to http://localhost:8000/api
    "paths": {
        "/orders/{id}": {"get": {"responses": {"200": {"$ref": "Order"}, "404": {}}}},
        "/orders": {"post": {"responses": {"201": {"$ref": "Order"}, "400": {}}}},
    },
    "schemas": {
        "Order": {
            "type": "object",
            "required": ["id", "status", "total"],
            "properties": {
                "id": {"type": "string", "pattern": "^[0-9]{5}$"},
                "status": {"enum": data.ORDER_STATUSES},
                "total": {"type": "number", "minimum": 0},
            },
        }
    },
    "request_bodies": {
        "POST /orders": {"items": "a non-empty list of {\"sku\": one of " + ", ".join(PRODUCTS)
                         + f", \"qty\": a whole number from {MIN_QTY} to {MAX_QTY}}}"},
    },
}


def quantity_ok(qty: int) -> bool:
    if state["bugs"]:
        return MIN_QTY <= qty <= MAX_QTY + 1      # planted bug 2: an off-by-one upper limit
    return MIN_QTY <= qty <= MAX_QTY


def apply_discount(raw_code: str) -> tuple[str, str]:
    """Returns (message, error). Rules from ShopBot's docs/discounts.md."""
    code = raw_code.strip().upper()                         # codes are not case-sensitive
    if not code:
        return "", "Enter a discount code"
    if state["discount"]:
        return "", "Only one discount code can be used per order"
    if code not in DISCOUNT_CODES:
        return "", "This code is not valid"
    if DISCOUNT_CODES[code]["expired"] and not state["bugs"]:   # planted bug 1: expiry ignored
        return "", "This code has expired"
    if all(PRODUCTS[sku]["gift_card"] for sku in state["cart"]):
        return "", "Discount codes cannot be applied to gift cards"
    state["discount"] = code
    return f"Discount applied: {code} ({DISCOUNT_CODES[code]['percent']}% off)", ""


def new_order(cart: dict) -> dict:
    order_id = str(state["next_order"])
    state["next_order"] += 1
    order = {"id": order_id, "status": "processing", "total": data.totals(cart, None)["total"]}
    state["orders"][order_id] = order
    return order


def order_request_problem(body) -> str | None:
    """Why a POST /api/orders body is invalid, or None if it is fine."""
    if not isinstance(body, dict) or not isinstance(body.get("items"), list):
        return "Body must be a JSON object with an 'items' list"
    if not body["items"] and not state["bugs"]:             # planted bug 4: an empty order is accepted
        return "An order needs at least one item"
    for item in body["items"]:
        if not isinstance(item, dict) or item.get("sku") not in PRODUCTS:
            return f"Unknown product: {item.get('sku') if isinstance(item, dict) else item!r}"
        qty = item.get("qty")
        if not isinstance(qty, int) or isinstance(qty, bool) or not quantity_ok(qty):
            return QUANTITY_ERROR
    return None


class Shop(BaseHTTPRequestHandler):
    server_version = "QAShop/1.0"

    # ---------- helpers ----------
    def send(self, status: int, body: str, content_type: str = "text/html; charset=utf-8") -> None:
        raw = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def send_json(self, status: int, payload) -> None:
        self.send(status, json.dumps(payload), "application/json")

    def read_body(self) -> bytes:
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def form(self) -> dict:
        return {k: v[0] for k, v in parse_qs(self.read_body().decode("utf-8"), keep_blank_values=True).items()}

    quiet = False                                   # make_server(quiet=True) turns the request log off

    def log_message(self, fmt, *args) -> None:      # one short line per request
        if self.quiet:
            return
        sys.stderr.write(f"  {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}\n")

    def cart_view(self, message: str = "", error: str = "", status: int = 200) -> None:
        self.send(status, pages.cart_page(state["cart"], data.totals(state["cart"], state["discount"]),
                                          message, error))

    def checkout_view(self, message: str = "", error: str = "", status: int = 200) -> None:
        t = data.totals(state["cart"], state["discount"])
        self.send(status, pages.checkout_page(state["cart"], t, state["discount"], message, error))

    # ---------- GET ----------
    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path == "/":
            self.send(200, pages.products_page())
        elif path == "/cart":
            self.cart_view()
        elif path == "/checkout":
            self.checkout_view()
        elif path == "/login":
            self.send(200, pages.login_page())
        elif path == "/api/health":
            self.send_json(200, {"status": "ok", "bugs": state["bugs"]})
        elif path == "/api/spec":
            self.send_json(200, API_SPEC)
        elif path == "/api/products":
            self.send_json(200, [{"sku": sku, **p} for sku, p in PRODUCTS.items()])
        elif match := re.fullmatch(r"/api/orders/([^/]+)", path):
            order = state["orders"].get(match.group(1))
            if order:
                self.send_json(200, order)
            else:
                self.send_json(404, {"error": f"Order {match.group(1)} not found"})
        else:
            self.send(404, pages.layout("Page not found", "<p>There is no page here.</p>"))

    # ---------- POST ----------
    def do_POST(self) -> None:
        path = self.path.split("?")[0]
        if path == "/cart/add":
            sku = self.form().get("sku")
            if sku in PRODUCTS:
                state["cart"][sku] = min(state["cart"].get(sku, 0) + 1, MAX_QTY)
                self.send(200, pages.products_page(f"Added {PRODUCTS[sku]['name']} to your cart"))
            else:
                self.send(400, pages.layout("Products", "", error="Unknown product"))
        elif path == "/cart/update":
            fields = self.form()
            sku, raw = fields.get("sku"), fields.get("quantity", "").strip()
            if sku not in state["cart"]:
                self.cart_view(error="That item is not in your cart", status=400)
            elif not raw.isdigit() or not quantity_ok(int(raw)):
                self.cart_view(error=QUANTITY_ERROR, status=400)      # the previous quantity stays
            else:
                state["cart"][sku] = int(raw)
                self.cart_view(message="Cart updated")
        elif path == "/checkout/discount":
            message, error = apply_discount(self.form().get("code", ""))
            self.checkout_view(message, error, status=400 if error else 200)
        elif path == "/checkout/place":
            if not state["cart"]:
                self.checkout_view(error="Your cart is empty", status=400)
                return
            order = new_order(state["cart"])
            order["total"] = data.totals(state["cart"], state["discount"])["total"]
            state["cart"], state["discount"] = {}, None
            self.send(200, pages.order_placed_page(order))
        elif path == "/login":
            fields = self.form()
            email = fields.get("email", "").strip().lower()
            if data.USERS.get(email) == fields.get("password"):
                self.send(200, pages.account_page(email))
            else:
                self.send(401, pages.login_page("Incorrect email or password"))
        elif path == "/api/reset":
            data.reset(bugs=state["bugs"])
            self.send_json(200, {"status": "reset", "bugs": state["bugs"]})
        elif path == "/api/orders":
            try:
                body = json.loads(self.read_body() or b"null")
            except json.JSONDecodeError:
                self.send_json(400, {"error": "Body is not valid JSON"})
                return
            problem = order_request_problem(body)
            if problem:
                self.send_json(400, {"error": problem})
            else:
                cart = {}
                for item in body["items"]:
                    cart[item["sku"]] = cart.get(item["sku"], 0) + item["qty"]
                self.send_json(201, new_order(cart))
        else:
            self.send_json(404, {"error": "Not found"})


def make_server(port: int = 8000, bugs: bool = True, host: str = "127.0.0.1",
                quiet: bool = False) -> ThreadingHTTPServer:
    """A QA Shop server (not yet started). quiet=True: no request log, e.g. while pytest runs."""
    data.reset(bugs=bugs)
    handler = type("QuietShop", (Shop,), {"quiet": True}) if quiet else Shop
    return ThreadingHTTPServer((host, port), handler)


def main() -> None:
    parser = argparse.ArgumentParser(description="QA Shop: a small shop to test against")
    parser.add_argument("--port", type=int, default=int(os.getenv("SHOP_PORT", "8000")))
    parser.add_argument("--no-bugs", action="store_true", help="fix every planted bug")
    args = parser.parse_args()
    bugs = not args.no_bugs and os.getenv("SHOP_BUGS", "on") != "off"

    server = make_server(args.port, bugs)
    print(f"QA Shop running at http://localhost:{args.port}  "
          f"({'with the planted bugs' if bugs else 'bugs fixed (--no-bugs)'})")
    print(f"API at http://localhost:{args.port}/api   (contract: /api/spec)   Stop with Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nQA Shop stopped.")


if __name__ == "__main__":
    main()
