"""Executor and response validators for the API testing agent (W9 D3 sections 4-5).

Only this code touches the network. Credentials come from environment
variables, never from the agent's plan.
"""
import os

import requests
from jsonschema import Draft202012Validator

BASE_URL = os.getenv("API_BASE_URL", "https://api.example.test")

SPEC = {
    "paths": {
        "/orders/{id}": {"get":  {"responses": {"200": {"$ref": "Order"}, "404": {}}}},
        "/orders":      {"post": {"responses": {"201": {"$ref": "Order"}, "400": {}}}},
    },
    "schemas": {
        "Order": {
            "type": "object",
            "required": ["id", "status", "total"],
            "properties": {
                "id":     {"type": "integer"},
                "status": {"enum": ["pending", "paid", "shipped"]},
                "total":  {"type": "number", "minimum": 0},
            },
        }
    },
}


def schema_problems(req: dict, response, spec: dict) -> list[str]:
    operation = spec["paths"][req["path_template"]][req["method"].lower()]
    ref = operation["responses"][str(req["expected_status"])].get("$ref")
    if not ref:
        return []                       # no body schema documented for this status
    schema = spec["schemas"][ref]
    return [e.message for e in Draft202012Validator(schema).iter_errors(response.json())]


def execute(req: dict, spec: dict) -> dict:
    response = requests.request(
        req["method"], BASE_URL + req["path"],
        json=req.get("body"), timeout=10,
        headers={"Authorization": f"Bearer {os.getenv('API_TOKEN', '')}"},
    )
    problems = []
    if response.status_code != req["expected_status"]:
        problems.append(f"status {response.status_code}, expected {req['expected_status']}")
    else:
        problems += schema_problems(req, response, spec)   # section 5
    return {"id": req["id"], "passed": not problems, "problems": problems,
            "elapsed_ms": int(response.elapsed.total_seconds() * 1000)}
