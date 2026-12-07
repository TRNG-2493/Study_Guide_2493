# mock_api.py - a pretend Coupon API that runs on your own computer (ready-made)
# start_mock() starts it in the background and returns its address; nothing leaves your machine.
# Bug modes (for practice), via start_mock("<mode>") or the MOCK_BUG variable:
#   no_discount, second_coupon_allowed (Lecture 05), missing_coupon, total_as_number (Lecture 06)
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def start_mock(bug=None):
    """Start the mock Coupon API. Returns (base_url, server); call server.shutdown() when done."""
    carts = {}

    def show(cart):
        """The cart as the API sends it (some bug modes change its shape)."""
        body = dict(cart)
        if bug == "missing_coupon":
            body.pop("coupon")
        if bug == "total_as_number":
            body["total"] = float(body["total"])
        return body

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):          # keep the terminal quiet
            pass

        def send(self, status, body):
            data = json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            parts = self.path.strip("/").split("/")
            if len(parts) == 2 and parts[0] == "carts" and parts[1] in carts:
                return self.send(200, show(carts[parts[1]]))
            self.send(404, {"error": "Cart not found"})

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
            parts = self.path.strip("/").split("/")
            if parts == ["carts"]:
                cart_id = f"c{len(carts) + 1}"
                carts[cart_id] = {"cart_id": cart_id, "subtotal": body["subtotal"],
                                  "total": body["subtotal"], "coupon": None}
                return self.send(201, show(carts[cart_id]))
            if len(parts) == 3 and parts[0] == "carts" and parts[2] == "coupon":
                cart = carts.get(parts[1])
                if cart is None:
                    return self.send(404, {"error": "Cart not found"})
                if cart["coupon"] and bug != "second_coupon_allowed":
                    return self.send(409, {"error": "Only one coupon per order"})
                if body.get("code") != "SAVE10":
                    return self.send(400, {"error": "Coupon code not recognised"})
                cents = round(float(cart["subtotal"]) * 100)
                if cents < 5000:
                    return self.send(400, {"error": "Spend $50.00 to use SAVE10"})
                if bug != "no_discount":
                    cart["total"] = f"{round(cents * 0.9) / 100:.2f}"
                cart["coupon"] = "SAVE10"
                return self.send(200, show(cart))
            self.send(404, {"error": "Not found"})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)      # port 0: any free port
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}", server
