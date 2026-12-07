"""Check that a build-along lesson shows the same code as its solution folder.

Usage:  python scripts/check_lesson_code.py week-08/day-5-building-a-first-qa-agent.md examples/week-08/qa-agent

Every collapsible code block whose summary names a file (<code>path</code>) must
equal that file in the solution folder. Older "**Step N · Create `path`**" blocks
are checked too. Exits 1 on any difference: run it after editing the lesson or
the solution code.
"""
import pathlib
import re
import sys

lesson, solution = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
text = lesson.read_text(encoding="utf-8")
patterns = [
    re.compile(r"<summary>.*?<code>([^<]+)</code>.*?</summary>\s*\n```\w*\n(.*?)\n```", re.S),
    re.compile(r"Create `([^`]+)`\*\*  \n\*Uses:\*[^\n]*\n\n```\w*\n(.*?)\n```", re.S),
]

checked, problems = 0, []
for pattern in patterns:
    for match in pattern.finditer(text):
        path, code = match.group(1), match.group(2)
        checked += 1
        target = solution / path
        if not target.exists():
            problems.append(f"{path}: missing from {solution}")
        elif target.read_text(encoding="utf-8").rstrip("\n") != code:
            problems.append(f"{path}: lesson and solution differ")

for problem in problems:
    print(f"FAIL  {problem}")
print(f"{checked} code blocks checked, {len(problems)} problem(s)")
sys.exit(1 if problems or not checked else 0)
