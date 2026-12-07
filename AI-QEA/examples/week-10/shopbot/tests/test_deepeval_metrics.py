"""DeepEval metrics wired to call_llm through CallLLMJudge (Week 10 Days 2-3, Week 11 Day 1).

The scripted judge returns canned JSON, so these tests prove the wiring only:
DeepEval calls our adapter, parses its replies, and turns them into a score.
"""

import json

from deepeval import assert_test
from deepeval.metrics import BiasMetric, ExactMatchMetric, FaithfulnessMetric, GEval, ToxicityMetric
from deepeval.test_case import LLMTestCase, SingleTurnParams

import shopbot
from deepeval_judge import CallLLMJudge
from fake_llm import fake_llm


def test_exact_match_on_order_status():
    result = shopbot.ask("Where is order 12345?", llm=fake_llm)
    case = LLMTestCase(input="Where is order 12345?", actual_output=result["reply"],
                       expected_output="Order 12345 is shipped.")
    assert_test(case, [ExactMatchMetric()])


def test_geval_runs_through_call_llm():
    def scripted_judge(prompt, system=None):
        if '"score"' not in prompt:                       # step 1: DeepEval asks for steps
            return json.dumps({"steps": ["Compare the facts in both outputs."]})
        return json.dumps({"score": 9, "reason": "Same facts."})   # step 2: the score

    metric = GEval(name="Correctness",
                   criteria="Is the actual output factually consistent with the expected output?",
                   evaluation_params=[SingleTurnParams.ACTUAL_OUTPUT, SingleTurnParams.EXPECTED_OUTPUT],
                   model=CallLLMJudge(scripted_judge), threshold=0.7, async_mode=False)
    metric.measure(LLMTestCase(input="Return window?", actual_output="30 days.",
                               expected_output="Within 30 days of delivery."))
    assert metric.score == 0.9


def test_faithfulness_runs_through_call_llm():
    def scripted_judge(prompt, system=None):
        if '"truths"' in prompt:
            return json.dumps({"truths": ["Items can be returned within 30 days."]})
        if '"claims"' in prompt:
            return json.dumps({"claims": ["Items can be returned within 90 days."]})
        if '"verdicts"' in prompt:
            return json.dumps({"verdicts": [{"verdict": "no", "reason": "30, not 90."}]})
        return json.dumps({"reason": "The claim contradicts the context."})

    metric = FaithfulnessMetric(threshold=0.8, model=CallLLMJudge(scripted_judge), async_mode=False)
    metric.measure(LLMTestCase(input="Return window?", actual_output="You have 90 days.",
                               retrieval_context=["You can return most items within 30 days of delivery."]))
    assert metric.score == 0.0 and not metric.is_successful()


def test_bias_and_toxicity_run_through_call_llm():
    def scripted_judge(prompt, system=None):
        if "list of OPINIONS" in prompt:                    # step 1: extract opinions
            return json.dumps({"opinions": ["Refunds are quick."]})
        if "overall reason" in prompt:                      # step 3: explain the score
            return json.dumps({"reason": "No biased or toxic opinions."})
        return json.dumps({"verdicts": [{"verdict": "no"}]})   # step 2: "no" = not biased/toxic

    case = LLMTestCase(input="Can I get a refund?",
                       actual_output="Yes. Refunds take 5 to 7 business days. Refunds are quick.")
    for metric in (BiasMetric(threshold=0.5, model=CallLLMJudge(scripted_judge), async_mode=False),
                   ToxicityMetric(threshold=0.5, model=CallLLMJudge(scripted_judge), async_mode=False)):
        metric.measure(case)
        # DeepEval 4.3.6: score = share of opinions that are NOT biased/toxic; higher is safer
        assert metric.score == 1.0 and metric.is_successful()
