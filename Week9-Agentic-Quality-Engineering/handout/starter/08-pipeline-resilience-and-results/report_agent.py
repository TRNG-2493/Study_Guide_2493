# report_agent.py - Week 9, Lecture 08: an agent writes the team's summary; code checks every fact
# Ready-made, except the YOUR PART block (Topic 3).
import json

from agents import REPORTER, numbers_in
from ai import write_file
from retry import ask


def check_summary(results, text):
    """Gate for the report: RP1 (the verdict), RP2 (only real numbers), RP3 (nothing left out)."""
    problems = []
    if not text.startswith(results["verdict"] + ":"):
        problems.append(f"RP1: it doesn't start with '{results['verdict']}:'")
    for number in sorted(numbers_in(text) - numbers_in(json.dumps(results))):
        problems.append(f"RP2: the number {number} isn't in the results")
    attention = [sid for sid, state in results["story_states"].items() if state != "DONE"]
    # ---- YOUR PART (Topic 3): RP3 - every story in attention, and every failed test, must be named ----
    # (the failed tests are in results["ui"]["failed_tests"] and results["api"]["failed_tests"])
    # ------------------------------------------------------------------------------------------------------
    return problems


def plain_report(results):
    """The fallback: a plain report built by code, used whenever the agent's report can't be trusted."""
    lines = [f"{results['verdict']}: the pipeline results."]
    lines += [f"{sid} is {state}." for sid, state in results["story_states"].items() if state != "DONE"]
    for kind in ["ui", "api"]:
        lines.append(f"{kind.upper()} tests: {results[kind]['tests']} run, {results[kind]['failed']} failed.")
    lines += [f"Reason: {reason}" for reason in results["reasons"]]
    return " ".join(lines)


with open("reports/summary.json", encoding="utf-8") as f:
    results = json.load(f)

reply = ask("reporter", REPORTER, json.dumps(results, indent=2), "pipeline")
if reply is None:
    text, source = plain_report(results), "plain report (no agent reply)"
else:
    reply = reply.strip()
    problems = check_summary(results, reply)
    if problems:
        text, source = plain_report(results), "plain report, because the agent's report failed: " + "; ".join(problems)
    else:
        text, source = reply, "ReportWriter agent, checked"

write_file("reports/summary.txt", f"{text}\n\n(written by: {source})\n")
print(text)
print(f"(written by: {source})")
