"""Provided: makes `shared` importable, and resets the QA Shop before every browser test."""
import pytest

import starter_path  # noqa: F401


@pytest.fixture(autouse=True)
def fresh_shop(request):
    """Browser tests start from the shop's starting data (one item in the cart, no discount)."""
    if "page" in request.fixturenames:
        request.getfixturevalue("page").request.post("/api/reset")
    yield
