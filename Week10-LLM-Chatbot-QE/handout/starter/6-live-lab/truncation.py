# truncation.py
from tokens import message_tokens

def fit_naive(messages, budget):
    """Drops messages from the front until they fit. (Buggy: shown for testing.)"""
    messages = list(messages)
    while message_tokens(messages) > budget:
        messages.pop(0)
    return messages

def fit_to_budget(messages, budget):
    """Keeps the system message and the new question; drops the oldest user/assistant pairs."""
    system, history, question = messages[0], list(messages[1:-1]), messages[-1]
    while history and message_tokens([system, *history, question]) > budget:
        del history[:2]                        # one turn = a user message and its reply
    if message_tokens([system, question]) > budget:
        raise ValueError("system message and question alone exceed the budget")
    return [system, *history, question]
