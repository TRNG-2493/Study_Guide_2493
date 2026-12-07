"""Offline tests for the Claude Code wiring in shared/llm.py (no claude, no login needed).

    python -m pytest shared
"""
import json
import subprocess

import pytest

import shared.llm as llm


class FakeRun:
    """Stands in for subprocess.run and records what call_llm asked for."""

    def __init__(self, stdout="", returncode=0, stderr=""):
        self.stdout, self.returncode, self.stderr = stdout, returncode, stderr
        self.command = self.input = self.system_text = None

    def __call__(self, command, input, cwd, **kwargs):
        self.command, self.input = command, input
        if "--system-prompt-file" in command:
            with open(command[command.index("--system-prompt-file") + 1], encoding="utf-8") as f:
                self.system_text = f.read()
        return subprocess.CompletedProcess(command, self.returncode, self.stdout, self.stderr)


@pytest.fixture
def claude(monkeypatch):
    monkeypatch.setattr(llm.shutil, "which", lambda name: "/usr/local/bin/claude")
    for name in ("CLAUDE_MODEL", "CLAUDE_BARE", "LLM_VERBOSE", "LLM_PROVIDER"):
        monkeypatch.delenv(name, raising=False)

    def install(**kwargs):
        fake = FakeRun(**kwargs)
        monkeypatch.setattr(llm.subprocess, "run", fake)
        return fake
    return install


def test_reply_comes_from_the_result_field(claude):
    fake = claude(stdout=json.dumps({"type": "result", "is_error": False, "result": '{"ok": true}'}))
    assert llm.call_llm("Return JSON", system="ROLE: tester\nRULES: none") == '{"ok": true}'
    assert fake.command[:4] == ["/usr/local/bin/claude", "-p", "--output-format", "json"]
    assert fake.command[fake.command.index("--tools") + 1] == ""      # no tools: a plain model call
    assert fake.input == "Return JSON"                                # prompt goes in on stdin
    assert fake.system_text == "ROLE: tester\nRULES: none"            # system prompt goes in a file


def test_model_and_bare_mode_come_from_the_environment(claude, monkeypatch):
    monkeypatch.setenv("CLAUDE_MODEL", "sonnet")
    monkeypatch.setenv("CLAUDE_BARE", "1")
    fake = claude(stdout=json.dumps({"is_error": False, "result": "ok"}))
    llm.call_llm("hi")
    assert fake.command[fake.command.index("--model") + 1] == "sonnet"
    assert "--bare" in fake.command and "--system-prompt-file" not in fake.command


def test_not_signed_in_becomes_llm_error(claude):
    claude(stdout=json.dumps({"is_error": True, "result": "Not logged in · Please run /login"}))
    with pytest.raises(llm.LLMError, match="Not logged in"):
        llm.call_llm("hi")


def test_crash_without_json_becomes_llm_error(claude):
    claude(stdout="", returncode=1, stderr="error: unknown option '--max-turns'")
    with pytest.raises(llm.LLMError, match="exit code 1.*unknown option"):
        llm.call_llm("hi")


def test_missing_claude_becomes_llm_error(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setattr(llm.shutil, "which", lambda name: None)
    with pytest.raises(llm.LLMError, match="not found on PATH.*--fake"):
        llm.call_llm("hi")


def test_timeout_becomes_llm_error(claude, monkeypatch):
    def slow(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="claude", timeout=180)
    monkeypatch.setattr(llm.subprocess, "run", slow)
    with pytest.raises(llm.LLMError, match="within 180 seconds"):
        llm.call_llm("hi")


# ---------- LLM_PROVIDER=gemini (Week 9 Day 4) ----------
class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def read(self):
        return self.payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def gemini(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.setattr(llm.time, "sleep", lambda seconds: None)

    def install(*replies):
        calls, queue = [], list(replies)

        def urlopen(request, timeout):
            calls.append(request)
            reply = queue.pop(0)
            if isinstance(reply, Exception):
                raise reply
            return FakeResponse(reply)
        monkeypatch.setattr(llm.urllib.request, "urlopen", urlopen)
        return calls
    return install


def http_error(code, payload):
    import io
    import urllib.error
    return urllib.error.HTTPError("https://example.test", code, "error", {}, io.BytesIO(json.dumps(payload).encode()))


def test_gemini_sends_system_and_prompt_and_returns_text(gemini):
    calls = gemini({"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]})
    assert llm.call_llm("the task", system="the rules") == '{"ok": true}'
    sent = json.loads(calls[0].data)
    assert sent["systemInstruction"]["parts"][0]["text"] == "the rules"
    assert sent["contents"][0]["parts"][0]["text"] == "the task"
    assert calls[0].get_header("X-goog-api-key") == "test-key"
    assert "gemini-2.5-flash:generateContent" in calls[0].full_url


def test_gemini_waits_after_a_rate_limit_then_succeeds(gemini):
    limit = http_error(429, {"error": {"message": "quota", "details": [{"retryDelay": "7s"}]}})
    calls = gemini(limit, {"candidates": [{"content": {"parts": [{"text": "hi"}]}}]})
    assert llm.call_llm("p") == "hi" and len(calls) == 2


def test_gemini_bad_key_is_an_llm_error(gemini):
    gemini(http_error(400, {"error": {"message": "API key not valid"}}))
    with pytest.raises(llm.LLMError, match="API key not valid"):
        llm.call_llm("p")


def test_gemini_without_a_key_is_an_llm_error(gemini, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    with pytest.raises(llm.LLMError, match="GEMINI_API_KEY is not set"):
        llm.call_llm("p")
