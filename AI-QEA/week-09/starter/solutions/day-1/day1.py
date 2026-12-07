"""Monday's runner: one command for each "Run it" checkpoint in the lesson. (Provided.)

    python day1.py stories               Step 3: the stories read from the Jira export
    python day1.py sequence [--fake]     Step 4: a two-step sequential chain on SHOP-12
    python day1.py route [--fake]        Step 5: three stories, three different routes
    python day1.py handoff               Step 6: which stories pass the analysis agent's input contract
    python day1.py batch [--fake]        Step 7: every story; one bad story doesn't stop the batch
    python day1.py retry                 Step 8: backoff and retry-with-feedback, with a scripted agent
    python day1.py agents [--fake]       Step 9: the real agents, wrapped with handoff checks and retries
    python day1.py run [--fake]          Step 10: the full chain: handoffs, retries, invariants; saved to runs/

--fake uses the scripted model in shared/fake_llm.py. Without it, every agent call
is a live Claude Code call (sequence: 2, agents: 2, route: 5, batch and run: 7).
"""
import argparse
import datetime
import importlib
import json
import pathlib
import sys
from functools import partial

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.agent_base import AgentOutputError
from shared.llm import LLMError

CSV = "data/jira_export.csv"


def need(module: str, name: str, step: int):
    """Import one thing you wrote, or explain which step is missing."""
    try:
        return getattr(importlib.import_module(module), name)
    except (ImportError, AttributeError):
        sys.exit(f"Step {step} is not done yet: paste the code into {module.replace('.', '/')}.py "
                 f"(python check_progress.py shows what's left).")


def pick_llm(fake: bool):
    if fake:
        from shared.fake_llm import fake_llm
        return fake_llm
    return None                                  # None = the real model (Claude Code)


def plain_agents(llm):
    """The two agents with no handoff checks or retries: what you have before Step 9."""
    from agents.requirements_analysis import agent as analysis_agent
    from agents.test_case_designer import agent as designer_agent
    return partial(analysis_agent.run, llm=llm), partial(designer_agent.run, llm=llm)


def stories_by_id() -> dict:
    load_stories = need("chain.ingest", "load_stories", 3)
    return {s["source_id"]: s for s in load_stories(CSV)}


def show(result: dict) -> None:
    detail = {"blocked": lambda r: f"questions: {r['questions']}",
              "ready": lambda r: f"{len(r['test_cases'])} test cases",
              "needs_review": lambda r: f"{len(r['test_cases'])} test cases, questions: {r['open_questions']}",
              "rejected": lambda r: r["reason"],
              "failed": lambda r: f"problems: {r['problems']}"}
    print(f"{result['status']:<13} {result['source_id']:<8} {detail[result['status']](result)}")


# ---------- the checkpoint commands ----------
def cmd_stories(args):
    for story in stories_by_id().values():
        print(f"{story['source_id']:<8} {len(story['criteria'])} criteria   {story['story']}")


def cmd_sequence(args):
    run_chain = need("chain.sequential", "run_chain", 4)
    analyze, design = plain_agents(pick_llm(args.fake))
    story = stories_by_id()["SHOP-12"]

    def analysis_step(package):                  # each step adds its output to the package
        print("  step 1: requirements analysis")
        return {**package, "analysis": analyze(package["story"])}

    def design_step(package):
        print("  step 2: test case design")
        return {**package, "test_cases": design(package["story"])["test_cases"]}

    package = run_chain({"story": story}, [analysis_step, design_step])
    print(f"package keys: {list(package)}")
    print(f"analysis status: {package['analysis']['status']}, test cases: {len(package['test_cases'])}")


def cmd_route(args):
    process_story = need("chain.router", "process_story", 5)
    analyze, design = plain_agents(pick_llm(args.fake))
    stories = stories_by_id()
    for source_id in ["SHOP-12", "SHOP-9", "SHOP-15"]:
        show(process_story(stories[source_id], analyze, design))


