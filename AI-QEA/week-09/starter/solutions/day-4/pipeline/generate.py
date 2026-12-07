"""Section 4: the generate job. Runs Tuesday's and Wednesday's agents, records every
story's outcome in reports/agent_run.json, and ends with an exit code CI can act on.

    python -m pipeline.generate          live model (Claude Code here; Gemini in CI)
    python -m pipeline.generate --fake   the scripted fake model
"""
import json
import pathlib
import sys
from functools import partial

import requests

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from agents.api_request import agent as api_agent
from agents.playwright_script import agent as script_agent
from agents.test_data import agent as data_agent
from chain.agents import make_agents
from chain.handoff import handoff
from chain.ingest import load_stories
from chain.mapping import save_test_data, write_generated_test
from chain.retry import call_with_retry
from pipeline.changes import plan_for_this_run
from pipeline.shop import running_shop
from shared.agent_base import AgentOutputError
from shared.llm import LLMError

EXIT_OK, EXIT_MODEL_UNREACHABLE, EXIT_AGENT_INVALID = 0, 2, 3
REPORT = pathlib.Path("reports/agent_run.json")


def wrap(module, llm):
    """An agent with Monday's handoff check and retries."""
    def call(data):
        handoff(data, module.SPEC["input_schema"])
        return call_with_retry(partial(module.run, llm=llm), data)
    return call


def generate_story(story: dict, llm, pages: dict) -> dict:
    """One story through the chain. Returns its entry for agent_run.json."""
    source_id = story["source_id"]
    approved = pathlib.Path(f"data/approved/{source_id}.json")
    analyze, design = make_agents(llm)
    if approved.exists():                                # a person approved a rewrite (Tuesday)
        story = json.loads(approved.read_text())
    else:
        analysis = analyze(story)
        if analysis["status"] == "needs_clarification":
            return {"source_id": source_id, "status": "blocked", "questions": analysis["open_questions"]}
    cases = design(story)
    entry = {"source_id": source_id, "outputs": [],
             "status": "needs_review" if cases["open_questions"] else "ready"}
    info = pages.get(source_id, {})
    if info.get("automation") == "data":
        data = wrap(data_agent, llm)({"source_id": source_id, "fields": info["fields"]})
        entry["outputs"].append(str(save_test_data(data, info["data_name"])))
    elif info.get("automation") == "script":
        ui_cases = [tc for tc in cases["test_cases"] if tc["layer"] == "ui"]
        script = wrap(script_agent, llm)({"source_id": source_id, "page": info["page"], "test_cases": ui_cases})
        entry["outputs"].append(str(write_generated_test(script)))
    return entry


def generate_api_plan(llm) -> dict:
    """Wednesday's API plan, from the spec the shop publishes."""
    source_id, story = next(iter(json.loads(pathlib.Path("data/api.json").read_text()).items()))
    with running_shop() as base:
        spec = requests.get(base + "/api/spec", timeout=10).json()
    data = {"source_id": source_id, "story": story["story"], "spec": spec, "test_data": story["test_data"]}
    plan = wrap(api_agent, llm)(data)
    path = pathlib.Path(f"generated/{source_id}.api_plan.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"source_id": source_id, "spec": spec, **plan}, indent=2) + "\n")
    return {"source_id": source_id, "status": "ready", "outputs": [str(path)]}


def run(llm) -> int:
    plan = plan_for_this_run()
    print(f"What to run: {plan['why']}")
    pages = json.loads(pathlib.Path("data/pages.json").read_text())
    stories = [s for s in load_stories("data/jira_export.csv") if s["source_id"] in plan["stories"]]
    results, exit_code = [], EXIT_OK
    jobs = [(s["source_id"], partial(generate_story, s, llm, pages)) for s in stories]
    if plan["api"]:
        api_id = next(iter(json.loads(pathlib.Path("data/api.json").read_text())))
        jobs.append((api_id, partial(generate_api_plan, llm)))
    for source_id, job in jobs:
        try:
            entry = job()
        except ValueError as err:                         # bad input (Monday): never sent to the model
            entry = {"source_id": source_id, "status": "rejected", "problems": [str(err)]}
        except AgentOutputError as err:                   # still invalid after retries
            entry = {"source_id": source_id, "status": "failed", "problems": err.problems}
            exit_code = EXIT_AGENT_INVALID
        except LLMError as err:                           # still unreachable after retries: stop
            results.append({"source_id": source_id, "status": "failed", "problems": [f"model error: {err}"]})
            exit_code = EXIT_MODEL_UNREACHABLE
            break
        results.append(entry)
        detail = (", ".join(entry.get("outputs", [])) or "; ".join(entry.get("problems", []))
                  or f"{len(entry.get('questions', []))} questions for the product owner")
        print(f"{entry['status']:<13} {source_id:<8} {detail}")
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(json.dumps({"why": plan["why"], "stories": results}, indent=2) + "\n")
    print(f"Wrote {REPORT}. Exit code {exit_code}")
    return exit_code


if __name__ == "__main__":
    llm = None
    if "--fake" in sys.argv:
        from shared.fake_llm import fake_llm as llm
    sys.exit(run(llm))
