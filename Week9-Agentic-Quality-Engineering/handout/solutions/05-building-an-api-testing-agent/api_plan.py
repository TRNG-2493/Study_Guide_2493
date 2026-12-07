# api_plan.py - Week 9, Lecture 05: the agent plans API requests; code checks the plan
# Finished version: the YOUR PART blocks filled in.
import json

from agents import API_PLANNER, save
from ai import read_json
from retry import ask_json

# The endpoints in api_spec.md: (method, path)
ENDPOINTS = [("POST", "/carts"), ("POST", "/carts/{cart_id}/coupon"), ("GET", "/carts/{cart_id}")]


def check_plan(test_cases, plans):
    """Gate for the API planner: rules RQ1-RQ4 from api_planner.md."""
    problems = []
    ids = [plan.get("tc_id") for plan in plans]
    for tc in test_cases:
        if ids.count(tc["id"]) != 1:
            problems.append(f"RQ1: {tc['id']} has {ids.count(tc['id'])} plans")
    for plan in plans:
        requests_ = plan.get("requests", [])
        # RQ2: every request's (method, path) is one of the spec's ENDPOINTS
        for request in requests_:
            if (request.get("method"), request.get("path")) not in ENDPOINTS:
                problems.append(f"RQ2: {plan['tc_id']} uses {request.get('method')} {request.get('path')}, which isn't in the spec")
        if not requests_ or requests_[0].get("path") != "/carts":
            problems.append(f"RQ3: {plan['tc_id']} doesn't start by creating a cart")
        # RQ4: the plan's expect says which status to expect
        if "status" not in plan.get("expect", {}):
            problems.append(f"RQ4: {plan['tc_id']} doesn't say which status to expect")
    return problems


with open("designs/US-205-v2.json", encoding="utf-8") as f:
    design = json.load(f)
with open("designs/US-205-v2-data.json", encoding="utf-8") as f:
    data = json.load(f)

request = {"test_cases": design["test_cases"], "data": data}
reply = ask_json("api_planner", API_PLANNER, json.dumps(request, indent=2), "US-205-v2")
if reply is None:
    print("US-205 | WAITING | paste prompts/api_planner/US-205-v2.txt into Claude")
else:
    plans = read_json(reply)["plans"]
    problems = check_plan(design["test_cases"], plans)
    if problems:
        print("US-205 | FAILED | api plan: " + "; ".join(problems))
    else:
        save("US-205", "3-api-plan-v2", plans)
        for plan in plans:
            steps = " -> ".join(f"{r['method']} {r['path']}" for r in plan["requests"])
            print(f"{plan['tc_id']} | {steps} | expect {plan['expect']}")
