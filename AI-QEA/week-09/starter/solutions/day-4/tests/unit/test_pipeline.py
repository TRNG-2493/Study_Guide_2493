"""Section 6: unit tests for the pipeline code. No git, no model, no shop."""
import pathlib

from pipeline.changes import changed_stories, what_to_run
from pipeline.consolidate import summarize
from pipeline.report import build_report, narrative_problems

FIXTURES = pathlib.Path(__file__).parent / "fixtures"
OLD = 'Issue key,Summary,Acceptance Criteria\nSHOP-1,Story one,"- a"\nSHOP-2,Story two,"- b"\n'
NEW = 'Issue key,Summary,Acceptance Criteria\nSHOP-1,Story one,"- a, changed"\nSHOP-2,Story two,"- b"\nSHOP-3,New,"- c"\n'


# ---------- what to run ----------
def test_only_new_and_edited_stories_are_regenerated():
    assert changed_stories(OLD, NEW) == ["SHOP-1", "SHOP-3"]


def test_an_agent_change_reruns_every_story():
    plan = what_to_run(["day-4/agents/test_data/instructions.md"], NEW, NEW)
    assert plan["stories"] == ["SHOP-1", "SHOP-2", "SHOP-3"] and plan["api"]


def test_an_app_only_change_generates_nothing():
    assert what_to_run(["shared/shop_app/server.py"], OLD, NEW)["stories"] == []


# ---------- consolidated results ----------
def test_reports_are_merged_into_one_summary():
    summary = summarize(FIXTURES / "sample_reports")
    assert summary["tests"] == {"api": {"passed": 1, "failed": 0, "skipped": 1},
                                "ui": {"passed": 2, "failed": 1, "skipped": 0}}
    assert summary["failures"] == ["ui: test_tc_002_expired_code"]
    assert summary["agents"] == {"ready": ["SHOP-12"], "blocked": ["SHOP-9"], "failed": ["SHOP-15"]}


# ---------- the report ----------
SUMMARY = {"tests": {"ui": {"passed": 2, "failed": 1, "skipped": 0}},
           "failures": ["ui: test_tc_002_expired_code"], "agents": {"blocked": ["SHOP-9"]}}


def test_a_narrative_that_skips_a_failure_is_not_published():
    vague = lambda prompt, system=None: "- Mostly fine, a few small issues."   # noqa: E731
    report = build_report(SUMMARY, llm=vague)
    assert "No AI narrative" in report and "Mostly fine" not in report
    assert "`ui: test_tc_002_expired_code`" in report          # the table is always there


def test_a_narrative_that_names_every_failure_is_published_and_labelled():
    good = lambda prompt, system=None: "- 1 failing: test_tc_002_expired_code"   # noqa: E731
    assert narrative_problems(good(""), SUMMARY) == []
    assert "### AI-generated narrative" in build_report(SUMMARY, llm=good)
