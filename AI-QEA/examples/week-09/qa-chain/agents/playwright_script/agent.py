"""Playwright script generation agent (W9 D2 sections 5-6).

Generated code is untrusted: it is checked statically before it is written to
disk, and it runs only against a test environment.
"""
import ast
import json
import pathlib

from agents.base import AgentOutputError, load_spec, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)
FORBIDDEN_CALLS = {"sleep", "wait_for_timeout"}


def check_playwright_script(code: str, expected_ids: list[str]) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        return [f"Syntax error on line {err.lineno}: {err.msg}"]

    problems = []
    test_names = [n.name for n in ast.walk(tree)
                  if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    for tc_id in expected_ids:
        prefix = "test_" + tc_id.lower().replace("-", "_")
        if not any(name.startswith(prefix) for name in test_names):
            problems.append(f"No test function for {tc_id} (expected {prefix}...)")

    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in FORBIDDEN_CALLS:
                problems.append(f"Line {node.lineno}: hard wait "
                                f"'{node.func.attr}' is not allowed")
    return problems


def rules(data: dict, output: dict) -> list[str]:
    expected = [tc["id"] for tc in data["test_cases"]]
    problems = check_playwright_script(output["code"], expected)
    for extra in sorted(set(output["covers"]) - set(expected)):
        problems.append(f"covers lists {extra}, which was not in the input")
    return problems


def render(data: dict) -> dict:
    return {"page": json.dumps(data["page"], indent=2),
            "test_cases": json.dumps(data["test_cases"], indent=2)}


def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, rules, llm=llm, feedback=feedback)


def write_generated_test(output: dict, out_dir=pathlib.Path("tests/generated")):
    problems = check_playwright_script(output["code"], output["covers"])
    if problems:
        raise AgentOutputError(problems, output["code"])
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / output["file_name"]).write_text(output["code"])
