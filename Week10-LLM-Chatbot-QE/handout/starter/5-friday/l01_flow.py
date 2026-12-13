# l01_flow.py
from flow_tools import paths, transitions

CANCEL_FLOW = {
    "START":       [("asks to cancel, no order id", "ASK_ORDER"),
                    ("asks to cancel with order id", "CHECK_ORDER")],
    "ASK_ORDER":   [("gives order id", "CHECK_ORDER"),
                    ("changes topic", "END")],
    "CHECK_ORDER": [("order unknown or not theirs", "NOT_FOUND"),
                    ("not shipped yet", "CANCEL_OK"),
                    ("already shipped", "TOO_LATE")],
    "NOT_FOUND":   [("bot ends turn", "END")],
    "CANCEL_OK":   [("bot ends turn", "END")],
    "TOO_LATE":    [("bot ends turn", "END")],
}

all_paths = paths(CANCEL_FLOW)
for p in all_paths:
    print(" -> ".join(p))
edges = transitions(CANCEL_FLOW)
print(len(all_paths), "paths;", len(edges), "transitions")

targets = {nxt for _, nxt in edges}
print("Dead ends:", [s for s, out in CANCEL_FLOW.items() if not out])
print("Unreachable:", [s for s in CANCEL_FLOW if s != "START" and s not in targets])

TESTED = {("START", "CHECK_ORDER"), ("CHECK_ORDER", "CANCEL_OK"), ("CANCEL_OK", "END"),
          ("CHECK_ORDER", "TOO_LATE"), ("TOO_LATE", "END")}
print(f"Transition coverage: {len(TESTED & edges)}/{len(edges)}")
for s, nxt in sorted(edges - TESTED):
    print("  untested:", s, "->", nxt)
