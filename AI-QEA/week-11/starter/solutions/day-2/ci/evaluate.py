"""Step 3: the golden-eval job: run the golden set, write a report. The gate decides, not this job.

    python -m ci.evaluate --fake --repeat 3                 reports/golden.json, the fake model
    python -m ci.evaluate --v2 --repeat 3                   the fake model's "new version"
    python -m ci.evaluate --repeat 3                        the real model (Gemini in CI)

Exit codes: 0 = the report was written (even if rows failed), 1 = a crash,
2 = the model could not be reached.
"""
import argparse
import json
import pathlib
import sys

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from evals.exact import run_golden
from evals.golden import load_rows
from shared.llm import LLMError
from shopbot.bot import ask

EXIT_OK, EXIT_MODEL_UNREACHABLE = 0, 2


def evaluate(llm, repeat: int) -> list[dict]:
    """Run the golden set and add the tokens used to every run (for the cost gate)."""
    usage = []

    def ask_and_count(message):
        result = ask(message, llm=llm)
        usage.append(result["usage"]["input_tokens"] + result["usage"]["output_tokens"])
        return result

    rows = run_golden(load_rows(), ask_and_count, repeat=repeat)
    tokens = iter(usage)                               # run_golden asks in order: row by row, run by run
    for row in rows:
        for run in row["runs"]:
            run["tokens"] = next(tokens)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="golden-eval: run the golden set, write a report")
    parser.add_argument("--fake", action="store_true", help="use the fake model")
    parser.add_argument("--v2", action="store_true", help="use the fake model's simulated new version")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--out", default="reports/golden.json")
    args = parser.parse_args()

    from shared.fake_llm import fake_llm, fake_llm_v2
    llm, label = (fake_llm_v2, "fake model v2") if args.v2 else (fake_llm, "fake model") if args.fake else (None, "live model")
    try:
        rows = evaluate(llm, args.repeat)
    except LLMError as err:
        print(f"MODEL UNREACHABLE: {err}")
        return EXIT_MODEL_UNREACHABLE

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"label": f"{label}, {args.repeat} repeat(s)", "rows": rows}, indent=2),
                   encoding="utf-8")
    passed = sum(r["pass_rate"] for r in rows) / len(rows)
    print(f"{len(rows)} rows ({label}, {args.repeat} repeats): pass rate {passed:.2f} -> {out}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
