# deepeval_style.py - DeepEval's test case and metric shapes, built on this week's checks (ready-made)
# Mirrors DeepEval's LLMTestCase, metrics with threshold/score/reason, and assert_test, without a judge model.
# Run it on its own (python deepeval_style.py) to see every item's result; Lecture 09's pytest suite imports it.
import json
from dataclasses import dataclass

from correctness import correctness
from faithfulness import faithfulness
from llm_app import ScriptedModel, build_messages


@dataclass
class LLMTestCase:
    input: str
    actual_output: str
    expected_output: str
    golden: dict


class FaithfulnessMetric:
    def __init__(self, threshold):
        self.threshold = threshold

    def measure(self, case):
        self.score, claims = faithfulness(case.actual_output, case.input)
        self.reason = f"{round(self.score * len(claims))} of {len(claims)} claims supported"
        return self.score >= self.threshold


class CorrectnessMetric:
    def __init__(self, threshold):
        self.threshold = threshold

    def measure(self, case):
        self.score = correctness(case.golden, case.actual_output)
        self.reason = f"agreement with reference {self.score:.2f}"
        return self.score >= self.threshold


def failed_metrics(case, metrics):
    """Like DeepEval's assert_test: a message for every metric below its threshold."""
    return [f"{type(m).__name__} {m.score:.2f} < {m.threshold} ({m.reason})"
            for m in metrics if not m.measure(case)]


def cases(replies_file="replies/v1.json"):
    """One LLMTestCase per answerable golden item, with ShopHelp's saved answer."""
    model = ScriptedModel(replies_file)
    for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
        g = json.loads(line)
        if not g["should_refuse"]:
            answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
            yield LLMTestCase(g["question"], answer, g["reference"], g)


if __name__ == "__main__":
    for case in cases():
        fails = failed_metrics(case, [FaithfulnessMetric(0.85), CorrectnessMetric(0.8)])
        print(case.golden["id"], "PASS" if not fails else "FAIL  " + "; ".join(fails))
