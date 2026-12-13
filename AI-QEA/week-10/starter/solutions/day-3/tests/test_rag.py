"""Step 5: tests for today's metrics. No model: fixed passages and a stand-in judge."""
import json

import pytest

from evals.faithfulness import faithfulness, split_claims
from evals.golden import load_rows
from evals.retrieval_metrics import doc_precision, doc_recall, fact_recall, retrieval_scores

GIFT_CARD_PASSAGES = [{"source": "discounts.md", "text": "Discount codes cannot be applied to gift cards."},
                      {"source": "orders.md", "text": "Orders can be cancelled within 1 hour of being placed."}]


def judge_that_says(*supported):
    """A stand-in judge model: one fixed verdict per claim."""
    return lambda prompt, system=None, temperature=0.0: json.dumps(
        {"verdicts": [{"claim": "...", "supported": s} for s in supported]})


def test_document_metrics_catch_the_wrong_document():
    assert doc_recall(["discounts.md", "orders.md"], ["returns.md"]) == 0.0
    assert doc_precision(["orders.md", "returns.md"], ["returns.md"]) == 0.5


def test_fact_recall_is_fooled_by_a_shared_phrase():
    assert fact_recall(GIFT_CARD_PASSAGES, ["gift cards"]) == 1.0          # the wrong passage mentions it
    assert fact_recall(GIFT_CARD_PASSAGES, ["cannot be returned"]) == 0.0   # a specific fact isn't fooled


def test_reply_is_split_into_claims():
    assert split_claims("No. Gift cards cannot be returned! Anything else?") == \
        ["No.", "Gift cards cannot be returned!", "Anything else?"]


def test_faithfulness_is_the_share_of_supported_claims():
    reply = "You have 30 days. We offer a lifetime warranty."
    result = faithfulness(reply, ["..."], llm=judge_that_says(True, False))
    assert result == {"score": 0.5, "unsupported": ["We offer a lifetime warranty."]}


def test_faithfulness_needs_one_verdict_per_claim():
    with pytest.raises(ValueError):
        faithfulness("One claim. Two claims.", ["..."], llm=judge_that_says(True))


@pytest.mark.xfail(strict=True, reason="known retrieval bug: the gift-card question finds discounts.md")
def test_gift_card_question_finds_the_returns_policy():
    row = next(r for r in load_rows() if r["id"] == "G-005")
    assert retrieval_scores(row)["doc_recall"] == 1.0
