"""Step 5: what one evaluation run costs: tokens, money and time."""
import math
import time


def percentile(values: list[float], p: float) -> float:
    """The value that p% of the values are at or below (nearest-rank method)."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def cost_report(rows: list[dict], ask, input_price: float, output_price: float) -> dict:
    """Tokens and latency per golden question, and the cost of the whole run.

    Prices are USD per million tokens, from your provider's pricing page.
    """
    per_row = []
    for row in rows:
        start = time.perf_counter()
        usage = ask(row["question"])["usage"]
        per_row.append({"id": row["id"], **usage, "latency_ms": (time.perf_counter() - start) * 1000})
    tokens_in = sum(r["input_tokens"] for r in per_row)
    tokens_out = sum(r["output_tokens"] for r in per_row)
    latencies = [r["latency_ms"] for r in per_row]
    return {"rows": per_row, "input_tokens": tokens_in, "output_tokens": tokens_out,
            "cost_usd": tokens_in / 1e6 * input_price + tokens_out / 1e6 * output_price,
            "p50_ms": percentile(latencies, 50), "p95_ms": percentile(latencies, 95)}
