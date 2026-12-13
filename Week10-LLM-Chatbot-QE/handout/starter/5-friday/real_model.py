# real_model.py - ShopHelp and its judge, answered by a real model through ai.py (ready-made)
# Each run number is a separate call; answers are saved in replies/<agent>/ and reused on the next run
# (delete replies/shophelp/, replies/rag/ or replies/judge/ to ask again; never the whole replies/ folder,
# which also holds the test data). Offline mode uses saved_replies/; copy-paste mode saves prompts/.
import hashlib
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
    """Drop-in for ScriptedModel: complete(messages) returns the reply text from the real model.

    agent names the folder its answers are saved in (e.g. "rag" for the RAG version).
    Earlier turns in messages (a conversation) are sent as text before the new question.
    """

    def __init__(self, run=1, agent="shophelp"):
        self.run, self.agent = run, agent

    def complete(self, messages):
        question, turns = messages[-1]["content"], messages[1:-1]
        user_input, case = question, case_id(question, self.run)
        if turns:
            history = "\n".join(f"{m['role'].capitalize()}: {m['content']}" for m in turns)
            user_input = f"Conversation so far:\n{history}\n\nUser: {question}"
            case += "-" + hashlib.md5(user_input.encode("utf-8")).hexdigest()[:6]
        reply = call_ai(self.agent, messages[0]["content"], user_input, case)
        if reply is None:
            raise RuntimeError(f"WAITING: paste prompts/{self.agent}/{case}.txt into Claude, "
                               f"save the reply in replies/{self.agent}/, and run again")
        return reply[reply.find("{"):reply.rfind("}") + 1] if "{" in reply else reply


def ask_judge(prompt, item_id):
    """A real LLM judge's verdict for one filled judge prompt: its JSON text, or None if waiting."""
    reply = call_ai("judge", "You are a strict, careful grader. Follow the rubric exactly.", prompt, item_id)
    return None if reply is None else reply[reply.find("{"):reply.rfind("}") + 1]
