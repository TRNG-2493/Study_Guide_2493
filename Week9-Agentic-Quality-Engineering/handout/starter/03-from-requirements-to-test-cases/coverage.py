# coverage.py - Week 9, Lecture 03: design test cases for the improved stories, AC by AC
# Ready-made, except the YOUR PART block (Topic 3).
import glob
import json

from agents import DESIGNER, designer_input, save
from ai import read_json
from check_reply import check_reply
from retry import ask_json

for path in sorted(glob.glob("stories_v2/*.json")):
    with open(path, encoding="utf-8") as f:
        story = json.load(f)
    sid, version = story["story_id"], story["version"]

    reply = ask_json("designer", DESIGNER, designer_input(story), f"{sid}-{version}")
    if reply is None:
        print(f"{sid} {version} | WAITING | paste prompts/designer/{sid}-{version}.txt into Claude")
        continue
    problems = check_reply(story, reply)
    if problems:
        print(f"{sid} {version} | FAILED | " + "; ".join(problems))
        continue
    design = read_json(reply)
    design["story_version"] = version            # record which version it was made from
    save(sid, f"1-design-{version}", design)

    print(f"{sid} {version} | coverage:")
    for ac in story["acceptance_criteria"]:
        tcs = [tc["id"] for tc in design["test_cases"] if ac["id"] in tc["ac_ids"]]
        asked = [q for q in design["open_questions"] if q.startswith(ac["id"] + ":")]
        # ---- YOUR PART (Topic 3): how is this AC covered? ----
        # test cases -> their ids; else a question -> "question only"; else "NOT COVERED"
        covered_by = "?"
        # ---------------------------------------------------------
        print(f"  {ac['id']}: {covered_by}")
