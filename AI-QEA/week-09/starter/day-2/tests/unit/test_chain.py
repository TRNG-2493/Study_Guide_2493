"""Section 7: test the chain with a fake for each agent. No model, no login, no network."""
import pytest

from chain import retry
from chain.batch import process_batch
from chain.handoff import handoff
from chain.ingest import load_stories
from chain.invariants import validate_package
from chain.retry import call_with_retry
from chain.router import process_story
from chain.sequential import run_chain
from shared.agent_base import AgentOutputError
from shared.llm import LLMError

STORY = {"source_id": "SHOP-12",
         "story": "As a shopper, I want to apply a discount code at checkout.",
         "criteria": ["A valid discount code reduces the order total",
                      'An expired code shows the message "This code has expired"']}
TESTABLE = {"status": "testable", "issues": [], "open_questions": []}


def design_ok(story):
    return {"source_id": story["source_id"], "test_cases": [], "open_questions": []}


def test_jira_csv_is_normalized():
    stories = load_stories("data/jira_export.csv")
    assert stories[0] == STORY
    assert [s["source_id"] for s in stories] == ["SHOP-12", "SHOP-9", "SHOP-15", "SHOP-21", "SHOP-7"]
    assert stories[3]["criteria"] == []                  # SHOP-21 has no criteria


def test_sequential_chain_passes_each_output_forward():
    assert run_chain({"n": 1}, [lambda d: {"n": d["n"] + 1}, lambda d: {"n": d["n"] * 10}]) == {"n": 20}


def test_vague_story_is_blocked_before_test_design():
    def analyze(story):
        return {"status": "needs_clarification", "issues": [],
                "open_questions": ["What does 'fast' mean?"]}

    def design(story):
        pytest.fail("test design must not run for a blocked story")

    result = process_story(STORY, analyze, design)
    assert result == {"source_id": "SHOP-12", "status": "blocked",
                      "questions": ["What does 'fast' mean?"]}


def test_open_questions_route_to_review():
    def design(story):
        return {**design_ok(story), "open_questions": ["Which codes exist?"]}

    assert process_story(STORY, lambda s: TESTABLE, design)["status"] == "needs_review"


def test_handoff_rejects_data_that_breaks_the_next_contract():
    schema = {"type": "object", "required": ["criteria"],
              "properties": {"criteria": {"type": "array", "minItems": 1}}}
    assert handoff(STORY, schema) is STORY
    with pytest.raises(ValueError, match="Handoff contract broken"):
        handoff({**STORY, "criteria": []}, schema)


def test_batch_records_each_error_class_and_keeps_going():
    def analyze(story):
        if not story["criteria"]:
            raise ValueError("Invalid input: criteria is empty")
        if story["source_id"] == "BAD":
            raise AgentOutputError(["status: 'maybe' is not one of [...]"], "{}")
        return TESTABLE

    stories = [{**STORY, "criteria": []}, {**STORY, "source_id": "BAD"}, STORY]
    results = process_batch(stories, analyze, design_ok)
    assert [r["status"] for r in results] == ["rejected", "failed", "ready"]


def test_contract_error_is_retried_with_feedback():
    received = []

    def agent(data, feedback=None):
        received.append(feedback)
        if len(received) == 1:
            raise AgentOutputError(["status: 'maybe' is not one of ['testable', 'needs_clarification']"], "{}")
        return TESTABLE

    assert call_with_retry(agent, STORY) == TESTABLE
    assert received[0] is None and "'maybe'" in received[1][0]


def test_transport_errors_back_off_then_give_up(monkeypatch):
    waits = []
    monkeypatch.setattr(retry.time, "sleep", waits.append)   # don't really wait in a test

    def agent(data, feedback=None):
        raise LLMError("429 Too Many Requests")

    with pytest.raises(LLMError):
        call_with_retry(agent, STORY, max_attempts=3, base_delay=1.0)
    assert len(waits) == 2
    assert 1.0 <= waits[0] <= 2.0 and 2.0 <= waits[1] <= 4.0   # backoff + jitter


def test_package_invariants():
    package = {"source_id": "SHOP-12", "test_cases": [{"covers_criterion": 1}]}
    assert validate_package(STORY, package) == ["Criterion 2 from SHOP-12 has no test"]
    assert validate_package(STORY, {**package, "source_id": "SHOP-99"})[0] == \
        "Lost traceability: source_id changed"
