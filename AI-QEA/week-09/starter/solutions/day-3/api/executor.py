"""Executor and response validation (sections 4-5). Plain code, no model.

Only this file touches the network. The base URL and any token come from
environment variables, never from the agent's plan.
"""
import os

import requests
from jsonschema import Draft202012Validator

MAX_MS = 2000   # timing budget for one request


def base_url() -> str:
    """Where the API is: the QA Shop on your laptop unless API_BASE_URL says otherwise."""
    return os.getenv("API_BASE_URL", "http://localhost:8000/api")


def schema_problems(req: dict, body, spec: dict) -> list[str]:
    """Section 5: the body must match the schema the spec documents for this status."""
    operation = spec["paths"][req["path_template"]][req["method"].lower()]
    ref = operation["responses"][str(req["expected_status"])].get("$ref")
    if not ref:
        return []                       # no body schema documented for this status
    schema = spec["schemas"][ref]
    return [f"body: {e.message}" for e in Draft202012Validator(schema).iter_errors(body)]


def execute(req: dict, spec: dict) -> dict:
    """Send one planned request and check the response: status, headers, schema, timing."""
    headers = {}
    if token := os.getenv("API_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    response = requests.request(req["method"], base_url() + req["path"],
                                json=req.get("body"), headers=headers, timeout=10)
    elapsed_ms = int(response.elapsed.total_seconds() * 1000)

    problems = []
    if response.status_code != req["expected_status"]:
        problems.append(f"status {response.status_code}, expected {req['expected_status']}")
    elif not response.headers.get("Content-Type", "").startswith("application/json"):
        problems.append(f"Content-Type is {response.headers.get('Content-Type')!r}, expected JSON")
    else:
        problems += schema_problems(req, response.json(), spec)
    if elapsed_ms > MAX_MS:
        problems.append(f"took {elapsed_ms} ms; the limit is {MAX_MS} ms")
    return {"id": req["id"], "passed": not problems, "problems": problems, "elapsed_ms": elapsed_ms}
