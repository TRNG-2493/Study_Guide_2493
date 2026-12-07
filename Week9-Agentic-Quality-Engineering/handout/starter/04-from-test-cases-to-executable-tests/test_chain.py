# test_chain.py - Week 9, Lecture 02: test the whole chain, offline
# Finished version: the three "YOUR PART" blocks filled in.
import glob
import json
import os
import shutil

import pytest

import retry
from chain import run_story

# ---- YOUR PART (Topic 3a): the reviewed run, normal offline mode ----
REVIEWED_RUN = {"US-205": "DONE", "US-311": "WAITING_FOR_PO", "US-312": "DONE",
                "US-313": "DONE", "US-315": "DONE"}
# ---- YOUR PART (Topic 3b): the reviewed run, practice mode (trouble) ----
REVIEWED_TROUBLE_RUN = {"US-205": "DONE",            # unreadable reply: asked again
                        "US-311": "WAITING_FOR_PO",
                        "US-312": "DONE",            # timed out once: tried again
                        "US-313": "ERROR",           # usage limit: retries can't fix it
                        "US-315": "DONE"}            # the other stories still ran
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def offline_and_clean(monkeypatch):
    monkeypatch.setenv("AI_OFFLINE", "1")           # saved replies: free and repeatable
    monkeypatch.setattr(retry, "WAIT_SECONDS", 0)   # no waiting during tests
    shutil.rmtree("runs", ignore_errors=True)       # every test starts with no trail


def run_all():
    """Run every story; return {story id: final state}."""
    states = {}
    for path in sorted(glob.glob("stories/*.json")):
        with open(path, encoding="utf-8") as f:
            story = json.load(f)
        states[story["story_id"]] = run_story(story)[0]
    return states


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def test_states_match_the_reviewed_run():
    assert run_all() == REVIEWED_RUN


def test_trouble_never_stops_the_run(monkeypatch):
    monkeypatch.setenv("AI_OFFLINE", "trouble")
    assert run_all() == REVIEWED_TROUBLE_RUN


def test_every_done_story_has_one_priority_per_test_case():
    for sid, state in run_all().items():
        if state == "DONE":
            design = load(f"runs/{sid}/1-design.json")
            final = load(f"runs/{sid}/2-final.json")
            assert [tc["id"] for tc in final] == [tc["id"] for tc in design["test_cases"]]
            assert all(tc["priority"] in ["high", "medium", "low"] for tc in final)


# ---- YOUR PART (Topic 3c): a WAITING_FOR_PO story never reaches the prioritiser ----
def test_a_waiting_story_never_reaches_the_prioritiser():
    run_all()
    assert os.path.exists("runs/US-311/1-design.json")
    assert not os.path.exists("runs/US-311/2-final.json")
# --------------------------------------------------------------------------------------
