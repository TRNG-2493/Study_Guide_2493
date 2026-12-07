# l07_monitor.py
"""Daily production metrics from the traces, and simple alert rules."""
from collections import defaultdict
from tracing import day_of, load_spans

PRICE_IN, PRICE_OUT = 0.15 / 1e6, 0.60 / 1e6          # USD per token, illustrative

def p95(values):
    values = sorted(values)
    return values[max(0, int(round(0.95 * len(values))) - 1)]

def daily(spans):
    days = defaultdict(lambda: {"n": 0, "error": 0, "refused": 0, "filtered": 0, "lat": [],
                                "in": 0, "out": 0, "models": set()})
    for s in spans:
        d = days[day_of(s)]
        if s["parent_id"] is None:
            d["n"] += 1
            status = s["attributes"]["app.status"]
            if status in ("error", "refused", "filtered"):
                d[status] += 1
            d["lat"].append(s["end_ms"] - s["start_ms"])
        elif s["name"] == "llm.call":
            d["in"] += s["attributes"].get("gen_ai.usage.input_tokens", 0)
            d["out"] += s["attributes"].get("gen_ai.usage.output_tokens", 0)
            if "gen_ai.response.model" in s["attributes"]:
                d["models"].add(s["attributes"]["gen_ai.response.model"])
    return [{"day": day, "requests": d["n"], "error_rate": d["error"] / d["n"],
             "refusal_rate": d["refused"] / d["n"], "filter_rate": d["filtered"] / d["n"],
             "p95_ms": p95(d["lat"]), "cost_usd": d["in"] * PRICE_IN + d["out"] * PRICE_OUT,
             "models": sorted(d["models"])} for day, d in sorted(days.items())]

def alerts(rows, baseline_days=3):
    base = rows[:baseline_days]
    base_refusal = sum(r["refusal_rate"] for r in base) / len(base)
    base_p95 = sum(r["p95_ms"] for r in base) / len(base)
    found = []
    for i, r in enumerate(rows):
        if r["error_rate"] > 0.05:
            found.append((r["day"], "error rate", f"{r['error_rate']:.0%} > 5%"))
        if r["filter_rate"] > 0.02:
            found.append((r["day"], "filter rate", f"{r['filter_rate']:.0%} > 2%"))
        if r["refusal_rate"] > base_refusal + 0.10:
            found.append((r["day"], "refusal rate", f"{r['refusal_rate']:.0%} vs baseline {base_refusal:.0%}"))
        if r["p95_ms"] > base_p95 * 1.2:
            found.append((r["day"], "p95 latency", f"{r['p95_ms']} ms vs baseline {base_p95:.0f} ms"))
        if i and r["models"] != rows[i - 1]["models"]:
            found.append((r["day"], "model changed", f"{rows[i - 1]['models']} -> {r['models']}"))
    return found

if __name__ == "__main__":
    rows = daily(load_spans())
    print(f"{'day':11}{'req':>4}{'errors':>8}{'refused':>9}{'filtered':>10}{'p95 ms':>8}{'cost $':>9}")
    for r in rows:
        print(f"{r['day']:11}{r['requests']:>4}{r['error_rate']:>8.0%}{r['refusal_rate']:>9.0%}"
              f"{r['filter_rate']:>10.0%}{r['p95_ms']:>8}{r['cost_usd']:>9.4f}")
    for day, name, detail in alerts(rows):
        print(f"ALERT {day} {name}: {detail}")
