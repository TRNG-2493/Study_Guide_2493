"""Step 3: wrap ShopBot with an audit trail: one JSON line per reply.

Every record says what came in, what went out, with which model, prompt version
and documents, how long it took and how many tokens it used. The same record
feeds the dashboard, the review queue and audits.
"""
import hashlib
import json
import pathlib
import time
import uuid
from datetime import datetime, timezone

from shopbot.bot import ask
from shopbot.guardrails import filter_output
from shopbot.reply import SYSTEM_PROMPT

LOG = pathlib.Path("logs/audit.jsonl")
PROMPT_VERSION = hashlib.sha256(SYSTEM_PROMPT.encode()).hexdigest()[:12]   # changes when the prompt changes


def monitored_ask(message: str, history: list[dict], session_id: str, llm=None,
                  model: str = "call_llm", log=LOG) -> dict:
    """ShopBot's ask(), plus one audit record appended to the log."""
    start = time.perf_counter()
    result = ask(message, history, llm=llm)
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "trace_id": uuid.uuid4().hex,
        "session": hashlib.sha256(session_id.encode()).hexdigest()[:16],   # pseudonymous
        "model": model,
        "prompt_version": PROMPT_VERSION,
        "message": filter_output(message),                # no raw emails or card numbers
        "reply": result["reply"],
        "intent": result["intent"],
        "sources": result["sources"],
        "input_tokens": result["usage"]["input_tokens"],
        "output_tokens": result["usage"]["output_tokens"],
        "latency_ms": round((time.perf_counter() - start) * 1000, 2),
        "redacted": "redacted]" in result["reply"],
        "fallback": "something went wrong" in result["reply"],
    }
    log = pathlib.Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as f:                # append-only
        f.write(json.dumps(record) + "\n")
    return result


def read_log(log=LOG) -> list[dict]:
    return [json.loads(line) for line in pathlib.Path(log).read_text(encoding="utf-8").splitlines() if line]
