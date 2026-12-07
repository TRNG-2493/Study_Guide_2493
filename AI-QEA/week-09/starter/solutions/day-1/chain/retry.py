"""Section 6: retries. Back off on transport errors; send feedback on contract errors."""
import random
import time

from shared.agent_base import AgentOutputError
from shared.llm import LLMError


def call_with_retry(agent, data, max_attempts=3, base_delay=1.0):
    feedback = None
    for attempt in range(1, max_attempts + 1):
        try:
            return agent(data, feedback=feedback)
        except LLMError as err:                  # transport: wait, then retry
            if attempt == max_attempts:
                raise
            delay = base_delay * 2 ** (attempt - 1)
            wait = delay + random.uniform(0, delay)          # backoff + jitter
            print(f"  attempt {attempt}: model error ({err}); retrying in {wait:.1f}s")
            time.sleep(wait)
        except AgentOutputError as err:          # contract: retry with feedback
            if attempt == max_attempts:
                raise
            print(f"  attempt {attempt}: reply broke the contract; retrying with feedback")
            feedback = err.problems
