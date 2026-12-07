"""Turn golden.jsonl rows into Promptfoo test cases (deterministic assertions)."""

import json
import pathlib

GOLDEN = pathlib.Path(__file__).parent / "golden.jsonl"


def create_tests():
    tests = []
    for line in GOLDEN.read_text().splitlines():
        row = json.loads(line)
        asserts = [{"type": "icontains", "value": fact} for fact in row["must_include"]]
        asserts += [{"type": "not-icontains", "value": text} for text in row["must_not_include"]]
        tests.append({"description": f"{row['id']} [{row['category']}]",
                      "vars": {"question": row["question"]},
                      "assert": asserts})
    return tests
