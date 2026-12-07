# tests/test_api.py - Week 9, Lecture 07: the API plan as pytest tests, one test per test case
# Ready-made, except the YOUR PART block (Topic 3).
import json
import os

import pytest

from api_run import check_response, send_all
from mock_api import start_mock

with open("designs/US-205-v2-api-plan.json", encoding="utf-8") as f:
    PLANS = json.load(f)


@pytest.fixture(scope="module")
def base_url():
    url, server = start_mock(os.environ.get("MOCK_BUG"))    # one mock for all the tests here
    yield url
    server.shutdown()


@pytest.mark.parametrize("plan", PLANS, ids=[plan["tc_id"] for plan in PLANS])
def test_api(plan, base_url):
    # ---- YOUR PART (Topic 3): send the plan's requests, check the response, fail on any problem ----
    pass
    # ---------------------------------------------------------------------------------------------------
