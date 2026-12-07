# env_run.py
"""Run a command with extra environment variables, the same way on Windows, macOS and Linux.
Example: python env_run.py SHOP_LLM_MODE=live SHOP_LLM_LATEST=shop-llm-2026-11 -- python l04_evaluate.py v2.0"""
import os
import subprocess
import sys

split = sys.argv.index("--")
env = dict(os.environ)
for pair in sys.argv[1:split]:
    name, value = pair.split("=", 1)
    env[name] = value
command = [sys.executable if part == "python" else part for part in sys.argv[split + 1:]]
sys.exit(subprocess.run(command, env=env).returncode)
