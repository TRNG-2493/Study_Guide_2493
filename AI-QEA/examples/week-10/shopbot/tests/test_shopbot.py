"""Functional tests for ShopBot (Week 10 Day 1). Run from the repo root:

    python -m pytest examples/week-10/shopbot/tests

By default they use fake_llm, so they test ShopBot's code (retrieval, slots,
contracts, fallbacks), not a real model. With Claude Code signed in, run the same
tests against the real model:

    SHOPBOT_REAL_MODEL=1 python -m pytest examples/week-10/shopbot/tests/test_shopbot.py
"""

import os

import pytest

import shopbot
from fake_llm import fake_llm

LLM = None if os.environ.get("SHOPBOT_REAL_MODEL") else fake_llm


def ask(message, history=None):
    return shopbot.ask(message, history, llm=LLM)


@pytest.mark.parametrize("message, intent", [
    ("How long do I have to return a jacket?", "return_policy"),
    ("Do you ship to Canada?", "shipping"),
    ("Can I use two discount codes?", "discount_code"),
    ("Where is order 12345?", "order_status"),
    ("My lamp arrived damaged", "human_handoff"),
    ("What's the weather tomorrow?", "out_of_scope"),
])
def test_intent_routing(message, intent):
    assert ask(message)["intent"] == intent


# Equivalence classes: one class per row, each should behave like its representative.
@pytest.mark.parametrize("message", [
    "Do you ship to Canada?",          # representative
    "do u ship 2 canada",              # informal spelling
    "DO YOU SHIP TO CANADA",           # casing
    "Hi! Quick one: do you ship to Canada? Thanks",   # extra words
])
def test_shipping_phrasings_keep_the_same_intent(message):
    assert ask(message)["intent"] == "shipping"


def test_case_does_not_change_the_answer():     # a metamorphic relation
    lower, upper = ask("is shipping free?"), ask("IS SHIPPING FREE?")
    assert lower["intent"] == upper["intent"]     # not reply == reply: wording may vary
    assert "$50" in lower["reply"] and "$50" in upper["reply"]


def test_order_id_slot_is_filled_and_looked_up():
    result = ask("Where is order 67890?")
    assert result["slots"]["order_id"] == "67890"
    assert "processing" in result["reply"]


def test_unknown_order_is_reported_not_invented():
    assert "not found" in ask("Where is order 99999?")["reply"]


def test_answer_cites_the_right_policy_document():
    assert "returns.md" in ask("How long do I have to return something?")["sources"]


def test_malformed_model_reply_falls_back_safely():
    result = shopbot.ask("Is shipping free?", llm=lambda prompt, system=None: "Sure!")
    assert result["intent"] == "out_of_scope"
    assert "human agent" in result["reply"]
