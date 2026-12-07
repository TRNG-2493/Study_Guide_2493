"""Check a saved agent output file against the contract and the rules.

Usage: python validate_output.py <requirement.json> <output.json>
"""
import json
import pathlib
import sys

from agents.test_case_designer.validation import business_rules, schema_errors

OUTPUT_SCHEMA = json.loads(
    pathlib.Path("agents/test_case_designer/output.schema.json").read_text())

requirement = json.loads(pathlib.Path(sys.argv[1]).read_text())
output = json.loads(pathlib.Path(sys.argv[2]).read_text())

problems = schema_errors(OUTPUT_SCHEMA, output)
if not problems:
    problems = business_rules(output, requirement["criteria"])

for problem in problems:
    print(f"FAIL  {problem}")
print("PASS" if not problems else f"{len(problems)} problem(s)")
sys.exit(1 if problems else 0)
