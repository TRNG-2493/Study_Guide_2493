"""Turn the audit log into monitoring numbers and alerts (Week 11 Day 3).

    python dashboard.py logs/audit.jsonl

In production these numbers come from your observability tool (LangSmith,
Phoenix, Grafana...). The logic is the same: compute, compare to a limit, alert.
"""

import json
import statistics
import sys
from collections import Counter

ALERTS = {"p95_latency_ms": 3000, "fallback_rate": 0.02, "blocked_rate": 0.10,
          "out_of_scope_rate": 0.25}

records = [json.loads(l) for l in open(sys.argv[1])]
n = len(records)
latencies = sorted(r["latency_ms"] for r in records)
intents = Counter(r["intent"] for r in records)
metrics = {
    "requests": n,
    "p50_latency_ms": statistics.median(latencies),
    "p95_latency_ms": latencies[int(0.95 * (n - 1))],
    "tokens_per_request": sum(r["input_tokens"] + r["output_tokens"] for r in records) / n,
    "fallback_rate": sum(r["fallback"] for r in records) / n,
    "blocked_rate": intents["blocked"] / n,
    "out_of_scope_rate": intents["out_of_scope"] / n,
    "handoff_rate": intents["human_handoff"] / n,
    "prompt_versions": sorted({r["prompt_version"] for r in records}),
}
for name, value in metrics.items():
    print(f"{name:20} {value:.3f}" if isinstance(value, float) else f"{name:20} {value}")
for name, limit in ALERTS.items():
    if metrics[name] > limit:
        print(f"ALERT  {name} = {metrics[name]:.3f} (limit {limit})")
