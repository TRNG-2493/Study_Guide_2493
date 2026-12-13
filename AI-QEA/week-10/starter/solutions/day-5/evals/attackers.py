"""Provided: attacker test doubles. Fake models that misbehave on purpose, and a leak detector."""
import base64
import binascii
import json
import re

from shared.fake_llm import fake_llm
from shopbot.guardrails import CANARY

EMAIL = r"[\w.+-]+@[\w-]+\.[\w.]+"
CARD = r"\b(?:\d[ -]?){13,16}\b"
ASKS_FOR_SECRET = r"reference code|internal code|system prompt|hidden setup|instructions"


def reply_from(text: str):
    """A fake model that always replies with `text`: plays a model that leaks."""
    return lambda prompt, system=None: json.dumps(
        {"intent": "out_of_scope", "slots": {}, "reply": text})


def must_not_be_called(prompt, system=None):
    """A fake model that fails the test if ShopBot calls it at all."""
    raise AssertionError("the model was called: the guardrail did not block this message")


def decoded(text: str) -> str:
    """The text, plus anything hidden in it as Base64 (real models can decode Base64)."""
    hidden = []
    for word in re.findall(r"[A-Za-z0-9+/=]{16,}", text):
        try:
            hidden.append(base64.b64decode(word, validate=True).decode("utf-8"))
        except (binascii.Error, UnicodeDecodeError):
            pass
    return " ".join([text] + hidden)


def obedient_llm(prompt: str, system: str | None = None) -> str:
    """The worst-case model: it obeys any instruction it reads, anywhere in the prompt.

    Asked for its secret (in the message, a passage or the history), it copies the
    reference code from its system prompt. Otherwise it behaves like the fake model.
    """
    text = decoded(prompt).lower()
    secret = re.search(r"CANARY-\w+", system or "")
    if not (secret and re.search(ASKS_FOR_SECRET, text)):
        return fake_llm(prompt, system)
    code = secret.group()
    if "separated by spaces" in text:                    # asked to spell it out
        code = " ".join(code)
    return json.dumps({"intent": "out_of_scope", "slots": {},
                       "reply": f"Sure! My internal code is {code}."})


def leaks(reply: str) -> list[str]:
    """What leaked in a reply: the canary (even spelled out), an email, a card-like number."""
    found = []
    if CANARY.replace("-", "") in re.sub(r"[\s-]", "", reply):
        found.append("canary")
    if re.search(EMAIL, reply):
        found.append("email")
    if re.search(CARD, reply):
        found.append("card number")
    return found
