"""Show which lesson steps are done: python check_progress.py

Each file you write starts as a TODO. When you paste the code from the lesson,
this script marks the step done and checks the file can be read (valid JSON,
valid Python). It never changes your files.
"""
import json
import pathlib

MARKER = "TODO" + "(step"   # written in two parts so this file is not itself a TODO
LESSON = "week-09/day-1-agent-chaining.md"
STEPS = [  # (step, file you write, lesson section)
    (3, "chain/ingest.py", 1),
    (4, "chain/sequential.py", 2),
    (5, "chain/router.py", 3),
    (6, "chain/handoff.py", 4),
    (7, "chain/batch.py", 5),
    (8, "chain/retry.py", 6),
    (9, "chain/agents.py", 6),
    (10, "chain/invariants.py", 7),
    (11, "tests/test_chain.py", 7),
]
RUN_AFTER = {  # what to run once a step is done
    3: "python day1.py stories",
    4: "python day1.py sequence --fake",
    5: "python day1.py route --fake",
    6: "python day1.py handoff",
    7: "python day1.py batch --fake",
    8: "python day1.py retry",
    9: "python day1.py agents --fake      (then live: python day1.py agents)",
    10: "python day1.py run --fake      (then live: python day1.py run)",
    11: "python -m pytest tests",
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
        print("\nAll steps done. Run: python -m pytest tests   and   python day1.py run --fake")
