# retry.py - Week 9, Lecture 02: try again, but only when it can help
# Finished version: the "YOUR PART" block filled in.
import time

from ai import call_ai, read_json

ATTEMPTS = 3        # how many times to try a call that fails
WAIT_SECONDS = 1    # wait 1 s after the first failure, 2 s after the second

# ---- YOUR PART (Topic 2): what do you tell the agent when its reply couldn't be read? ----
REASK_NOTE = "Your last reply was not valid JSON. Reply with ONE complete JSON object and nothing else."
# ------------------------------------------------------------------------------------------


def ask(agent, instructions, user_input, case_id):
    """Call the AI. If the call itself fails, wait and try again, up to ATTEMPTS times."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return call_ai(agent, instructions, user_input, case_id)
        except RuntimeError as err:
            print(f"  {agent} {case_id}: attempt {attempt} failed: {err}")
            if attempt == ATTEMPTS:
                raise                               # give up: the story becomes ERROR
            time.sleep(WAIT_SECONDS * attempt)


def ask_json(agent, instructions, user_input, case_id):
    """Like ask(), but if the reply has no readable JSON, ask once more and say why."""
    reply = ask(agent, instructions, user_input, case_id)
    if reply is None:
        return None
    try:
        read_json(reply)
        return reply
    except ValueError:
        print(f"  {agent} {case_id}: the reply was not valid JSON, asking again")
        again = user_input + "\n\n" + REASK_NOTE
        return ask(agent, instructions, again, case_id + "-retry")
