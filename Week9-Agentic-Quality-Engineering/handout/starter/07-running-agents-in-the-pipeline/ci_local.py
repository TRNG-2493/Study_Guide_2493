# ci_local.py - a LOCAL PRACTICE STAND-IN for a GitLab runner (ready-made)
# It reads a GitLab CI file and runs each job's script, stage by stage, on your computer.
# It understands: stages, variables (file and job), rules: changes, script, when: always,
# retry, allow_failure and timeout. It ignores image and skips "pip install",
# "playwright install" and "export" lines.
# It is NOT GitLab: a pipeline that passes here must still pass a real GitLab run.
#
# Usage:  python ci_local.py                       (runs .gitlab-ci.yml)
#         python ci_local.py ci/practice.yml       (runs another pipeline file)
#         Set CHANGED_FILES to pretend only some files changed, e.g. "stories/US-312.json".
import fnmatch
import os
import subprocess
import sys

import yaml

NOT_JOBS = {"stages", "variables", "default", "workflow", "include"}
SKIP = ("pip install", "playwright install", "export ")


def should_run(job, changed):
    """GitLab's rules: changes. With no list of changed files, every job runs."""
    patterns = [p for rule in job.get("rules", []) for p in rule.get("changes", [])]
    if changed is None or not patterns:
        return True
    return any(fnmatch.fnmatch(f, p.replace("**/", "")) or fnmatch.fnmatch(f, p) for f in changed for p in patterns)


def seconds(timeout):
    """'10m' -> 600, '30s' -> 30, nothing -> one hour."""
    if not timeout:
        return 3600
    number, unit = int(str(timeout)[:-1]), str(timeout)[-1]
    return number * 60 if unit == "m" else number


def run_job(name, job, env):
    """Run one job's script lines; return its exit code (0 = success)."""
    for line in job.get("script", []):
        if line.startswith(SKIP):
            continue
        print(f"  $ {line}")
        try:
            code = subprocess.run(line, shell=True, env=env, timeout=seconds(job.get("timeout"))).returncode
        except subprocess.TimeoutExpired:
            print(f"  job {name} hit its timeout ({job.get('timeout')})")
            code = 124
        if code != 0:
            return code
    return 0


ci_file = sys.argv[1] if len(sys.argv) > 1 else ".gitlab-ci.yml"
with open(ci_file, encoding="utf-8") as f:
    ci = yaml.safe_load(f)
base_env = dict(os.environ, **{k: str(v) for k, v in (ci.get("variables") or {}).items()})
changed = os.environ["CHANGED_FILES"].split() if os.environ.get("CHANGED_FILES") else None
jobs = {name: job for name, job in ci.items() if name not in NOT_JOBS and not name.startswith(".")}

results, failed = [], False
for stage in ci.get("stages", ["test"]):
    stage_failed = False
    for name, job in jobs.items():
        if job.get("stage", "test") != stage:
            continue
        if (failed and job.get("when") != "always") or not should_run(job, changed):
            results.append((stage, name, "skipped"))
            continue
        print(f"\n=== {stage} / {name}")
        env = dict(base_env, **{k: str(v) for k, v in (job.get("variables") or {}).items()})
        tries = 1 + int(job.get("retry", 0))
        for attempt in range(1, tries + 1):
            code = run_job(name, job, env)
            if code == 0 or attempt == tries:
                break
            print(f"  attempt {attempt} failed (exit {code}): retrying")
        if code == 0:
            results.append((stage, name, "passed" if attempt == 1 else f"passed on attempt {attempt}"))
        elif job.get("allow_failure"):
            results.append((stage, name, f"failed, allowed (exit {code})"))
        else:
            results.append((stage, name, f"FAILED (exit {code})"))
            stage_failed = True
    failed = failed or stage_failed

print("\n=== Pipeline summary")
for stage, name, result in results:
    print(f"{stage:8} {name:14} {result}")
print("Pipeline", "FAILED" if failed else "passed")
sys.exit(1 if failed else 0)
