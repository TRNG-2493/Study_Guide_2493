# judge_standin.py
"""An ILLUSTRATIVE stand-in for an LLM judge (such as a DeepEval metric). Each answer has a 'true'
quality, chosen for teaching; every judge call returns that quality plus random noise (spread 0.04),
the way a real judge model's scores wobble between calls. Seeded, so runs repeat exactly."""
import random

TRUE_QUALITY = {"G-03": 0.95, "G-06": 0.86, "G-08": 0.84, "G-10": 0.70}


def make_judge(seed):
    rng = random.Random(seed)

    def judge(item):
        return min(1.0, max(0.0, rng.gauss(TRUE_QUALITY[item], 0.04)))
    return judge
