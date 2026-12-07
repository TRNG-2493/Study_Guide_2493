"""Show which lesson steps are done: python check_progress.py

Each file you write starts as a TODO. When you paste the code from the lesson,
this script marks the step done and checks the file can be read (valid JSON,
valid Python). It never changes your files.
"""
import json
import pathlib

MARKER = "TODO" + "(step"   # written in two parts so this file is not itself a TODO
LESSON = "week-09/day-2-test-design-and-automation-agents.md"
STEPS = [  # (step, file you write, lesson section)
    (3, "agents/requirements_enhancement/instructions.md", 2),
    (4, "agents/requirements_enhancement/agent.py", 2),
    (5, "agents/test_data/instructions.md", 4),
    (6, "agents/test_data/agent.py", 4),
    (7, "agents/playwright_script/instructions.md", 5),
    (8, "agents/playwright_script/agent.py", 5),
    (9, "chain/mapping.py", 6),
    (10, "tests/ui/test_quantity.py", 6),
    (11, "tests/unit/test_agents.py", 6),
]
RUN_AFTER = {  # what to run once a step is done
    4: "python day2.py enhance SHOP-9 --fake",
    6: "python day2.py check-data   and   python day2.py data SHOP-15 --fake",
    8: "python day2.py check-script tests/unit/fixtures/bad_generated_script.txt   and   python day2.py script SHOP-12 --fake",
    9: "python day2.py build --fake",
    10: "python day2.py test-shop --no-bugs   then   python day2.py test-shop",
    11: "python -m pytest tests/unit",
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
        print("\nAll steps done. Run: python -m pytest tests/unit   and   python day2.py build --fake")
