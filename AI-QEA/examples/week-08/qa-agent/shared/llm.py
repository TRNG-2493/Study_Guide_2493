"""call_llm(): send one prompt to the model and return its reply as text.

The model is Claude Code, run as `claude -p` with no tools, so it behaves like a
plain model: it only sees the prompt and cannot touch your files. You must have
Claude Code installed and signed in. Offline runs use --fake and never call this.
(A short version of the repo's shared/llm.py, which adds options for CI.)
"""
import json
import os
import shutil
import subprocess
import tempfile


class LLMError(RuntimeError):
    """The model call itself failed: not installed, not signed in, timeout."""


def call_llm(prompt: str, *, system: str | None = None, temperature: float = 0.0) -> str:
    claude = shutil.which("claude")
    if claude is None:
        raise LLMError("Claude Code (`claude`) was not found. Install it, or run with --fake.")

    with tempfile.TemporaryDirectory() as folder:      # empty folder: no project files loaded
        command = [claude, "-p", "--output-format", "json",
                   "--tools", "", "--max-turns", "1", "--no-session-persistence"]
        if system:
            system_file = os.path.join(folder, "system.txt")
            with open(system_file, "w", encoding="utf-8") as f:
                f.write(system)
            command += ["--system-prompt-file", system_file]
        try:
            done = subprocess.run(command, input=prompt, capture_output=True, text=True,
                                  encoding="utf-8", cwd=folder, timeout=180)
        except subprocess.TimeoutExpired as err:
            raise LLMError("Claude Code did not reply within 180 seconds") from err

    try:
        result = json.loads(done.stdout)
    except json.JSONDecodeError:
        raise LLMError(f"Claude Code failed: {(done.stderr or done.stdout)[:300]}") from None
    if result.get("is_error"):
        raise LLMError(f"Claude Code returned an error: {result.get('result')}")
    return result["result"]
