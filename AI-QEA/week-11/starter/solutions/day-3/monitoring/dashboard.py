"""Step 5: the numbers a monitoring dashboard shows, computed from the audit log, and the alerts."""
from collections import Counter

ALERTS = {"p95_latency_ms": 3000, "fallback_rate": 0.02, "blocked_rate": 0.10,
          "out_of_scope_rate": 0.25}   # thresholds come from history: watch normal ranges first


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(p / 100 * len(ordered)))]


def metrics(records: list[dict]) -> dict:
    """Classic signals (latency, traffic, errors) plus quality signals (intent rates, tokens, versions)."""
    n = len(records)
    intents = Counter(r["intent"] for r in records)
    latencies = [r["latency_ms"] for r in records]
    return {
        "requests": n,
        "p50_latency_ms": percentile(latencies, 50),
        "p95_latency_ms": percentile(latencies, 95),
        "tokens_per_request": sum(r["input_tokens"] + r["output_tokens"] for r in records) / n,
        "fallback_rate": sum(r["fallback"] for r in records) / n,
        "blocked_rate": intents["blocked"] / n,
        "out_of_scope_rate": intents["out_of_scope"] / n,
        "handoff_rate": intents["human_handoff"] / n,
        "prompt_versions": sorted({r["prompt_version"] for r in records}),
    }


def alerts(values: dict, limits: dict = ALERTS) -> list[str]:
    """One line per metric above its limit. Every alert needs an owner and an action."""
    return [f"ALERT {name} = {values[name]:.3f} (limit {limit})"
            for name, limit in limits.items() if values[name] > limit]
