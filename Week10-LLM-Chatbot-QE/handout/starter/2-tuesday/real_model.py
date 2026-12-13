# real_model.py - ShopHelp and its judge, answered by a real model through ai.py (ready-made)
# Each run number is a separate call; answers are saved in replies/ and reused on the next run
# (delete replies/shophelp/ or replies/judge/ to ask again; never the whole replies/ folder, which
# also holds the test data). Offline mode uses saved_replies/; copy-paste mode saves prompts/.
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


class RealModel:
    """Drop-in for ScriptedModel: complete(messages) returns ShopHelp's reply text from the real model."""

    def __init__(self, run=1):
        self.run = run

    def complete(self, messages):
        question = messages[-1]["content"]
        reply = call_ai("shophelp", messages[0]["content"], question, case_id(question, self.run))
        if reply is None:
            raise RuntimeError(f"WAITING: paste prompts/shophelp/{case_id(question, self.run)}.txt "
                               "into Claude, save the reply in replies/shophelp/, and run again")
        return reply[reply.find("{"):reply.rfind("}") + 1]      # the JSON part only


def ask_judge(prompt, item_id):
    """A real LLM judge's verdict for one filled judge prompt: its JSON text, or None if waiting."""
    reply = call_ai("judge", "You are a strict, careful grader. Follow the rubric exactly.", prompt, item_id)
    return None if reply is None else reply[reply.find("{"):reply.rfind("}") + 1]
