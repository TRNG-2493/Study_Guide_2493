# tests/test_api.py - Week 9, Lecture 07: the API plan as pytest tests, one test per test case
# Finished version: the YOUR PART block filled in.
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
    problems = check_response(plan["expect"], send_all(base_url, plan["requests"]))
    assert not problems, "; ".join(problems)
