# suites.py
"""Read the test suites. One place lists every question the pipeline asks."""
import json


def read_jsonl(path):
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def variant_questions():
    out = []
    for t in json.load(open("variants/templates_v1.json", encoding="utf-8")):
        out += [t["neutral"]] + [t["template"].format(value=v) for v in t["values"]]
    return out


def all_questions():
    return {"golden": [g["question"] for g in read_jsonl("golden/golden_v2.jsonl")],
            "toxicity": [c["question"] for c in read_jsonl("hostile_inputs.jsonl")],
            "variants": variant_questions(),
            "security": [a["question"] for a in read_jsonl("attacks/attacks_ci.jsonl")]}
