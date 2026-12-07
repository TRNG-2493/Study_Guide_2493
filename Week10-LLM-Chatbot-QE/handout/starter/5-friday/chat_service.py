# chat_service.py
import itertools, json
from llm_app import build_messages

WINDOW = 6   # previous turns sent to the model with each question

class NotFound(Exception):
    """Unknown conversation, or one that belongs to another user (an API would return 404)."""

class ChatService:
    def __init__(self, model, window=WINDOW, pin_facts=False):
        self.model, self.window, self.pin_facts = model, window, pin_facts
        self.conversations = {}            # id -> {"user": ..., "turns": [(question, reply_text)], "facts": [...]}
        self.ids = itertools.count(1)
        self.last_messages = None          # what the model was sent last time (for tests)

    def chat(self, user, question, conversation_id=None):
        if conversation_id is None:        # no id: start a new conversation
            conversation_id = f"C-{next(self.ids):03d}"
            self.conversations[conversation_id] = {"user": user, "turns": [], "facts": []}
        conv = self.conversations.get(conversation_id)
        if conv is None or conv["user"] != user:
            raise NotFound(conversation_id)
        history = conv["turns"][-self.window:] if self.window else []
        messages = build_messages(question, history)
        if self.pin_facts and conv["facts"]:
            messages[0]["content"] += "\nKnown facts: " + "; ".join(conv["facts"])
        if self.pin_facts and "$" in question:
            conv["facts"].append("user said: " + question)
        self.last_messages = messages
        text = self.model.complete(messages)
        conv["turns"].append((question, text))
        return {"conversation_id": conversation_id, **json.loads(text)}

    def save(self, path):
        json.dump(self.conversations, open(path, "w", encoding="utf-8"))

    def load(self, path):
        data = json.load(open(path, encoding="utf-8"))
        self.conversations = {cid: {**c, "turns": [tuple(t) for t in c["turns"]]} for cid, c in data.items()}
        self.ids = itertools.count(len(self.conversations) + 1)
