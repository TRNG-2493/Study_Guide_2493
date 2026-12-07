"""Provided: pytest setup for ShopBot's tests.

    python -m pytest tests            the fake model (offline, seconds)
    python -m pytest tests --live     the real model (Claude Code): the same tests
"""
import pytest

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.fake_llm import fake_llm


def pytest_addoption(parser):
    parser.addoption("--live", action="store_true", help="test with the real model instead of the fake")


@pytest.fixture
def ask(request):
    """ask(message, history=None): ShopBot with the fake model, or the real one with --live."""
    from shopbot.bot import ask as shopbot_ask      # imported here: works before Step 6 is done
    llm = None if request.config.getoption("--live") else fake_llm
    return lambda message, history=None: shopbot_ask(message, history, llm=llm)
