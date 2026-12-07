"""W9 D4: changed-file detection, run_chain.py exit codes, and consolidate.py."""
import json
import pathlib
import shutil
import subprocess
import sys

import pytest

import run_chain

ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_requirement_change_runs_only_that_story():
    assert run_chain.stories_to_run(["requirements/SHOP-12-discount.json", "README.md"]) == \
        ["requirements/SHOP-12-discount.json"]


def test_agent_change_adds_the_reference_set():
    stories = run_chain.stories_to_run(["agents/test_case_designer/prompt_template.txt"])
    assert stories == ["requirements/reference/REF-1-login.json",
                       "requirements/reference/REF-2-deactivate.json"]


def test_app_only_change_generates_nothing():
    assert run_chain.stories_to_run(["src/checkout.py"]) == []


@pytest.fixture
def project(tmp_path):
    """A scratch copy of the project, so a run never writes into the example folder."""
    for name in ("agents", "api", "shared", "requirements"):
        shutil.copytree(ROOT / name, tmp_path / name)
    for name in ("chain.py", "run_chain.py", "fake_llm.py"):
        shutil.copy(ROOT / name, tmp_path / name)
    (tmp_path / "shared" / "llm.py").write_text(      # the copy can't reach the repo's shared/
        "class LLMError(RuntimeError):\n    pass\n\n\n"
        "def call_llm(prompt, *, system=None, temperature=0.0):\n"
        "    raise AssertionError('--fake runs must not call the real model')\n")
    return tmp_path


def run(project, *args):
    return subprocess.run([sys.executable, "run_chain.py", *args], cwd=project,
                          capture_output=True, text=True)


def test_offline_run_routes_every_story(project):
    result = run(project, "--all", "--fake")
    assert result.returncode == 0, result.stderr
    statuses = {s["source_id"]: s["status"] for s in
                json.loads((project / "reports/agent_run.json").read_text())["stories"]}
    assert statuses == {"SHOP-12": "ready", "SHOP-15": "ready", "SHOP-21": "rejected",
                        "SHOP-9": "blocked", "SHOP-30": "ready", "REF-1": "ready", "REF-2": "ready"}
    assert (project / "tests/generated/test_shop_12.py").exists()
    assert (project / "generated/quantity.data.json").exists()
    assert (project / "generated/SHOP-30.api_plan.json").exists()


def test_invalid_agent_output_exits_3(project):
    fake = project / "fake_llm.py"
    fake.write_text(fake.read_text().replace(
        '"priority": "high" if kind == "positive" else "medium"', '"priority": "urgent"'))
    result = run(project, "--all", "--fake")
    assert result.returncode == 3
    report = json.loads((project / "reports/agent_run.json").read_text())
    assert any(s["status"] == "failed" for s in report["stories"])


def test_unreachable_model_exits_2(project):
    fake = project / "fake_llm.py"
    fake.write_text(fake.read_text() + "\n\nfrom shared.llm import LLMError\n\n\n"
                    "def fake_llm(prompt, system=None, temperature=0.0):\n"
                    "    raise LLMError('503 Service Unavailable')\n")
    (project / "chain.py").write_text((project / "chain.py").read_text()
                                      .replace("base_delay=1.0", "base_delay=0.0"))
    assert run(project, "--all", "--fake").returncode == 2


def test_consolidated_summary_matches_the_lesson():
    out = subprocess.run([sys.executable, "consolidate.py", "tests/unit/fixtures/reports"],
                         cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == {
        "tests": {"api": {"passed": 1, "failed": 0, "skipped": 1},
                  "ui": {"passed": 2, "failed": 1, "skipped": 0}},
        "failures": ["ui: test_tc_002_expired_code"],
        "agents": {"ready": ["SHOP-12"], "blocked": ["SHOP-9"], "failed": ["SHOP-15"]}}
