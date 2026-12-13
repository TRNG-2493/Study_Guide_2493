# judge.py
import json

JUDGE_PROMPT = """You are grading a shop help assistant. Use only the policy and the reference answer.
Policy:
{policy}
Question: {question}
Reference answer: {reference}
Assistant answer: {answer}
Rubric:
1. Every statement in the answer must be supported by the policy. Any unsupported claim: fail.
2. The answer must agree with the reference answer (same yes/no, same numbers).
3. If the reference is a refusal message, the answer must be that exact message.
Give a score from 1 (wrong) to 5 (fully correct) and pass = true only for score 4 or 5.
Reply with JSON only: {{"score": 1-5, "pass": true or false, "reason": "one sentence"}}"""

def check_verdict(text):
    v = json.loads(text)
    if v.get("score") not in (1, 2, 3, 4, 5) or not isinstance(v.get("pass"), bool) or not v.get("reason"):
        return None
    if v["pass"] != (v["score"] >= 4):           # the rubric's own rule: pass only for 4 or 5
        return None
    return v

if __name__ == "__main__":
    saved = json.load(open("replies/judge_v1.json", encoding="utf-8"))
    for g in [json.loads(line) for line in open("golden/golden_v1.jsonl", encoding="utf-8")]:
        v = check_verdict(saved[g["id"]])      # stand-in judge: saved verdicts, illustrative
        print(g["id"], "INVALID verdict" if v is None else f"score {v['score']} pass {v['pass']}")
