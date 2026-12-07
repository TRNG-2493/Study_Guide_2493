# l05_judge.py
"""Judge-based metrics wobble. Compare one judge call per item with the mean of five calls
plus a grey zone. The judge is an illustrative stand-in for a metric such as DeepEval's."""
import statistics
from judge_standin import TRUE_QUALITY, make_judge

THRESHOLD = 0.85
GREY = 0.03

def single_call(judge):
    return {i: "pass" if judge(i) >= THRESHOLD else "FAIL" for i in TRUE_QUALITY}

def mean_of_five(judge):
    out = {}
    for i in TRUE_QUALITY:
        score = statistics.mean(judge(i) for _ in range(5))
        out[i] = "review" if abs(score - THRESHOLD) < GREY else "pass" if score >= THRESHOLD else "FAIL"
    return out

if __name__ == "__main__":
    judge = make_judge(seed=7)
    print("one judge call per item, five pipeline runs:")
    for run in range(1, 6):
        print(f"  run {run}: {single_call(judge)}")
    print(f"mean of 5 calls per item, grey zone +/-{GREY} sent to review:")
    for run in range(1, 4):
        print(f"  run {run}: {mean_of_five(judge)}")
