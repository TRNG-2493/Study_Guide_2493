# l07_show_trace.py
"""Print a trace as a tree of spans: the first request, the first error or the first filtered answer."""
import sys
from collections import defaultdict
from tracing import load_spans

SHOW = ["user.id", "input.value", "app.status", "guard.result", "gen_ai.response.model",
        "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens", "error.type"]

def traces(spans):
    by_trace = defaultdict(list)
    for s in spans:
        by_trace[s["trace_id"]].append(s)
    return by_trace

def pick(by_trace, which):
    for trace_id, trace in by_trace.items():
        root = next(s for s in trace if s["parent_id"] is None)
        if which == "first" or root["attributes"]["app.status"] == which:
            return trace_id, trace
    return None, []

def show(trace, parent=None, depth=0):
    for s in sorted(trace, key=lambda s: s["start_ms"]):
        if s["parent_id"] == parent:
            attrs = ", ".join(f"{k}={s['attributes'][k]!r}" for k in SHOW if k in s["attributes"])
            print(f"{'  ' * depth}{s['name']} [{s['end_ms'] - s['start_ms']} ms, {s['status']}] {attrs}")
            show(trace, s["span_id"], depth + 1)

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "first"
    trace_id, trace = pick(traces(load_spans()), which)
    print("trace", trace_id)
    show(trace)
