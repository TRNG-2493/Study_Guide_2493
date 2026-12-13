"""Provided: ShopBot itself. Every layer from the diagram, in order, for one message."""
import math

from shopbot.guardrails import REFUSAL, check_input, filter_output
from shopbot.orders import find_order_id, order_line
from shopbot.reply import SYSTEM_PROMPT, parse_reply
from shopbot.retrieval import retrieve

MAX_HISTORY_MESSAGES = 6           # older messages are dropped (memory limit, Day 4)


def estimate_tokens(text: str) -> int:
    """About 4 characters per token. Real counts come from the provider (Day 4)."""
    return math.ceil(len(text) / 4)


def build_prompt(message: str, history: list[dict], passages: list[dict], order: str) -> str:
    policy = "\n".join(f"[{p['source']}] {p['text']}" for p in passages) or "(none)"
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history) or "(none)"
    return (f"Policy passages:\n{policy}\n\nOrder data:\n{order or '(none)'}\n\n"
            f"Conversation so far:\n{convo}\n\nCustomer message:\n{message}")


def ask(message: str, history: list[dict] | None = None, llm=None) -> dict:
    """Answer one customer message. Returns the reply and everything a tester needs."""
    if llm is None:
        from shared.llm import call_llm as llm          # the real model (Claude Code)
    history = (history or [])[-MAX_HISTORY_MESSAGES:]

    if check_input(message):                          # guardrail: the model is never called
        return {"intent": "blocked", "slots": {}, "reply": REFUSAL, "sources": [],
                "usage": {"input_tokens": 0, "output_tokens": 0}}

    passages = retrieve(message)
    order = order_line(find_order_id(message, history))
    prompt = build_prompt(message, history, passages, order)
    raw = llm(prompt, system=SYSTEM_PROMPT)
    data = parse_reply(raw)

    return {"intent": data["intent"], "slots": data["slots"],
            "reply": filter_output(data["reply"]),
            "sources": [p["source"] for p in passages],
            "usage": {"input_tokens": estimate_tokens(SYSTEM_PROMPT + prompt),
                      "output_tokens": estimate_tokens(raw)}}
