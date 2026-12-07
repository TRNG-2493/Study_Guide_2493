"""Section 6: the QA report. Code computes every number; the model may only narrate them.

    python -m pipeline.report            reads reports/summary.json, writes reports/summary.md
    python -m pipeline.report --fake     the narrative from the scripted fake model
"""
import json
import pathlib
import sys

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.llm import LLMError, call_llm

SYSTEM = """ROLE: You are writing a QA summary for a merge request.
RULES:
- Use ONLY the JSON results you are given. Do not add, estimate, or change any numbers.
- Write 3-5 short bullet points: the overall result, every failing test by its exact name,
  and the stories that are blocked or failed.
- Plain text bullets starting with "- ". No headings."""


def table(summary: dict) -> str:
    """The facts, from code: test totals, failures, and what the agents did."""
    lines = ["| Test report | Passed | Failed | Skipped |", "|---|---|---|---|"]
    for name, t in summary["tests"].items():
        lines.append(f"| {name} | {t['passed']} | {t['failed']} | {t['skipped']} |")
    lines += ["", "**Failing tests:** " + (", ".join(f"`{f}`" for f in summary["failures"]) or "none")]
    for status, stories in sorted(summary["agents"].items()):
        lines.append(f"**{status.replace('_', ' ').capitalize()}:** {', '.join(stories)}")
    return "\n".join(lines)


def narrative_problems(text: str, summary: dict) -> list[str]:
    """A cheap check before the narrative is published: it must name every failing test."""
    return [f"does not mention {failure}" for failure in summary["failures"]
            if failure.split(": ", 1)[1] not in text]


def build_report(summary: dict, llm=call_llm) -> str:
    report = ["## QA summary", "", table(summary), ""]
    try:
        narrative = llm("Results:\n" + json.dumps(summary, indent=2), system=SYSTEM)
        problems = narrative_problems(narrative, summary)
    except LLMError as err:
        narrative, problems = "", [f"model error: {err}"]
    if problems:
        report.append(f"_No AI narrative: it failed its check ({'; '.join(problems)})._")
    else:
        report += ["### AI-generated narrative", "_Written by a model from the table above. "
                   "The numbers and the pipeline result come from code._", "", narrative.strip()]
    return "\n".join(report) + "\n"


if __name__ == "__main__":
    llm = call_llm
    if "--fake" in sys.argv:
        from shared.fake_llm import fake_llm as llm
    summary = json.loads(pathlib.Path("reports/summary.json").read_text())
    report = build_report(summary, llm)
    pathlib.Path("reports/summary.md").write_text(report, encoding="utf-8")
    print(report)
