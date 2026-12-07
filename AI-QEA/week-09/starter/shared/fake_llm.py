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
    """Keep every criterion (no scope creep); turn each vague word into a stated assumption."""
    refined, assumptions, changes = [], [], []
    for word in VAGUE_WORDS:
        if word in data["story"].lower():
            assumptions.append(f"'{word}' (in the story) needs a measurable definition from the product owner")
            changes.append(f"Story: '{word}' is not testable as written; listed as an assumption")
    for number, criterion in enumerate(data["criteria"], start=1):
        text = criterion
        for word in VAGUE_WORDS:
            if word in criterion.lower():
                text = f"{text} ('{word}' as defined in the assumptions)"
                assumptions.append(f"'{word}' (criterion {number}) needs a measurable definition "
                                   "from the product owner")
                changes.append(f"Criterion {number}: marked '{word}' as needing a definition")
        refined.append({"text": text, "derived_from": number})
    return {"refined_criteria": refined, "assumptions": assumptions, "changes": changes}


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
    # A doubt a real model might raise: an error is mentioned, but not the exact message.
    questions = [f"What exact message should appear for: {c}?" for c in story["criteria"]
                 if "error" in c.lower() and '"' not in c]
    return {"source_id": story["source_id"], "test_cases": cases, "open_questions": questions}


