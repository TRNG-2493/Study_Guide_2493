"""Tuesday's runner: one command for each "Run it" checkpoint in the lesson. (Provided.)

    python day2.py analyze [--fake]              Section 1: the analysis agent on every story
    python day2.py enhance SHOP-9 [--fake]       Section 2: rewrite a story, then YOU approve it (or not)
    python day2.py design SHOP-12 [--fake]       Section 3: test cases, each with a ui/api layer
    python day2.py check-data                    Section 4: the label check on hand-made records (no model)
    python day2.py data SHOP-15 [--fake]         Section 4: test data for the quantity field
    python day2.py check-script FILE             Section 5: the static checks on any script (no model)
    python day2.py script SHOP-12 [--fake]       Section 5: a generated Playwright test file
    python day2.py build [--fake]                Section 6: the whole chain; writes generated/ and tests/generated/
    python day2.py test-shop [--no-bugs]         Section 6: run tests/ui and tests/generated against the QA Shop
                             [--headed]          ... and watch the browser while they run

--fake uses the scripted model in shared/fake_llm.py; without it, each agent call is
a live Claude Code call. test-shop starts its own QA Shop and needs pytest-playwright.
"""
import argparse
import importlib
import json
import os
import pathlib
import socket
import subprocess
import sys
import threading
from functools import partial

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from chain.handoff import handoff
from chain.ingest import load_stories
from chain.retry import call_with_retry
from shared.agent_base import AgentOutputError
from shared.llm import LLMError

CSV, PAGES, APPROVED = "data/jira_export.csv", "data/pages.json", pathlib.Path("data/approved")


def need(module: str, name: str, step: int):
    """Import one thing you wrote, or explain which step is missing."""
    try:
        return getattr(importlib.import_module(module), name)
    except (ImportError, AttributeError):
        sys.exit(f"Step {step} is not done yet: paste the code into {module.replace('.', '/')}.py "
                 f"(python check_progress.py shows what's left).")


def agent(name: str, step: int, llm):
    """An agent wrapped like Monday's: handoff check against its input contract, then retries.

    step is the lesson step where you write the agent's agent.py (0 = provided agent).
    """
    if step:
        instructions = pathlib.Path(f"agents/{name}/instructions.md")
        if "TODO" + "(step" in instructions.read_text():
            sys.exit(f"Step {step - 1} is not done yet: paste the instructions into {instructions}.")
        need(f"agents.{name}.agent", "run", step)
    module = importlib.import_module(f"agents.{name}.agent")

    def call(data):
        handoff(data, module.SPEC["input_schema"])
        return call_with_retry(partial(module.run, llm=llm), data)
    return call


def pick_llm(fake: bool):
    if fake:
        from shared.fake_llm import fake_llm
        return fake_llm
    return None                                   # None = the real model (Claude Code)


def stories() -> dict:
    return {s["source_id"]: s for s in load_stories(CSV)}


def story_for(source_id: str) -> dict:
    """The approved version if a human approved one (section 2), else the Jira story."""
    approved = APPROVED / f"{source_id}.json"
    if approved.exists():
        return json.loads(approved.read_text())
    if source_id not in stories():
        sys.exit(f"No story {source_id}. Stories: {', '.join(stories())}")
    return stories()[source_id]


def pages() -> dict:
    return json.loads(pathlib.Path(PAGES).read_text())


def model_errors(command):
    def wrapped(args):
        try:
            command(args)
        except LLMError as err:
            sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or use --fake.")
        except AgentOutputError as err:
            sys.exit(f"The agent's reply was still invalid after retries: {err.problems}")
    return wrapped


# ---------- section 1 ----------
def cmd_analyze(args):
    analyze = agent("requirements_analysis", 0, pick_llm(args.fake))
    for story in stories().values():
        try:
            result = analyze(story)
        except ValueError as err:
            print(f"{'rejected':<20} {story['source_id']:<8} {err}")
            continue
        issues = "; ".join(f"{i['type']} '{i['text']}'" for i in result["issues"]) or "no issues"
        print(f"{result['status']:<20} {story['source_id']:<8} {issues}")


