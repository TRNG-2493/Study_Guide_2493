"""Test data generation agent (W9 D2 section 4).

The field rules are known, so plain code is the oracle: it re-checks every
accept/reject label and the boundary coverage. This example checks integer
fields with min and max; add checks for your other field types.
"""
import json
import pathlib

from shared.agent_base import load_spec, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)


def check_record(record: dict, field: dict) -> str | None:
    """Return a problem if the record's label disagrees with the field rules."""
    value = record["value"]
    truly_valid = isinstance(value, int) and field["min"] <= value <= field["max"]
    claimed_valid = record["expected"] == "accept"
    if truly_valid != claimed_valid:
        return (f"{record['case_id']}: value {value!r} is labelled "
                f"'{record['expected']}' but the rules say "
                f"{'accept' if truly_valid else 'reject'}")
    return None


def rules(data: dict, output: dict) -> list[str]:
    fields = {f["name"]: f for f in data["fields"]}
    problems = []
    for record in output["records"]:
        field = fields.get(record["field"])
        if field is None:
            problems.append(f"{record['case_id']}: unknown field {record['field']!r}")
        elif field["type"] == "integer" and "min" in field and "max" in field:
            if isinstance(record["value"], bool):          # True is an int in Python
                record = {**record, "value": str(record["value"])}
            if problem := check_record(record, field):
                problems.append(problem)
    for field in fields.values():
        if field["type"] == "integer" and "min" in field and "max" in field:
            present = {r["value"] for r in output["records"]
                       if r["field"] == field["name"] and type(r["value"]) is int}
            needed = [field["min"] - 1, field["min"], field["max"], field["max"] + 1]
            for value in needed:
                if value not in present:
                    problems.append(f"{field['name']}: boundary value {value} is missing")
    return problems


def render(data: dict) -> dict:
    return {"fields": json.dumps(data["fields"], indent=2)}


def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, rules, llm=llm, feedback=feedback)
