"""Section 6: unit tests for each new agent's check, and for the mapping. No model, no browser."""
import json
import pathlib

import pytest

from agents.playwright_script import agent as script_agent
from agents.requirements_enhancement import agent as enhancement_agent
from agents.test_data import agent as data_agent
from chain.mapping import save_test_data, write_generated_test
from shared.agent_base import AgentOutputError

STORY = {"source_id": "SHOP-9",
         "story": "As a user, I want fast search so I can find products easily.",
         "criteria": ["Search returns relevant results", "Search handles errors"]}
QUANTITY = {"name": "quantity", "type": "integer", "min": 1, "max": 99}
FIXTURES = pathlib.Path(__file__).parent / "fixtures"


def reply(data):
    """A fake model that always returns this JSON."""
    return lambda prompt, system=None: json.dumps(data)


# ---------- enhancement: derived_from ----------
def test_dropped_and_invented_criteria_are_reported():
    output = {"refined_criteria": [{"text": "Results appear within 1 second", "derived_from": 1},
                                   {"text": "Search supports voice input", "derived_from": 7}],
              "assumptions": [], "changes": []}
    with pytest.raises(AgentOutputError) as err:
        enhancement_agent.run({**STORY, "analysis": {"issues": []}}, llm=reply(output))
    assert err.value.problems == ["Refined criterion has no valid source: 'Search supports voice input'",
                                  "Original criterion 2 was dropped"]


# ---------- test data: code is the oracle ----------
def test_wrong_label_is_reported():
    record = {"case_id": "D-03", "value": 100, "technique": "boundary", "expected": "accept"}
    assert data_agent.check_record(record, QUANTITY) == \
        "D-03: value 100 is labelled 'accept' but the rules say reject"


def test_text_is_never_a_valid_quantity():
    record = {"case_id": "D-04", "value": "abc", "technique": "partition", "expected": "reject"}
    assert data_agent.check_record(record, QUANTITY) is None


def test_missing_boundary_values_are_reported():
    output = {"records": [{"case_id": "D-01", "field": "quantity", "value": 1,
                           "technique": "boundary", "expected": "accept"}]}
    with pytest.raises(AgentOutputError) as err:
        data_agent.run({"source_id": "SHOP-15", "fields": [QUANTITY]}, llm=reply(output))
    assert err.value.problems == ["quantity: boundary value 0 is missing",
                                  "quantity: boundary value 99 is missing",
                                  "quantity: boundary value 100 is missing"]


# ---------- Playwright script: static checks ----------
def test_missing_test_and_hard_wait_are_reported():
    code = (FIXTURES / "bad_generated_script.txt").read_text()
    assert script_agent.check_playwright_script(code, ["TC-001", "TC-002"]) == [
        "No test function for TC-002 (expected test_tc_002...)",
        "Line 8: hard wait 'wait_for_timeout' is not allowed"]


def test_hard_coded_url_and_syntax_errors_are_reported():
    code = "def test_tc_001_x(page):\n    page.goto('http://localhost:8000/cart')\n"
    assert script_agent.check_playwright_script(code, ["TC-001"]) == [
        "Line 2: hard-coded URL 'http://localhost:8000/cart'; use a path"]
    assert script_agent.check_playwright_script("def test_tc_001(:\n", ["TC-001"])[0] \
        .startswith("Syntax error on line 1")


# ---------- mapping ----------
def test_only_checked_scripts_are_written(tmp_path):
    good = {"file_name": "test_ok.py", "covers": ["TC-001"],
            "code": "def test_tc_001_ok(page):\n    page.goto('/cart')\n"}
    bad = {**good, "file_name": "test_bad.py", "covers": ["TC-001", "TC-002"]}
    assert write_generated_test(good, out_dir=tmp_path).name == "test_ok.py"
    with pytest.raises(AgentOutputError):
        write_generated_test(bad, out_dir=tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["test_ok.py"]


def test_test_data_is_saved_for_pattern_a(tmp_path):
    path = save_test_data({"records": []}, "quantity", out_dir=tmp_path)
    assert path.name == "quantity.data.json" and json.loads(path.read_text()) == {"records": []}
