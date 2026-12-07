"""Run the agent chain on changed stories (W9 D4 sections 2 and 4).

    python run_chain.py --all --fake                          # offline, with the scripted fake_llm
    python run_chain.py requirements/SHOP-12-discount.json    # live, one story, through Claude Code
    python run_chain.py --all                                 # live, every story under requirements/
    python run_chain.py                                       # CI: stories changed in this merge request

Writes generated/ (test cases, data, API plans), tests/generated/ (Playwright
scripts that passed the static checks) and reports/agent_run.json.
Exit codes: 0 ok, 1 bug in the code (uncaught exception), 2 the model was still
unreachable after retries, 3 an agent could not produce valid output (already
recorded in the report).
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

import chain
from agents.api_request import agent as api_agent
from agents.base import AgentOutputError
from agents.playwright_script import agent as script_agent
from agents.test_data import agent as data_agent
from shared.llm import LLMError

EXIT_OK, EXIT_CODE_BUG, EXIT_AGENT_INVALID = 0, 1, 3
EXIT_LLM_UNAVAILABLE = 2

REFERENCE_SET = sorted(str(p) for p in pathlib.Path("requirements/reference").glob("*.json"))
GENERATED = pathlib.Path("generated")


def changed_files() -> list[str]:
    base = os.environ.get("CI_MERGE_REQUEST_DIFF_BASE_SHA", "origin/main")
    return subprocess.run(["git", "diff", "--name-only", base, "HEAD"],
                          capture_output=True, text=True, check=True).stdout.split()


def stories_to_run(changed: list[str]) -> list[str]:
    stories = {p for p in changed
               if p.startswith("requirements/") and p.endswith(".json")}
    if any(p.startswith("agents/") for p in changed):
        stories.update(REFERENCE_SET)      # prompt/schema change: regression run
    return sorted(stories)


def write_json(path, data) -> None:
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n")


def automate(story: dict, result: dict) -> None:
    """Route ready test cases to the automation agents (W9 D1 section 3 table)."""
    sid = story["source_id"]
    ui_cases = [tc for tc in result["test_cases"] if tc["layer"] == "ui"]
    if ui_cases and "page" in story:
        script = chain.call_with_retry(script_agent.run, {
            "source_id": sid, "page": story["page"], "test_cases": ui_cases})
        script_agent.write_generated_test(script)
        result["script"] = script["file_name"]
    if "fields" in story:
        data = chain.call_with_retry(data_agent.run, {"source_id": sid, "fields": story["fields"]})
        write_json(GENERATED / f"{story.get('data_name', sid)}.data.json", data)
    if "api_spec" in story:
        plan = chain.call_with_retry(api_agent.run, {"source_id": sid, "spec": story["api_spec"]})
        write_json(GENERATED / f"{sid}.api_plan.json", plan)


def run_all(paths: list[str]) -> dict:
    stories = []
    for path in paths:
        if not pathlib.Path(path).exists():          # deleted in the merge request
            continue
        story = json.loads(pathlib.Path(path).read_text())
        core = {k: story[k] for k in ("source_id", "story", "criteria") if k in story}
        result = chain.process_batch([core])[0]
        if result["status"] in ("ready", "needs_review"):
            write_json(GENERATED / f"{story['source_id']}.test_cases.json",
                       {k: result[k] for k in ("source_id", "test_cases", "open_questions")})
            try:
                automate(story, result)
            except AgentOutputError as err:
                result = {**result, "status": "failed", "problems": err.problems}
        summary = {k: v for k, v in result.items() if k not in ("test_cases", "open_questions")}
        print(f"{summary['status']:<13} {story.get('source_id', path)}")
        stories.append(summary)
    return {"stories": stories}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stories", nargs="*", help="story files to run (default: changed stories)")
    parser.add_argument("--all", action="store_true", help="run every story, not just changed ones")
    parser.add_argument("--fake", action="store_true", help="offline: use the scripted fake_llm")
    args = parser.parse_args()

    if args.fake:
        from fake_llm import fake_llm
        chain.use_llm(fake_llm)
    if args.stories:
        paths = args.stories
    elif args.all:
        paths = sorted(str(p) for p in pathlib.Path("requirements").rglob("*.json"))
    else:
        paths = stories_to_run(changed_files())

    try:
        results = run_all(paths)
    except LLMError as err:            # transport errors, already retried with backoff
        print(f"Model unavailable after retries: {err}", file=sys.stderr)
        sys.exit(EXIT_LLM_UNAVAILABLE)
    write_json("reports/agent_run.json", results)
    if any(r["status"] == "failed" for r in results["stories"]):
        sys.exit(EXIT_AGENT_INVALID)   # contract failures, already recorded in the report
    sys.exit(EXIT_OK)


if __name__ == "__main__":
    main()
