"""Section 6: the real agents, each wrapped with a handoff check and retries."""
from functools import partial

from agents.requirements_analysis import agent as analysis_agent
from agents.test_case_designer import agent as designer_agent
from chain.handoff import handoff
from chain.retry import call_with_retry


def make_agents(llm=None):
    """Return (analyze, design), ready for process_story() and process_batch().

    llm=None means the real model (Claude Code); pass fake_llm for offline runs.
    """
    def analyze(story: dict) -> dict:
        handoff(story, analysis_agent.SPEC["input_schema"])
        return call_with_retry(partial(analysis_agent.run, llm=llm), story)

    def design(story: dict) -> dict:
        handoff(story, designer_agent.SPEC["input_schema"])
        return call_with_retry(partial(designer_agent.run, llm=llm), story)

    return analyze, design
