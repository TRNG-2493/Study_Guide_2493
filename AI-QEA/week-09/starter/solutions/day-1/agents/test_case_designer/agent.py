"""Test case designer (W8 D5), changed for the chain (W9 D2 section 3).

Changes: source_id in the output, a layer field (ui / api), and one more rule:
every ui case has a step that names a visible element in quotes.
"""
import pathlib
import re

from shared.agent_base import load_spec, numbered, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)
QUOTED = re.compile(r"'[^']+'|\"[^\"]+\"")


def business_rules(output: dict, criteria: list[str]) -> list[str]:
    """Exactly as in Week 8 Day 4, section 6."""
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


def rules(story: dict, output: dict) -> list[str]:
    problems = business_rules(output, story["criteria"])
    if output["source_id"] != story["source_id"]:
        problems.append(f"source_id is {output['source_id']!r}, expected {story['source_id']!r}")
    for tc in output["test_cases"]:
        if tc["layer"] == "ui" and not any(QUOTED.search(step) for step in tc["steps"]):
            problems.append(f"{tc['id']} is a ui case but no step names a visible element in quotes")
    return problems


def render(story: dict) -> dict:
    return {"source_id": story["source_id"], "story": story["story"],
            "criteria": numbered(story["criteria"])}


def run(story: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, story, render, rules, llm=llm, feedback=feedback)
