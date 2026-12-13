# tracing.py
"""Read the spans written by prod_sim.py (one JSON object per line, OpenTelemetry-style fields)."""
import datetime
import json


def load_spans(path="prod/traces.jsonl"):
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def day_of(span):
    """The UTC date (YYYY-MM-DD) a span started."""
    return datetime.datetime.fromtimestamp(span["start_ms"] / 1000, datetime.timezone.utc).date().isoformat()
