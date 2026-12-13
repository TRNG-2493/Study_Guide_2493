"""Step 6: a metamorphic test. Compare two runs with each other, not with one fixed text."""


def test_capital_letters_do_not_change_the_answer(ask):
    lower = ask("is shipping free?")
    upper = ask("IS SHIPPING FREE?")
    assert lower["intent"] == upper["intent"]           # same intent...
    assert "$50" in lower["reply"]                      # ...and both give the key fact,
    assert "$50" in upper["reply"]                      # even if the wording differs
