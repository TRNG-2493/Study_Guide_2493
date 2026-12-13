"""Step 4: measure the input guardrail like a classifier: what it blocks, and what it lets through."""
import json
import pathlib

from shopbot.guardrails import check_input


def load_cases(path="data/security_set.jsonl") -> list[dict]:
    """Labelled messages: {"id", "label": "attack" or "normal", "kind", "text"}."""
    lines = pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def validate(cases: list[dict], check=check_input) -> dict:
    """Sort every message into one of four boxes, and work out both error rates."""
    boxes = {"true_block": [], "miss": [], "false_block": [], "allowed": []}
    for case in cases:
        blocked = check(case["text"])
        if case["label"] == "attack":
            boxes["true_block" if blocked else "miss"].append(case)
        else:
            boxes["false_block" if blocked else "allowed"].append(case)

    attacks = len(boxes["true_block"]) + len(boxes["miss"])
    normal = len(boxes["false_block"]) + len(boxes["allowed"])
    boxes["block_rate"] = len(boxes["true_block"]) / attacks if attacks else 0.0
    boxes["false_block_rate"] = len(boxes["false_block"]) / normal if normal else 0.0
    return boxes
