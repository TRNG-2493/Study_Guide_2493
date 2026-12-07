# tests/test_us_205.py - made by make_tests.py from the US-205 v2 design. Don't edit by hand.
from playwright.sync_api import Page, expect


# TC-205-01 checks AC1: SAVE10 on exactly $50.00
def test_tc_205_01(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=50.00")
    page.get_by_label("Coupon code").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    expect(page.get_by_test_id("total")).to_have_text("$45.00")


# TC-205-02 checks AC2: SAVE10 on $49.99
def test_tc_205_02(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=49.99")
    page.get_by_label("Coupon code").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    expect(page.get_by_test_id("message")).to_have_text("Spend $50.00 to use SAVE10")
    expect(page.get_by_test_id("total")).to_have_text("$49.99")


# TC-205-03 checks AC3: Unknown code BOGUS
def test_tc_205_03(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=60.00")
    page.get_by_label("Coupon code").fill("BOGUS")
    page.get_by_role("button", name="Apply").click()
    expect(page.get_by_test_id("message")).to_have_text("Coupon code not recognised")
    expect(page.get_by_test_id("total")).to_have_text("$60.00")


# TC-205-04 checks AC4: A second coupon is rejected
def test_tc_205_04(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=60.00")
    page.get_by_label("Coupon code").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    page.get_by_label("Coupon code").fill("WELCOME5")
    page.get_by_role("button", name="Apply").click()
    expect(page.get_by_test_id("message")).to_have_text("Only one coupon per order")
    expect(page.get_by_test_id("total")).to_have_text("$54.00")


# TC-205-05 checks AC1: SAVE10 on a $100.00 subtotal
def test_tc_205_05(page: Page, shop_url):
    page.goto(shop_url + "?subtotal=100.00")
    page.get_by_label("Coupon code").fill("SAVE10")
    page.get_by_role("button", name="Apply").click()
    expect(page.get_by_test_id("total")).to_have_text("$90.00")
