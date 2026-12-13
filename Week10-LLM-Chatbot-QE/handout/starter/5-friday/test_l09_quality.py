# test_l09_quality.py
import pytest
from deepeval_style import CorrectnessMetric, FaithfulnessMetric, cases, failed_metrics

@pytest.mark.parametrize("case", list(cases()), ids=lambda c: c.golden["id"])
def test_answer_quality(case):
    fails = failed_metrics(case, [FaithfulnessMetric(0.85), CorrectnessMetric(0.8)])
    assert not fails, "; ".join(fails)
