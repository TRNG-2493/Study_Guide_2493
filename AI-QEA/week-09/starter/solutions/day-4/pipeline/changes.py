"""Section 2: decide what the generate job should run, from the files a merge request changed.

    python -m pipeline.changes --demo     # what runs for a few example changes (no git needed)
"""
import csv
import io
import os
import pathlib
import subprocess
import sys

CSV, PAGES, API = "data/jira_export.csv", "data/pages.json", "data/api.json"


def changed_files(base: str) -> list[str]:
    """Paths changed between the merge request's base commit and HEAD (git diff)."""
    return subprocess.run(["git", "diff", "--name-only", base, "HEAD"],
                          capture_output=True, text=True, check=True).stdout.split()


def old_version(base: str, path: str) -> str:
    """A file's content at the base commit ('' if it did not exist yet)."""
    # "<commit>:./path" means path relative to this folder, wherever the repository root is.
    result = subprocess.run(["git", "show", f"{base}:./{path}"], capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else ""


def changed_stories(old_csv: str, new_csv: str) -> list[str]:
    """Stories that are new, or whose row in the Jira export changed."""
    old = {row["Issue key"]: row for row in csv.DictReader(io.StringIO(old_csv))}
    return sorted(row["Issue key"] for row in csv.DictReader(io.StringIO(new_csv))
                  if old.get(row["Issue key"]) != row)


def inside(path: str, folder: str) -> bool:
    """Is day-4/agents/x.py (or agents/x.py) inside agents/?"""
    parts = pathlib.PurePosixPath(path).parts
    return folder in parts


def what_to_run(changed: list[str], old_csv: str, new_csv: str) -> dict:
    """The stories to regenerate, whether to re-plan the API tests, and why."""
    all_stories = changed_stories("", new_csv)
    if any(inside(p, "agents") or p.endswith(PAGES) for p in changed):
        return {"stories": all_stories, "api": True,
                "why": "agent instructions, templates or page context changed: regression run on every story"}
    stories = changed_stories(old_csv, new_csv) if any(p.endswith(CSV) for p in changed) else []
    api = any(p.endswith(API) for p in changed)
    why = (f"changed stories: {', '.join(stories)}" if stories else "no story changed") + \
          ("; API story changed" if api else "")
    return {"stories": stories, "api": api, "why": why}


def plan_for_this_run() -> dict:
    """In a merge request pipeline, look at the diff. Anywhere else (your laptop, Run pipeline), run everything."""
    new_csv = pathlib.Path(CSV).read_text(encoding="utf-8")
    base = os.getenv("CI_MERGE_REQUEST_DIFF_BASE_SHA")
    if not base:
        return {"stories": changed_stories("", new_csv), "api": True,
                "why": "not a merge request pipeline: run everything"}
    return what_to_run(changed_files(base), old_version(base, CSV), new_csv)


if __name__ == "__main__":
    if "--demo" not in sys.argv:
        print(plan_for_this_run())
        sys.exit()
    new = pathlib.Path(CSV).read_text(encoding="utf-8")
    old = new.replace("A valid discount code reduces the order total", "A valid code works")
    examples = [["README.md"], ["day-4/data/jira_export.csv"], ["day-4/data/api.json"],
                ["day-4/agents/playwright_script/instructions.md"]]
    for changed in examples:
        print(f"{', '.join(changed):<48} -> {what_to_run(changed, old, new)}")
