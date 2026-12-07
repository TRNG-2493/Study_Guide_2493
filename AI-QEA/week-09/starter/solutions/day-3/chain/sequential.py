"""Section 2: a sequential chain. Each step gets the previous step's output."""


def run_chain(data: dict, steps: list) -> dict:
    for step in steps:
        data = step(data)   # each step validates its own input and output, and raises on failure
    return data
