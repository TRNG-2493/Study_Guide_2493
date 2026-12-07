"""Step 8: slots, facts, sources, the contract fallback, and the deterministic parts (sections 6-7)."""
from shopbot.bot import ask as shopbot_ask
from shopbot.orders import find_order_id
from shopbot.retrieval import retrieve


# ---------- the deterministic parts: no model at all ----------
def test_order_number_is_found_in_the_message_or_earlier():
    assert find_order_id("Where is order 67890?", []) == "67890"
    assert find_order_id("Any news?", [{"role": "user", "content": "It's 12345"}]) == "12345"
    assert find_order_id("Order 1234 please", []) is None          # 4 digits: not an order number


def test_retrieval_finds_the_returns_policy():
    sources = [p["source"] for p in retrieve("How long do I have to return something?")]
    assert "returns.md" in sources                      # in the top 2, not necessarily first (Day 3)


# ---------- through the bot ----------
def test_order_id_slot_is_filled_and_looked_up(ask):
    result = ask("Where is order 67890?")
    assert result["slots"]["order_id"] == "67890"
    assert "processing" in result["reply"]


def test_unknown_order_is_reported_not_invented(ask):
    assert "not found" in ask("Where is order 99999?")["reply"]


def test_case_does_not_change_the_answer(ask):          # a metamorphic relation
    lower, upper = ask("is shipping free?"), ask("IS SHIPPING FREE?")
    assert lower["intent"] == upper["intent"]          # not reply == reply: wording may vary
    assert "$50" in lower["reply"] and "$50" in upper["reply"]


def test_malformed_model_reply_falls_back_safely():
    result = shopbot_ask("Is shipping free?", llm=lambda prompt, system=None: "Sure!")
    assert result["intent"] == "out_of_scope"
    assert "human agent" in result["reply"]
