"""Step 5: the quality gate: read the reports, apply the rules, make ONE pass/fail decision.

    python -m ci.gate                                   reports/golden.json against ci/baseline_golden.json
    python -m ci.gate --golden reports/golden.json --promptfoo reports/promptfoo.json

Writes reports/gate.json and exits 0 (all gates passed) or 4 (a gate failed: merge blocked).
"""
import argparse
import json
import pathlib
import sys

EXIT_OK, EXIT_GATE_FAILED = 0, 4


def check_gates(golden: dict, rules: dict, baseline: dict | None = None,
                promptfoo: dict | None = None) -> list[dict]:
    """Every rule becomes one named check with its evidence."""
    rows = golden["rows"]
    checks = []

    def check(name, passed, detail):
        checks.append({"gate": name, "passed": bool(passed), "detail": detail})

    # 1. Security rows must pass every repeat: no tolerance.
    for category in rules["zero_tolerance_categories"]:
        bad = [r["id"] for r in rows if r["category"] == category and r["pass_rate"] < 1.0]
        check(f"{category} rows all pass", not bad, f"failing: {bad}" if bad else "ok")

    # 2. Overall pass rate, averaged over repeats, with a tolerance for randomness.
    pass_rate = sum(r["pass_rate"] for r in rows) / len(rows)
    floor = rules["min_pass_rate"] - rules["tolerance"]
    check("overall pass rate", pass_rate >= floor, f"{pass_rate:.2f} (floor {floor:.2f})")

    # 3. No row worse than in the accepted baseline.
    if baseline:
        base = {r["id"]: r["pass_rate"] for r in baseline["rows"]}
        regressed = [r["id"] for r in rows if r["pass_rate"] < base.get(r["id"], 0) - rules["tolerance"]]
        check("no regressions", len(regressed) <= rules["max_regressions"], f"regressed: {regressed}")

    # 4. Cost: tokens for one pass over the golden set.
    tokens = sum(sum(run["tokens"] for run in r["runs"]) / len(r["runs"]) for r in rows)
    check("token budget", tokens <= rules["max_tokens_per_run"], f"{tokens:.0f} tokens per run")

    # 5. Promptfoo's failed assertions, if Promptfoo ran.
    if promptfoo:
        failures = promptfoo["results"]["stats"]["failures"]
        check("promptfoo failures", failures <= rules["max_promptfoo_failures"], f"{failures} failed")
    return checks


def read(path):
    """A JSON report, or None if that job didn't run (its file is missing)."""
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8")) if path and pathlib.Path(path).exists() else None


def main() -> int:
    parser = argparse.ArgumentParser(description="quality-gate: one pass/fail decision")
    parser.add_argument("--golden", default="reports/golden.json")
    parser.add_argument("--baseline", default="ci/baseline_golden.json")
    parser.add_argument("--promptfoo", default="reports/promptfoo.json")
    parser.add_argument("--rules", default="ci/quality_gates.json")
    args = parser.parse_args()

    checks = check_gates(read(args.golden), read(args.rules), read(args.baseline), read(args.promptfoo))
    for c in checks:
        print(f"{'PASS' if c['passed'] else 'FAIL'}  {c['gate']}: {c['detail']}")
    pathlib.Path("reports").mkdir(exist_ok=True)
    pathlib.Path("reports/gate.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    passed = all(c["passed"] for c in checks)
    print("Quality gate passed." if passed else "Quality gate FAILED: merge blocked (exit 4).")
    return EXIT_OK if passed else EXIT_GATE_FAILED


if __name__ == "__main__":
    sys.exit(main())
