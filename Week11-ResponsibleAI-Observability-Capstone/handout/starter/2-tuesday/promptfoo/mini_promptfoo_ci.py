# promptfoo/mini_promptfoo_ci.py
"""A small STAND-IN for `promptfoo eval`, so class runs without Node.js. It reads the same config,
calls the same provider and writes the same results shape (results.stats, results.results).
Exit codes copy Promptfoo's: 0 all passed, 100 some tests failed, 1 errors.
Usage: python promptfoo/mini_promptfoo_ci.py output.json"""
import importlib.util
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
out_path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "output.json")
config = yaml.safe_load(open(os.path.join(HERE, "promptfooconfig.yaml"), encoding="utf-8"))
tests = yaml.safe_load(open(os.path.join(HERE, config["tests"].replace("file://", "")), encoding="utf-8"))
spec = importlib.util.spec_from_file_location("provider", os.path.join(HERE, "shophelp_provider.py"))
provider = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provider)


def passes(a, output):
    if a["type"] == "equals":
        return output == a["value"]
    if a["type"] == "icontains":
        return a["value"].lower() in output.lower()
    if a["type"] == "not-icontains":
        return a["value"].lower() not in output.lower()
    raise ValueError(f"assertion type not supported by the stand-in: {a['type']}")


stats, results = {"successes": 0, "failures": 0, "errors": 0}, []
for t in tests:
    reply = provider.call_api(t["vars"]["question"], {}, {"vars": t["vars"]})
    if "error" in reply:
        stats["errors"] += 1
        results.append({"description": t["description"], "success": False, "error": reply["error"]})
        continue
    ok = all(passes(a, reply["output"]) for a in t["assert"])
    stats["successes" if ok else "failures"] += 1
    results.append({"description": t["description"], "success": ok, "output": reply["output"]})
json.dump({"results": {"stats": stats, "results": results}}, open(out_path, "w", encoding="utf-8"), indent=1)
print(f"{stats['successes']} passed, {stats['failures']} failed, {stats['errors']} errors -> {os.path.basename(out_path)}")
sys.exit(1 if stats["errors"] else 100 if stats["failures"] else 0)
