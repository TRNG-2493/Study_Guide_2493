# tests/conftest.py - ready-made: gives every test the shop page's address (shop_url)
import pathlib

import pytest

SHOP = pathlib.Path(__file__).resolve().parent.parent / "shop" / "cart.html"


@pytest.fixture
def shop_url():
    """The demo shop page as a file:// address, so the tests need no web server."""
    return SHOP.as_uri()
