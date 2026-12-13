"""Provided: the GitLab pipeline's three jobs, run on your laptop, in the same order.

    python run_pipeline.py                  the fake model: the gate should pass
    python run_pipeline.py --model v2       the fake model's pretend new version: the gate should block it
    python run_pipeline.py --model live     the real model (Claude Code): 36 calls

Each job runs the same command as in .gitlab-ci.yml, as a separate program, and
the pipeline stops or carries on the way GitLab would.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

parser = argparse.ArgumentParser(description="Run the ShopBot quality pipeline locally")
parser.add_argument("--model", choices=["fake", "v2", "live"], default="fake",
                    help="fake (default), v2 (the pretend new version) or live (Claude Code)")
args = parser.parse_args()

for step, path in [(3, "ci/quality_gates.json"), (4, "ci/gate.py")]:
    if "TODO" + "(step" in open(path, encoding="utf-8").read():
        sys.exit(f"Step {step} is not done yet: paste the code from the lesson into {path}.")


def job(name: str, command: list[str]) -> int:
    print(f"\n=== {name}: python {' '.join(command)}", flush=True)
    started = time.monotonic()
    code = subprocess.run([sys.executable, *command], env={**os.environ, "PYTHONIOENCODING": "utf-8"}).returncode
    print(f"=== {name}: exit code {code} ({time.monotonic() - started:.0f}s)", flush=True)
    return code


shutil.rmtree("reports", ignore_errors=True)
os.makedirs("reports")

# Stage 1, validate: the offline unit tests. Broken code means no model calls.
if job("unit-tests", ["-m", "pytest", "tests", "-q", "--junitxml=reports/unit.xml"]) != 0:
    sys.exit("Pipeline stopped: the unit tests failed. Fix the code first.")

# Stage 2, test: the golden set. It reports; it does not decide.
code = job("golden-eval", ["-m", "ci.evaluate", "--model", args.model])
if code != 0:
    sys.exit(f"Pipeline stopped: golden-eval failed with exit code {code}.")

# Stage 3, report: one decision from all the reports.
gate = job("quality-gate", ["-m", "ci.gate"])
print(f"\nPipeline {'passed' if gate == 0 else 'FAILED: the merge request would be blocked'}. "
      "Evidence: reports/gate.json")
sys.exit(gate)
