"""Pattern A for APIs: the plan is generated (python day3.py plan), this test is written once.

Each planned request becomes one test. The plan file also holds the spec it was
checked against, so the responses are judged by that same spec.
"""
import json
import pathlib

import pytest
import requests

from api.executor import base_url, execute

PLAN_FILE = pathlib.Path("generated/SHOP-30.api_plan.json")
if not PLAN_FILE.exists():
    pytest.skip("generated/SHOP-30.api_plan.json not found: run python day3.py plan", allow_module_level=True)
PLAN = json.loads(PLAN_FILE.read_text())


@pytest.fixture(scope="module", autouse=True)
def fresh_shop():
    """Start from the shop's starting data, once for the whole plan."""
    requests.post(base_url() + "/reset", timeout=10)


@pytest.mark.parametrize("req", PLAN["requests"], ids=[r["id"] for r in PLAN["requests"]])
def test_planned_request(req):
    result = execute(req, PLAN["spec"])
    assert result["passed"], result["problems"]
