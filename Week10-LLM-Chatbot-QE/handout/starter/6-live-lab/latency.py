# latency.py
import json, math, random, time
from tokens import estimate_tokens, message_tokens

def percentile(values, p):
    """Nearest-rank percentile: the smallest value with at least p% of values at or below it."""
    ordered = sorted(values)
    return ordered[max(1, math.ceil(p / 100 * len(ordered))) - 1]

class SimulatedLatency:
    """Wraps a stand-in model and invents a realistic-looking delay for each call (illustrative).
    Nothing sleeps: the delay is recorded, so runs are fast and repeatable with a seed."""
    def __init__(self, model, seed=42):
        self.model, self.rng = model, random.Random(seed)

    def complete(self, messages):
        text = self.model.complete(messages)
        first_token = 0.25 + 0.0005 * message_tokens(messages) + self.rng.expovariate(1 / 0.3)
        if self.rng.random() < 0.03:                # now and then the provider is slow
            first_token += self.rng.uniform(3, 6)
        self.first_token_s = round(first_token, 3)
        self.total_s = round(first_token + 0.03 * estimate_tokens(json.loads(text)["answer"]), 3)
        return text

def timed(fn, *args):
    """Real wall-clock time of one call, in seconds."""
    start = time.perf_counter()
    result = fn(*args)
    return result, time.perf_counter() - start
