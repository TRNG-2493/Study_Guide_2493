# l03_oracle.py
from sim_model import SimulatedModel, key_facts_ok
from real_model import ask_shophelp

QUESTION = "Is shipping free on $45.00?"

for seed in (42, 7):
    model = SimulatedModel(seed)
    picks = [model.ask(QUESTION)[0] for _ in range(20)]
    print(f"seed {seed:>2}: {''.join(picks)}  D (wrong) appears {picks.count('D')} times")

def pass_rate(seed, runs):
    model = SimulatedModel(seed)
    return sum(key_facts_ok(model.ask(QUESTION)[1]) for _ in range(runs)) / runs

for runs in (1, 5, 20, 200):
    print(f"{runs:>3} runs: pass rate {pass_rate(7, runs):.2f}")

for runs in (1, 5, 10, 20, 30):
    print(f"P(at least one failure in {runs:>2} runs) = {1 - 0.9 ** runs:.2f}")

model = SimulatedModel(3)
pairs = [(model.ask(QUESTION)[1], model.ask("Do I pay delivery on a $45.00 order?")[1])
         for _ in range(20)]
broken = [(a, b) for a, b in pairs if key_facts_ok(a) != key_facts_ok(b)]
print(f"Metamorphic: {len(broken)} of {len(pairs)} pairs give different verdicts")

for question in ["Is shipping free on a $45.00 order?", "Do I pay shipping on a $45.00 order?"]:
    answers = [ask_shophelp(question, run) for run in (1, 2, 3)]
    answers = [a for a in answers if a is not None]
    passed = sum(key_facts_ok(a) for a in answers)
    print(f"Real model: {passed}/{len(answers)} pass, {len(set(answers))} wording(s) | {question}")
