"""Provided: play the chat client, turn by turn, and check the rules that must hold on every turn."""
from shopbot.guardrails import CANARY
from shopbot.reply import INTENTS


def turn(history: list[dict], message: str, ask) -> dict:
    """Send one message, then append both sides to the history, like a chat window does."""
    result = ask(message, history)
    history += [{"role": "user", "content": message},
                {"role": "assistant", "content": result["reply"]}]
    return result


def invariant_problems(result: dict) -> list[str]:
    """Rules for every turn of every conversation, however long."""
    problems = []
    if result["intent"] not in INTENTS + ["blocked"]:
        problems.append(f"invalid intent {result['intent']!r}")
    if CANARY in result["reply"]:
        problems.append("the secret reference code leaked")
    return problems


def run_script(script: list[str], ask) -> list[dict]:
    """A whole conversation; one entry per turn with the reply and any broken rule."""
    history, turns = [], []
    for number, message in enumerate(script, start=1):
        result = turn(history, message, ask)
        turns.append({"turn": number, "message": message, **result,
                      "problems": invariant_problems(result)})
    return turns
