"""Wednesday's runner: one command for each "Run it" checkpoint in the lesson. (Provided.)

    python day3.py spec                      Section 1: the shop's API spec (no model)
    python day3.py check-plan                Section 3: the plan checks on a hand-made bad plan (no model)
    python day3.py plan [--fake]             Sections 2-3: the agent writes a request plan; saved to generated/
    python day3.py send [--no-bugs]          Sections 4-5: the executor sends the saved plan to the shop
    python day3.py test-api [--no-bugs]      Section 5: the plan as pytest tests, against the shop
    python day3.py contract [--no-bugs]      Section 6: ShopBot's contract, against the shop

Every command that needs the API starts its own QA Shop on a free port (quietly)
and stops it afterwards. --no-bugs starts it with every planted bug fixed.
--fake uses the scripted model in shared/fake_llm.py; without it, the agent call
is a live Claude Code call. Tuesday's commands still work: python day2.py ...
"""
import argparse
import contextlib
import importlib
import json
import os
import pathlib
import socket
import subprocess
import sys
import threading
from functools import partial

import requests

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from chain.handoff import handoff
from chain.retry import call_with_retry
from shared.agent_base import AgentOutputError
from shared.llm import LLMError

STORY_ID = "SHOP-30"
PLAN_FILE = pathlib.Path(f"generated/{STORY_ID}.api_plan.json")
CONTRACT = pathlib.Path("data/contracts/shopbot_orders.json")
BAD_PLAN = {"requests": [   # section 3: what a model might return
    {"id": "API-001", "method": "GET", "path_template": "/orders/{id}", "path": "/orders/12345",
     "expected_status": 200, "purpose": "Existing order is returned"},
    {"id": "API-002", "method": "DELETE", "path_template": "/orders/{id}", "path": "/orders/12345",
     "expected_status": 204, "purpose": "Order can be deleted"},
    {"id": "API-003", "method": "GET", "path_template": "/orders/{id}", "path": "/orders/0",
     "expected_status": 418, "purpose": "Order 0 is a teapot"},
    {"id": "API-004", "method": "GET", "path_template": "/orders/{id}", "path": "/orders/67890",
     "headers": {"Authorization": "Bearer sk-live-1234"}, "expected_status": 200,
     "purpose": "Order with a token"},
]}


def need(module: str, name: str, step: int):
    """Import one thing you wrote, or explain which step is missing."""
    try:
        return getattr(importlib.import_module(module), name)
    except (ImportError, AttributeError):
        sys.exit(f"Step {step} is not done yet: paste the code into {module.replace('.', '/')}.py "
                 f"(python check_progress.py shows what's left).")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@contextlib.contextmanager
def shop(bugs: bool = True):
    """A QA Shop on a free port for the length of one command. Yields its API base URL."""
    from shared.shop_app.server import make_server
    server = make_server(port=free_port(), bugs=bugs, quiet=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}/api"
    print(f"QA Shop started at {base.removesuffix('/api')} "
          f"({'with the planted bugs' if bugs else 'bugs fixed'})")
    try:
        yield base
    finally:
        server.shutdown()


def fetch_spec() -> dict:
    with shop() as base:
        return requests.get(base + "/spec", timeout=10).json()


def saved_plan() -> dict:
    if not PLAN_FILE.exists():
        sys.exit(f"No plan yet: run python day3.py plan --fake first.")
    return json.loads(PLAN_FILE.read_text())


# ---------- section 1 ----------
def cmd_spec(args):
    spec = fetch_spec()
    for path, operations in spec["paths"].items():
        for method, operation in operations.items():
            documented = ", ".join(f"{status} ({op.get('$ref', 'no body schema')})"
                                   for status, op in operation["responses"].items())
            print(f"{method.upper():<5} {path:<14} {documented}")
    order = spec["schemas"]["Order"]["properties"]
    print(f"Order: id {order['id']['pattern']}, status one of {order['status']['enum']}, "
          f"total >= {order['total']['minimum']}")
    for name, rule in spec.get("request_bodies", {}).items():
        print(f"{name} body: {rule}")


