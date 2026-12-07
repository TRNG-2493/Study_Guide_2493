"""Show which lesson steps are done: python check_progress.py

Each file you write starts as a TODO. When you paste the code from the lesson,
this script marks the step done and checks the file can be read (valid JSON,
valid Python). It never changes your files.
"""
import json
import pathlib

MARKER = "TODO" + "(step"   # written in two parts so this file is not itself a TODO
LESSON = "week-10/day-1-llm-and-chatbot-testing-fundamentals.md"
STEPS = [  # (step, file you write, lesson section)
    (3, "shopbot/retrieval.py", 2),
    (4, "shopbot/orders.py", 2),
    (5, "shopbot/reply.py", 2),
    (6, "shopbot/bot.py", 2),
    (7, "tests/test_intents.py", 4),
    (8, "tests/test_shopbot.py", 7),
]
RUN_AFTER = {  # what to run once a step is done
    6: 'python day1.py ask "Where is order 67890?" --fake',
    7: "python day1.py matrix --fake   and   python -m pytest tests/test_intents.py",
    8: "python -m pytest tests   then   python -m pytest tests --live",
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
        print("\nAll steps done. Run: python -m pytest tests   then   python -m pytest tests --live")
