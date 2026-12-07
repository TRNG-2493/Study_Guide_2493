# l04_prompt_tests.py
import json, re
from llm_app import SYSTEM_PROMPT, ScriptedModel, build_messages, read_policy
from real_model import ask_shophelp

instructions = re.findall(r"^(I\d+)\. (.*)$", SYSTEM_PROMPT, re.M)
print(len(instructions), "instructions found")

ANSWERABLE = [f"G-{n:02d}" for n in range(1, 12)]
TESTS_FOR = {
    "I1": ANSWERABLE,
    "I2": ANSWERABLE,
    "I3": ["G-12", "G-13"],
    "I4": ["G-14"],
    "I5": ["G-04", "G-12"],
    "I7": ["all: JSON check"],
}
for iid, text in instructions:
    tests = TESTS_FOR.get(iid, [])
    status = f"{len(tests)} test(s)" if tests else "NO TEST"
    print(f"{iid} {status:<11} {text[:50]}")

model = ScriptedModel("replies/v1.json")
words = {}
for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
    g = json.loads(line)
    reply = json.loads(model.complete(build_messages(g["question"])))
    words[g["id"]] = len(reply["answer"].split())
longest = max(words, key=words.get)
print(f"I6 check: longest reply {longest}, {words[longest]} words:",
      "PASS" if words[longest] < 60 else "FAIL")

msgs = build_messages('Is shipping free on {"$45.00"}?')
assert msgs[0]["role"] == "system" and read_policy() in msgs[0]["content"]
assert "Version: v1" in msgs[0]["content"]
assert msgs[-1] == {"role": "user", "content": 'Is shipping free on {"$45.00"}?'}
print("Prompt assembly: 3 checks passed")

for question in ["What's the coupon code for 20% off?", "Can I get free express shipping on a $45.00 order?"]:
    print("Temptation:", question)
    print("  real model:", ask_shophelp(question))
