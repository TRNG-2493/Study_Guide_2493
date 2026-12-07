# real_model.py - ShopHelp answered by a real model, through ai.py (ready-made)
# Uses ShopHelp's own instructions and store policy (llm_app.py). Each run number is a
# separate call, so asking for runs 1-5 gives five real answers; they're saved in replies/.
import re

from ai import call_ai, read_json
from llm_app import SYSTEM_PROMPT, read_policy

INSTRUCTIONS = SYSTEM_PROMPT + "\n\nStore policy:\n" + read_policy()


def case_id(question, run):
    """A file-name-safe ID for one run of one question, e.g. is-shipping-free-...-run1."""
    return re.sub(r"[^a-z0-9]+", "-", question.lower()).strip("-")[:50] + f"-run{run}"


def ask_shophelp(question, run=1):
    """ShopHelp's answer text for one run, or None if it's waiting for you to paste a reply."""
    reply = call_ai("shophelp", INSTRUCTIONS, question, case_id(question, run))
    return None if reply is None else read_json(reply)["answer"]
