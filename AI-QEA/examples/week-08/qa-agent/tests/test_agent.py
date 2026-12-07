"""Unit tests for the agent. A fake llm returns canned replies, so no model is called."""
import json

import pytest

from agents.test_case_designer.agent import AgentOutputError, run

STORY = {"story": "As a shopper, I want to apply a discount code at checkout.",
         "criteria": ["A valid code reduces the order total",
                      "An expired code shows an error"]}

def case(id_, criterion, kind):
    return {"id": id_, "title": f"Discount check {id_}", "covers_criterion": criterion,
            "type": kind, "steps": ["Go to checkout", "Enter code"],
            "expected_result": "As specified", "priority": "high"}

GOOD = {"test_cases": [case("TC-001", 1, "positive"), case("TC-002", 1, "negative"),
                       case("TC-003", 2, "positive"), case("TC-004", 2, "negative")],
        "open_questions": []}

def fake_llm(reply: str):
    return lambda prompt, system=None: reply

def test_valid_reply_is_returned():
    assert run(STORY, llm=fake_llm(json.dumps(GOOD))) == GOOD

def test_prose_reply_is_rejected():
    with pytest.raises(AgentOutputError, match="not valid JSON"):
        run(STORY, llm=fake_llm("Sure! Here are your test cases..."))

def test_missing_negative_case_is_rejected():
    bad = {**GOOD, "test_cases": GOOD["test_cases"][:3]}  # drop TC-004
    with pytest.raises(AgentOutputError) as err:
        run(STORY, llm=fake_llm(json.dumps(bad)))
    assert "Criterion 2 has no negative test case" in err.value.problems

def test_bad_input_never_reaches_the_model():
    def exploding_llm(prompt, system=None):
        raise AssertionError("model should not be called")
    with pytest.raises(ValueError, match="Invalid input"):
        run({"story": "too short", "criteria": []}, llm=exploding_llm)
