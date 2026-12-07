"""Wrap ShopBot with an audit trail (Week 11 Day 3).

    python monitored_shopbot.py --fake      # simulate traffic into logs/audit.jsonl

Every reply becomes one JSON line: what came in, what went out, which prompt
version, model, and documents were used, and how long and how many tokens it took.
That one record feeds monitoring (dashboard.py), human review (review_queue.py),
and audits.
"""

import hashlib
import json
import pathlib
import sys
import time
import uuid
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import shopbot_path  # noqa: E402,F401

import shopbot  # noqa: E402
from fake_llm import fake_llm  # noqa: E402

LOG = pathlib.Path(__file__).parent / "logs" / "audit.jsonl"
PROMPT_VERSION = hashlib.sha256(shopbot.SYSTEM_PROMPT.encode()).hexdigest()[:12]


def monitored_ask(message, history, session_id, llm=None, model="call_llm"):
    start = time.perf_counter()
    result = shopbot.ask(message, history, llm=llm)
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "trace_id": uuid.uuid4().hex,
        "session": hashlib.sha256(session_id.encode()).hexdigest()[:16],  # pseudonymous
        "model": model,
        "prompt_version": PROMPT_VERSION,
        "message": shopbot.filter_output(message),       # no raw emails or card numbers
        "reply": result["reply"],
        "intent": result["intent"],
        "sources": result["sources"],
        "input_tokens": result["usage"]["input_tokens"],
        "output_tokens": result["usage"]["output_tokens"],
        "latency_ms": round((time.perf_counter() - start) * 1000, 2),
        "redacted": "redacted]" in result["reply"],
        "fallback": "something went wrong" in result["reply"],
    }
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(json.dumps(record) + "\n")
    return result


if __name__ == "__main__" and "--fake" in sys.argv:
    LOG.unlink(missing_ok=True)
    questions = [json.loads(l)["question"]
                 for l in (shopbot_path.SHOPBOT_DIR / "golden.jsonl").read_text().splitlines()]
    for n in range(40):                                   # 40 simulated sessions
        history = []
        for message in questions[n % len(questions):][:3]:
            result = monitored_ask(message, history, f"customer-{n}", llm=fake_llm, model="fake_llm")
            history += [{"role": "user", "content": message},
                        {"role": "assistant", "content": result["reply"]}]
    print(f"wrote {sum(1 for _ in LOG.open())} records to {LOG.name}")
