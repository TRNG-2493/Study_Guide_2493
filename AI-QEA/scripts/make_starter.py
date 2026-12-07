"""Build (or rebuild) a starter folder from its solution folder.

Usage:  python scripts/make_starter.py week-09/starter/solutions/day-1 week-09/starter/day-1
        python scripts/make_starter.py examples/week-08/qa-agent week-08/starter/day-5/qa-agent --solution-only tests/test_scripts.py

The solution's check_progress.py lists the files students write (its STEPS and
LESSON constants). Those files become one-line TODO files in the starter; every
other file is copied unchanged. README.md, runs/ and caches are skipped: each
starter keeps its own README.md. Afterwards, check the result with
scripts/check_starter.py.
"""
import ast
import json
import pathlib
import shutil
import sys

solution, starter = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
solution_only = set(sys.argv[sys.argv.index("--solution-only") + 1:]) if "--solution-only" in sys.argv else set()
SKIP_PARTS = {"__pycache__", "runs", "reports", ".pytest_cache"}

constants = {}
for node in ast.parse((solution / "check_progress.py").read_text(encoding="utf-8")).body:
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) \
            and node.targets[0].id in ("STEPS", "LESSON"):
        constants[node.targets[0].id] = ast.literal_eval(node.value)
steps, lesson = constants["STEPS"], constants["LESSON"]
to_write = {path: (step, section) for step, path, section in steps}

readme = (starter / "README.md").read_text(encoding="utf-8") if (starter / "README.md").exists() else None
if starter.exists():
    shutil.rmtree(starter)
for source in sorted(solution.rglob("*")):
    rel = source.relative_to(solution)
    if source.is_dir() or SKIP_PARTS & set(rel.parts) or rel.as_posix() in {"README.md", *solution_only}:
        continue
    target = starter / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    if rel.as_posix() not in to_write:
        shutil.copy(source, target)
        continue
    step, section = to_write[rel.as_posix()]
    where = f"{lesson}, section {section}, Step {step}"
    if target.suffix == ".json":
        text = json.dumps({f"TODO(step {step})": f"Replace everything in this file with the code from {where}."},
                          indent=2) + "\n"
    elif target.suffix == ".py":
        text = f"# TODO(step {step}): Replace everything in this file with the code from\n# {where}.\n"
    else:
        text = f"TODO(step {step}): Replace everything in this file with the code from\n{where}.\n"
    target.write_text(text, encoding="utf-8")
if readme is not None:
    (starter / "README.md").write_text(readme, encoding="utf-8")
print(f"{starter}: {len(to_write)} files to write, built from {solution}")
