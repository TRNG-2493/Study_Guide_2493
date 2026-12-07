"""Check the two command-line scripts offline: validate_output.py and run_agent.py."""
import json
import pathlib
import runpy
import shutil
import subprocess
import sys

import agents.test_case_designer.agent as agent


def test_validate_output_flags_missing_negative_cases():
    result = subprocess.run([sys.executable, "validate_output.py",
                             "requirements/discount.json", "out.json"],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert result.stdout.splitlines() == ["FAIL  Criterion 1 has no negative test case",
                                          "FAIL  Criterion 2 has no negative test case",
                                          "2 problem(s)"]


def test_validate_output_passes_a_good_sample():
    result = subprocess.run([sys.executable, "validate_output.py",
                             "agents/test_case_designer/samples/discount_code.input.json",
                             "agents/test_case_designer/samples/discount_code.output.json"],
                            capture_output=True, text=True)
    assert result.returncode == 0 and result.stdout.strip() == "PASS"


def covering_reply(prompt, system=None):
    """A scripted model: one positive and one negative case per numbered criterion."""
    criteria = prompt.split("Acceptance criteria:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    cases = []
    for number in range(1, len(criteria) + 1):
        for kind in ("positive", "negative"):
            cases.append({"id": f"TC-{len(cases) + 1:03d}", "title": f"Criterion {number} {kind}",
                          "covers_criterion": number, "type": kind, "steps": ["Do the thing"],
                          "expected_result": "As specified", "priority": "medium"})
    return json.dumps({"test_cases": cases, "open_questions": []})


def test_run_agent_batch_with_a_scripted_model(tmp_path, monkeypatch, capsys):
    (tmp_path / "requirements").mkdir()
    for name in ("discount", "password", "empty_criteria"):
        src = f"requirements/{name}.json"
        (tmp_path / src).write_text(open(src).read())
    (tmp_path / "requirements" / "broken.json").write_text("{not json")
    script = str(pathlib.Path("run_agent.py").resolve())
    monkeypatch.setattr(agent, "call_llm", covering_reply)
    monkeypatch.chdir(tmp_path)
    runpy.run_path(script, run_name="__main__")
    out = capsys.readouterr().out
    assert "PASS      discount.json: 4 test cases, 0 open questions" in out
    assert "PASS      password.json: 10 test cases, 0 open questions" in out
    assert "REJECTED  empty_criteria.json" in out and "REJECTED  broken.json" in out
    assert "2 passed, 0 failed, 2 rejected" in out


def test_fake_run_reproduces_the_lesson_output(tmp_path):
    for name in ("agents", "requirements", "shared"):
        shutil.copytree(name, tmp_path / name)
    for name in ("run_agent.py", "fake_llm.py"):
        shutil.copy(name, tmp_path / name)
    result = subprocess.run([sys.executable, "run_agent.py", "--fake"], cwd=tmp_path,
                            capture_output=True, text=True)
    lines = result.stdout.splitlines()
    assert lines[:6] == [
        "FAIL      deactivate.json: ['TC-003 points to criterion 2, which does not exist', "
        "'TC-004 points to criterion 2, which does not exist']",
        "PASS      discount.json: 4 test cases, 0 open questions",
        "REJECTED  empty_criteria.json: Invalid input: ['criteria: [] should be non-empty']",
        "FAIL      password.json: ['Criterion 5 has no negative test case', "
        "'Criterion 5 has no positive test case']",
        "PASS      quantity.json: 6 test cases, 0 open questions",
        "PASS      search.json: 4 test cases, 3 open questions"]
    assert lines[-1].startswith("3 passed, 2 failed, 1 rejected -> runs")
