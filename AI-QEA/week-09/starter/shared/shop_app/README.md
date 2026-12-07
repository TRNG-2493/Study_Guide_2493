# QA Shop: the app you test in Week 9

A small web shop and orders API that runs on your own laptop. In Week 9 your agents generate tests from user stories, and those tests run against this shop: Playwright tests against its pages (Day 2), API tests against its orders API (Day 3), and both in the pipeline (Day 4).

It is the same shop **ShopBot** answers questions about in Weeks 10–11: the same orders (12345, 67890, 24680) and the same rules for discount codes and shipping (ShopBot's [`docs/`](../../../../examples/week-10/shopbot/docs/)).

The shop has **four planted bugs**. Finding them with your agents' tests is part of the week: see [Bug hunt](#bug-hunt-find-these).

---

## Files

| File | What it is |
|---|---|
| `server.py` | The web server: every page and API endpoint, and three of the four planted bugs. Start the shop with this file. See [How the code works](#how-the-code-works). |
| `data.py` | The shop's data and rules: products, discount codes, orders, the demo login, quantity limits, shipping, the price calculation, and the fourth planted bug. |
| `pages.py` | The HTML for each page. Plain forms with real labels, so tests can find fields by their label text. |
| `__init__.py` | Empty: makes `shop_app` a Python package. |
| `tests/test_shop_app.py` | The instructor's self-tests: every rule, with the bugs on and off. Students do not need it. |
| `README.md` | This file. |

It uses only Python's standard library: nothing to install.

---

## Run it

From the **starter folder** (`week-09/starter`), with your virtual environment active:

```powershell
python shared/shop_app/server.py
```

```text
QA Shop running at http://localhost:8000  (with the planted bugs)
API at http://localhost:8000/api   (contract: /api/spec)   Stop with Ctrl+C
```

Open **http://localhost:8000** in your browser. The server prints one line per request while it runs. **Leave this terminal open** and open a second terminal for your other commands. Stop the shop with **Ctrl+C**.

| Option | What it does |
|---|---|
| `--no-bugs` | The same shop with every planted bug fixed. Run your tests against both to see which failures are real bugs. |
| `--port 8001` | Use another port, for example if 8000 is busy. |
| `SHOP_BUGS=off` (environment variable) | The same as `--no-bugs`, handy in CI. |

To check the shop is up from another terminal: open http://localhost:8000/api/health. It answers `{"status": "ok", "bugs": true}`.

---

## Pages

Each page shows errors in a paragraph with `role="alert"` and success messages with `role="status"`. In Playwright that is `page.get_by_role("alert")` and `page.get_by_role("status")`.

| Page | URL | Fields and buttons (exact names) | What it does |
|---|---|---|---|
| Products | `/` | Button "Add to cart" for each product | Adds one of that product to the cart |
| Cart | `/cart` | Field **"Quantity"**, button **"Update"** | Changes the quantity. Allowed: whole numbers 1 to 99. Anything else shows the alert *"Quantity must be a whole number from 1 to 99"* and keeps the previous quantity. |
| Checkout | `/checkout` | Field **"Discount code"**, buttons **"Apply"** and **"Place order"** | Applies one discount code and shows the totals. "Place order" creates an order and shows its number. |
| Log in | `/login` | Fields **"Email"** and **"Password"**, button **"Log in"** | Correct login shows "My account". A wrong password shows the alert *"Incorrect email or password"* and stays on the login page. |

The totals on the cart and checkout pages have test IDs (`subtotal`, `discount`, `shipping`, `total`), so tests can read them with `page.get_by_test_id("total")`.

When the cart has more than one product, each field is labelled "Quantity for <product name>" instead of "Quantity".

---

## Test data

Everything starts from this state, and goes back to it when the server restarts or you call `/api/reset`.

**Cart:** 1 × Water Bottle, so the cart and checkout pages work straight away, with exactly one "Quantity" field.

| Product | SKU | Price |
|---|---|---|
| Water Bottle | `BOTTLE` | $25.00 |
| Canvas Tote Bag | `TOTE` | $18.00 |
| Wireless Mouse | `MOUSE` | $40.00 |
| Gift Card ($50) | `GIFT50` | $50.00 |

| Discount code | Discount | State |
|---|---|---|
| `SAVE10` | 10% | valid |
| `WELCOME5` | 5% | valid |
| `SUMMER20` | 20% | **expired** |

| Order | Status | Total |
|---|---|---|
| `12345` | shipped | $43.00 |
| `67890` | processing | $25.00 |
| `24680` | delivered | $58.00 |
| `13579` | cancelled | $18.00 |

**Login:** `shopper@example.com` / `test1234` (made-up test data).

**Rules** (from ShopBot's policy documents):

- **Discount codes:**
  - Only one code per order.
  - Codes are not case-sensitive.
  - An expired code shows *"This code has expired"*.
  - A code never discounts a gift card.
- **Standard shipping:** free when the total after discount is $50 or more; otherwise $5.99.
- **Quantity:** a whole number from 1 to 99.

---

## Orders API

The API lives under **http://localhost:8000/api**. Its contract, in the format the Week 9 Day 3 agent reads, is at **`GET /api/spec`**.

| Method and path | Success | Errors |
|---|---|---|
| `GET /api/orders/{id}` | `200` `{"id": "12345", "status": "shipped", "total": 43.0}` | `404` when the order does not exist |
| `POST /api/orders` | `201` with the new order (`status` is `"processing"`) | `400` with `{"error": "..."}` when the body is invalid |
| `GET /api/spec` | `200` the contract: paths, response codes, the `Order` schema | — |
| `GET /api/products` | `200` the product list | — |
| `GET /api/health` | `200` `{"status": "ok", "bugs": true}` | — |
| `POST /api/reset` | `200` back to the starting data | — |

The **contract** for an order:

- `id` is a 5-digit string.
- `status` is one of `processing`, `shipped`, `delivered`, `cancelled`.
- `total` is a number, 0 or more.

The **POST body** lists the items to order. It must be non-empty, every `sku` must be a real product, and every `qty` must be a whole number from 1 to 99:

```json
{"items": [{"sku": "MOUSE", "qty": 2}]}
```

**Reset between tests.** Tests change the shop's data: a discount stays applied, and placing an order empties the cart. Start each test from a clean shop by calling `POST /api/reset` first. In Playwright, that is `page.request.post("/api/reset")`.

---

## Bug hunt: find these

Four bugs are planted in the shop. Each one breaks a rule written above. Your job in Week 9 is to find them with tests your agents generate, not by reading `server.py`.

| # | Find this | Rule it breaks | Day |
|---|---|---|---|
| 1 | A discount code that should be refused is accepted at checkout | Expired codes cannot be used | Day 2 (UI tests) |
| 2 | A quantity just outside the allowed range is accepted in the cart | Quantity is 1 to 99 | Day 2 (boundary test data) |
| 3 | An order comes back from the API with a value its contract does not allow | `status` is one of four values | Day 3 (schema validation) |
| 4 | The API accepts an order it should reject | An order needs at least one item | Day 3 (negative requests) |

When a test fails, re-run it against `--no-bugs`:

- **It passes against `--no-bugs`:** you found a planted bug. Write it up like a real defect report: steps, expected result, actual result.
- **It also fails against `--no-bugs`:** the test itself is wrong. Look at what the agent generated.

---

## How the code works

Three files, each with one job. `server.py` receives a request and decides what to do, `data.py` holds the state and the rules, and `pages.py` turns the result into HTML.

### One request, start to finish

Clicking **Apply** on the checkout page with the code `SUMMER20`:

```text
browser: POST /checkout/discount   (form field code=SUMMER20)
  └─ server.py  Shop.do_POST()                    picks the branch for this path
       ├─ Shop.form()                             reads the form fields → {"code": "SUMMER20"}
       ├─ apply_discount("SUMMER20")              the discount rules; changes state["discount"]
       │     (planted bug 1: with bugs on, the "expired" check is skipped)
       └─ Shop.checkout_view(message, error)
            ├─ data.totals(cart, discount)        subtotal, discount, shipping, total
            └─ pages.checkout_page(...)           the HTML, with the message in role="status"
                                                  or the error in role="alert"
  ◄── 200 with the page (or 400 if there was an error)
```

An API call works the same way, but answers with `Shop.send_json()` instead of a page. For example, `GET /api/orders/13579` goes `do_GET()` → `state["orders"]` → `send_json(200, order)`.

### server.py: requests and rules

| Name | What it does | Called by, and when |
|---|---|---|
| `main()` | Reads `--port`, `--no-bugs` and `SHOP_BUGS`, prints the address, and serves until Ctrl+C. | `python shared/shop_app/server.py` |
| `make_server(port, bugs=True, host, quiet=False)` | Resets the data, then builds a server that is **not started yet**. `quiet=True` turns off the one-line-per-request log. | `main()`; Tuesday's `day2.py test-shop`, Wednesday's `day3.py` and Thursday's `pipeline/shop.py` start their own shop with it, in a background thread. |
| `Shop` | The request handler: one object per request. | Python's `ThreadingHTTPServer`, for every request. |
| `Shop.do_GET()` | One branch per page or API path: `/`, `/cart`, `/checkout`, `/login`, `/api/health`, `/api/spec`, `/api/products`, `/api/orders/{id}`. Anything else is 404. | Every GET request. |
| `Shop.do_POST()` | One branch per form or API action: `/cart/add`, `/cart/update`, `/checkout/discount`, `/checkout/place`, `/login`, `/api/reset`, `/api/orders`. | Every POST request. |
| `Shop.send()`, `Shop.send_json()` | Write the status, headers and body (HTML or JSON). | Every branch of `do_GET()` and `do_POST()`. |
| `Shop.form()`, `Shop.read_body()` | Read a submitted form, or a raw JSON body. | The POST branches. |
| `Shop.cart_view()`, `Shop.checkout_view()` | Work out the totals and send the cart or checkout page, with a message or an error. | The cart and checkout branches. |
| `Shop.log_message()` | Prints `POST /cart/update -> 400` style lines, unless `quiet`. | Python's server, after each request. |
| `quantity_ok(qty)` | Is the quantity allowed (1 to 99)? **Planted bug 2** lives here. | `/cart/update` and `order_request_problem()`. |
| `apply_discount(raw_code)` | All the discount rules: empty, one per order, unknown, expired, gift cards. Returns `(message, error)`. **Planted bug 1** lives here. | `/checkout/discount`. |
| `new_order(cart)` | Creates an order with the next ID and status `processing`. | `/checkout/place` and `POST /api/orders`. |
| `order_request_problem(body)` | Why a `POST /api/orders` body is invalid, or `None`. **Planted bug 4** lives here. | `POST /api/orders`. |
| `API_SPEC` | The API contract that `GET /api/spec` returns. | Wednesday's API agent reads it. |

### data.py: state and rules

| Name | What it is |
|---|---|
| `PRODUCTS`, `DISCOUNT_CODES`, `ORDER_STATUSES`, `USERS` | The product list, discount codes, allowed order statuses, and the demo login. |
| `MIN_QTY`, `MAX_QTY`, `FREE_SHIPPING_FROM`, `STANDARD_SHIPPING` | The limits and shipping rules. |
| `STARTING_ORDERS`, `STARTING_CART` | What the shop looks like after a reset. |
| `state` | **Everything that changes**, in one dict: `cart`, `discount`, `orders`, `next_order`, `bugs`. In memory only. |
| `reset(bugs=True)` | Puts `state` back to the start. With bugs on, it plants **bug 3** (order 13579 gets the status `refunded`). Called by `make_server()` and `POST /api/reset`. |
| `totals(cart, discount)` | Subtotal, discount (never on gift cards), shipping and total, rounded to cents. Called by every page that shows prices, and by `new_order()`. |

### pages.py: the HTML

| Function | The page it builds |
|---|---|
| `layout(title, body, message, error)` | The frame around every page: menu, title, and the message (`role="status"`) or error (`role="alert"`). |
| `products_page()` | `/`: one "Add to cart" button per product. |
| `cart_page()`, `cart_table()`, `totals_block()` | `/cart`: the quantity fields and the totals (with `data-testid`s). |
| `checkout_page()` | `/checkout`: the discount field, totals, and "Place order". |
| `login_page()`, `account_page()` | `/login`, and the page after a correct login. |
| `order_placed_page(order)` | After "Place order": the new order number. |
| `money(value)` | `25` → `$25.00`. |

**Why the pages are so plain:** every field has a real `<label>`, and every message has a role. That's what lets the agents' Playwright tests use `get_by_label("Quantity")` and `get_by_role("alert")` instead of fragile CSS selectors.

---

## Self-tests (instructor)

From `week-09/starter/shared`:

```powershell
python -m pytest shop_app/tests
```

There are 36 tests: every rule and every planted bug, each run with the bugs on and off. That includes a real browser check of the labels and buttons the Playwright agent uses (skipped if Playwright is not installed).

---

## Troubleshooting

| What you see | Fix |
|---|---|
| `OSError: [Errno 98] Address already in use`, or `[WinError 10048]` on Windows | Another program, or another copy of the shop, uses port 8000. Close it, or use `--port 8001`. |
| The browser says it can't reach `localhost:8000` | The shop isn't running: start it, and keep its terminal open. |
| `ModuleNotFoundError: No module named 'shop_app'` when running the self-tests | Run `python -m pytest` from `week-09/starter/shared`. |
| A test passes alone but fails after other tests | The shop kept data from an earlier test: call `/api/reset` at the start of each test. |
