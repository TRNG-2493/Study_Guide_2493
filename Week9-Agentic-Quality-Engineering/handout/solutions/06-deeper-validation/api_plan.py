# api_plan.py - Week 9, Lectures 05 and 06: the agent plans API requests; code checks the plan
# Finished version: the YOUR PART blocks filled in.
import json

from agents import API_PLANNER, save
from ai import read_json
from retry import ask_json

# The endpoints in api_spec.md: (method, path)
ENDPOINTS = [("POST", "/carts"), ("POST", "/carts/{cart_id}/coupon"), ("GET", "/carts/{cart_id}")]
# The error messages in api_spec.md
SPEC_ERRORS = ["Coupon code not recognised", "Spend $50.00 to use SAVE10",
               "Only one coupon per order", "Cart not found"]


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


def rule_total(plan):
    """US-205's rule (the same as in plan_data.py), applied to the plan's own requests."""
    cents = round(float(plan["requests"][0]["body"]["subtotal"]) * 100)
    codes = [r["body"]["code"] for r in plan["requests"] if r["path"].endswith("/coupon")]
    if codes and codes[0] == "SAVE10" and cents >= 5000:
        cents = round(cents * 0.9)
    return f"{cents / 100:.2f}"


def check_expectations(plans):
    """Agent output validation: is what each plan EXPECTS right? Rules AO1-AO3."""
    problems = []
    for plan in plans:
        expect = plan["expect"]
        coupons = [r for r in plan["requests"] if r["path"].endswith("/coupon")]
        # AO1: an expected error message must be one of SPEC_ERRORS
        if "error" in expect and expect["error"] not in SPEC_ERRORS:
            problems.append(f"AO1: {plan['tc_id']} expects the error {expect['error']!r}, which isn't in the spec")
        # AO2: an expected total must match US-205's rule
        if "total" in expect and expect["total"] != rule_total(plan):
            problems.append(f"AO2: {plan['tc_id']} expects total {expect['total']}, the rule gives {rule_total(plan)}")
        # AO3: a plan that applies more than one coupon must expect status 409
        if len(coupons) > 1 and expect["status"] != 409:
            problems.append(f"AO3: {plan['tc_id']} applies {len(coupons)} coupons but expects status {expect['status']}, not 409")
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
    if not problems:                          # shape first, then meaning
        problems = check_expectations(plans)
    if problems:
        print("US-205 | FAILED | api plan: " + "; ".join(problems))
    else:
        save("US-205", "3-api-plan-v2", plans)
        for plan in plans:
            steps = " -> ".join(f"{r['method']} {r['path']}" for r in plan["requests"])
            print(f"{plan['tc_id']} | {steps} | expect {plan['expect']}")
