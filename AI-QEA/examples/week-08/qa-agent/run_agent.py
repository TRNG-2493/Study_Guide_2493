"""Run the agent against every requirement file and save the results."""
import datetime
import json
import pathlib
import sys

from agents.test_case_designer.agent import AgentOutputError, run
from shared.llm import LLMError

llm = None                               # None = the real model through call_llm (Claude Code)
mode = "live"
if "--fake" in sys.argv:
    from fake_llm import fake_llm as llm   # offline: scripted replies, same every run
    mode = "fake"

stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
run_dir = pathlib.Path("runs") / f"{stamp}-{mode}"     # e.g. runs/20261119-110007-fake
run_dir.mkdir(parents=True, exist_ok=True)

passed = failed = rejected = 0
for req_file in sorted(pathlib.Path("requirements").glob("*.json")):
    try:
        requirement = json.loads(req_file.read_text())
        output = run(requirement, llm=llm)
        (run_dir / f"{req_file.stem}.output.json").write_text(json.dumps(output, indent=2))
        print(f"PASS      {req_file.name}: {len(output['test_cases'])} test cases, "
              f"{len(output['open_questions'])} open questions")
        passed += 1
    except AgentOutputError as err:      # model replied, but broke the output contract
        (run_dir / f"{req_file.stem}.error.json").write_text(
            json.dumps({"problems": err.problems, "raw_reply": err.raw_reply}, indent=2))
        print(f"FAIL      {req_file.name}: {err.problems}")
        failed += 1
    except ValueError as err:            # broken file or invalid input: never sent to the model
        print(f"REJECTED  {req_file.name}: {err}")
        rejected += 1
    except LLMError as err:              # the model call itself failed: stop the whole batch
        print(f"MODEL ERROR {req_file.name}: {err}")
        print("Check that Claude Code is installed and signed in, or run with --fake.")
        sys.exit(2)

print(f"\n{passed} passed, {failed} failed, {rejected} rejected -> {run_dir}")
