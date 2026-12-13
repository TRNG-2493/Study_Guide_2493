"""Provided: the golden-eval job. Run the golden set, write a report. It never decides pass or fail.

    python -m ci.evaluate                  the fake model, 3 runs per question -> reports/golden.json
    python -m ci.evaluate --model v2       the fake model's pretend new version
    python -m ci.evaluate --model live     the real model (Claude Code here; Gemini in GitLab)

Exit codes: 0 = the report was written (even if questions failed),
1 = a crash (Python's own), 2 = the model could not be reached.
"""
import argparse
import json
import pathlib
import sys

import starter_path  # noqa: F401  (finds the starter's shopbot/ and shared/ folders)
from evals.golden import load_rows, run_golden
from shared.fake_llm import fake_llm, fake_llm_v2
from shared.llm import LLMError
from shopbot.bot import ask

MODELS = {"fake": (fake_llm, "fake model"), "v2": (fake_llm_v2, "fake model v2"), "live": (None, "real model")}
EXIT_OK, EXIT_MODEL_UNREACHABLE = 0, 2


def main() -> int:
    parser = argparse.ArgumentParser(description="golden-eval: run the golden set, write a report")
    parser.add_argument("--model", choices=MODELS, default="fake")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--out", default="reports/golden.json")
    args = parser.parse_args()

    llm, label = MODELS[args.model]
    try:
        rows = run_golden(load_rows(), lambda message: ask(message, llm=llm), repeat=args.repeat)
    except LLMError as err:
        print(f"MODEL UNREACHABLE: {err}")
        return EXIT_MODEL_UNREACHABLE

    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    label = f"{label}, {args.repeat} runs per question"
    out.write_text(json.dumps({"label": label, "rows": rows}, indent=2), encoding="utf-8")
    passed = sum(r["pass_rate"] for r in rows) / len(rows)
    print(f"{len(rows)} questions ({label}): pass rate {passed:.2f} -> {out}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
