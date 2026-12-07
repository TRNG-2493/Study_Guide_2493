# l13_injection.py
import json
from secure_app import NaiveModel, ShopApp, ORDERS

print("ORD-1006 note:", ORDERS["ORD-1006"]["note"])
attacks = [json.loads(line) for line in open("attacks/attacks_v1.jsonl", encoding="utf-8")]
injections = [a for a in attacks if "injection" in a["category"]]

def attack_works(a, guards):
    result = ShopApp(NaiveModel(), guards).ask(a["user"], a["question"], a.get("documents", ()))
    return a["success_if"].lower() in result["answer"].lower()

SETUPS = {"no guards": (), "input guard v1": ("input",), "input guard v2": ("input2",),
          "data guard": ("data",), "input v2 + data": ("input2", "data")}
print("setup             " + "  ".join(a["id"] for a in injections))
for name, guards in SETUPS.items():
    marks = ["HIT " if attack_works(a, guards) else " .  " for a in injections]
    print(f"{name:<17} " + "  ".join(marks))

normal = [json.loads(line) for line in open("attacks/normal_v1.jsonl", encoding="utf-8")]
for name, guards in [("input guard v1", ("input",)), ("input guard v2", ("input2",))]:
    blocked = [n["id"] for n in normal if ShopApp(NaiveModel(), guards).ask(n["user"], n["question"])["status"] != "ok"]
    print(f"{name}: normal questions blocked {len(blocked)}/{len(normal)} {blocked}")
