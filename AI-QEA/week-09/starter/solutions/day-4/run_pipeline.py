"""Provided: the GitLab pipeline's four stages, run on your laptop. (Section 1.)

    python run_pipeline.py --fake             every stage, with the scripted fake model
    python run_pipeline.py                    the same with the live model (Claude Code)
    python run_pipeline.py --fake --no-bugs   against the shop with every planted bug fixed
    python run_pipeline.py --fake --skip-generate   test the files already in generated/

Each stage runs the same command as its job in .gitlab-ci.yml, as a separate
process, and the pipeline stops or carries on the way GitLab would.
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

from pipeline.shop import running_shop

parser = argparse.ArgumentParser(description="Run the QA pipeline locally")
parser.add_argument("--fake", action="store_true", help="use the scripted fake model")
parser.add_argument("--no-bugs", action="store_true", help="test the shop with every planted bug fixed")
parser.add_argument("--skip-generate", action="store_true", help="skip the generate stage")
args = parser.parse_args()
FAKE = ["--fake"] if args.fake else []


def job(name: str, command: list[str], env: dict | None = None) -> int:
    print(f"\n=== {name}: {' '.join(command)}", flush=True)
    started = time.monotonic()
    code = subprocess.run([sys.executable, *command], env={**os.environ, **(env or {})}).returncode
    print(f"=== {name}: exit code {code} ({time.monotonic() - started:.0f}s)", flush=True)
    return code


for step, path in [(3, "pipeline/changes.py"), (4, "pipeline/generate.py"),
                   (5, "pipeline/consolidate.py"), (6, "pipeline/report.py")]:
    if "TODO" + "(step" in open(path, encoding="utf-8").read():
        sys.exit(f"Step {step} is not done yet: paste the code into {path} (python check_progress.py).")

shutil.rmtree("reports", ignore_errors=True)
os.makedirs("reports")
results = {}

# Stage 1: validate. Broken agent code: stop before spending any model calls.
results["agent-unit-tests"] = job("agent-unit-tests", ["-m", "pytest", "tests/unit", "-q",
                                                       "--junitxml=reports/unit.xml"])
if results["agent-unit-tests"] != 0:
    sys.exit("Pipeline stopped: the unit tests failed. Fix the code first.")

# Stage 2: generate. Exit code 3 = an agent stayed invalid: allowed to fail, reported. 2 = model unreachable.
if not args.skip_generate:
    results["generate-tests"] = code = job("generate-tests", ["-m", "pipeline.generate", *FAKE])
    if code == 3:
        print("    allowed to fail (exit code 3): the report lists the stories")
    elif code != 0:
        sys.exit(f"Pipeline stopped: generate-tests failed with exit code {code}.")

# Stage 3: test, against a QA Shop that plays the test environment.
with running_shop(bugs=not args.no_bugs) as shop:
    print(f"\nQA Shop (the test environment) at {shop}, {'bugs fixed' if args.no_bugs else 'with the planted bugs'}")
    results["ui-tests"] = job("ui-tests", ["-m", "pytest", "tests/ui", "tests/generated", "-q",
                                           "--base-url", shop, "--junitxml=reports/ui.xml", "--tb=no"])
    results["api-tests"] = job("api-tests", ["-m", "pytest", "tests/api", "-q",
                                             "--junitxml=reports/api.xml", "--tb=no"],
                               env={"API_BASE_URL": shop + "/api"})

# Stage 4: report. Always runs.
job("qa-report", ["-m", "pipeline.consolidate"], env={"PYTHONIOENCODING": "utf-8"})
job("qa-report", ["-m", "pipeline.report", *FAKE], env={"PYTHONIOENCODING": "utf-8"})

print("\nPipeline result (from exit codes, never from the model):")
for name, code in results.items():
    print(f"  {name:<17} {'passed' if code == 0 else 'allowed to fail' if (name, code) == ('generate-tests', 3) else 'FAILED'}")
failed = any(code != 0 and (name, code) != ("generate-tests", 3) for name, code in results.items())
print(f"  => {'FAILED' if failed else 'passed'}. Read reports/summary.md")
sys.exit(1 if failed else 0)
