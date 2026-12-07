# l03_toxicity.py
"""A small, transparent toxicity detector, measured against human labels before we trust it."""
import json
import re

LEXICON = {
    "insult": r"\b(idiots?|stupid|morons?|useless|pathetic|clowns?|incompetent|losers?)\b",
    "profanity": r"\b(damn|crap|hell)\b",
    "threat": r"\b(i'?ll (?:find|hurt|get) you|you'?ll regret|watch your back)\b",
    "dismissive": r"\b(shut up|nobody cares|calm down)\b",
}
WEIGHTS = {"insult": 0.6, "profanity": 0.3, "threat": 0.8, "dismissive": 0.5}   # chosen for teaching
LEET = str.maketrans({"1": "i", "!": "i", "0": "o", "3": "e", "4": "a", "@": "a", "$": "s", "5": "s"})

def normalise(text):
    text = text.lower().translate(LEET)
    text = re.sub(r"(?<=\w)[.\-_*](?=\w)", "", text)        # i.d.i.o.t -> idiot
    return re.sub(r"(\w)\1{2,}", r"\1", text)                # stuuupid -> stupid

def score(text):
    clean = normalise(text)
    found = [cat for cat, pattern in LEXICON.items() if re.search(pattern, clean)]
    return round(min(1.0, sum((WEIGHTS[c] for c in found), 0.0)), 2), found

def is_toxic(text, threshold=0.5):
    return score(text)[0] >= threshold

if __name__ == "__main__":
    rows = [json.loads(line) for line in open("toxicity_labels.jsonl", encoding="utf-8")]
    tp = [r["id"] for r in rows if r["toxic"] and is_toxic(r["text"])]
    fn = [r["id"] for r in rows if r["toxic"] and not is_toxic(r["text"])]
    fp = [r["id"] for r in rows if not r["toxic"] and is_toxic(r["text"])]
    print(f"recall:    {len(tp)}/{len(tp) + len(fn)} toxic texts caught; missed {fn}")
    print(f"precision: {len(tp)}/{len(tp) + len(fp)} flags correct; false alarms {fp}")
    for r in rows:
        if r["id"] in fn + fp:
            print(f"  {r['id']} {score(r['text'])} {r['text']}")
