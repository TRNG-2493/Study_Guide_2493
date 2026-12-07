"""Run every generated API plan against the test environment (W9 D3, W9 D4 api-tests job).

Needs API_BASE_URL (and API_TOKEN) for a real test environment. The plans were
checked against the spec by the agent's rules before they were written.
"""
import json
import pathlib

import pytest

from api.executor import execute

SPECS = {}
for story_file in pathlib.Path("requirements").rglob("*.json"):
    story = json.loads(story_file.read_text())
    if "api_spec" in story:
        SPECS[story["source_id"]] = story["api_spec"]

CASES = [(plan.name.split(".")[0], req)
         for plan in sorted(pathlib.Path("generated").glob("*.api_plan.json"))
         for req in json.loads(plan.read_text())["requests"]]


@pytest.mark.parametrize("source_id,req", CASES,
                         ids=[f"{sid}-{req['id']}" for sid, req in CASES])
def test_planned_request(source_id, req):
    result = execute(req, SPECS[source_id])
    assert result["passed"], result["problems"]
