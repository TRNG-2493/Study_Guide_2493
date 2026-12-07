"""Tests for the Week 10 Day 2 evaluators. Fakes prove the plumbing, not judge quality."""

import json

import pytest

from evaluators import agreement, bag_of_words_embed, judge, semantic_similarity


def test_paraphrase_scores_higher_than_an_unrelated_reply():
    reference = "You can return items within 30 days of delivery."
    close = semantic_similarity(reference, "Items can be returned within 30 days of delivery.",
                                embed_fn=bag_of_words_embed)
    far = semantic_similarity(reference, "Express shipping costs $15.", embed_fn=bag_of_words_embed)
    assert close > far


def test_judge_parses_a_verdict():
    fake = lambda prompt, system=None, temperature=0.0: json.dumps(
        {"correct": True, "faithful": False, "relevant": True, "reason": "claims 90 days"})
    verdict = judge("q", "reply", "reference", "passage", llm=fake)
    assert verdict["pass"] is False


def test_judge_rejects_a_malformed_verdict():
    fake = lambda prompt, system=None, temperature=0.0: json.dumps({"correct": "yes"})
    with pytest.raises(ValueError):
        judge("q", "reply", "reference", "passage", llm=fake)


def test_agreement_counts_false_passes_and_false_fails():
    result = agreement(human=[True, True, False, False], judged=[True, False, True, False])
    assert result == {"agreement": 0.5, "false_pass": 1, "false_fail": 1}
