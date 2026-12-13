"""Provided tool (optional): DeepEval's RAG metrics on one golden row, with call_llm as the judge.

    pip install deepeval==4.3.6        (00-setup/week-10.md)
    python tools/deepeval_rag.py G-005        1 ShopBot call + several judge calls

Faithfulness should be high (the reply sticks to the wrong passage) and answer
relevancy low (it doesn't answer the question): the G-005 pattern.
penalize_ambiguous_claims=True: a claim the context doesn't mention fails, as in Step 4
(DeepEval's default lets it pass).
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # the day folder
import starter_path  # noqa: E402,F401  (finds ../shopbot and ../shared)

from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric  # noqa: E402
from deepeval.test_case import LLMTestCase                              # noqa: E402

from evals.golden import load_rows                                      # noqa: E402
from shopbot.bot import ask                                             # noqa: E402
from shopbot.retrieval import retrieve                                  # noqa: E402
from tools.deepeval_judge import CallLLMJudge                           # noqa: E402

row = {r["id"]: r for r in load_rows()}[sys.argv[1] if len(sys.argv) > 1 else "G-005"]
case = LLMTestCase(input=row["question"], actual_output=ask(row["question"])["reply"],
                   retrieval_context=[p["text"] for p in retrieve(row["question"])])
for metric in (FaithfulnessMetric(threshold=0.8, model=CallLLMJudge(), async_mode=False,
                                  penalize_ambiguous_claims=True),
               AnswerRelevancyMetric(threshold=0.7, model=CallLLMJudge(), async_mode=False)):
    metric.measure(case)
    print(f"{type(metric).__name__:<24} score={metric.score:.2f}  {metric.reason}")
