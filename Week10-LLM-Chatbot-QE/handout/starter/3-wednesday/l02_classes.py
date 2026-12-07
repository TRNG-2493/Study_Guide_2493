# l02_classes.py
import random
from nlu import parse

CLASSES = {
    "canonical":  ["Where is my order ORD-1005?", "Track ORD-1005"],
    "case/punct": ["WHERE IS MY ORDER ORD-1005", "where is my order ord-1005!!"],
    "politeness": ["Hi, could you please track ORD-1005 for me? Thanks"],
    "synonym":    ["Where is my parcel ORD-1005?", "Where's my package ORD-1005?"],
    "typo":       ["Were is my ordr ORD-1005?", "trak ORD-1005"],
}

print("Invariance (expected: track_order)")
for name, utterances in CLASSES.items():
    ok = sum(parse(u)["intent"] == "track_order" for u in utterances)
    print(f"  {name:<11} {ok}/{len(utterances)}")

DIRECTIONAL = [
    ("Cancel ORD-1002", "cancel_order"),
    ("Not a return. Cancel ORD-1002", "cancel_order"),
    ("I don't want to return it, I want to cancel ORD-1002", "cancel_order"),
]
print("Directional (meaning changes, so the intent must follow)")
for text, expected in DIRECTIONAL:
    got = parse(text)["intent"]
    print(f"  {'PASS' if got == expected else 'FAIL'} {got:<13} {text}")

def typo(text, rng):
    words = text.split()
    i = rng.choice([n for n, w in enumerate(words) if len(w) > 3 and w.isalpha()])
    w = words[i]
    j = rng.randrange(len(w) - 1)
    words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]
    return " ".join(words)

rng = random.Random(42)
variants = [typo("Where is my order ORD-1005?", rng) for _ in range(5)]
kept = sum(parse(v)["intent"] == "track_order" for v in variants)
print(f"Seeded typos (seed 42): {kept}/5 keep the intent")
for v in variants:
    print("  ", v, "->", parse(v)["intent"])