# ---------- section 2 ----------
def cmd_enhance(args):
    story = stories()[args.story]
    analysis = agent("requirements_analysis", 0, pick_llm(args.fake))(story)
    enhanced = agent("requirements_enhancement", 4, pick_llm(args.fake))({**story, "analysis": analysis})
    print(f"Original criteria for {story['source_id']}:")
    for number, text in enumerate(story["criteria"], start=1):
        print(f"  {number}. {text}")
    print("Refined criteria:")
    for item in enhanced["refined_criteria"]:
        print(f"  (from {item['derived_from']}) {item['text']}")
    for title, key in [("Assumptions", "assumptions"), ("Changes", "changes")]:
        print(f"{title}:")
        for line in enhanced[key] or ["(none)"]:
            print(f"  - {line}")
    answer = "y" if args.yes else input("\nApprove the refined criteria for test design? [y/N] ").strip().lower()
    if answer == "y":
        from agents.requirements_enhancement.agent import approved_story
        APPROVED.mkdir(parents=True, exist_ok=True)
        path = APPROVED / f"{story['source_id']}.json"
        path.write_text(json.dumps(approved_story(story, enhanced), indent=2) + "\n")
        print(f"Approved: saved {path}. build and design now use it instead of the Jira story.")
    else:
        print("Not approved: nothing saved. The story stays blocked until it is clarified.")


# ---------- section 3 ----------
def cmd_design(args):
    result = agent("test_case_designer", 0, pick_llm(args.fake))(story_for(args.story))
    for tc in result["test_cases"]:
        print(f"{tc['id']}  criterion {tc['covers_criterion']}  {tc['type']:<8} {tc['layer']:<3}  {tc['title']}")
    for question in result["open_questions"]:
        print(f"open question: {question}")


# ---------- section 4 ----------
def cmd_check_data(args):
    check_record = need("agents.test_data.agent", "check_record", 6)
    field = {"name": "quantity", "type": "integer", "min": 1, "max": 99}
    records = [
        {"case_id": "D-01", "value": 1,     "technique": "boundary",  "expected": "accept"},
        {"case_id": "D-02", "value": 0,     "technique": "boundary",  "expected": "reject"},
        {"case_id": "D-03", "value": 100,   "technique": "boundary",  "expected": "accept"},
        {"case_id": "D-04", "value": "abc", "technique": "partition", "expected": "reject"},
    ]
    for record in records:
        print(f"{record['case_id']}  {record['value']!r:<6} labelled {record['expected']:<7} "
              f"{check_record(record, field) or 'OK'}")


def cmd_data(args):
    page = pages().get(args.story, {})
    if "fields" not in page:
        sys.exit(f"{args.story} has no fields in {PAGES}. Try SHOP-15.")
    result = agent("test_data", 6, pick_llm(args.fake))({"source_id": args.story, "fields": page["fields"]})
    for r in result["records"]:
        print(f"{r['case_id']}  {r['field']}  {r['value']!r:<6} {r['technique']:<10} {r['expected']}")
    print(f"{len(result['records'])} records; every label and boundary value checked by the rules")


# ---------- section 5 ----------
def cmd_check_script(args):
    check = need("agents.playwright_script.agent", "check_playwright_script", 8)
    ids = args.ids.split(",")
    problems = check(pathlib.Path(args.file).read_text(), ids)
    print(problems if problems else f"No problems found (checked for {', '.join(ids)})")


def ui_cases(source_id: str, llm) -> list[dict]:
    design = agent("test_case_designer", 0, llm)
    return [tc for tc in design(story_for(source_id))["test_cases"] if tc["layer"] == "ui"]


def cmd_script(args):
    page = pages().get(args.story, {})
    if "page" not in page:
        sys.exit(f"{args.story} has no page in {PAGES}. Try SHOP-12 or SHOP-7.")
    llm = pick_llm(args.fake)
    result = agent("playwright_script", 8, llm)(
        {"source_id": args.story, "page": page["page"], "test_cases": ui_cases(args.story, llm)})
    print(f"# {result['file_name']}  (covers {', '.join(result['covers'])}; static checks passed)")
    print(result["code"])


