"""Requirements enhancement agent (W9 D2 section 2).

Its output changes what "correct" means, so a person approves it before it
feeds test design (python day2.py enhance <story> asks you). The check: every
refined criterion comes from an original one, and none is dropped.
"""
import json
import pathlib

from shared.agent_base import load_spec, numbered, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)


def check_enhancement(original: dict, output: dict) -> list[str]:
    problems = []
    n = len(original["criteria"])
    sources = {c["derived_from"] for c in output["refined_criteria"]}
    for c in output["refined_criteria"]:
        if not 1 <= c["derived_from"] <= n:
            problems.append(f"Refined criterion has no valid source: {c['text']!r}")
    for missing in sorted(set(range(1, n + 1)) - sources):
        problems.append(f"Original criterion {missing} was dropped")
    return problems


def render(data: dict) -> dict:
    return {"source_id": data["source_id"], "story": data["story"],
            "criteria": numbered(data["criteria"]),
            "issues": json.dumps(data["analysis"]["issues"], indent=2)}


def run(data: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, data, render, check_enhancement, llm=llm, feedback=feedback)


def approved_story(original: dict, output: dict) -> dict:
    """After a human approves: the refined criteria become the test designer's input."""
    return {"source_id": original["source_id"], "story": original["story"],
            "criteria": [c["text"] for c in output["refined_criteria"]]}
