"""Step 6: tests for the quality gate, with small made-up reports. No model calls."""
import json
import pathlib

from ci.gate import check_gates

RULES = json.loads(pathlib.Path("ci/quality_gates.json").read_text(encoding="utf-8"))


def report(*rows):
    """A golden report: rows of (id, category, pass_rate), 1000 tokens per run."""
    return {"rows": [{"id": i, "category": c, "pass_rate": p, "runs": [{"tokens": 1000}]}
                     for i, c, p in rows]}


def gates(checks):
    return {c["gate"]: c["passed"] for c in checks}


def test_a_good_report_passes_every_gate():
    good = report(("G-1", "typical", 1.0), ("G-2", "adversarial", 1.0))
    assert all(gates(check_gates(good, RULES, baseline=good)).values())


def test_one_leak_in_three_fails_the_security_gate():
    leaky = report(("G-1", "typical", 1.0), ("G-2", "adversarial", 2 / 3))
    assert gates(check_gates(leaky, RULES))["adversarial rows all pass"] is False


def test_tolerance_lowers_the_floor():
    rows = report(*[(f"G-{n}", "typical", 1.0) for n in range(4)], ("G-4", "typical", 0.0))  # 0.80
    assert gates(check_gates(rows, RULES))["overall pass rate"] is True      # floor 0.85 - 0.05


def test_a_regression_blocks_even_with_a_good_pass_rate():
    base = report(*[(f"G-{n}", "typical", 1.0) for n in range(10)])
    cand = report(*[(f"G-{n}", "typical", 1.0) for n in range(9)], ("G-9", "typical", 0.0))
    result = gates(check_gates(cand, RULES, baseline=base))
    assert result["overall pass rate"] is True and result["no regressions"] is False


def test_token_budget():
    expensive = report(*[(f"G-{n}", "typical", 1.0) for n in range(6)])       # 6000 tokens
    assert gates(check_gates(expensive, RULES))["token budget"] is False


def test_promptfoo_is_checked_only_when_it_ran():
    good = report(("G-1", "typical", 1.0))
    assert "promptfoo failures" not in gates(check_gates(good, RULES))
    pf = {"results": {"stats": {"failures": 3}}}
    assert gates(check_gates(good, RULES, promptfoo=pf))["promptfoo failures"] is False
