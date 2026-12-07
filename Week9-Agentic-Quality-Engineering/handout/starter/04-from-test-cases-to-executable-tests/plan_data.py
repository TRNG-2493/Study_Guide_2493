# plan_data.py - Week 9, Lecture 04: exact test data for every test case, checked by our own rule
# Ready-made, except the YOUR PART block (Topic 1).
import json

from agents import DATA_PLANNER, save
from ai import read_json
from retry import ask_json


def expected_total(subtotal, codes):
    """US-205's rule, written by us, not by the AI: SAVE10 takes 10% off $50.00 or more."""
    cents = round(float(subtotal) * 100)
    # ---- YOUR PART (Topic 1): the discount rule, in cents ----
    # If SAVE10 is the FIRST code typed and the subtotal is $50.00 (5000 cents) or more,
    # take 10% off (and round to whole cents).
    # ------------------------------------------------------------
    return f"{cents / 100:.2f}"


def check_data(test_cases, rows):
    """Gate for the data planner: D1 (one row per test case) and D4 (the right total)."""
    problems = []
    ids = [row.get("tc_id") for row in rows]
    for tc in test_cases:
        if ids.count(tc["id"]) != 1:
            problems.append(f"D1: {tc['id']} has {ids.count(tc['id'])} data rows")
    for row in rows:
        oracle = expected_total(row["subtotal"], row["codes"])
        if row.get("expected_total") != oracle:
            problems.append(f"D4: {row['tc_id']} expects ${row.get('expected_total')}, the rule gives ${oracle}")
    return problems


with open("designs/US-205-v2.json", encoding="utf-8") as f:
    design = json.load(f)

reply = ask_json("data_planner", DATA_PLANNER, json.dumps(design["test_cases"], indent=2), "US-205-v2")
if reply is None:
    print("US-205 | WAITING | paste prompts/data_planner/US-205-v2.txt into Claude")
else:
    rows = read_json(reply)["data"]
    problems = check_data(design["test_cases"], rows)
    if problems:
        print("US-205 | FAILED | data: " + "; ".join(problems))
    else:
        save("US-205", "2-data-v2", rows)
        for row in rows:
            print(f"{row['tc_id']} | ${row['subtotal']} | {' then '.join(row['codes'])} | expects ${row['expected_total']}")
