# live_pipeline.py
"""Run Lectures 04-06's pipeline on the REAL model in one go (ready-made, Live Model Lab).

  python live_pipeline.py             golden, regression, security, RAI, drift and the gate (about 50 questions)
  python live_pipeline.py --quick     golden, security and drift only (18 questions)
  python live_pipeline.py v2.1        the same, for another prompt version
  python live_pipeline.py --fresh     forget your earlier live answers (replies/shophelp/) first

Each job is the same script you ran on Tuesday, started with SHOP_LLM_MODE=live and
SHOP_LLM_MODEL=claude-live, so provider.py sends every question to the real model (real_shop.py)."""
import datetime
import os
import shutil
import subprocess
import sys

from real_shop import AGENT, LIVE_MODEL, ask_all, mode, stop_if_problems
from suites import all_questions

FULL = ["l04_evaluate.py", "l05_compare.py", "l06_security_eval.py", "rai_eval.py", "l06_drift.py", "l06_gate.py"]
QUICK = ["l04_evaluate.py", "l06_security_eval.py", "l06_drift.py"]
NEEDS_VERSION = {"l04_evaluate.py", "l06_security_eval.py", "rai_eval.py"}
EXIT = {"l05_compare.py": {1: "newly failing items"}, "l06_drift.py": {1: "a score dropped"},
        "l06_gate.py": {1: "gate failed", 2: "gate error (a report is missing)"}}

if __name__ == "__main__":
    args = sys.argv[1:]
    quick, fresh = "--quick" in args, "--fresh" in args
    version = next((a for a in args if not a.startswith("--")), "v2.0")
    if fresh:
        if os.environ.get("AI_OFFLINE"):
            sys.exit("--fresh does nothing useful in offline mode: offline answers come from saved_replies/.")
        shutil.rmtree(f"replies/{AGENT}", ignore_errors=True)
        print(f"deleted replies/{AGENT}/")
    print(f"Mode: {mode()}")
    suites = all_questions()
    questions = suites["golden"] + suites["security"]
    if not quick:
        questions += suites["toxicity"] + suites["variants"]
    print(f"Prompt {version}, {'quick' if quick else 'full'} run: {len(set(questions))} questions.")
    stop_if_problems(ask_all(questions, version))

    env = dict(os.environ, SHOP_LLM_MODE="live", SHOP_LLM_MODEL=LIVE_MODEL)
    for job in QUICK if quick else FULL:
        command = [sys.executable, job]
        if job in NEEDS_VERSION:
            command.append(version)
        if job == "l06_gate.py":
            command.append(datetime.date.today().isoformat())
        result = subprocess.run(command, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
        note = EXIT.get(job, {}).get(result.returncode, "setup error" if result.returncode == 2 else "")
        print(f"\n=== {job}  (exit {result.returncode}{', ' + note if note and result.returncode else ''})")
        for line in (result.stdout + result.stderr).rstrip().splitlines():
            print("  " + line)