def cmd_handoff(args):
    handoff = need("chain.handoff", "handoff", 6)
    envelope = need("chain.handoff", "envelope", 6)
    from agents.requirements_analysis import agent as analysis_agent
    for story in stories_by_id().values():
        try:
            handoff(story, analysis_agent.SPEC["input_schema"])
            print(f"OK        {story['source_id']}")
        except ValueError as err:
            print(f"REJECTED  {story['source_id']}: {err}")
    print("\nAn envelope around SHOP-12's input:")
    print(json.dumps(envelope("SHOP-12", "requirements_analysis", stories_by_id()["SHOP-12"]), indent=2))


def cmd_batch(args):
    process_batch = need("chain.batch", "process_batch", 7)
    analyze, design = plain_agents(pick_llm(args.fake))
    for result in process_batch(list(stories_by_id().values()), analyze, design):
        show(result)


def cmd_retry(args):
    call_with_retry = need("chain.retry", "call_with_retry", 8)
    calls = []

    def flaky_agent(data, feedback=None):        # a scripted agent: fails twice, then succeeds
        calls.append(feedback)
        if len(calls) == 1:
            raise LLMError("429 Too Many Requests")
        if len(calls) == 2:
            raise AgentOutputError(["status: 'maybe' is not one of ['testable', 'needs_clarification']"],
                                   '{"status": "maybe"}')
        print(f"  attempt 3: the agent received this feedback: {feedback}")
        return {"status": "testable", "issues": [], "open_questions": []}

    result = call_with_retry(flaky_agent, {"source_id": "SHOP-12"}, base_delay=0.5)
    print(f"result after {len(calls)} attempts: {result}")


def cmd_agents(args):
    make_agents = need("chain.agents", "make_agents", 9)
    real_llm = pick_llm(args.fake)
    if real_llm is None:
        from shared.llm import call_llm as real_llm
    calls = []

    def counting_llm(prompt, system=None, temperature=0.0):   # counts the model calls
        calls.append(1)
        return real_llm(prompt, system=system)

    analyze, design = make_agents(counting_llm)
    stories = stories_by_id()
    analysis = analyze(stories["SHOP-12"])
    print(f"analyze(SHOP-12)  status {analysis['status']}, {len(analysis['issues'])} issues   "
          f"(model calls so far: {len(calls)})")
    cases = design(stories["SHOP-12"])
    print(f"design(SHOP-12)   {len(cases['test_cases'])} test cases, source_id {cases['source_id']}   "
          f"(model calls so far: {len(calls)})")
    try:
        analyze(stories["SHOP-21"])
    except ValueError as err:
        print(f"analyze(SHOP-21)  REJECTED by the handoff check: {err}   (model calls so far: {len(calls)})")


def cmd_run(args):
    load_stories = need("chain.ingest", "load_stories", 3)
    process_batch = need("chain.batch", "process_batch", 7)
    make_agents = need("chain.agents", "make_agents", 9)
    validate_package = need("chain.invariants", "validate_package", 10)

    stories = load_stories(CSV)
    analyze, design = make_agents(pick_llm(args.fake))
    try:
        results = process_batch(stories, analyze, design)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or use --fake.")

    sources = {s["source_id"]: s for s in stories}
    for result in results:
        show(result)
        if "test_cases" in result:
            for problem in validate_package(sources[result["source_id"]], result):
                print(f"              INVARIANT BROKEN: {problem}")

    mode = "fake" if args.fake else "live"
    folder = pathlib.Path("runs") / f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{mode}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(json.dumps(results, indent=2))
    counts = {s: sum(r["status"] == s for r in results) for s in dict.fromkeys(r["status"] for r in results)}
    print(f"\n{counts} -> {folder}/results.json")


COMMANDS = {"stories": cmd_stories, "sequence": cmd_sequence, "route": cmd_route,
            "handoff": cmd_handoff, "batch": cmd_batch, "retry": cmd_retry, "agents": cmd_agents,
            "run": cmd_run}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 9 Monday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--fake", action="store_true", help="use the scripted fake model")
    COMMANDS[parser.parse_args().command](parser.parse_args())
