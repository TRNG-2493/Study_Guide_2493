"""Merge agent results and JUnit reports into one summary."""
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

reports = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "reports")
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

print(json.dumps(summary, indent=2))
