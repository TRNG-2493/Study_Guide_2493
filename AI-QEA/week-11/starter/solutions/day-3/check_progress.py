"""Show which lesson steps are done: python check_progress.py

Each file you write starts as a TODO. When you paste the code from the lesson,
this script marks the step done and checks the file can be read (valid JSON,
valid Python). It never changes your files.
"""
import json
import pathlib

MARKER = "TODO" + "(step"   # written in two parts so this file is not itself a TODO
LESSON = "week-11/day-3-ai-observability-and-enterprise-qe.md"
STEPS = [  # (step, file you write, lesson section)
    (3, "monitoring/audit.py", 4),
    (4, "tests/test_audit.py", 4),
    (5, "monitoring/dashboard.py", 5),
    (6, "monitoring/review.py", 6),
    (7, "tests/test_monitoring.py", 6),
]
RUN_AFTER = {  # what to run once a step is done
    3: "python day3.py traffic --fake",
    4: "python -m pytest tests/test_audit.py",
    5: "python day3.py dashboard",
    6: "python day3.py review   then   python day3.py feedback",
    7: "python -m pytest tests",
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
        print("\nAll steps done. The AI weeks are complete. Run: python -m pytest tests   then   python day3.py traffic --sessions 2   (live)")
