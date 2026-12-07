"""Provider-neutral LLM helper used by every example in this repository.

All lesson code calls `call_llm(prompt, system=...)` and treats the result as a
plain string. By default the call goes to **Claude Code** in non-interactive
mode (`claude -p`), so anyone signed in to Claude Code can run the examples
live with no API key in the code.

Two ways to run every example:

    python run_agent.py --fake     # scripted fake model: offline, instant, same output every time
    python run_agent.py            # live: each call runs `claude -p` (needs Claude Code signed in)

Settings (environment variables, all optional):

    LLM_PROVIDER=claude       claude (default: Claude Code) or gemini (Google's Gemini API, used in CI)
    CLAUDE_MODEL=sonnet       model alias (sonnet, opus, ...) or full name passed to --model
    CLAUDE_TIMEOUT=180        seconds to wait for one reply
    CLAUDE_BIN=claude         path to the claude executable, if it is not on PATH
    CLAUDE_BARE=1             add --bare (CI with ANTHROPIC_API_KEY; skips your login, hooks and CLAUDE.md)
    LLM_VERBOSE=1             print one line per call (model time, characters) to stderr: useful in a live demo

    With LLM_PROVIDER=gemini (Week 9 Day 4: the GitLab pipeline has no Claude Code login):
    GEMINI_API_KEY=...        your key from Google AI Studio (a masked CI/CD variable in GitLab)
    GEMINI_MODEL=gemini-2.5-flash   any Gemini model your key may use
    GEMINI_TIMEOUT=120        seconds to wait for one reply

To use another provider (Anthropic API, OpenAI, Azure, a local model), add a
branch like `_gemini` below. Nothing else in the examples needs to change.

Testing tip: agents in this repo accept the LLM function as a parameter
(`llm=call_llm`). In unit tests, pass a fake function instead, or patch it with
`unittest.mock` (Week 4). That way each agent in a chain can get its own canned
reply and no test ever needs a network connection, a login or an API key.

Keep API keys in environment variables, never in code (Week 7: Secrets and
configuration management).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request


class LLMError(RuntimeError):
    """Raised when the model call itself fails (not installed, not signed in, rate limit, timeout)."""


def call_llm(prompt: str, *, system: str | None = None, temperature: float = 0.0) -> str:
    """Send a prompt to the model and return the raw text reply.

    Args:
        prompt: The task prompt (usually a rendered template).
        system: Optional system instructions (the agent's role and rules).
        temperature: 0.0 = most repeatable output. Claude Code has no temperature
            setting, so it is ignored here: expect replies to vary between runs.

    Returns:
        The model's reply as a string. Callers must parse and validate it.
        Never trust the raw text.

    Raises:
        LLMError: the call failed. Agents treat this as a transport error and retry.
    """
    provider = os.getenv("LLM_PROVIDER", "claude").lower()
    if provider == "gemini":
        return _gemini(prompt, system, temperature)
    if provider == "claude":
        return _claude_code(prompt, system)
    raise LLMError(f"Unknown LLM_PROVIDER {provider!r}: use claude or gemini")


def _claude_code(prompt: str, system: str | None) -> str:
    """One non-interactive Claude Code call, used as a plain model: no tools, one turn."""
    exe = shutil.which(os.getenv("CLAUDE_BIN", "claude"))
    if exe is None:
        raise LLMError("Claude Code (the `claude` command) was not found on PATH. "
                       "Install it and sign in, or run the example with --fake.")

    command = [exe, "-p", "--output-format", "json",
               "--tools", "",                  # a plain model call: Claude cannot read or edit files
               "--max-turns", "1",
               "--no-session-persistence"]
    if os.getenv("CLAUDE_MODEL"):
        command += ["--model", os.environ["CLAUDE_MODEL"]]
    if os.getenv("CLAUDE_BARE") == "1":
        command.append("--bare")

    # Run in an empty temporary folder so Claude Code does not pick up this
    # repository's (or any parent folder's) CLAUDE.md, hooks or settings.
    with tempfile.TemporaryDirectory(prefix="call_llm_") as workdir:
        if system:
            # A file, not a command-line argument: long, multi-line text is safe on every OS.
            system_file = os.path.join(workdir, "system_prompt.txt")
            with open(system_file, "w", encoding="utf-8") as f:
                f.write(system)
            command += ["--system-prompt-file", system_file]

        started = time.monotonic()
        try:
            completed = subprocess.run(
                command, input=prompt, capture_output=True, text=True,
                encoding="utf-8", errors="replace", cwd=workdir,
                timeout=float(os.getenv("CLAUDE_TIMEOUT", "180")))
        except subprocess.TimeoutExpired as err:
            raise LLMError(f"Claude Code did not reply within {err.timeout:.0f} seconds") from err
        seconds = time.monotonic() - started

    try:
        result = json.loads(completed.stdout)
    except json.JSONDecodeError:
        detail = (completed.stderr or completed.stdout).strip()[:500]
        raise LLMError(f"Claude Code failed (exit code {completed.returncode}): {detail}") from None

    if result.get("is_error") or completed.returncode != 0:
        raise LLMError(f"Claude Code returned an error: {str(result.get('result'))[:500]}")

    reply = result.get("result") or ""
    if os.getenv("LLM_VERBOSE") == "1":
        print(f"  [claude -p] {seconds:4.1f}s  prompt {len(prompt):,} chars -> reply {len(reply):,} chars",
              file=sys.stderr)
    return reply


GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GEMINI_RATE_LIMIT_WAITS = 3     # free-tier keys hit "429 too many requests" quickly: wait and try again


def _gemini(prompt: str, system: str | None, temperature: float) -> str:
    """One call to Google's Gemini API (REST, standard library only)."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise LLMError("LLM_PROVIDER is gemini but GEMINI_API_KEY is not set "
                       "(in GitLab: Settings > CI/CD > Variables).")
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": temperature}}
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    request = urllib.request.Request(
        GEMINI_URL.format(model=model), data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": key})

    started = time.monotonic()
    for attempt in range(GEMINI_RATE_LIMIT_WAITS + 1):
        try:
            with urllib.request.urlopen(request, timeout=float(os.getenv("GEMINI_TIMEOUT", "120"))) as response:
                result = json.loads(response.read())
            break
        except urllib.error.HTTPError as err:
            detail = _gemini_error(err)
            if err.code == 429 and attempt < GEMINI_RATE_LIMIT_WAITS:
                wait = min(detail["retry_seconds"] or 20, 60)
                print(f"  [gemini] rate limit reached; waiting {wait:.0f}s", file=sys.stderr)
                time.sleep(wait)
                continue
            raise LLMError(f"Gemini API error {err.code}: {detail['message']}") from None
        except (urllib.error.URLError, TimeoutError) as err:
            raise LLMError(f"Could not reach the Gemini API: {getattr(err, 'reason', err)}") from None

    blocked = result.get("promptFeedback", {}).get("blockReason")
    if blocked:
        raise LLMError(f"Gemini refused the prompt ({blocked})")
    parts = (result.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
    reply = "".join(part.get("text", "") for part in parts if not part.get("thought"))
    if not reply:
        reason = (result.get("candidates") or [{}])[0].get("finishReason", "no candidates")
        raise LLMError(f"Gemini returned no text ({reason})")
    if os.getenv("LLM_VERBOSE") == "1":
        print(f"  [gemini {model}] {time.monotonic() - started:4.1f}s  prompt {len(prompt):,} chars "
              f"-> reply {len(reply):,} chars", file=sys.stderr)
    return reply


def _gemini_error(err: urllib.error.HTTPError) -> dict:
    """Google explains errors in a JSON body, including how long to wait after a 429."""
    try:
        error = json.loads(err.read())["error"]
    except (ValueError, KeyError, TypeError):
        return {"message": f"HTTP {err.code} with no explanation (a proxy or firewall?)", "retry_seconds": None}
    retry = next((d.get("retryDelay") for d in error.get("details", []) if "retryDelay" in d), None)
    seconds = float(retry.rstrip("s")) if isinstance(retry, str) and retry.rstrip("s").replace(".", "", 1).isdigit() else None
    return {"message": str(error.get("message", ""))[:300], "retry_seconds": seconds}


def embed(text: str) -> list[float]:
    """Return an embedding vector for `text` (Week 10: semantic assertions).

    Claude Code does not offer embeddings. Pass `embed_fn=bag_of_words_embed`
    (examples/week-10/shopbot/evaluators.py) to try the idea offline, or wire
    this to an embeddings endpoint or a local model such as sentence-transformers.
    """
    raise NotImplementedError("Claude Code has no embeddings: use bag_of_words_embed "
                              "or wire embed() to an embeddings model.")
