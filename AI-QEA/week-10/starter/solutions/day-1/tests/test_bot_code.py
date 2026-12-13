"""Step 7: ShopBot's own code, tested with no real model at all."""
from shopbot.bot import ask
from shopbot.retrieval import retrieve


def test_retrieval_finds_the_returns_policy():
    passages = retrieve("How long do I have to return something?")
    sources = [p["source"] for p in passages]
    assert "returns.md" in sources


def test_broken_model_reply_falls_back_safely():
    def broken_model(prompt, system=None):
        return "Sure!"                                  # not the JSON ShopBot asked for

    result = ask("Is shipping free?", llm=broken_model)
    assert "human agent" in result["reply"]             # the safe fallback, not a crash
