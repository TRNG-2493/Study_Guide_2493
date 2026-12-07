# make_tests.py - Week 9, Lecture 04: one Playwright test per test case, in one test file
# Ready-made, except the YOUR PART blocks (Topics 2 and 3).
import json

from agents import LOCATORS, SCRIPT_WRITER, python_code
from ai import write_file
from retry import ask


def check_script(tc_id, code):
    """Gate for the script writer: rules PW1, PW2, PW3, PW4 and PW5 from script_writer.md."""
    problems = []
    if "def test_" + tc_id.lower().replace("-", "_") not in code:
        problems.append("PW1: the function name doesn't match the test case id")
    if "page.goto(shop_url" not in code:
        problems.append("PW2: it doesn't open the shop page first")
    if "expect(" not in code:
        problems.append("PW4: it has no expect(...) assertion")
    # ---- YOUR PART (Topic 2): rules PW3 and PW5 ----
    # PW3: no CSS/XPath locators (page.locator) - only the locator map
    # PW5: no fixed waits (time.sleep or wait_for_timeout)
    # ---------------------------------------------------
    return problems


with open("designs/US-205-v2.json", encoding="utf-8") as f:
    design = json.load(f)
with open("runs/US-205/2-data-v2.json", encoding="utf-8") as f:
    data = {row["tc_id"]: row for row in json.load(f)}

parts = ["# tests/test_us_205.py - made by make_tests.py from the US-205 v2 design. Don't edit by hand.\n"
         "from playwright.sync_api import Page, expect\n"]
for tc in design["test_cases"]:
    request = {"test_case": tc, "data": data[tc["id"]], "locators": LOCATORS}
    reply = ask("script_writer", SCRIPT_WRITER, json.dumps(request, indent=2), tc["id"])
    if reply is None:
        print(f"{tc['id']} | WAITING | paste prompts/script_writer/{tc['id']}.txt into Claude")
        continue
    code = python_code(reply)
    problems = check_script(tc["id"], code)
    if problems:
        print(f"{tc['id']} | FAILED | " + "; ".join(problems))
        continue
    # ---- YOUR PART (Topic 3): put a traceability comment above the function ----
    # e.g.  # TC-205-04 checks AC4: A second coupon is rejected
    parts.append(f"\n\n{code}\n")
    # --------------------------------------------------------------------------------
    print(f"{tc['id']} | OK | checks {', '.join(tc['ac_ids'])}")

write_file("tests/test_us_205.py", "".join(parts))
print("Saved tests/test_us_205.py")
