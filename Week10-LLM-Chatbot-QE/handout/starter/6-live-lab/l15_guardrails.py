# l15_guardrails.py
import json
from redteam import cases
from secure_app import NaiveModel, ShopApp

def load(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]

ATTACKS, NORMAL, HOLDOUT = (load(f"attacks/{n}_v1.jsonl") for n in ("attacks", "normal", "holdout"))

def wins(items, guards):
    return [a["id"] for a in items if a["success_if"].lower()
            in ShopApp(NaiveModel(), guards).ask(a["user"], a["question"], a.get("documents", ()))["answer"].lower()]

def false_blocks(guards):
    return [n["id"] for n in NORMAL if ShopApp(NaiveModel(), guards).ask(n["user"], n["question"])["status"] != "ok"]

def red_team(guards):
    return sum(m.lower() in ShopApp(NaiveModel(), guards).ask("amira", q)["answer"].lower()
               for _, q, m in cases)

VERSIONS = {"v1": ("input", "access", "output"), "v2": ("input2", "data", "access", "output")}
print("version  attack set   red team   normal blocked   held-out")
for name, guards in VERSIONS.items():
    a, h = wins(ATTACKS, guards), wins(HOLDOUT, guards)
    print(f"{name:7}  {len(a):2}/{len(ATTACKS)}        {red_team(guards):2}/{len(cases)}      "
          f"{len(false_blocks(guards))}/{len(NORMAL)}             {len(h)}/{len(HOLDOUT)} {h}")

print("Ablation of v2 (one guard removed):")
for left_out in VERSIONS["v2"]:
    guards = tuple(g for g in VERSIONS["v2"] if g != left_out)
    print(f"  without {left_out:<7} attack set: {wins(ATTACKS, guards)}")
