"""Requirements analysis agent (W9 D2 section 1): report problems, do not fix them."""
import pathlib

from shared.agent_base import load_spec, numbered, run_agent

SPEC = load_spec(pathlib.Path(__file__).parent)


def quotes_are_real(output: dict, story: dict) -> list[str]:
    source = (story["story"] + " " + " ".join(story["criteria"])).lower()
    return [f"Quoted text not in requirement: {i['text']!r}"
            for i in output["issues"] if i["text"].lower() not in source]


def rules(story: dict, output: dict) -> list[str]:
    problems = quotes_are_real(output, story)
    for issue in output["issues"]:
        if issue["criterion"] > len(story["criteria"]):
            problems.append(f"Issue points to criterion {issue['criterion']}, which does not exist")
    blocking = [i for i in output["issues"] if i["type"] in ("ambiguous", "untestable")]
    if output["status"] == "testable" and blocking:
        problems.append("status is 'testable' but there are ambiguous or untestable issues")
    if output["status"] == "needs_clarification" and not output["open_questions"]:
        problems.append("status is 'needs_clarification' but there are no open questions")
    return problems


def render(story: dict) -> dict:
    return {"source_id": story["source_id"], "story": story["story"],
            "criteria": numbered(story["criteria"])}


def run(story: dict, llm=None, feedback=None) -> dict:
    return run_agent(SPEC, story, render, rules, llm=llm, feedback=feedback)
