"""Section 6: verify a consumer's contract against the provider. Plain code, no model.

A contract lists the requests one consumer sends and only the response fields
it actually uses. It can be stricter than the spec (a status value the consumer
does not understand) and can cover what the spec leaves out (a 404 body).
"""
import requests

TYPES = {"string": str, "number": (int, float)}


def check_fields(body, fields: dict) -> list[str]:
    """fields maps a name to a type ("string", "number") or to the list of values the consumer understands."""
    if not isinstance(body, dict):
        return [f"body is {type(body).__name__}, the consumer expects an object"]
    problems = []
    for name, rule in fields.items():
        if name not in body:
            problems.append(f"field '{name}' is missing")
        elif isinstance(rule, list):
            if body[name] not in rule:
                problems.append(f"'{name}' is {body[name]!r}; the consumer only understands {rule}")
        elif not isinstance(body[name], TYPES[rule]) or isinstance(body[name], bool):
            problems.append(f"'{name}' should be a {rule}, got {body[name]!r}")
    return problems


def verify_contract(contract: dict, base_url: str) -> list[str]:
    """Replay every interaction in the contract and report where the provider breaks it."""
    problems = []
    for interaction in contract["interactions"]:
        request, expected = interaction["request"], interaction["response"]
        response = requests.request(request["method"], base_url + request["path"],
                                    json=request.get("body"), timeout=10)
        where = f"{request['method']} {request['path']}"
        if response.status_code != expected["status"]:
            problems.append(f"{where}: status {response.status_code}, "
                            f"the consumer expects {expected['status']}")
            continue
        problems += [f"{where}: {p}" for p in check_fields(response.json(), expected["fields"])]
    return problems
