"""API request generation agent (W9 D3): the agent plans, code executes."""
import json
import pathlib

from agents.base import load_spec, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)


def check_plan(plan: dict, spec: dict) -> list[str]:
    problems = []
    for req in plan["requests"]:
        operation = spec["paths"].get(req["path_template"], {}).get(req["method"].lower())
        if operation is None:
            problems.append(f"{req['id']}: {req['method']} {req['path_template']} "
                            "is not in the spec")
            continue
        if str(req["expected_status"]) not in operation["responses"]:
            problems.append(f"{req['id']}: status {req['expected_status']} is not documented")
        if "authorization" in {h.lower() for h in req.get("headers", {})}:
            problems.append(f"{req['id']}: plans must not contain credentials")
    return problems


def coverage_problems(plan: dict, spec: dict) -> list[str]:
    """Every operation in the excerpt has a positive (2xx) and a negative (4xx) request."""
    problems = []
    for path, operations in spec["paths"].items():
        for method in operations:
            statuses = [r["expected_status"] for r in plan["requests"]
                        if r["path_template"] == path and r["method"].lower() == method]
            if not any(200 <= s < 300 for s in statuses):
                problems.append(f"{method.upper()} {path} has no positive request")
            if not any(400 <= s < 500 for s in statuses):
                problems.append(f"{method.upper()} {path} has no negative request")
    return problems


def rules(data: dict, output: dict) -> list[str]:
    return check_plan(output, data["spec"]) + coverage_problems(output, data["spec"])


def render(data: dict) -> dict:
    return {"spec": json.dumps(data["spec"], indent=2)}


def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, rules, llm=llm, feedback=feedback)
