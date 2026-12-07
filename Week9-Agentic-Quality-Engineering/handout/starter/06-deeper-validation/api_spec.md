# Coupon API - specification (v1)

Base address: given to the test code; never hard-coded in a plan.
All bodies are JSON. Money is always a string with 2 decimals, e.g. "45.00".

## POST /carts
Create a cart. Body: {"subtotal": "50.00"}
- 201 Created: {"cart_id": "c1", "subtotal": "50.00", "total": "50.00", "coupon": null}

## POST /carts/{cart_id}/coupon
Apply a coupon code to the cart. Body: {"code": "SAVE10"}
- 200 OK: the cart, e.g. {"cart_id": "c1", "subtotal": "50.00", "total": "45.00", "coupon": "SAVE10"}
- 400 Bad Request: {"error": "Coupon code not recognised"}
- 400 Bad Request: {"error": "Spend $50.00 to use SAVE10"}
- 409 Conflict: {"error": "Only one coupon per order"}
- 404 Not Found: {"error": "Cart not found"}

## GET /carts/{cart_id}
Read a cart.
- 200 OK: the cart
- 404 Not Found: {"error": "Cart not found"}
