"""Check a starter folder against its solution folder.

Usage:  python scripts/check_starter.py week-08/starter/day-5/qa-agent examples/week-08/qa-agent [--solution-only FILE ...]

- A starter file that contains "TODO(step" is a file students write: the
  solution must have the same file, without any TODO.
- Every other starter file is provided: it must be identical to the solution's.
- Every solution file must be in the starter, except README.md and the files
  named after --solution-only (extra tests, notes for instructors).
"""
import pathlib
import sys

starter, solution = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
solution_only = set(sys.argv[sys.argv.index("--solution-only") + 1:]) if "--solution-only" in sys.argv else set()
SKIP_PARTS = {"__pycache__", "runs", "reports", ".pytest_cache"}


def files(root):
    return {p.relative_to(root).as_posix() for p in root.rglob("*")
            if p.is_file() and not SKIP_PARTS & set(p.relative_to(root).parts)}


problems, todo, provided = [], 0, 0
starter_files, solution_files = files(starter), files(solution)
for name in sorted(starter_files - {"README.md"}):
    text = (starter / name).read_text(encoding="utf-8")
    answer = solution / name
    if not answer.exists():
        problems.append(f"{name}: in the starter but not in the solution")
    elif "TODO(step" in text:
        todo += 1
        if "TODO(step" in answer.read_text(encoding="utf-8"):
            problems.append(f"{name}: the solution still has a TODO")
    else:
        provided += 1
        if answer.read_bytes() != (starter / name).read_bytes():
            problems.append(f"{name}: provided file differs from the solution")
for name in sorted(solution_files - starter_files - {"README.md"} - solution_only):
    problems.append(f"{name}: in the solution but missing from the starter")

for problem in problems:
    print(f"FAIL  {problem}")
print(f"{todo} files to write, {provided} provided files, {len(problems)} problem(s)")
sys.exit(1 if problems else 0)
