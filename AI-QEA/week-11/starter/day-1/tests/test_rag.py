"""Step 6: unit tests for the RAG metrics and the report. No model: fixed inputs, fixed judges."""
import json

import pytest

from evals.faithfulness import faithfulness, split_claims
from evals.report import write_report
from evals.retrieval_metrics import doc_precision, doc_recall, fact_recall

GIFT_CARD_PASSAGES = [{"source": "discounts.md", "text": "Discount codes cannot be applied to gift cards."},
                      {"source": "orders.md", "text": "Orders can be cancelled within 1 hour of being placed."}]


def test_document_metrics_catch_the_wrong_document():
    retrieved = [p["source"] for p in GIFT_CARD_PASSAGES]
    assert doc_recall(retrieved, ["returns.md"]) == 0.0
    assert doc_precision(["orders.md", "returns.md"], ["returns.md"]) == 0.5


def test_fact_recall_is_fooled_by_a_shared_phrase():
    assert fact_recall(GIFT_CARD_PASSAGES, ["gift cards"]) == 1.0          # the wrong passage mentions it
    assert fact_recall(GIFT_CARD_PASSAGES, ["cannot be returned"]) == 0.0   # a specific fact isn't fooled


def test_reply_is_split_into_claims():
    assert split_claims("No. Gift cards cannot be returned! Anything else?") == \
        ["No.", "Gift cards cannot be returned!", "Anything else?"]


def judge_saying(*supported):
    """A fake judge that returns these verdicts, one per claim."""
    return lambda prompt, system=None, temperature=0.0: json.dumps(
        {"verdicts": [{"claim": "c", "supported": s} for s in supported]})


def test_faithfulness_is_the_share_of_supported_claims():
    result = faithfulness("You have 30 days. We offer a lifetime warranty.", ["..."], judge_saying(True, False))
    assert result == {"score": 0.5, "unsupported": ["We offer a lifetime warranty."]}


def test_faithfulness_rejects_a_verdict_per_claim_mismatch():
    with pytest.raises(ValueError):
        faithfulness("One claim. Two claims.", ["..."], judge_saying(True))


def test_report_lists_every_retrieval_problem(tmp_path):
    rows = [{"id": "G-005", "category": "edge", "expected_doc": "returns.md", "retrieved": ["discounts.md"],
             "doc_recall": 0.0, "doc_precision": 0.0, "fact_recall": 1.0, "faithfulness": 1.0, "reply": "..."},
            {"id": "G-007", "category": "edge", "expected_doc": "orders.md", "retrieved": ["orders.md"],
             "doc_recall": 1.0, "doc_precision": 1.0, "fact_recall": 0.0, "faithfulness": 1.0, "reply": "..."}]
    markdown = write_report(rows, "test", out_dir=tmp_path)
    assert "**Retrieval problems:** G-005, G-007" in markdown
    assert json.loads((tmp_path / "rag_eval.json").read_text())["model"] == "test"
