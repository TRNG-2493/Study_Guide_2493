"""Playwright script generation agent (section 5). Its output is code, so the check is static analysis."""
import ast
import json
import pathlib

from shared.agent_base import load_spec, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)
FORBIDDEN_CALLS = {"sleep", "wait_for_timeout"}


def check_playwright_script(code: str, expected_ids: list[str]) -> list[str]:
    """What we can prove without running the code: it parses, every test case has a
    test function, and it breaks none of our conventions."""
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
        if isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and node.value.startswith(("http://", "https://")):
            problems.append(f"Line {node.lineno}: hard-coded URL {node.value!r}; use a path")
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