# ---------- section 6 ----------
def cmd_build(args):
    save_test_data = need("chain.mapping", "save_test_data", 9)
    write_generated_test = need("chain.mapping", "write_generated_test", 9)
    make_agents = need("chain.agents", "make_agents", 0)
    llm = pick_llm(args.fake)
    analyze, design = make_agents(llm)
    page_info = pages()
    for source_id, story in stories().items():
        approved = (APPROVED / f"{source_id}.json").exists()
        try:
            if not approved:                           # a human-approved story skips analysis
                analysis = analyze(story)
                if analysis["status"] == "needs_clarification":
                    print(f"{'blocked':<17} {source_id:<8} (approve a refined version with: "
                          f"python day2.py enhance {source_id})")
                    continue
            result = design(story_for(source_id))
        except ValueError as err:
            print(f"{'rejected':<17} {source_id:<8} {err}")
            continue
        info, made = page_info.get(source_id, {}), "test cases only (no page or fields in pages.json)"
        if info.get("automation") == "data":
            data = agent("test_data", 6, llm)({"source_id": source_id, "fields": info["fields"]})
            made = f"{save_test_data(data, info['data_name'])} ({len(data['records'])} records)"
        elif info.get("automation") == "script":
            cases = [tc for tc in result["test_cases"] if tc["layer"] == "ui"]
            script = agent("playwright_script", 8, llm)(
                {"source_id": source_id, "page": info["page"], "test_cases": cases})
            made = f"{write_generated_test(script)} ({len(script['covers'])} tests)"
        status = "ready (approved)" if approved else ("needs_review" if result["open_questions"] else "ready")
        print(f"{status:<17} {source_id:<8} {made}")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def cmd_test_shop(args):
    from shared.shop_app.server import make_server
    if not any(pathlib.Path("tests/generated").glob("test_*.py")):
        sys.exit("No generated tests yet: run python day2.py build --fake first.")
    port = free_port()
    server = make_server(port=port, bugs=not args.no_bugs, quiet=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"QA Shop started at http://127.0.0.1:{port} "
          f"({'bugs fixed' if args.no_bugs else 'with the planted bugs'})")
    targets = [p for p in ["tests/ui", "tests/generated"] if any(pathlib.Path(p).glob("test_*.py"))]
    # One line per failure (--tb=no -rf); COLUMNS keeps that line from being cut short.
    result = subprocess.run([sys.executable, "-m", "pytest", *targets, "-q", "-p", "no:cacheprovider",
                             "--base-url", f"http://127.0.0.1:{port}", "-o", "console_output_style=classic",
                             "--tb=no", "-rf", *(["--headed", "--slowmo", "300"] if args.headed else [])],
                            env={**os.environ, "COLUMNS": "160"})
    server.shutdown()
    sys.exit(result.returncode)


COMMANDS = {"analyze": cmd_analyze, "enhance": cmd_enhance, "design": cmd_design,
            "check-data": cmd_check_data, "data": cmd_data, "check-script": cmd_check_script,
            "script": cmd_script, "build": cmd_build, "test-shop": cmd_test_shop}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 9 Tuesday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("story", nargs="?", default=None, help="a story ID, e.g. SHOP-12 (or a file for check-script)")
    parser.add_argument("--fake", action="store_true", help="use the scripted fake model")
    parser.add_argument("--yes", action="store_true", help="enhance: approve without asking")
    parser.add_argument("--no-bugs", action="store_true", help="test-shop: run against the shop with every bug fixed")
    parser.add_argument("--headed", action="store_true", help="test-shop: show the browser while the tests run")
    parser.add_argument("--ids", default="TC-001,TC-002", help="check-script: the TC IDs the file must cover")
    args = parser.parse_args()
    args.file = args.story
    if args.command in ("enhance", "design", "data", "script", "check-script") and not args.story:
        parser.error(f"{args.command} needs a story ID (or a file for check-script)")
    model_errors(COMMANDS[args.command])(args)
