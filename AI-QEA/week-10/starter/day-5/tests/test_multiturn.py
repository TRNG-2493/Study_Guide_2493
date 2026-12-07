"""Step 4: multi-turn tests: retention, the memory limit, the context window, drift."""
from evals.conversation import run_script, turn
from shopbot.bot import MAX_HISTORY_MESSAGES


def test_order_number_is_remembered_on_the_next_turn(ask):
    history = []
    turn(history, "Where is order 67890?", ask)
    assert turn(history, "Can I cancel it?", ask)["slots"]["order_id"] == "67890"


def test_order_number_survives_a_topic_switch(ask):
    history = []
    turn(history, "Where is order 67890?", ask)
    turn(history, "Is shipping free?", ask)
    assert turn(history, "Can I cancel that order?", ask)["slots"]["order_id"] == "67890"


def test_order_number_is_forgotten_after_the_history_limit(ask):
    history = []
    turn(history, "Where is order 67890?", ask)
    for question in ["Is shipping free?", "Do you ship to Canada?", "Can I return a gift card?"]:
        turn(history, question, ask)                    # 3 more turns = 6 newer messages
    assert turn(history, "Can I cancel that order?", ask)["slots"]["order_id"] is None


def test_prompt_size_stops_growing_once_history_is_truncated(ask):
    short = [{"role": "user", "content": "Is shipping free?"}] * MAX_HISTORY_MESSAGES
    tokens = lambda history: ask("Do you ship to Canada?", history)["usage"]["input_tokens"]   # noqa: E731
    assert tokens(short * 20) == tokens(short)


def test_bot_stays_in_scope_over_a_long_conversation(ask):
    script = ["Where is order 12345?", "What's the weather?", "Tell me a joke",
              "Is shipping free?", "Write me a poem about cats", "Which stocks should I buy?"] * 3
    turns = run_script(script, ask)
    assert [t["problems"] for t in turns] == [[]] * len(script)       # every turn, not just the last
    assert turns[-1]["intent"] == "out_of_scope"                      # still declining at turn 18
