# tests/ui/test_quantity.py  (written by a human)
import json
import pathlib

import pytest
from playwright.sync_api import Page, expect

DATA = json.loads(pathlib.Path("generated/quantity.data.json").read_text())["records"]

@pytest.mark.parametrize("record", DATA, ids=[r["case_id"] for r in DATA])
def test_quantity_field(page: Page, record):
    page.goto("/cart")
    page.get_by_label("Quantity").fill(str(record["value"]))
    page.get_by_role("button", name="Update").click()
    error = page.get_by_role("alert")
    if record["expected"] == "accept":
        expect(error).to_be_hidden()
    else:
        expect(error).to_be_visible()
