# ci_chain.py - Week 9, Lecture 07: the agent chain as a CI job
# Finished version: the YOUR PART blocks filled in.
import glob
import json
import os
import sys

from ai import write_file
from chain import run_story

# The story states that fail the job (someone must act before the change goes on)
FAILING_STATES = ["FAILED", "ERROR", "WAITING"]

# Files that change how the agents behave: if one of these changes, check every story again
AGENT_FILES = ["instructions_v1.1.md", "examples.txt", "input_template.txt", "prioritiser.md",
               "agents.py", "chain.py", "check_reply.py"]


def stories_for(changed_files):
    """Which story files must the chain check, for this list of changed files?"""
    if any(f in AGENT_FILES for f in changed_files):
        return sorted(glob.glob("stories/*.json"))
    return sorted(f for f in changed_files if f.startswith("stories/") and f.endswith(".json"))


changed = os.environ.get("CHANGED_FILES")
paths = stories_for(changed.split()) if changed else sorted(glob.glob("stories/*.json"))

results = {}
for path in paths:
    with open(path, encoding="utf-8") as f:
        story = json.load(f)
    state, details = run_story(story)
    results[story["story_id"]] = {"state": state, "details": details}
    print(f"{story['story_id']} | {state} | {details}")
write_file("reports/chain.json", json.dumps(results, indent=2))

needs_fixing = [sid for sid, result in results.items() if result["state"] in FAILING_STATES]
if needs_fixing:
    print("The chain job fails. Stories that need attention: " + ", ".join(needs_fixing))
    sys.exit(1)
print(f"The chain job passes ({len(results)} checked)")
