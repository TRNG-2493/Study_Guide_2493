# consolidate.py - Week 9, Lecture 08: every job's results in one place, and one verdict
# Finished version: the YOUR PART block filled in.
import json
import os
import sys
import xml.etree.ElementTree as ET

from ai import write_file


def junit_facts(path):
    """Count the tests in a JUnit report and list the ones that failed."""
    if not os.path.exists(path):
        return {"tests": 0, "failed": 0, "failed_tests": []}
    cases = list(ET.parse(path).getroot().iter("testcase"))
    failed = [case.get("name") for case in cases
              if case.find("failure") is not None or case.find("error") is not None]
    return {"tests": len(cases), "failed": len(failed), "failed_tests": failed}


def quality_gate(results):
    """The rules for GO: QG1 (no story needs fixing), QG2 (tests ran), QG3 (no test failed)."""
    reasons = []
    bad = [sid for sid, state in results["story_states"].items() if state in ["FAILED", "ERROR", "WAITING"]]
    if bad:
        reasons.append("QG1: stories need attention: " + ", ".join(bad))
    # QG2: every test job left results; QG3: no test failed
    for kind in ["ui", "api"]:
        if results[kind]["tests"] == 0:
            reasons.append(f"QG2: no {kind} test results")
        elif results[kind]["failed"] > 0:
            reasons.append(f"QG3: {kind} tests failed: " + ", ".join(results[kind]["failed_tests"]))
    return reasons


chain = {}
if os.path.exists("reports/chain.json"):
    with open("reports/chain.json", encoding="utf-8") as f:
        chain = json.load(f)

states = {sid: r["state"] for sid, r in chain.items()}
results = {"stories_checked": len(states),
           "stories_done": list(states.values()).count("DONE"),
           "story_states": states,
           "ui": junit_facts("reports/ui.xml"),
           "api": junit_facts("reports/api.xml")}
reasons = quality_gate(results)
results["verdict"] = "NO-GO" if reasons else "GO"
results["reasons"] = reasons
write_file("reports/summary.json", json.dumps(results, indent=2))

print(f"Verdict: {results['verdict']}")
print(f"Stories: {results['stories_checked']} checked, {results['stories_done']} DONE")
print(f"UI tests: {results['ui']['tests']} run, {results['ui']['failed']} failed")
print(f"API tests: {results['api']['tests']} run, {results['api']['failed']} failed")
for reason in reasons:
    print(" -", reason)
sys.exit(1 if reasons else 0)
