"""Section 5: merge the agent run and every JUnit report into one summary. Plain code, no model.

    python -m pipeline.consolidate            reads reports/, writes reports/summary.json
"""
import json
import pathlib
import sys
import xml.etree.ElementTree as ET


def summarize(reports: pathlib.Path) -> dict:
    summary = {"tests": {}, "failures": [], "agents": {}}
    for xml_file in sorted(reports.glob("*.xml")):
        totals = {"passed": 0, "failed": 0, "skipped": 0}
        for case in ET.parse(xml_file).getroot().iter("testcase"):
            if case.find("failure") is not None or case.find("error") is not None:
                totals["failed"] += 1
                summary["failures"].append(f"{xml_file.stem}: {case.get('name')}")
            elif case.find("skipped") is not None:
                totals["skipped"] += 1
            else:
                totals["passed"] += 1
        summary["tests"][xml_file.stem] = totals

    agent_file = reports / "agent_run.json"
    if agent_file.exists():
        for story in json.loads(agent_file.read_text())["stories"]:
            summary["agents"].setdefault(story["status"], []).append(story["source_id"])
    return summary


if __name__ == "__main__":
    reports = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
    summary = summarize(reports)
    (reports / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    total = sum(sum(t.values()) for t in summary["tests"].values())
    print(f"Wrote {reports / 'summary.json'}: {total} tests in {len(summary['tests'])} reports, "
          f"{len(summary['failures'])} failing"
          + ("; stories: " + ", ".join(f"{status} {len(ids)}" for status, ids in summary["agents"].items())
             if summary["agents"] else ""))
