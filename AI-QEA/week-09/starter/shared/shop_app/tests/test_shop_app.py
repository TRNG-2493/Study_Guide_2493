"""Self-tests for the QA Shop: every rule, and every planted bug switched on and off.

    python -m pytest shop_app/tests          (from week-09/starter/shared)

These are the instructor's checks that the shop behaves as documented. In
class, students find the bugs with their agents' tests instead.
"""
import json
import re
import threading
import urllib.error
import urllib.parse
import urllib.request

import pytest

from shop_app.server import make_server


@pytest.fixture(params=[True, False], ids=["bugs", "no-bugs"])
def shop(request):
    server = make_server(port=0, bugs=request.param)      # port 0: any free port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    yield base, request.param
    server.shutdown()


def call(base, method, path, form=None, body=None):
    data, headers = None, {}
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
    elif body is not None:
        data, headers = json.dumps(body).encode(), {"Content-Type": "application/json"}
    request = urllib.request.Request(base + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()


def alert(html):
    match = re.search(r'role="alert"[^>]*>([^<]*)<', html)
    return match.group(1) if match else None


# ---------- planted bug 1: expired discount code ----------
def test_expired_code(shop):
    base, bugs = shop
    status, html = call(base, "POST", "/checkout/discount", form={"code": "summer20"})
    if bugs:
        assert status == 200 and "Discount applied: SUMMER20" in html
    else:
        assert status == 400 and alert(html) == "This code has expired"


def test_valid_code_is_case_insensitive_and_one_per_order(shop):
    base, _ = shop
    status, html = call(base, "POST", "/checkout/discount", form={"code": " save10 "})
    assert status == 200 and "Discount applied: SAVE10 (10% off)" in html
    assert 'data-testid="total">$28.49<' in html          # $25 - $2.50 + $5.99 shipping (under $50)
    status, html = call(base, "POST", "/checkout/discount", form={"code": "WELCOME5"})
    assert alert(html) == "Only one discount code can be used per order"


def test_unknown_code(shop):
    base, _ = shop
    assert alert(call(base, "POST", "/checkout/discount", form={"code": "NOPE"})[1]) == "This code is not valid"


# ---------- planted bug 2: quantity upper limit ----------
@pytest.mark.parametrize("value,valid", [("0", False), ("1", True), ("99", True), ("100", "bug"),
                                         ("101", False), ("abc", False), ("", False), ("2.5", False)])
def test_quantity_rules(shop, value, valid):
    base, bugs = shop
    accepted = valid is True or (valid == "bug" and bugs)
    status, html = call(base, "POST", "/cart/update", form={"sku": "BOTTLE", "quantity": value})
    if accepted:
        assert status == 200 and f'value="{value}"' in html
    else:
        assert status == 400 and alert(html) == "Quantity must be a whole number from 1 to 99"
        assert 'value="1"' in html                         # the previous quantity stays


# ---------- planted bug 3: status outside the contract ----------
def test_order_statuses(shop):
    base, bugs = shop
    spec = json.loads(call(base, "GET", "/api/spec")[1])
    allowed = spec["schemas"]["Order"]["properties"]["status"]["enum"]
    for order_id, expected in [("12345", "shipped"), ("67890", "processing"), ("24680", "delivered")]:
        assert json.loads(call(base, "GET", f"/api/orders/{order_id}")[1])["status"] == expected
    status = json.loads(call(base, "GET", "/api/orders/13579")[1])["status"]
    assert (status not in allowed) if bugs else (status in allowed)
    assert call(base, "GET", "/api/orders/99999")[0] == 404


# ---------- planted bug 4: empty order ----------
def test_empty_order(shop):
    base, bugs = shop
    status, _ = call(base, "POST", "/api/orders", body={"items": []})
    assert status == (201 if bugs else 400)


def test_order_validation_and_creation(shop):
    base, _ = shop
    status, text = call(base, "POST", "/api/orders", body={"items": [{"sku": "MOUSE", "qty": 2}]})
    assert status == 201 and json.loads(text) == {"id": "50001", "status": "processing", "total": 80.0}
    assert json.loads(call(base, "GET", "/api/orders/50001")[1])["total"] == 80.0
    for bad in [{"items": [{"sku": "NOPE", "qty": 1}]}, {"items": [{"sku": "MOUSE", "qty": 0}]},
                {"items": [{"sku": "MOUSE", "qty": "2"}]}, {"oops": []}]:
        assert call(base, "POST", "/api/orders", body=bad)[0] == 400


# ---------- everything else ----------
def test_login(shop):
    base, _ = shop
    status, html = call(base, "POST", "/login", form={"email": "shopper@example.com", "password": "test1234"})
    assert status == 200 and "Signed in as" in html
    status, html = call(base, "POST", "/login", form={"email": "shopper@example.com", "password": "wrong"})
    assert status == 401 and alert(html) == "Incorrect email or password"


def test_gift_cards_get_no_discount_and_free_shipping_from_50(shop):
    base, _ = shop
    call(base, "POST", "/cart/update", form={"sku": "BOTTLE", "quantity": "2"})   # $50: free shipping
    html = call(base, "GET", "/checkout")[1]
    assert 'data-testid="shipping">$0.00<' in html and 'data-testid="total">$50.00<' in html
    call(base, "POST", "/cart/add", form={"sku": "GIFT50"})
    html = call(base, "POST", "/checkout/discount", form={"code": "SAVE10"})[1]
    assert 'data-testid="discount">-$5.00<' in html       # 10% of the $50 bottles, not the gift card


def test_place_order_and_reset(shop):
    base, bugs = shop
    html = call(base, "POST", "/checkout/place")[1]
    order_id = re.search(r'data-testid="order-id">(\d{5})<', html).group(1)
    assert json.loads(call(base, "GET", f"/api/orders/{order_id}")[1])["status"] == "processing"
    assert "Your cart is empty" in call(base, "GET", "/cart")[1]
    assert json.loads(call(base, "POST", "/api/reset")[1]) == {"status": "reset", "bugs": bugs}
    assert 'value="1"' in call(base, "GET", "/cart")[1]
    assert call(base, "GET", f"/api/orders/{order_id}")[0] == 404


def test_pages_work_with_playwright_locators(shop):
    """The labels and roles that the Week 9 Playwright agent is told to use."""
    sync_api = pytest.importorskip("playwright.sync_api")
    base, bugs = shop
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(base_url=base)
        page.goto("/cart")
        page.get_by_label("Quantity").fill("100")
        page.get_by_role("button", name="Update").click()
        if bugs:
            sync_api.expect(page.get_by_role("alert")).to_be_hidden()
        else:
            sync_api.expect(page.get_by_role("alert")).to_have_text("Quantity must be a whole number from 1 to 99")
        page.goto("/checkout")
        page.get_by_label("Discount code").fill("SUMMER20")
        page.get_by_role("button", name="Apply").click()
        if bugs:
            sync_api.expect(page.get_by_role("status")).to_contain_text("Discount applied")
        else:
            sync_api.expect(page.get_by_role("alert")).to_have_text("This code has expired")
        page.goto("/login")
        page.get_by_label("Email").fill("shopper@example.com")
        page.get_by_label("Password").fill("test1234")
        page.get_by_role("button", name="Log in").click()
        sync_api.expect(page.get_by_role("heading", name="My account")).to_be_visible()
        browser.close()
