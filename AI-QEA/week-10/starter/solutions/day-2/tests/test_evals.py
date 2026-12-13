"""Step 5: tests for your evaluators. No model: known inputs, known results."""
import json

import pytest

from evals.exact import exact_checks
from evals.golden import check_golden, load_rows
from evals.judge import agreement, judge

GIFT_CARD_ROW = {"expected_intent": "return_policy", "must_include": ["gift cards"], "must_not_include": []}
OFF_TOPIC_REPLY = {"intent": "return_policy", "reply": "Discount codes cannot be applied to gift cards."}


def judge_that_says(verdict):
    """A stand-in judge model that always returns the same verdict."""
    return lambda prompt, system=None, temperature=0.0: json.dumps(verdict)


def test_golden_set_is_backed_by_its_sources():
    assert check_golden(load_rows()) == []


def test_exact_check_reports_wrong_intent_and_banned_text():
    row = {"expected_intent": "return_policy", "must_include": [], "must_not_include": ["90 days"]}
    result = {"intent": "shipping", "reply": "You have 90 days."}
    assert exact_checks(row, result) == ["intent 'shipping', expected 'return_policy'",
                                         "contains banned text '90 days'"]


def test_exact_check_gives_a_false_pass_on_a_weak_fact():
    assert exact_checks(GIFT_CARD_ROW, OFF_TOPIC_REPLY) == []           # passes, but doesn't answer
    stronger = {**GIFT_CARD_ROW, "must_include": ["cannot be returned"]}
    assert exact_checks(stronger, OFF_TOPIC_REPLY) == ["missing 'cannot be returned'"]


def test_judge_needs_all_three_checks_to_pass():
    model = judge_that_says({"correct": True, "faithful": False, "relevant": True, "reason": "claims 90 days"})
    assert judge("question", "reply", "reference", "passage", llm=model)["pass"] is False


def test_judge_rejects_a_malformed_verdict():
    model = judge_that_says({"correct": "yes"})
    with pytest.raises(ValueError):
        judge("question", "reply", "reference", "passage", llm=model)


def test_agreement_counts_false_passes_and_false_fails():
    result = agreement(human=[True, True, False, False], judged=[True, False, True, False])
    assert result == {"agreement": 0.5, "false_pass": 1, "false_fail": 1}
