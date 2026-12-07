"""All checks on the agent's output, shared by agent.py, validate_output.py and the tests."""
import json

from jsonschema import Draft202012Validator


def parse_json_reply(reply: str):
    """Day 2: tolerate markdown fences, fail loudly on anything else."""
    text = reply.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        return json.loads(text)
    except json.JSONDecodeError as err:
        raise ValueError(f"Reply is not valid JSON: {err}") from err


def schema_errors(schema: dict, data) -> list[str]:
    """Every JSON Schema violation, as 'path: message' strings."""
    return [
        f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}"
        for e in Draft202012Validator(schema).iter_errors(data)
    ]


def business_rules(output: dict, criteria: list[str]) -> list[str]:
    problems = []
    cases = output["test_cases"]

    ids = [tc["id"] for tc in cases]
    if len(ids) != len(set(ids)):
        problems.append("Duplicate test case IDs")

    for tc in cases:
        if tc["covers_criterion"] > len(criteria):
            problems.append(f"{tc['id']} points to criterion "
                            f"{tc['covers_criterion']}, which does not exist")

    for number in range(1, len(criteria) + 1):
        kinds = {tc["type"] for tc in cases if tc["covers_criterion"] == number}
        for missing in sorted({"positive", "negative"} - kinds):
            problems.append(f"Criterion {number} has no {missing} test case")
    return problems
