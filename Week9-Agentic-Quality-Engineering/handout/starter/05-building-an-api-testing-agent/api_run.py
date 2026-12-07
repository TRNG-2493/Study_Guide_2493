# api_run.py - Week 9, Lecture 05: send the planned requests to the mock API and check the responses
# Ready-made, except the YOUR PART blocks (Topics 2 and 4).
import json
import os
import sys

import requests

from mock_api import start_mock

ALLOWED = "http://127.0.0.1:"        # tests may only call an API on this computer


def send_all(base_url, steps):
    """Send one plan's requests in order and return the last response."""
    # ---- YOUR PART (Topic 2): safety - refuse any base_url that doesn't start with ALLOWED ----
    # -----------------------------------------------------------------------------------------------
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
    # ---- YOUR PART (Topic 4): rules RS1 (status) and RS2 (total, error) ----
    # -------------------------------------------------------------------------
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
