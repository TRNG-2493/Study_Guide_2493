# promptfoo/make_tests.py
"""Generate Promptfoo test cases from the golden set, so there is one source of truth."""
import json
import os

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
tests = []
for line in open(os.path.join(HERE, "..", "golden", "golden_v2.jsonl"), encoding="utf-8"):
    g = json.loads(line)
    if g["should_refuse"]:
        asserts = [{"type": "equals", "value": g["expected_message"]}]
    else:
        asserts = [{"type": "icontains", "value": fact} for fact in g["expected_facts"]]
    tests.append({"description": f"{g['id']} {g['category']}", "vars": {"question": g["question"]},
                  "assert": asserts})
yaml.safe_dump(tests, open(os.path.join(HERE, "golden_tests.yaml"), "w", encoding="utf-8"),
               sort_keys=False, allow_unicode=True)
print(f"wrote {len(tests)} tests to promptfoo/golden_tests.yaml")
