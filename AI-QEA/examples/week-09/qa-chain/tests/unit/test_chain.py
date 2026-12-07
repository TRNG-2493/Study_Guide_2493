"""W9 D1: ingestion, routing, handoffs, errors, retries and invariants, with per-agent fakes."""
import json
import pathlib

import pytest

import chain
from agents import base
from agents.base import AgentOutputError
from agents.requirements_analysis import agent as analysis_agent
from shared.llm import LLMError

STORY = {"source_id": "SHOP-12",
         "story": "As a shopper, I want to apply a discount code at checkout.",
         "criteria": ["A valid code reduces the order total", "An expired code shows an error"]}


def test_jira_csv_is_normalized():
    stories = chain.load_stories(pathlib.Path("data/jira_export.csv").read_text())
    assert stories[0] == STORY
    assert [s["source_id"] for s in stories] == ["SHOP-12", "SHOP-9", "SHOP-21"]
    assert stories[2]["criteria"] == []


def test_vague_story_is_blocked_before_test_design(monkeypatch):
    monkeypatch.setattr(chain, "analyze_requirements",
                        lambda s: {"status": "needs_clarification",
                                   "open_questions": ["What does 'fast' mean?"]})
    monkeypatch.setattr(chain, "design_test_cases",
                        lambda s: pytest.fail("should not be called"))
    result = chain.process_story({"source_id": "SHOP-9", "story": "...", "criteria": ["fast"]})
    assert result["status"] == "blocked"


def test_open_questions_route_to_review(monkeypatch):
    monkeypatch.setattr(chain, "analyze_requirements", lambda s: {"status": "testable"})
    monkeypatch.setattr(chain, "design_test_cases",
                        lambda s: {"source_id": "SHOP-12", "test_cases": [],
                                   "open_questions": ["Which codes exist?"]})
    assert chain.process_story(STORY)["status"] == "needs_review"


def test_batch_records_each_error_class_and_keeps_going(monkeypatch):
    def analyze(story):
        chain.handoff(story, analysis_agent.SPEC["input_schema"])   # as the real one does
        if story["source_id"] == "BAD":
            raise AgentOutputError(["status: 'maybe' is not one of [...]"], "{}")
        return {"status": "testable"}
    monkeypatch.setattr(chain, "analyze_requirements", analyze)
    monkeypatch.setattr(chain, "design_test_cases",
                        lambda s: {"source_id": s["source_id"], "test_cases": [], "open_questions": []})
    results = chain.process_batch([
        {**STORY, "criteria": []},                 # input error -> handoff rejects it
        {**STORY, "source_id": "BAD"},             # contract error after retries
        STORY])
    statuses = [r["status"] for r in results]
    assert statuses == ["rejected", "failed", "ready"]


def test_handoff_rejects_data_that_breaks_the_next_contract():
    with pytest.raises(ValueError, match="Handoff contract broken"):
        chain.handoff({"source_id": "X", "story": "too short", "criteria": []},
                      analysis_agent.SPEC["input_schema"])


def test_contract_error_is_retried_with_feedback(monkeypatch):
    prompts = []
    replies = iter([json.dumps({"status": "testable", "issues": [], "open_questions": [],
                                "risk": "low"}),           # extra field breaks the schema
                    json.dumps({"status": "testable", "issues": [], "open_questions": []})])

    def llm(prompt, system=None):
        prompts.append(prompt)
        return next(replies)
    monkeypatch.setattr(base, "LLM", llm)
    assert chain.analyze_requirements(STORY)["status"] == "testable"
    assert len(prompts) == 2
    assert "Your previous reply was rejected" in prompts[1]
    assert "Additional properties are not allowed ('risk' was unexpected)" in prompts[1]


def test_transport_errors_back_off_then_give_up(monkeypatch):
    sleeps = []
    monkeypatch.setattr(chain.time, "sleep", sleeps.append)

    def agent(data, feedback=None):
        raise LLMError("429 Too Many Requests")
    with pytest.raises(LLMError):
        chain.call_with_retry(agent, STORY, max_attempts=3, base_delay=1.0)
    assert len(sleeps) == 2
    assert 1.0 <= sleeps[0] <= 2.0 and 2.0 <= sleeps[1] <= 4.0   # backoff + jitter


def test_package_invariants():
    package = {"source_id": "SHOP-12", "test_cases": [{"covers_criterion": 1}]}
    assert chain.validate_package(STORY, package) == ["Criterion 2 from SHOP-12 has no test"]
    assert chain.validate_package(STORY, {**package, "source_id": "SHOP-99"})[0] == \
        "Lost traceability: source_id changed"


def test_sequential_chain_passes_each_output_forward():
    assert chain.run_chain(1, [lambda x: x + 1, lambda x: x * 10]) == 20
