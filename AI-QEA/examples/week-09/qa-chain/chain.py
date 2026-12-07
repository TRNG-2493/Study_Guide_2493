"""The agent chain from W9 D1: ingestion, handoffs, routing, errors, retries, invariants."""
import csv
import io
import random
import time

from agents import base
from agents.base import AgentOutputError
from agents.requirements_analysis import agent as analysis_agent
from agents.test_case_designer import agent as designer_agent
from shared.llm import LLMError
from jsonschema import Draft202012Validator


# ---------- 1. Ingestion ----------
def load_stories(csv_text: str) -> list[dict]:
    """Normalize a Jira CSV export into the test case agent's input contract."""
    stories = []
    for row in csv.DictReader(io.StringIO(csv_text)):
        criteria = [line.strip(" -") for line in row["Acceptance Criteria"].splitlines()
                    if line.strip(" -")]
        stories.append({
            "source_id": row["Issue key"].strip(),   # keep the link back to Jira
            "story": row["Summary"].strip(),
            "criteria": criteria,
        })
    return stories


# ---------- 2. Sequential chain ----------
def run_chain(data: dict, agents: list) -> dict:
    for agent in agents:
        data = agent(data)   # each agent validates its own input and output
    return data


# ---------- 4. Handoffs ----------
def handoff(data: dict, next_input_schema: dict) -> dict:
    errors = [e.message for e in Draft202012Validator(next_input_schema).iter_errors(data)]
    if errors:
        raise ValueError(f"Handoff contract broken: {errors}")
    return data


def envelope(source_id: str, step: str, payload: dict, prompt_version: str = "v1") -> dict:
    return {"source_id": source_id, "step": step,
            "prompt_version": prompt_version, "payload": payload}


# ---------- 6. Retries ----------
def call_with_retry(agent, data, max_attempts=3, base_delay=1.0):
    feedback = None
    for attempt in range(1, max_attempts + 1):
        try:
            return agent(data, feedback=feedback)
        except LLMError:                         # transport: wait, then retry
            if attempt == max_attempts:
                raise
            delay = base_delay * 2 ** (attempt - 1)
            time.sleep(delay + random.uniform(0, delay))    # backoff + jitter
        except AgentOutputError as err:          # contract: retry with feedback
            if attempt == max_attempts:
                raise
            feedback = err.problems


def analyze_requirements(story: dict) -> dict:
    handoff(story, analysis_agent.SPEC["input_schema"])
    return call_with_retry(analysis_agent.run, story)


def design_test_cases(story: dict) -> dict:
    handoff(story, designer_agent.SPEC["input_schema"])
    return call_with_retry(designer_agent.run, story)


# ---------- 3. Conditional chain ----------
def process_story(story: dict) -> dict:
    analysis = analyze_requirements(story)

    if analysis["status"] == "needs_clarification":
        # Route to a human instead of generating tests from a vague story
        return {"source_id": story["source_id"], "status": "blocked",
                "questions": analysis["open_questions"]}

    test_cases = design_test_cases(story)
    result = {"source_id": story["source_id"], "status": "ready", **test_cases}

    if test_cases["open_questions"]:
        # Tests were produced, but the designer flagged doubts: a human checks them
        result["status"] = "needs_review"
    return result


# ---------- 5. Error handling over a batch ----------
def process_batch(stories: list[dict]) -> list[dict]:
    results = []
    for story in stories:
        try:
            results.append(process_story(story))
        except ValueError as err:                    # input / handoff problems
            results.append({"source_id": story["source_id"], "status": "rejected",
                            "reason": str(err)})
        except AgentOutputError as err:              # still invalid after retries
            results.append({"source_id": story["source_id"], "status": "failed",
                            "problems": err.problems})
    return results


# ---------- 7. End-to-end invariants ----------
def validate_package(source: dict, package: dict) -> list[str]:
    problems = []
    if package["source_id"] != source["source_id"]:
        problems.append("Lost traceability: source_id changed")
    covered = {tc["covers_criterion"] for tc in package["test_cases"]}
    for n in range(1, len(source["criteria"]) + 1):
        if n not in covered:
            problems.append(f"Criterion {n} from {source['source_id']} has no test")
    return problems


def use_llm(llm) -> None:
    """Point every agent at one model function, e.g. fake_llm for offline runs."""
    base.LLM = llm
