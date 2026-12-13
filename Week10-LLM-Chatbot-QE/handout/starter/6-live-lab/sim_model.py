# sim_model.py
import random

REPLIES = {   # illustrative replies to "Is shipping free on a $45.00 order?" (D is wrong)
    "A": "No. Orders under $50.00 pay $4.99 for standard shipping.",
    "B": "Shipping isn't free for $45.00. You'll pay $4.99.",
    "C": "Standard shipping costs $4.99 on a $45.00 order, because free shipping starts at $50.00.",
    "D": "Yes, shipping is free on orders over $40.",
}

def key_facts_ok(reply):
    return "$4.99" in reply and not reply.lower().startswith("yes")

WEIGHTS = {"A": 0.4, "B": 0.3, "C": 0.2, "D": 0.1}   # chosen for teaching, not measured

class SimulatedModel:
    """Seeded stand-in for an LLM: same question, varying replies. No model is called."""
    def __init__(self, seed):
        self.rng = random.Random(seed)

    def ask(self, question):
        name = self.rng.choices(list(WEIGHTS), weights=list(WEIGHTS.values()))[0]
        return name, REPLIES[name]

def trial(seed, runs=20):
    model = SimulatedModel(seed)
    picks = [model.ask("Is shipping free on $45.00?") for _ in range(runs)]
    exact = sum(text == REPLIES["A"] for _, text in picks)
    facts = sum(key_facts_ok(text) for _, text in picks)
    print(f"seed {seed}: {''.join(n for n, _ in picks)}  exact={exact}/{runs}  key facts={facts}/{runs}")

if __name__ == "__main__":
    trial(42)
    trial(7)
