"""Show which lesson steps are done: python check_progress.py

Each file you write starts as a TODO. When you paste the code from the lesson,
this script marks the step done and checks the file can be read (valid JSON,
valid Python). It never changes your files.
"""
import json
import pathlib

MARKER = "TODO" + "(step"   # written in two parts so this file is not itself a TODO
LESSON = "week-09/day-3-api-testing-agents.md"
STEPS = [  # (step, file you write, lesson section)
    (3, "agents/api_request/instructions.md", 2),
    (4, "agents/api_request/agent.py", 3),
    (5, "api/executor.py", 4),
    (6, "tests/api/test_api_plans.py", 5),
    (7, "api/contract.py", 6),
    (8, "tests/unit/test_api.py", 7),
]
RUN_AFTER = {  # what to run once a step is done
    4: "python day3.py check-plan   and   python day3.py plan --fake",
    5: "python day3.py send --no-bugs   then   python day3.py send",
    6: "python day3.py test-api --no-bugs   then   python day3.py test-api",
    7: "python day3.py contract --no-bugs   then   python day3.py contract",
    8: "python -m pytest tests/unit",
}


def status(path: pathlib.Path) -> str:
    if not path.exists():
        return "missing"
    text = path.read_text(encoding="utf-8")
    if MARKER in text:
        return "todo"
    try:
        if path.suffix == ".json":
            json.loads(text)
        elif path.suffix == ".py":
            compile(text, str(path), "exec")
    except (json.JSONDecodeError, SyntaxError) as err:
        return f"error: {err}"
    return "done" if text.strip() else "empty"


if __name__ == "__main__":
    next_step = None
    for step, name, section in STEPS:
        result = status(pathlib.Path(name))
        mark = {"done": "[done]", "todo": "[    ]"}.get(result, "[FIX ]")
        print(f"{mark} Step {step:>2}  {name}")
        if result not in ("done", "todo"):
            print(f"         {result}: compare it with section {section}, Step {step} of the lesson")
        if result == "done" and step in RUN_AFTER:
            print(f"         run it: {RUN_AFTER[step]}")
        if result != "done" and next_step is None:
            next_step = (step, name, section)

    if next_step:
        step, name, section = next_step
        print(f"\nNext: Step {step} -> {name}  (lesson section {section}, {LESSON})")
    else:
        print("\nAll steps done. Run: python -m pytest tests/unit   and   python day3.py test-api")
