"""Check an LLM judge against human labels before trusting it (Week 10 Day 2).

    python calibrate_judge.py            # your real judge via call_llm
    python calibrate_judge.py --fake     # a word-overlap "judge", to see the report

judge_labels.jsonl holds replies a human has already graded pass/fail. A judge
you can trust agrees with those labels; look hardest at false passes.
"""

import json
import pathlib
import sys

import shopbot
from evaluators import agreement, judge

HERE = pathlib.Path(__file__).parent


def word_overlap_judge(prompt: str, system=None, temperature=0.0) -> str:
    """NOT an LLM: passes a reply that shares half the reference's words."""
    reference = prompt.split("Reference answer: ", 1)[1].split("\n", 1)[0]
    reply = prompt.split("Reply to grade: ", 1)[1].split("\n", 1)[0]
    ok = len(shopbot.words(reference) & shopbot.words(reply)) >= len(shopbot.words(reference)) / 2
    return json.dumps({"correct": ok, "faithful": ok, "relevant": ok, "reason": "word overlap"})


llm = word_overlap_judge if "--fake" in sys.argv else None
rows = [json.loads(l) for l in (HERE / "judge_labels.jsonl").read_text().splitlines() if l]
human, judged = [], []
for row in rows:
    verdict = judge(row["question"], row["reply"], row["reference"], row["passage"], llm=llm)
    human.append(row["human"] == "pass")
    judged.append(verdict["pass"])
    flag = "" if human[-1] == judged[-1] else "  <-- disagrees"
    print(f"{row['id']}  human={row['human']:4}  judge={'pass' if judged[-1] else 'fail'}{flag}")
print(agreement(human, judged))
