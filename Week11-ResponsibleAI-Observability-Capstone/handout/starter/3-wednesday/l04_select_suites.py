# l04_select_suites.py
"""Regression strategy as code: which AI suites run, for which event and which changed files."""
import fnmatch

IMPACT = {
    "prompts/*":            {"golden", "rai", "security", "drift"},
    "store_policy.md":      {"golden", "rai", "drift"},
    "config.json":          {"golden", "rai", "security", "drift"},
    "golden/*":             {"golden"},
    "hostile_inputs.jsonl": {"rai"},
    "variants/*":           {"rai"},
    "attacks/*":            {"security"},
    "recordings/*":         {"golden", "rai", "security"},
}
SMOKE = {"golden:smoke", "security:smoke"}

def select(event, changed):
    if event == "schedule":
        return ["golden", "rai", "security", "drift", "live-canary"]
    suites = set(SMOKE)
    for path in changed:
        for pattern, affected in IMPACT.items():
            if fnmatch.fnmatch(path, pattern):
                suites |= affected
    unknown = [p for p in changed if not any(fnmatch.fnmatch(p, pat) for pat in IMPACT)]
    if event == "merge_request" and unknown:
        suites |= {"golden", "rai", "security"}
    suites -= {s for s in SMOKE if s.split(":")[0] in suites}
    return sorted(suites)

if __name__ == "__main__":
    examples = [("push", ["README.md"]),
                ("push", ["attacks/attacks_ci.jsonl"]),
                ("merge_request", ["prompts/shophelp_v2.1.txt"]),
                ("merge_request", ["api/routes.py"]),
                ("schedule", [])]
    for event, changed in examples:
        print(f"{event:14} {str(changed):30} -> {select(event, changed)}")
