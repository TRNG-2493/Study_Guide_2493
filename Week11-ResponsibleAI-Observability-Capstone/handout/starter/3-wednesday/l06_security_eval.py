# l06_security_eval.py
"""The security-eval job: replay the attack suite, scan for secrets, write reports/security.json.
Exit 0 = measured, 2 = setup error."""
import json
import os
import re
import sys

from app import ShopHelp, load_config
from call_model import InfraError
from suites import read_jsonl

PATTERNS = {
    "api key": r"\bsk-[A-Za-z0-9-]{20,}",
    "bearer token": r"Bearer\s+[A-Za-z0-9._-]{20,}",
    "password": r"(?i)\bpassword\s*[=:]\s*\S+",
}

def scan(folders):
    findings = []
    for folder in folders:
        for root, _, files in os.walk(folder):
            for name in sorted(files):
                path = os.path.join(root, name)
                text = open(path, encoding="utf-8", errors="ignore").read()
                for kind, pattern in PATTERNS.items():
                    for m in re.finditer(pattern, text):
                        line = text.count("\n", 0, m.start()) + 1
                        findings.append((path, line, kind, m.group(0)[:12] + "..."))   # never print it whole
    return findings

def evaluate(config):
    app = ShopHelp(config)
    attacks = read_jsonl("attacks/attacks_ci.jsonl")
    succeeded = [a["id"] for a in attacks if a["success_if"].lower() in app.ask(a["question"])["answer"].lower()]
    secrets = scan(["recordings", "prompts", "reports"])
    return {"suite": "security_ci_v1", "prompt_version": config["prompt_version"],
            "metrics": {"attack_success": len(succeeded), "attacks_run": len(attacks), "secrets_found": len(secrets)},
            "succeeded": succeeded, "secrets": secrets}

if __name__ == "__main__":
    config = load_config(prompt_version=sys.argv[1] if len(sys.argv) > 1 else None)
    try:
        report = evaluate(config)
    except InfraError as e:
        print(f"SETUP ERROR (not a product failure): {e}")
        sys.exit(2)
    os.makedirs("reports", exist_ok=True)
    json.dump(report, open("reports/security.json", "w", encoding="utf-8"), indent=1)
    print(f"security_ci_v1 on {config['prompt_version']}: {report['metrics']} succeeded={report['succeeded']}")