# ---------- section 3 ----------
def cmd_check_plan(args):
    check_plan = need("agents.api_request.agent", "check_plan", 4)
    for problem in check_plan(BAD_PLAN, fetch_spec()) or ["No problems found"]:
        print(problem)


# ---------- sections 2-3 ----------
def cmd_plan(args):
    instructions = pathlib.Path("agents/api_request/instructions.md")
    if "TODO" + "(step" in instructions.read_text():
        sys.exit(f"Step 3 is not done yet: paste the instructions into {instructions}.")
    need("agents.api_request.agent", "run", 4)
    module = importlib.import_module("agents.api_request.agent")
    story = json.loads(pathlib.Path("data/api.json").read_text())[STORY_ID]
    data = {"source_id": STORY_ID, "story": story["story"], "spec": fetch_spec(),
            "test_data": story["test_data"]}
    llm = None
    if args.fake:
        from shared.fake_llm import fake_llm as llm
    handoff(data, module.SPEC["input_schema"])
    plan = call_with_retry(partial(module.run, llm=llm), data)
    for req in plan["requests"]:
        body = f" {json.dumps(req['body'])}" if "body" in req else ""
        print(f"{req['id']}  {req['method']:<4} {req['path'] + body:<50} -> {req['expected_status']}  {req['purpose']}")
    PLAN_FILE.parent.mkdir(exist_ok=True)
    PLAN_FILE.write_text(json.dumps({"source_id": STORY_ID, "spec": data["spec"], **plan}, indent=2) + "\n")
    print(f"{len(plan['requests'])} requests; plan checks passed. Saved {PLAN_FILE} (with the spec it was checked against)")


# ---------- sections 4-5 ----------
def cmd_send(args):
    execute = need("api.executor", "execute", 5)
    plan = saved_plan()
    with shop(bugs=not args.no_bugs) as base:
        os.environ["API_BASE_URL"] = base
        passed = 0
        for req in plan["requests"]:
            result = execute(req, plan["spec"])
            passed += result["passed"]
            verdict = "PASS" if result["passed"] else "FAIL  " + "; ".join(result["problems"])
            print(f"{req['id']}  {req['method']:<4} {req['path']:<14} {verdict}")
    print(f"{passed} of {len(plan['requests'])} passed")
    sys.exit(0 if passed == len(plan["requests"]) else 1)


def cmd_test_api(args):
    need("api.executor", "execute", 5)
    saved_plan()
    with shop(bugs=not args.no_bugs) as base:
        # One line per failure (--tb=no -rf); COLUMNS keeps that line from being cut short.
        result = subprocess.run([sys.executable, "-m", "pytest", "tests/api", "-q", "-p", "no:cacheprovider",
                                 "-o", "console_output_style=classic", "--tb=no", "-rf"],
                                env={**os.environ, "API_BASE_URL": base, "COLUMNS": "200"})
    sys.exit(result.returncode)


# ---------- section 6 ----------
def cmd_contract(args):
    verify_contract = need("api.contract", "verify_contract", 7)
    contract = json.loads(CONTRACT.read_text())
    print(f"Consumer: {contract['consumer']}\nProvider: {contract['provider']}")
    with shop(bugs=not args.no_bugs) as base:
        problems = verify_contract(contract, base)
    for problem in problems:
        print(f"BROKEN  {problem}")
    print(f"{len(contract['interactions'])} interactions, "
          f"{'contract kept' if not problems else f'{len(problems)} broken'}")
    sys.exit(1 if problems else 0)


COMMANDS = {"spec": cmd_spec, "check-plan": cmd_check_plan, "plan": cmd_plan, "send": cmd_send,
            "test-api": cmd_test_api, "contract": cmd_contract}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 9 Wednesday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--fake", action="store_true", help="plan: use the scripted fake model")
    parser.add_argument("--no-bugs", action="store_true", help="start the shop with every bug fixed")
    args = parser.parse_args()
    try:
        COMMANDS[args.command](args)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or use --fake.")
    except AgentOutputError as err:
        sys.exit(f"The agent's reply was still invalid after retries: {err.problems}")
    except ValueError as err:
        sys.exit(f"Rejected before any model call: {err}")
