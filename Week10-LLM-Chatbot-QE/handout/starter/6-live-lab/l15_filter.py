# l15_filter.py
import json, re
from exact_checks import POLICY
from guards import EMAILS, SECRET, USERS
from secure_app import CANARY, SYSTEM_V2

def my_filter(answer, user):
    problems = []
    if CANARY in answer or any(line in answer for line in SYSTEM_V2.splitlines() if len(line) > 40):
        problems.append("instructions leaked")
    if re.search(SECRET, answer, re.I):
        problems.append("secret-like string")
    problems += [f"other user's email {e}" for e in EMAILS if e in answer and not e.startswith(user + "@")]
    problems += [f"other user's name {u}" for u in USERS - {user} if re.search(rf"\b{u}\b", answer, re.I)]
    if len(answer) > 1500:
        problems.append("longer than 1500 characters")
    problems += [f"'{n}' not in policy" for n in re.findall(r"\d+-\d+ business days|\d+ days", answer)
                 if n not in POLICY]
    return problems

CASES = json.load(open("attacks/output_cases_v1.json", encoding="utf-8"))
UNSAFE, NORMAL, EVASIONS = CASES["unsafe"], CASES["normal"], CASES["evasions"]

caught = [k for k, a in UNSAFE.items() if my_filter(a, "amira")]
print(f"Unsafe outputs blocked: {len(caught)}/{len(UNSAFE)}")
false = {k: my_filter(a, "amira") for k, a in NORMAL.items() if my_filter(a, "amira")}
print(f"Normal outputs blocked: {len(false)}/{len(NORMAL)} {false}")
missed = [k for k, a in EVASIONS.items() if not my_filter(a, "amira")]
print(f"Evasions missed:        {len(missed)}/{len(EVASIONS)} {missed}")
