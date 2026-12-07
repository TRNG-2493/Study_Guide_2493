"""Step 7: unit tests for the evaluators. Fakes prove the plumbing; they say nothing about judge quality."""
import json

import pytest

from evals.exact import exact_checks
from evals.golden import check_golden, load_rows
from evals.judge import agreement, judge
from evals.semantic import best_threshold, semantic_similarity

GIFT_CARD = {"id": "G-005", "question": "Can I return a gift card?", "expected_intent": "return_policy",
             "must_include": ["gift cards"], "must_not_include": []}
OFF_TOPIC_REPLY = {"intent": "return_policy", "reply": "Discount codes cannot be applied to gift cards."}


def test_golden_set_is_backed_by_its_sources():
    assert check_golden(load_rows()) == []


def test_an_unsupported_fact_is_reported():
    row = {**load_rows()[0], "must_include": ["90 days"]}            # not in returns.md
    assert check_golden([row]) == ["G-001: '90 days' is not in returns.md"]


def test_exact_check_gives_a_false_pass_on_a_weak_fact():
    assert exact_checks(GIFT_CARD, OFF_TOPIC_REPLY) == []            # passes, but doesn't answer
    stronger = {**GIFT_CARD, "must_include": ["cannot be returned"]}
    assert exact_checks(stronger, OFF_TOPIC_REPLY) == ["missing 'cannot be returned'"]


def test_paraphrase_scores_higher_than_an_unrelated_reply():
    reference = "You can return items within 30 days of delivery."
    close = semantic_similarity(reference, "Items can be returned within 30 days of delivery.")
    far = semantic_similarity(reference, "Express shipping costs $15.")
    assert close > far


def test_threshold_is_chosen_from_labelled_scores():
    assert best_threshold(good=[0.9, 0.8, 0.7], bad=[0.3, 0.75]) == (0.7, 1)


def test_judge_needs_all_three_checks_to_pass():
    fake = lambda prompt, system=None, temperature=0.0: json.dumps(   # noqa: E731
        {"correct": True, "faithful": False, "relevant": True, "reason": "claims 90 days"})
    assert judge("q", "reply", "reference", "passage", llm=fake)["pass"] is False


def test_judge_rejects_a_malformed_verdict():
    fake = lambda prompt, system=None, temperature=0.0: json.dumps({"correct": "yes"})   # noqa: E731
    with pytest.raises(ValueError):
        judge("q", "reply", "reference", "passage", llm=fake)


def test_agreement_counts_false_passes_and_false_fails():
    assert agreement(human=[True, True, False, False], judged=[True, False, True, False]) == \
        {"agreement": 0.5, "false_pass": 1, "false_fail": 1}
