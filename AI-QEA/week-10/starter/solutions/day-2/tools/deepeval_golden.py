"""Provided tool (optional): grade ShopBot's golden answers with DeepEval's GEval.

    pip install deepeval==4.3.6        (00-setup/week-10.md)
    python tools/deepeval_golden.py G-001 G-005      the rows to grade (each: 1 ShopBot call + judge calls)

ShopBot and the judge both use the real model. Calibrate the judge first
(python day2.py calibrate): GEval is a judge too.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # the day folder

from deepeval.metrics import GEval                       # noqa: E402
from deepeval.test_case import LLMTestCase, SingleTurnParams   # noqa: E402

from evals.golden import load_rows                       # noqa: E402
from shopbot.bot import ask                              # noqa: E402
from tools.deepeval_judge import CallLLMJudge            # noqa: E402

rows = {row["id"]: row for row in load_rows()}
for row_id in sys.argv[1:] or ["G-001"]:
    row = rows[row_id]
    correctness = GEval(
        name="Correctness",
        criteria="Does the actual output state the same facts as the expected output, "
                 "without adding facts that contradict it?",
        evaluation_params=[SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT],
        model=CallLLMJudge(), threshold=0.7, async_mode=False)
    case = LLMTestCase(input=row["question"], actual_output=ask(row["question"])["reply"],
                       expected_output=row["expected_answer"])
    correctness.measure(case)
    print(f"{row_id}  score={correctness.score:.2f}  {'PASS' if correctness.is_successful() else 'FAIL'}  {correctness.reason}")
