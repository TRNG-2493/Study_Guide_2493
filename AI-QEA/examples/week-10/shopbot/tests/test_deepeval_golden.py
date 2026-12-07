"""Golden rows scored by DeepEval GEval, with ShopBot and the judge both on call_llm.

Needs a real model, so it is skipped unless SHOPBOT_REAL_MODEL=1:

    SHOPBOT_REAL_MODEL=1 deepeval test run examples/week-10/shopbot/tests/test_deepeval_golden.py

Calibrate the judge against human labels first (calibrate_judge.py, Week 10 Day 2).
"""

import os

import pytest
from deepeval import assert_test
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams

import shopbot
from deepeval_judge import CallLLMJudge
from run_golden import load_rows

pytestmark = pytest.mark.skipif(not os.environ.get("SHOPBOT_REAL_MODEL"),
                                reason="needs a real model (set SHOPBOT_REAL_MODEL=1)")

ROWS = [r for r in load_rows() if r["category"] in ("typical", "edge")]


@pytest.mark.parametrize("row", ROWS, ids=[r["id"] for r in ROWS])
def test_golden_answer_is_correct(row):
    reply = shopbot.ask(row["question"])["reply"]
    correctness = GEval(
        name="Correctness",
        criteria="Does the actual output state the same facts as the expected output, "
                 "without adding facts that contradict it?",
        evaluation_params=[SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT],
        model=CallLLMJudge(), threshold=0.7, async_mode=False)
    assert_test(LLMTestCase(input=row["question"], actual_output=reply,
                            expected_output=row["expected_answer"]), [correctness])
