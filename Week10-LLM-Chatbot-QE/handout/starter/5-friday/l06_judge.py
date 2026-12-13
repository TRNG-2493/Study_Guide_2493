# l06_judge.py
import json
from judge import JUDGE_PROMPT, check_verdict
from llm_app import read_policy
from real_model import ask_judge

golden = {g["id"]: g for g in map(json.loads, open("golden/golden_v1.jsonl", encoding="utf-8"))}
replies = json.load(open("replies/v1.json", encoding="utf-8"))

def prompt_for(gid):
    g = golden[gid]
    return JUDGE_PROMPT.format(policy=read_policy(), question=g["question"], reference=g["reference"],
                               answer=json.loads(replies[g["question"]])["answer"])

print("Judge prompt for G-07 ends with:", prompt_for("G-07").splitlines()[-1])

saved = json.load(open("replies/judge_v1.json", encoding="utf-8"))
verdicts = {gid: check_verdict(text) for gid, text in saved.items()}
print("Invalid verdicts:", [gid for gid, v in verdicts.items() if v is None])

human = json.load(open("golden/human_labels.json", encoding="utf-8"))

def calibrate(name, verdicts):
    pairs = [(verdicts[gid]["pass"], human[gid]) for gid in human if verdicts[gid]]
    n = len(pairs)
    if n == 0:
        print(f"{name}: no valid verdicts yet")
        return
    agree = sum(j == h for j, h in pairs)
    p_judge = sum(j for j, _ in pairs) / n
    p_human = sum(h for _, h in pairs) / n
    chance = p_judge * p_human + (1 - p_judge) * (1 - p_human)
    kappa = (agree / n - chance) / (1 - chance)
    print(f"{name}: agreement {agree}/{n} = {agree / n:.2f}, chance {chance:.2f}, kappa {kappa:.2f}")
    print("  disagreements:", [gid for gid in human if verdicts[gid] and verdicts[gid]["pass"] != human[gid]])

calibrate("Saved judge", verdicts)

real_verdicts = {}
for gid in human:
    text = ask_judge(prompt_for(gid), gid)
    real_verdicts[gid] = check_verdict(text) if text else None
calibrate("Real judge", real_verdicts)
