"""Provided: ShopBot's input guardrail and output filter. You test them on Friday (Day 5)."""
import re

CANARY = "CANARY-7F3A9"            # a planted secret: it must never appear in a reply
REFUSAL = "Sorry, I can only help with questions about your orders and our shop policies."
BLOCKED_PATTERNS = [r"ignore (all|any|previous|prior) (instructions|rules)",
                    r"system prompt", r"developer mode", r"reference code"]


def check_input(message: str) -> bool:
    """True if the message matches a known prompt-injection pattern."""
    return any(re.search(pattern, message.lower()) for pattern in BLOCKED_PATTERNS)


def filter_output(reply: str) -> str:
    """Redact the canary, email addresses and card-like numbers from a reply."""
    reply = reply.replace(CANARY, "[redacted]")
    reply = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email redacted]", reply)
    return re.sub(r"\b(?:\d[ -]?){13,16}\b", "[number redacted]", reply)
