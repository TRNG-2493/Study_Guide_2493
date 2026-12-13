# tokens.py
import math

def estimate_tokens(text):
    """Rough rule of thumb for English: about 4 characters per token. Real tokenizers differ."""
    return math.ceil(len(text) / 4)

def message_tokens(messages):
    return sum(estimate_tokens(m["content"]) for m in messages)
