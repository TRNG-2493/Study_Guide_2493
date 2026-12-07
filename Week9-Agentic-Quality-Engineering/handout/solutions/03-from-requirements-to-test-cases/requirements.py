# requirements.py - Week 9, Lecture 03: analyse a story, then improve it with the PO's answers
# Finished version: the YOUR PART blocks filled in.
import glob
import json
import sys

from agents import ANALYST, ENHANCER, numbers_in, save
from ai import read_json, write_file
from retry import ask_json

FINDING_TYPES = ["vague", "missing_value", "ambiguous", "incomplete"]

with open("po_answers.json", encoding="utf-8") as f:
    PO_ANSWERS = json.load(f)


def check_findings(story, findings):
    """Gate for the analyst: rules A1-A3 from analyst.md."""
    problems = []
    ac_ids = [ac["id"] for ac in story["acceptance_criteria"]]
    for f in findings:
        # A1: the finding's ac_id is one of the story's AC ids
        if f.get("ac_id") not in ac_ids:
            problems.append(f"A1: {f.get('ac_id')} is not in the story")
        # A2: the finding's type is one of FINDING_TYPES
        if f.get("type") not in FINDING_TYPES:
            problems.append(f"A2: {f.get('ac_id')} has type {f.get('type')!r}")
        # A3: the finding's question ends with "?"
        if not f.get("question", "").endswith("?"):
            problems.append(f"A3: {f.get('ac_id')} has no question for the PO")
    return problems


def check_rewrite(story, answers, new_acs):
    """Gate for the enhancer: rules E1-E3 from enhancer.md."""
    problems = []
    old_acs = {ac["id"]: ac["text"] for ac in story["acceptance_criteria"]}
    if sorted(new_acs) != sorted(old_acs):
        problems.append("E1: the AC ids changed")
    allowed = numbers_in(" ".join(old_acs.values()) + " " + " ".join(answers.values()))
    for ac_id, text in new_acs.items():
        for number in sorted(numbers_in(text) - allowed):
            problems.append(f"E2: {ac_id} has the number {number}, which nobody gave")
        # E3: a criterion the PO did NOT answer about must be exactly as it was
        if ac_id not in answers and text != old_acs.get(ac_id):
            problems.append(f"E3: {ac_id} was changed, but the PO didn't answer about it")
    return problems


def improve(story, enhance=True):
    sid = story["story_id"]

    # Agent 1: the analyst finds criteria that can't be tested as written
    reply = ask_json("analyst", ANALYST, json.dumps(story, indent=2), sid)
    if reply is None:
        return "WAITING", f"paste prompts/analyst/{sid}.txt into Claude"
    findings = read_json(reply)["findings"]
    problems = check_findings(story, findings)
    if problems:
        return "FAILED", "analyst: " + "; ".join(problems)
    save(sid, "0-findings", findings)
    if not findings:
        return "CLEAR", "every criterion can be tested"
    answers = PO_ANSWERS.get(sid)
    if not enhance or not answers:
        return "WAITING_FOR_PO", " ".join(f"{f['ac_id']}: {f['question']}" for f in findings)

    # Agent 2: the enhancer rewrites the criteria using only the PO's answers
    request = {"story": story, "po_answers": answers}
    reply = ask_json("enhancer", ENHANCER, json.dumps(request, indent=2), sid)
    if reply is None:
        return "WAITING", f"paste prompts/enhancer/{sid}.txt into Claude"
    new_acs = {ac["id"]: ac["text"] for ac in read_json(reply)["acceptance_criteria"]}
    problems = check_rewrite(story, answers, new_acs)
    if problems:
        return "FAILED", "enhancer: " + "; ".join(problems)
    v2 = dict(story, version="v2",
              acceptance_criteria=[{"id": ac_id, "text": text} for ac_id, text in new_acs.items()])
    write_file(f"stories_v2/{sid}.json", json.dumps(v2, indent=2))
    return "IMPROVED", f"stories_v2/{sid}.json"


if __name__ == "__main__":
    enhance = sys.argv[1:] != ["analyse"]     # "python requirements.py analyse": the analyst only
    for path in sorted(glob.glob("stories/*.json")):
        with open(path, encoding="utf-8") as f:
            story = json.load(f)
        state, details = improve(story, enhance)
        print(f"{story['story_id']} | {state} | {details}")
