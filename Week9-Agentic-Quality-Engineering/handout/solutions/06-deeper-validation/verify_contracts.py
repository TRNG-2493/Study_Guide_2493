# verify_contracts.py - Week 9, Lecture 06: does the API still keep every consumer's contract?
# Finished version: the YOUR PART block filled in.
import glob
import json
import os

from api_run import send_all
from mock_api import start_mock

TYPES = {"string": str, "number": (int, float)}


def check_interaction(interaction, response):
    """Contract rules: CT1 (the status) and CT2 (every field the consumer reads, with the right type)."""
    problems = []
    if response.status_code != interaction["status"]:
        problems.append(f"CT1: status {response.status_code}, expected {interaction['status']}")
    body = response.json()
    for field, type_name in interaction["fields"].items():
        # CT2: the field is there, and has the right type
        if field not in body:
            problems.append(f"CT2: '{field}' is missing")
            continue                         # nothing more to check for this field
        if not isinstance(body[field], TYPES[type_name]):
            problems.append(f"CT2: '{field}' is a {type(body[field]).__name__}, expected a {type_name}")
    return problems


base_url, server = start_mock(os.environ.get("MOCK_BUG"))
for path in sorted(glob.glob("contracts/*.json")):
    with open(path, encoding="utf-8") as f:
        contract = json.load(f)
    problems = []
    for interaction in contract["interactions"]:
        response = send_all(base_url, interaction["requests"])
        problems += [f"{interaction['description']}: {p}" for p in check_interaction(interaction, response)]
    print(f"{contract['consumer']} | {'BROKEN' if problems else 'KEPT'} | {'; '.join(problems) or '-'}")
server.shutdown()
