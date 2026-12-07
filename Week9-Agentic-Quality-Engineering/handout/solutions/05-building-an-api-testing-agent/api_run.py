# api_run.py - Week 9, Lecture 05: send the planned requests to the mock API and check the responses
# Finished version: the YOUR PART blocks filled in.
import json
import os
import sys

import requests

from mock_api import start_mock

ALLOWED = "http://127.0.0.1:"        # tests may only call an API on this computer


def send_all(base_url, steps):
    """Send one plan's requests in order and return the last response."""
    # Safety: only ever call an API on this computer
    if not base_url.startswith(ALLOWED):
        raise RuntimeError(f"not allowed to call {base_url}: tests only call a local mock")
    cart_id, response = None, None
    for step in steps:
        path = step["path"].replace("{cart_id}", str(cart_id))
        response = requests.request(step["method"], base_url + path, json=step.get("body"), timeout=5)
        if response.status_code == 201:
            cart_id = response.json()["cart_id"]       # remember the new cart for the next steps
    return response


def check_response(expect, response):
    """Response validation: rules RS1 (status) and RS2 (fields) against the plan's "expect"."""
    problems = []
    # RS1: the status code
    if response.status_code != expect["status"]:
        problems.append(f"RS1: status {response.status_code}, expected {expect['status']}")
    # RS2: the body fields the plan expects (the total and the error message)
    body = response.json()
    for field in ["total", "error"]:
        if field in expect and body.get(field) != expect[field]:
            problems.append(f"RS2: {field} is {body.get(field)!r}, expected {expect[field]!r}")
    return problems


# Which plans to send: the agent's plan (the default), or a file you name,
# e.g. "python api_run.py plans/sample.json" for the hand-written sample
plan_file = sys.argv[1] if len(sys.argv) > 1 else "runs/US-205/3-api-plan-v2.json"
with open(plan_file, encoding="utf-8") as f:
    plans = json.load(f)
if isinstance(plans, dict):                  # a file with a single plan, like plans/sample.json
    plans = [plans]

base_url, server = start_mock(os.environ.get("MOCK_BUG"))
for plan in plans:
    problems = check_response(plan["expect"], send_all(base_url, plan["requests"]))
    print(f"{plan['tc_id']} | {'FAIL' if problems else 'PASS'} | {'; '.join(problems) or '-'}")
server.shutdown()
