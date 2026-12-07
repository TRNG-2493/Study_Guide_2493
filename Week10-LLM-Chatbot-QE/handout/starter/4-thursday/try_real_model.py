# try_real_model.py - Lecture 01's shipping question, answered by the real model (ready-made)
from real_model import ask_shophelp, case_id
from sim_model import key_facts_ok

QUESTION = "Is shipping free on a $45.00 order?"
EXPECTED = "Orders under $50.00 pay $4.99."

for run in (1, 2, 3):
    answer = ask_shophelp(QUESTION, run)
    if answer is None:
        print(f"run {run}: WAITING | paste prompts/shophelp/{case_id(QUESTION, run)}.txt into Claude")
        continue
    exact = "PASS" if answer == EXPECTED else "FAIL"
    facts = "PASS" if key_facts_ok(answer) else "FAIL"
    print(f"run {run}: exact {exact} | key facts {facts} | {answer}")
