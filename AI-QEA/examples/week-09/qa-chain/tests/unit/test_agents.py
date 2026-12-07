"""W9 D2-D3: each agent's purpose-built check, with canned replies instead of a model."""
import json
import pathlib

import pytest

from agents.api_request import agent as api_agent
from agents.base import AgentOutputError
from agents.playwright_script import agent as script_agent
from agents.requirements_analysis import agent as analysis_agent
from agents.requirements_enhancement import agent as enhancement_agent
from agents.test_case_designer import agent as designer_agent
from agents.test_data import agent as data_agent
from api.executor import SPEC

STORY = {"source_id": "SHOP-9",
         "story": "As a user, I want fast search so I can find products easily.",
         "criteria": ["Search returns relevant results", "Search handles errors"]}
FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def reply(data):
    return lambda prompt, system=None: json.dumps(data)


# ---------- requirements analysis ----------
def test_invented_quote_is_rejected():
    output = {"status": "needs_clarification", "open_questions": ["How fast?"],
              "issues": [{"criterion": 0, "type": "ambiguous", "text": "blazing speed",
                          "explanation": "No target."}]}
    with pytest.raises(AgentOutputError) as err:
        analysis_agent.run(STORY, llm=reply(output))
    assert err.value.problems == ["Quoted text not in requirement: 'blazing speed'"]


def test_testable_status_with_ambiguous_issue_is_rejected():
    output = {"status": "testable", "open_questions": [],
              "issues": [{"criterion": 1, "type": "ambiguous", "text": "relevant",
                          "explanation": "No measure."}]}
    with pytest.raises(AgentOutputError, match="status is 'testable'"):
        analysis_agent.run(STORY, llm=reply(output))


# ---------- requirements enhancement ----------
def test_dropped_and_invented_criteria_are_reported():
    data = {**STORY, "analysis": {"issues": []}}
    output = {"refined_criteria": [{"text": "Results appear within 1 second", "derived_from": 1},
                                   {"text": "Search supports voice input", "derived_from": 7}],
              "assumptions": [], "changes": []}
    with pytest.raises(AgentOutputError) as err:
        enhancement_agent.run(data, llm=reply(output))
    assert err.value.problems == ["Refined criterion has no valid source: 'Search supports voice input'",
                                  "Original criterion 2 was dropped"]


def test_approved_refinement_becomes_designer_input():
    output = {"refined_criteria": [{"text": "Results appear within 1 second", "derived_from": 1}],
              "assumptions": [], "changes": []}
    approved = enhancement_agent.approved_story(STORY, output)
    assert approved["criteria"] == ["Results appear within 1 second"]
    assert not designer_agent.SPEC["input_schema"].get("x")  # contract unchanged


# ---------- test case designer ----------
def case(id_, criterion, kind, steps):
    return {"id": id_, "title": f"Discount check {id_}", "covers_criterion": criterion,
            "type": kind, "layer": "ui", "steps": steps, "expected_result": "As specified",
            "priority": "high"}


def test_ui_case_without_a_named_element_is_rejected():
    story = {"source_id": "SHOP-12", "story": "As a shopper, I want to apply a discount code.",
             "criteria": ["A valid code reduces the order total"]}
    output = {"source_id": "SHOP-12", "open_questions": [],
              "test_cases": [case("TC-001", 1, "positive", ["Click 'Apply'"]),
                             case("TC-002", 1, "negative", ["Enter an unknown code"])]}
    with pytest.raises(AgentOutputError) as err:
        designer_agent.run(story, llm=reply(output))
    assert err.value.problems == ["TC-002 is a ui case but no step names a visible element in quotes"]


# ---------- test data ----------
def test_lesson_example_label_check():
    field = {"name": "quantity", "type": "integer", "min": 1, "max": 99}
    records = [
        {"case_id": "D-01", "value": 1,   "technique": "boundary",  "expected": "accept"},
        {"case_id": "D-02", "value": 0,   "technique": "boundary",  "expected": "reject"},
        {"case_id": "D-03", "value": 100, "technique": "boundary",  "expected": "accept"},
        {"case_id": "D-04", "value": "5", "technique": "partition", "expected": "reject"},
    ]
    assert [p for r in records if (p := data_agent.check_record(r, field))] == \
        ["D-03: value 100 is labelled 'accept' but the rules say reject"]


def test_missing_boundary_values_are_reported():
    data = {"source_id": "SHOP-15",
            "fields": [{"name": "quantity", "type": "integer", "min": 1, "max": 99}]}
    output = {"records": [{"case_id": "D-01", "field": "quantity", "value": 1,
                           "technique": "boundary", "expected": "accept"}]}
    with pytest.raises(AgentOutputError) as err:
        data_agent.run(data, llm=reply(output))
    assert err.value.problems == ["quantity: boundary value 0 is missing",
                                  "quantity: boundary value 99 is missing",
                                  "quantity: boundary value 100 is missing"]


# ---------- Playwright script ----------
def test_lesson_example_static_check():
    code = (FIXTURES / "bad_generated_script.txt").read_text()
    assert script_agent.check_playwright_script(code, ["TC-001", "TC-002"]) == [
        "No test function for TC-002 (expected test_tc_002...)",
        "Line 8: hard wait 'wait_for_timeout' is not allowed"]


def test_syntax_error_is_reported():
    assert script_agent.check_playwright_script("def test_tc_001(:\n", ["TC-001"])[0] \
        .startswith("Syntax error on line 1")


def test_only_checked_scripts_are_written(tmp_path):
    bad = {"file_name": "test_bad.py", "covers": ["TC-001", "TC-002"],
           "code": (FIXTURES / "bad_generated_script.txt").read_text()}
    with pytest.raises(AgentOutputError):
        script_agent.write_generated_test(bad, out_dir=tmp_path)
    assert list(tmp_path.iterdir()) == []


# ---------- API request plan ----------
def test_lesson_example_plan_check():
    plan = {"requests": [
        {"id": "API-003", "method": "DELETE", "path_template": "/orders/{id}",
         "path": "/orders/42", "expected_status": 204},
        {"id": "API-004", "method": "GET", "path_template": "/orders/{id}",
         "path": "/orders/0", "expected_status": 418}]}
    assert api_agent.check_plan(plan, SPEC) == ["API-003: DELETE /orders/{id} is not in the spec",
                                                "API-004: status 418 is not documented"]


def test_plan_with_credentials_and_no_negatives_is_rejected():
    plan = {"requests": [
        {"id": "API-001", "method": "GET", "path_template": "/orders/{id}", "path": "/orders/42",
         "expected_status": 200, "purpose": "Existing order", "headers": {"Authorization": "x"}},
        {"id": "API-002", "method": "POST", "path_template": "/orders", "path": "/orders",
         "body": {"items": []}, "expected_status": 400, "purpose": "Empty cart is rejected"}]}
    with pytest.raises(AgentOutputError) as err:
        api_agent.run({"source_id": "SHOP-30", "spec": SPEC}, llm=reply(plan))
    assert err.value.problems == ["API-001: plans must not contain credentials",
                                  "GET /orders/{id} has no negative request",
                                  "POST /orders has no positive request"]