def _test_data(data: dict) -> dict:
    records = []
    for field in data["fields"]:
        if field["type"] == "integer" and "min" in field and "max" in field:
            lo, hi = field["min"], field["max"]
            values = [(lo - 1, "boundary"), (lo, "boundary"), (hi, "boundary"),
                      (hi + 1, "boundary"), ((lo + hi) // 2, "partition"), ("abc", "partition"),
                      ("2.5", "edge"), ("", "edge")]
            for value, technique in values:
                ok = isinstance(value, int) and lo <= value <= hi
                records.append({"case_id": f"D-{len(records) + 1:02d}", "field": field["name"],
                                "value": value, "technique": technique,
                                "expected": "accept" if ok else "reject"})
    return {"records": records}


def _script(data: dict) -> dict:
    """Write one Playwright test per test case, using the page context's labels, messages
    and test data. Scripted for the QA Shop's checkout and login pages."""
    page, lines = data["page"], ["from playwright.sync_api import Page, expect", ""]
    for tc in data["test_cases"]:
        criterion = tc["expected_result"].removeprefix("Behaves as stated: ").lower()
        body = _test_body(page, criterion, tc["type"] == "positive")
        name = "test_" + tc["id"].lower().replace("-", "_") + "_" + tc["type"]
        lines += ["", f"def {name}(page: Page):", f"    page.goto({page['path']!r})", *body, ""]
    slug = data["source_id"].lower().replace("-", "_")
    return {"file_name": f"test_{slug}.py", "code": "\n".join(lines).rstrip() + "\n",
            "covers": [tc["id"] for tc in data["test_cases"]]}


def _test_body(page: dict, criterion: str, positive: bool) -> list[str]:
    msg, td = page.get("messages", {}), page.get("test_data", {})
    alert = "page.get_by_role('alert')"
    if "Discount code" in page.get("labels", []):
        def apply(code):
            return [f"    page.get_by_label('Discount code').fill({code!r})",
                    "    page.get_by_role('button', name='Apply').click()"]
        valid, expired, unknown = td["valid codes"][0], td["expired codes"][0], td["unknown codes"][0]
        if "expired" in criterion:
            if positive:
                return apply(expired) + [f"    expect({alert}).to_have_text({msg['expired']!r})"]
            return apply(valid) + [f"    expect({alert}).to_be_hidden()"]
        if positive:
            return apply(valid) + [f"    expect(page.get_by_role('status')).to_contain_text({msg['applied']!r})"]
        return apply(unknown) + [f"    expect({alert}).to_have_text({msg['unknown']!r})"]
    if "Email" in page.get("labels", []):
        user = td["registered user"]
        def login(password):
            return [f"    page.get_by_label('Email').fill({user['email']!r})",
                    f"    page.get_by_label('Password').fill({password!r})",
                    "    page.get_by_role('button', name='Log in').click()"]
        account = f"page.get_by_role('heading', name={msg['account heading']!r})"
        if "wrong" in criterion:
            if positive:
                return login(td["wrong password"]) + [
                    f"    expect({alert}).to_have_text({msg['wrong login']!r})",
                    f"    expect(page.get_by_role('heading', name={msg['login heading']!r})).to_be_visible()"]
            return login(user["password"]) + [f"    expect({alert}).to_be_hidden()"]
        if positive:
            return login(user["password"]) + [f"    expect({account}).to_be_visible()"]
        return login(td["wrong password"]) + [f"    expect({account}).to_be_hidden()"]
    label = (page.get("labels") or ["Name"])[0]
    button = (page.get("buttons") or ["Submit"])[0]
    return [f"    page.get_by_label({label!r}).fill('1')",
            f"    page.get_by_role('button', name={button!r}).click()",
            f"    expect({alert}).{'to_be_hidden' if positive else 'to_be_visible'}()"]


def _api_plan(data: dict) -> dict:
    """GET: every existing order (200) and the unknown one (404). POST: one good order (201)
    and the classic bad ones (400): empty, unknown product, quantity below and above the range."""
    test, requests = data["test_data"], []

    def add(method, template, path, status, purpose, body=None):
        req = {"id": f"API-{len(requests) + 1:03d}", "method": method, "path_template": template,
               "path": path, "expected_status": status, "purpose": purpose}
        if body is not None:
            req["body"] = body
        requests.append(req)

    for path, operations in data["spec"]["paths"].items():
        for method in operations:
            if method == "get" and "{" in path:
                for order in test.get("existing orders", []):
                    add("GET", path, path.replace("{id}", order), 200, f"Existing order {order} is returned")
                add("GET", path, path.replace("{id}", test.get("unknown order", "99999")), 404,
                    "An order that does not exist is not found")
            elif method == "post":
                sku = (test.get("products") or ["ITEM"])[0]
                qty = test.get("quantity", {"min": 1, "max": 99})
                add("POST", path, path, 201, "A valid order is created", {"items": [{"sku": sku, "qty": 2}]})
                add("POST", path, path, 400, "An order with no items is rejected", {"items": []})
                add("POST", path, path, 400, "An unknown product is rejected",
                    {"items": [{"sku": "NOPE", "qty": 1}]})
                add("POST", path, path, 400, "Quantity below the minimum is rejected",
                    {"items": [{"sku": sku, "qty": qty["min"] - 1}]})
                add("POST", path, path, 400, "Quantity above the maximum is rejected",
                    {"items": [{"sku": sku, "qty": qty["max"] + 1}]})
    return {"requests": requests}


def _qa_summary(summary: dict) -> str:
    """Week 9 Day 4: the report narrative. Plain text, not JSON."""
    failed = sum(t["failed"] for t in summary["tests"].values())
    passed = sum(t["passed"] for t in summary["tests"].values())
    lines = [f"- Overall: {failed} failing and {passed} passing tests: "
             + ("needs attention before merging." if failed else "all green.")]
    lines += [f"- Failing: {f.split(': ', 1)[1]} ({f.split(': ', 1)[0]} tests)." for f in summary["failures"]]
    for status in ("blocked", "failed", "rejected"):
        if summary["agents"].get(status):
            lines.append(f"- Stories {status}: {', '.join(summary['agents'][status])}.")
    return "\n".join(lines)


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
    if role.startswith("You are writing a QA summary"):
        return _qa_summary(json.loads(prompt.split("Results:\n", 1)[1]))
    builder = next(fn for start, fn in AGENTS.items() if role.startswith(start))
    return json.dumps(builder(_input(prompt)))
