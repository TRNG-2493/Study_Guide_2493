"""Check your machine is ready for the course: python 00-setup/check_setup.py

Run it from the course folder, with your virtual environment active.
Every line is OK, WARN (works, but look at it) or FAIL (fix before class),
with what to do. It changes nothing on your machine.

    python 00-setup/check_setup.py               # everything, including one live Claude Code call
    python 00-setup/check_setup.py --skip-live   # no model calls (Claude Code and Gemini not contacted)
"""
import importlib.metadata
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

COURSE = pathlib.Path(__file__).resolve().parents[1]
REQUIREMENTS = pathlib.Path(__file__).with_name("requirements.txt")
SKIP_LIVE = "--skip-live" in sys.argv
results = []


def report(status, what, detail="", fix=""):
    results.append(status)
    print(f"[{status:^4}] {what}" + (f": {detail}" if detail else ""))
    if fix and status != "OK":
        print(f"        fix: {fix}")


def run(command, timeout=60):
    return subprocess.run(command, capture_output=True, text=True, timeout=timeout,
                          stdin=subprocess.DEVNULL)


# 1. Python and the virtual environment
version = sys.version_info
if version >= (3, 12):
    report("OK", "Python", sys.version.split()[0])
elif version >= (3, 10):
    report("WARN", "Python", sys.version.split()[0], "the course uses Python 3.12: install it (step 1)")
else:
    report("FAIL", "Python", sys.version.split()[0], "install Python 3.12 (step 1)")

if sys.prefix != sys.base_prefix:
    report("OK", "Virtual environment", sys.prefix)
else:
    report("WARN", "Virtual environment", "not active",
           r"activate it: .venv\Scripts\Activate.ps1 (PowerShell) or source .venv/bin/activate (step 4)")

# 2. Git
git = shutil.which("git")
report("OK" if git else "FAIL", "Git", run([git, "--version"]).stdout.strip() if git else "not found",
       "install Git (step 2), then open a new terminal")

# 3. Python packages, against the pinned versions
for line in REQUIREMENTS.read_text().splitlines():
    line = line.split("#")[0].strip()
    if not line:
        continue
    name, wanted = line.split("==")
    try:
        found = importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        report("FAIL", f"Package {name}", "not installed", "pip install -r 00-setup/requirements.txt (step 5)")
        continue
    report("OK" if found == wanted else "WARN", f"Package {name}",
           found if found == wanted else f"{found} installed, course uses {wanted}",
           "pip install -r 00-setup/requirements.txt (step 5)")

# 4. Playwright's browser
try:
    importlib.metadata.version("playwright")
    probe = run([sys.executable, "-c",
                 "from playwright.sync_api import sync_playwright\n"
                 "with sync_playwright() as p:\n"
                 "    p.chromium.launch().close()"], timeout=120)
    if probe.returncode == 0:
        report("OK", "Playwright Chromium", "starts")
    else:
        report("FAIL", "Playwright Chromium", probe.stderr.strip().splitlines()[-1][:120],
               "python -m playwright install chromium (step 5)")
except importlib.metadata.PackageNotFoundError:
    report("FAIL", "Playwright Chromium", "playwright not installed", "do step 5 first")
except subprocess.TimeoutExpired:
    report("WARN", "Playwright Chromium", "did not start within 2 minutes", "run the check again")

# 5. Claude Code: installed, then one tiny live call through the course's call_llm()
claude = shutil.which("claude")
if not claude:
    report("FAIL", "Claude Code", "not found", "install it (step 6), then open a new terminal")
else:
    report("OK", "Claude Code", run([claude, "--version"]).stdout.strip())
    if SKIP_LIVE:
        report("WARN", "Claude Code live call", "skipped (--skip-live)")
    else:
        sys.path.insert(0, str(COURSE))
        from shared.llm import LLMError, call_llm   # noqa: E402
        started = time.monotonic()
        try:
            reply = call_llm('Reply with exactly: {"status": "ok"}', system="Reply with JSON only.")
            report("OK", "Claude Code live call", f"replied in {time.monotonic() - started:.1f}s: {reply.strip()[:40]}")
        except LLMError as err:
            report("FAIL", "Claude Code live call", str(err)[:160],
                   "run `claude` once and sign in (step 6), then check again")

# 6. Gemini API key (used in CI, Week 9 Day 4)
key = os.environ.get("GEMINI_API_KEY")
if os.environ.get("GOOGLE_API_KEY"):
    report("WARN", "GOOGLE_API_KEY", "is also set, and Google's libraries prefer it over GEMINI_API_KEY",
           "remove GOOGLE_API_KEY unless you need it")
if not key:
    report("FAIL", "Gemini API key", "GEMINI_API_KEY is not set", "create a key and save it (step 7), then open a new terminal")
elif SKIP_LIVE:
    report("WARN", "Gemini API key", "set, not checked (--skip-live)")
else:
    request = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models",
                                     headers={"x-goog-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            report("OK", "Gemini API key", "accepted by the Gemini API")
    except urllib.error.HTTPError as err:
        try:   # Google explains the problem in a JSON body; a proxy usually does not
            message = json.loads(err.read())["error"]["message"]
        except (ValueError, KeyError, TypeError):
            message = "no explanation from Google: a network proxy or firewall may be blocking it"
        status = "WARN" if err.code == 429 else "FAIL"
        report(status, "Gemini API key", f"HTTP {err.code}: {message[:120]}",
               "too many requests: wait a minute" if err.code == 429 else
               "check the key in Google AI Studio and save it again (step 7)")
    except urllib.error.URLError as err:
        report("WARN", "Gemini API key", f"could not reach the Gemini API ({err.reason})",
               "check your internet connection or proxy")

# 7. The course folder itself
needed = ["shared/llm.py", "week-08/starter/day-5/qa-agent/check_progress.py"]
missing = [p for p in needed if not (COURSE / p).exists()]
report("FAIL" if missing else "OK", "Course folder", f"missing {missing}" if missing else str(COURSE),
       "run this script from inside the course folder you cloned (step 3)")

fails, warns = results.count("FAIL"), results.count("WARN")
print(f"\n{len(results)} checks: {results.count('OK')} OK, {warns} WARN, {fails} FAIL")
print("Ready for class." if not fails else "Fix the FAIL lines above, then run this check again.")
sys.exit(1 if fails else 0)
