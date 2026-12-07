"""Show which lesson steps are done: python check_progress.py

Each file you write starts as a TODO. When you paste the code from the lesson,
this script marks the step done and checks the file can be read (valid JSON,
valid Python). It never changes your files.
"""
import json
import pathlib

MARKER = "TODO" + "(step"   # written in two parts so this file is not itself a TODO

LESSON = "week-08/day-5-building-a-first-qa-agent.md"
STEPS = [  # (step, file you write, lesson section)
    (4, "agents/test_case_designer/instructions.md", 1),
    (5, "agents/test_case_designer/prompt_template.txt", 2),
    (6, "agents/test_case_designer/input.schema.json", 3),
    (7, "agents/test_case_designer/output.schema.json", 3),
    (9, "agents/test_case_designer/validation.py", 4),
    (10, "validate_output.py", 5),
    (12, "agents/test_case_designer/agent.py", 6),
    (15, "run_agent.py", 7),
    (16, "tests/test_agent.py", 8),
]
RUN_AFTER = {  # what to run once a step is done
    10: "python validate_output.py requirements/discount.json out.json",
    15: "python run_agent.py --fake      (then: python run_agent.py)",
    16: "python -m pytest tests",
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
    print("\nAll steps done. Run: python -m pytest tests   and   python run_agent.py --fake")
