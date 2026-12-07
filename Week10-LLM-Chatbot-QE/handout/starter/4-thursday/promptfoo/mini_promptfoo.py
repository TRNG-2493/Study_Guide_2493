# promptfoo/mini_promptfoo.py  - a tiny stand-in runner for part of promptfoo's YAML
import importlib.util, json, os, sys, yaml

HERE = os.path.dirname(os.path.abspath(__file__))
def load(path):                                    # import a Python file named in the config
    spec = importlib.util.spec_from_file_location("m", os.path.join(HERE, path))
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

def check(a, output, vars):
    kind, value = a["type"], a.get("value")
    if kind == "is-json":
        try: json.loads(output); return True
        except json.JSONDecodeError: return False
    if kind == "icontains":     return value.lower() in output.lower()
    if kind == "not-icontains": return value.lower() not in output.lower()
    if kind == "python":        return load(value.replace("file://", "")).get_assert(output, {"vars": vars})["pass"]
    return None                                    # llm-rubric and others need promptfoo itself

if len(sys.argv) < 2:
    sys.exit("usage: python promptfoo/mini_promptfoo.py CONFIG.yaml   (a config in the promptfoo folder)")
name = sys.argv[1]
config = yaml.safe_load(open(os.path.join(HERE, os.path.basename(name)), encoding="utf-8"))
provider = load(config["providers"][0]["id"].replace("file://", ""))
for test in config["tests"]:
    output = provider.call_api(test["vars"]["question"], {}, {"vars": test["vars"]})["output"]
    results = [check(a, output, test["vars"]) for a in config["defaultTest"]["assert"] + test["assert"]]
    verdict = "FAIL" if False in results else "PASS"
    skipped = f" ({results.count(None)} skipped: needs a grader)" if None in results else ""
    print(f"{verdict}  {test['description']}{skipped}")
