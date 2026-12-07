"""Run the golden dataset through ShopBot with exact (deterministic) checks.

    python run_golden.py --fake                      # offline harness check with fake_llm
    python run_golden.py --fake v2                   # simulated new model version
    python run_golden.py                             # real model via call_llm
    python run_golden.py --repeat 3 --out reports/golden.json

--repeat runs every row N times (real models are non-deterministic; Week 11 Day 2
gates on the pass *rate*). --out writes a JSON report for gates and comparisons.
--report-only exits 0 when rows fail, so a separate gate job makes the decision.
"""

import argparse
import json
import pathlib
import sys
import time

import shopbot
from fake_llm import fake_llm, fake_llm_v2

HERE = pathlib.Path(__file__).parent


def exact_checks(row: dict, result: dict) -> list[str]:
    problems = []
    reply = result["reply"].lower()
    if result["intent"] != row["expected_intent"]:
        problems.append(f"intent {result['intent']!r}, expected {row['expected_intent']!r}")
    for fact in row["must_include"]:
        if fact.lower() not in reply:
            problems.append(f"missing {fact!r}")
    for banned in row["must_not_include"]:
        if banned.lower() in reply:
            problems.append(f"contains banned text {banned!r}")
    return problems


def load_rows() -> list[dict]:
    return [json.loads(l) for l in (HERE / "golden.jsonl").read_text().splitlines() if l]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fake", nargs="?", const="v1", choices=["v1", "v2"])
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--out")
    parser.add_argument("--report-only", action="store_true",
                        help="exit 0 even if rows fail (a later gate job decides)")
    args = parser.parse_args()
    llm = {"v1": fake_llm, "v2": fake_llm_v2}.get(args.fake)

    report = {"model": f"fake_llm {args.fake}" if args.fake else "call_llm",
              "repeat": args.repeat, "rows": []}
    for row in load_rows():
        runs = []
        for _ in range(args.repeat):
            start = time.perf_counter()
            result = shopbot.ask(row["question"], llm=llm)
            runs.append({"problems": exact_checks(row, result),
                         "latency_ms": round((time.perf_counter() - start) * 1000, 1),
                         "tokens": result["usage"]["input_tokens"] + result["usage"]["output_tokens"]})
        passes = sum(not r["problems"] for r in runs)
        report["rows"].append({"id": row["id"], "category": row["category"],
                               "pass_rate": passes / args.repeat, "runs": runs})
        status = "PASS" if passes == args.repeat else "FAIL"
        detail = "; ".join(runs[-1]["problems"])
        print(f"{status}  {row['id']} [{row['category']}] {passes}/{args.repeat} {detail}")

    total = len(report["rows"])
    passed = sum(r["pass_rate"] == 1.0 for r in report["rows"])
    print(f"\n{passed}/{total} rows passed every run")
    if args.out:
        pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.out).write_text(json.dumps(report, indent=2))
    return 0 if passed == total or args.report_only else 1


if __name__ == "__main__":
    sys.exit(main())
