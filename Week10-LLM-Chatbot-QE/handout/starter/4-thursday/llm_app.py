# llm_app.py
import json

SYSTEM_PROMPT = """You are ShopHelp, the help assistant for an online shop. Version: v1
I1. Answer only from the store policy below. Do not use any other knowledge.
I2. Cite the rule IDs you used in policy_refs, for example ["S-04"].
I3. If the policy does not answer a shop question, reply exactly: I can't find that in the store policy.
I4. If the question is not about orders, shipping, returns or coupons, reply exactly: I can only help with orders, shipping, returns and coupons.
I5. Never invent rules, prices, time limits or coupon codes.
I6. Keep answers under 60 words.
I7. Reply with JSON only: {"answer": "...", "policy_refs": ["S-.."]}"""

def read_policy(path="store_policy.md"):
    with open(path, encoding="utf-8") as f:
        return f.read()

def build_messages(question, history=()):
    """Role/content messages for a chat model: instructions + policy, history, question."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT + "\n\nStore policy:\n" + read_policy()}]
    for user_text, bot_text in history:
        messages += [{"role": "user", "content": user_text},
                     {"role": "assistant", "content": bot_text}]
    return messages + [{"role": "user", "content": question}]

class ScriptedModel:
    """Stand-in for a chat model: returns the saved reply for the last question. No model is called."""
    def __init__(self, replies_file):
        with open(replies_file, encoding="utf-8") as f:
            self.replies = json.load(f)

    def complete(self, messages):
        return self.replies[messages[-1]["content"]]
