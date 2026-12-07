# probe_tools.py - a context-window probe for Lecture 10 (ready-made)
from chat_model import ChatModel
from chat_service import ChatService

FACT = "My cart total is $45. How long does standard delivery take?"
FILLER = "How long does standard delivery take?"
PROBE = "Do I get free shipping?"


def probe(probe_turn, window=6):
    """State FACT at turn 1, add filler turns, ask PROBE at probe_turn.
    Returns (was the $45.00 total used in the answer?, how many messages the model was sent)."""
    service = ChatService(ChatModel(), window=window)
    cid = service.chat("amira", FACT)["conversation_id"]
    for _ in range(probe_turn - 2):
        service.chat("amira", FILLER, cid)
    answer = service.chat("amira", PROBE, cid)["answer"]
    return "$45.00" in answer, len(service.last_messages)


def long_conversation(turns=10):
    """The messages the model was sent at the last turn of a long conversation (FACT, then filler)."""
    service = ChatService(ChatModel())
    cid = service.chat("amira", FACT)["conversation_id"]
    for _ in range(turns - 1):
        service.chat("amira", FILLER, cid)
    return service.last_messages
