"""Section 4: check data against the next agent's input contract before handing it over."""
from jsonschema import Draft202012Validator


def handoff(data: dict, next_input_schema: dict) -> dict:
    """Return data unchanged if it fits the next agent's input contract, else raise ValueError."""
    errors = [e.message for e in Draft202012Validator(next_input_schema).iter_errors(data)]
    if errors:
        raise ValueError(f"Handoff contract broken: {errors}")
    return data


def envelope(source_id: str, step: str, payload: dict, prompt_version: str = "v1") -> dict:
    """Wrap a step's output with metadata that travels through the whole chain."""
    return {"source_id": source_id, "step": step,
            "prompt_version": prompt_version, "payload": payload}
