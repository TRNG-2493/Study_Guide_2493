"""Provided: the GitLab pipeline's stages, run on your laptop. (Section 1.)

    python run_pipeline.py --fake        validate, golden-eval, quality-gate with the fake model
    python run_pipeline.py --v2          the same with the fake model's "new version": the gate blocks it
    python run_pipeline.py               the real model (Claude Code here; Gemini in CI)

Each stage runs the same command as its job in .gitlab-ci.yml, as a separate
process, and the pipeline stops or carries on the way GitLab would.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

parser = argparse.ArgumentParser(description="Run the ShopBot quality pipeline locally")
parser.add_argument("--fake", action="store_true", help="use the fake model")
parser.add_argument("--v2", action="store_true", help="use the fake model's simulated new version")
parser.add_argument("--repeat", type=int, default=3)
args = parser.parse_args()
MODEL = ["--v2"] if args.v2 else ["--fake"] if args.fake else []


def job(name: str, command: list[str]) -> int:
    print(f"\n=== {name}: python {' '.join(command)}", flush=True)
    started = time.monotonic()
    code = subprocess.run([sys.executable, *command], env={**os.environ, "PYTHONIOENCODING": "utf-8"}).returncode
    print(f"=== {name}: exit code {code} ({time.monotonic() - started:.0f}s)", flush=True)
    return code


for step, path in [(3, "ci/evaluate.py"), (4, "ci/quality_gates.json"), (5, "ci/gate.py")]:
    if "TODO" + "(step" in open(path, encoding="utf-8").read():
        sys.exit(f"Step {step} is not done yet: paste the code into {path} (python check_progress.py).")

shutil.rmtree("reports", ignore_errors=True)
os.makedirs("reports")

# Stage 1: validate. Offline unit tests: broken code means no model calls.
if job("unit-tests", ["-m", "pytest", "tests", "-q", "--junitxml=reports/unit.xml"]) != 0:
    sys.exit("Pipeline stopped: the unit tests failed. Fix the code first.")

# Stage 2: test. The runner reports; it does not decide.
code = job("golden-eval", ["-m", "ci.evaluate", "--repeat", str(args.repeat), *MODEL])
if code != 0:
    sys.exit(f"Pipeline stopped: golden-eval failed with exit code {code}.")

# Stage 3: report. One decision from all the reports.
gate = job("quality-gate", ["-m", "ci.gate"])
print(f"\nPipeline {'passed' if gate == 0 else 'FAILED: the merge request would be blocked'}. "
      "Evidence: reports/gate.json")
sys.exit(gate)
