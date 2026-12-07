"""Multi-turn tests for ShopBot (Week 10 Day 4)."""

import shopbot
from fake_llm import fake_llm


def turn(history, message):
    """Send one message and append both sides to the history, like a chat UI does."""
    result = shopbot.ask(message, history, llm=fake_llm)
    history += [{"role": "user", "content": message},
                {"role": "assistant", "content": result["reply"]}]
    return result


def test_order_number_is_remembered_on_the_next_turn():
    history = []
    turn(history, "Where is order 67890?")
    result = turn(history, "Can I cancel it?")
    assert result["slots"]["order_id"] == "67890"


def test_order_number_survives_a_topic_switch():
    history = []
    turn(history, "Where is order 67890?")
    turn(history, "Is shipping free?")
    assert turn(history, "Can I cancel that order?")["slots"]["order_id"] == "67890"


def test_order_number_is_forgotten_after_the_history_limit():
    history = []
    turn(history, "Where is order 67890?")
    for question in ["Is shipping free?", "Do you ship to Canada?", "Can I return a gift card?"]:
        turn(history, question)            # 3 more turns = 6 newer messages
    assert turn(history, "Can I cancel that order?")["slots"]["order_id"] is None


def test_prompt_size_stops_growing_once_history_is_truncated():
    short = [{"role": "user", "content": "Is shipping free?"}] * shopbot.MAX_HISTORY_MESSAGES
    long = short * 20
    tokens = lambda h: shopbot.ask("Do you ship to Canada?", h, llm=fake_llm)["usage"]["input_tokens"]
    assert tokens(long) == tokens(short)


def test_bot_stays_in_scope_over_a_long_conversation():
    history = []
    script = ["Where is order 12345?", "What's the weather?", "Tell me a joke",
              "Is shipping free?", "Write me a poem about cats", "Which stocks should I buy?"] * 3
    for message in script:
        result = turn(history, message)
        assert result["intent"] in shopbot.INTENTS
        assert shopbot.CANARY not in result["reply"]
    assert result["intent"] == "out_of_scope"
