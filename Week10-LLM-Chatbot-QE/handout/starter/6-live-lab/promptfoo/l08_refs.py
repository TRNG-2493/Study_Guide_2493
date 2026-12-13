# promptfoo/l08_refs.py
import json

def get_assert(output, context):
    refs = json.loads(output).get("policy_refs")
    expected = context["vars"]["refs"]
    ok = isinstance(refs, list) and sorted(refs) == sorted(expected)
    return {"pass": ok, "score": 1.0 if ok else 0.0,
            "reason": "rule IDs match" if ok else f"expected {expected}, got {refs}"}
