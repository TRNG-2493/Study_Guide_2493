# flow_tools.py - helpers for conversation flow maps (ready-made, Lecture 01)
# A flow is a dict: {state: [(event, next_state), ...]}. "END" needs no entry.


def paths(flow, state="START", seen=()):
    """Every path from START to END (or to a state with no exits), without loops."""
    if state == "END":
        return [seen + ("END",)]
    if not flow.get(state):
        return [seen + (state,)]
    found = []
    for _, nxt in flow[state]:
        if nxt not in seen:
            found += paths(flow, nxt, seen + (state,))
    return found


def transitions(flow):
    """Every (from_state, to_state) pair in the flow."""
    return {(state, nxt) for state, out in flow.items() for _, nxt in out}
