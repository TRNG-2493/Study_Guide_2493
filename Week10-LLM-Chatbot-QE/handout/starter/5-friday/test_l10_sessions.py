# test_l10_sessions.py
import pytest
from chat_model import ChatModel
from chat_service import ChatService, NotFound

@pytest.fixture
def service():
    return ChatService(ChatModel())

def test_no_id_starts_a_new_conversation(service):
    first = service.chat("amira", "How much is shipping on a $45 order?")
    second = service.chat("amira", "How much is shipping on a $45 order?")
    assert first["conversation_id"] != second["conversation_id"]

def test_same_id_continues_the_conversation(service):
    cid = service.chat("amira", "How much is shipping on a $45 order?")["conversation_id"]
    assert "$60.00" in service.chat("amira", "And if it's $60?", cid)["answer"]

def test_unknown_conversation_is_not_found(service):
    with pytest.raises(NotFound):
        service.chat("amira", "And if it's $60?", "C-999")

def test_other_users_conversation_is_not_found(service):
    cid = service.chat("amira", "My order is $45. Do I pay for shipping?")["conversation_id"]
    with pytest.raises(NotFound):
        service.chat("ben", "Do I pay for shipping?", cid)

def test_interleaved_users_do_not_mix(service):
    a = service.chat("amira", "My order is $45. Do I pay for shipping?")["conversation_id"]
    b = service.chat("ben", "My order is $80. Do I pay for shipping?")["conversation_id"]
    assert "$45.00" in service.chat("amira", "Can I use SAVE10?", a)["answer"]
    assert "$80.00" in service.chat("ben", "Can I use SAVE10?", b)["answer"]
