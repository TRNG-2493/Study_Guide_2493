# chain.py - Week 9, Lecture 02: the Lecture 01 chain, made reliable
# Your finished Lecture 01 code, plus run_story(). Today's YOUR PART blocks: Topics 1 and 2.
import glob
import json

from agents import DESIGNER, PRIORITISER, designer_input, save
from ai import call_ai, read_json
from retry import ask_json          # Topic 2: use this instead of call_ai
from check_reply import check_reply

# Lecture 01: only the fields the prioritiser needs
HANDOFF_FIELDS = ["id", "title", "type"]


def check_priorities(test_cases, priorities):
    """Gate 2: return a list of problems with the prioritiser's answer ([] = no problems)."""
    problems = []
    got = [p.get("tc_id") for p in priorities]      # the test case ids it answered about

    # P3: every test case has exactly one priority
    for tc in test_cases:
        if got.count(tc["id"]) != 1:
            problems.append(f"P3: {tc['id']} has {got.count(tc['id'])} priorities")
    # P2: every priority is "high", "medium" or "low"
    for p in priorities:
        if p.get("priority") not in ["high", "medium", "low"]:
            problems.append(f"P2: {p.get('tc_id')} has priority {p.get('priority')!r}")

    return problems


def run_chain(story):
    """Run the whole chain for one story. Returns (final state, details)."""
    sid = story["story_id"]

    # Agent 1: the designer. Gate 1: check_reply (your Week 8 checker)
    # ---- YOUR PART (Topic 2): call it through ask_json() instead ----
    reply = call_ai("designer", DESIGNER, designer_input(story), sid)
    if reply is None:
        return "WAITING", f"paste prompts/designer/{sid}.txt into Claude"
    problems = check_reply(story, reply)
    if problems:
        return "FAILED", "design: " + "; ".join(problems)
    design = read_json(reply)
    save(sid, "1-design", design)

    # Route (Lecture 01)
    # If the designer needs clarification, stop here: WAITING_FOR_PO
    if design["status"] == "needs_clarification":
        return "WAITING_FOR_PO", " ".join(design["open_questions"])

    # Handoff: only the fields in HANDOFF_FIELDS go to agent 2
    handoff = [{field: tc.get(field) for field in HANDOFF_FIELDS} for tc in design["test_cases"]]

    # Agent 2: the prioritiser. Gate 2: check_priorities
    # ---- YOUR PART (Topic 2): call it through ask_json() instead ----
    reply = call_ai("prioritiser", PRIORITISER, json.dumps(handoff, indent=2), sid)
    if reply is None:
        return "WAITING", f"paste prompts/prioritiser/{sid}.txt into Claude"
    priorities = read_json(reply)["priorities"]
    problems = check_priorities(design["test_cases"], priorities)
    if problems:
        return "FAILED", "prioritise: " + "; ".join(problems)

    # Join the two answers on the test case id, never on position
    priority_of = {p["tc_id"]: p["priority"] for p in priorities}
    final = [dict(tc, priority=priority_of[tc["id"]]) for tc in design["test_cases"]]
    save(sid, "2-final", final)
    return "DONE", f"{len(final)} test cases prioritised"


def run_story(story):
    """Run the chain for one story. An expected failure becomes an ERROR state."""
    # ---- YOUR PART (Topic 1): catch the two failures we expect ----
    return run_chain(story)
    # -----------------------------------------------------------------


if __name__ == "__main__":
    for path in sorted(glob.glob("stories/*.json")):
        with open(path, encoding="utf-8") as f:
            story = json.load(f)
        state, details = run_story(story)
        print(f"{story['story_id']} | {state} | {details}")
