"""Check that live mode works before class: one tiny call through call_llm().

    python scripts/check_llm.py                 # uses Claude Code (claude -p)
    CLAUDE_MODEL=sonnet python scripts/check_llm.py

Prints the reply and how long it took, or tells you what to fix.
If this fails, every example still runs offline with --fake.
"""
import pathlib
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from shared.llm import LLMError, call_llm  # noqa: E402

exe = shutil.which("claude")
if exe:
    version = subprocess.run([exe, "--version"], capture_output=True, text=True,
                             stdin=subprocess.DEVNULL, timeout=30).stdout.strip()
    print(f"Claude Code found: {exe} ({version})")

started = time.monotonic()
try:
    reply = call_llm('Reply with exactly this JSON and nothing else: {"status": "ok"}',
                     system="You are a JSON API. Reply with JSON only.")
except LLMError as err:
    print(f"FAILED: {err}")
    print("Fix: install Claude Code, run `claude` once to sign in, then try again.")
    sys.exit(1)

print(f"Reply in {time.monotonic() - started:.1f}s: {reply.strip()}")
print("Live mode works. Run any example without --fake to use Claude Code.")
