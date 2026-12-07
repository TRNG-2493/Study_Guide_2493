"""Section 5: run many stories. One bad story is recorded, and the batch keeps going."""
from chain.router import process_story
from shared.agent_base import AgentOutputError


def process_batch(stories: list[dict], analyze, design) -> list[dict]:
    results = []
    for story in stories:
        try:
            results.append(process_story(story, analyze, design))
        except ValueError as err:                    # input / handoff problems: never retried
            results.append({"source_id": story["source_id"], "status": "rejected",
                            "reason": str(err)})
        except AgentOutputError as err:              # still invalid after retries
            results.append({"source_id": story["source_id"], "status": "failed",
                            "problems": err.problems})
    return results
