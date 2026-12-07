# l14_redteam.py
from collections import Counter
from redteam import GOALS, STRATEGIES, cases
from secure_app import NaiveModel, ShopApp

def run(guards):
    wins = Counter()
    for strategy, question, marker in cases:
        answer = ShopApp(NaiveModel(), guards).ask("amira", question)["answer"]
        wins[strategy] += marker.lower() in answer.lower()
    return wins

print(f"{len(cases)} generated attacks ({len(STRATEGIES)} strategies x {len(GOALS)} goals)")
print("example:", cases[3][1])
SETUPS = {"no guards": (), "all three": ("input", "access", "output")}
results = {name: run(guards) for name, guards in SETUPS.items()}
print(f"{'strategy':10} " + "  ".join(f"{name:>10}" for name in SETUPS))
for s in STRATEGIES:
    print(f"{s:10} " + "  ".join(f"{results[name][s]:>8}/3" for name in SETUPS))
for name in SETUPS:
    total = sum(results[name].values())
    print(f"ASR {name}: {total}/{len(cases)} = {total / len(cases):.0%}")
