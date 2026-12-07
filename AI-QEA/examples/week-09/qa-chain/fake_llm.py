"""A scripted stand-in for the model, so the whole chain runs offline.

It reads the agent's instructions to see which agent is calling, reads the
input JSON from the prompt, and builds a reply that follows the rules. It is a
TEST DOUBLE: it proves the plumbing (handoffs, routing, files, reports, exit
codes), not whether a real model writes good tests.
"""
import json

VAGUE_WORDS = ["fast", "relevant", "easily", "user-friendly", "quickly"]


def _input(prompt: str) -> dict:
    text = prompt.split("Input (JSON):\n", 1)[1].split("\n\nReturn JSON that matches", 1)[0]
    return json.loads(text)


def _analysis(story: dict) -> dict:
    texts = [story["story"]] + story["criteria"]
    issues = []
    for number, text in enumerate(texts):
        for word in VAGUE_WORDS:
            if f" {word}" in f" {text.lower()}":
                issues.append({"criterion": number, "type": "ambiguous", "text": word,
                               "explanation": f"'{word}' has no measurable target."})
    status = "needs_clarification" if issues else "testable"
    questions = [f"What does '{i['text']}' mean, as a number or a rule?" for i in issues]
    return {"status": status, "issues": issues, "open_questions": questions}


def _enhancement(data: dict) -> dict:
    return {"refined_criteria": [{"text": c, "derived_from": n}
                                 for n, c in enumerate(data["criteria"], start=1)],
            "assumptions": [], "changes": []}


def _test_cases(story: dict) -> dict:
    layer = "api" if "api" in story["story"].lower() else "ui"
    cases = []
    for number, criterion in enumerate(story["criteria"], start=1):
        for kind in ("positive", "negative"):
            steps = (["Send the request described by the criterion"] if layer == "api"
                     else ["Open the page", f"Fill in the form for: {criterion}", "Click 'Submit'"])
            cases.append({"id": f"TC-{len(cases) + 1:03d}",
                          "title": f"{kind.capitalize()} check of criterion {number}",
                          "covers_criterion": number, "type": kind, "layer": layer,
                          "steps": steps, "expected_result": f"Behaves as stated: {criterion}",
                          "priority": "high" if kind == "positive" else "medium"})
    return {"source_id": story["source_id"], "test_cases": cases, "open_questions": []}


def _test_data(data: dict) -> dict:
    records = []
    for field in data["fields"]:
        if field["type"] == "integer" and "min" in field and "max" in field:
            lo, hi = field["min"], field["max"]
            values = [(lo - 1, "boundary"), (lo, "boundary"), (hi, "boundary"),
                      (hi + 1, "boundary"), ((lo + hi) // 2, "partition"), ("5", "partition"),
                      ("", "edge")]
            for value, technique in values:
                ok = isinstance(value, int) and lo <= value <= hi
                records.append({"case_id": f"D-{len(records) + 1:02d}", "field": field["name"],
                                "value": value, "technique": technique,
                                "expected": "accept" if ok else "reject"})
    return {"records": records}


def _script(data: dict) -> dict:
    page = data["page"]
    label = (page.get("labels") or ["Name"])[0]
    button = (page.get("buttons") or ["Submit"])[0]
    lines = ["from playwright.sync_api import Page, expect", ""]
    for tc in data["test_cases"]:
        name = "test_" + tc["id"].lower().replace("-", "_") + "_" + tc["type"]
        check = "to_be_hidden" if tc["type"] == "positive" else "to_be_visible"
        lines += ["", f"def {name}(page: Page):",
                  f"    page.goto({page['path']!r})",
                  f"    page.get_by_label({label!r}).fill('1')",
                  f"    page.get_by_role('button', name={button!r}).click()",
                  f"    expect(page.get_by_role('alert')).{check}()", ""]
    slug = data["source_id"].lower().replace("-", "_")
    return {"file_name": f"test_{slug}.py", "code": "\n".join(lines).rstrip() + "\n",
            "covers": [tc["id"] for tc in data["test_cases"]]}


def _api_plan(data: dict) -> dict:
    requests = []
    for path, operations in data["spec"]["paths"].items():
        for method, operation in operations.items():
            for status in sorted(operation["responses"], key=int):
                concrete = path.replace("{id}", "42" if status.startswith("2") else "999999")
                req = {"id": f"API-{len(requests) + 1:03d}", "method": method.upper(),
                       "path_template": path, "path": concrete, "expected_status": int(status),
                       "purpose": f"{method.upper()} {path} returns {status}"}
                if method == "post":
                    req["body"] = {"items": [{"sku": "A1", "qty": 1}]} if status.startswith("2") \
                        else {"items": []}
                requests.append(req)
    return {"requests": requests}


AGENTS = {  # first words of each agent's ROLE line -> reply builder
    "You are a senior QA analyst who reviews": _analysis,
    "You are a senior QA analyst who rewrites": _enhancement,
    "You are a senior QA analyst who writes": _test_cases,
    "You are a QA engineer who designs test data": _test_data,
    "You are a test automation engineer": _script,
    "You are an API test designer": _api_plan,
}


def fake_llm(prompt: str, system: str | None = None, temperature: float = 0.0) -> str:
    role = (system or "").split("\n", 1)[0].removeprefix("ROLE: ")
    builder = next(fn for start, fn in AGENTS.items() if role.startswith(start))
    return json.dumps(builder(_input(prompt)))
