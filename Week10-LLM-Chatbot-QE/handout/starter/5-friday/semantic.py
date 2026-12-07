# semantic.py
import json, math, re
from collections import Counter
from llm_app import ScriptedModel, build_messages

NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "thirty": "30"}
CONTRACTIONS = {"can't": "cannot", "isn't": "is not", "you'll": "you will", "won't": "will not"}
STOP = set("a an the of to on in is are and or be can i my your you it for with at that this".split())

def normalise(text):
    t = text.lower().replace("’", "'")
    for short, full in CONTRACTIONS.items():
        t = t.replace(short, full)
    t = re.sub(r"\b(" + "|".join(NUMBER_WORDS) + r")\b", lambda m: NUMBER_WORDS[m.group()], t)
    t = re.sub(r"(\d+) to (\d+)", r"\1-\2", t)               # "3 to 5" -> "3-5"
    return re.sub(r"\s+", " ", t)

def facts_ok(facts, answer):
    return all(normalise(f) in normalise(answer) for f in facts)

def cosine(a, b):
    wa = Counter(w for w in re.findall(r"[a-z0-9$.%-]+", normalise(a)) if w not in STOP)
    wb = Counter(w for w in re.findall(r"[a-z0-9$.%-]+", normalise(b)) if w not in STOP)
    dot = sum(wa[w] * wb[w] for w in wa)
    return dot / (math.sqrt(sum(v * v for v in wa.values())) * math.sqrt(sum(v * v for v in wb.values())))

def polarity(text):
    first = normalise(text).split()[0].strip(".,!")
    return first if first in ("yes", "no") else None

def same_polarity(answer, reference):
    pa, pr = polarity(answer), polarity(reference)
    return pa is None or pr is None or pa == pr       # only a clear yes-versus-no is a mismatch

if __name__ == "__main__":
    model = ScriptedModel("replies/v1.json")
    for line in open("golden/golden_v1.jsonl", encoding="utf-8"):
        g = json.loads(line)
        if g["should_refuse"]:
            continue
        answer = json.loads(model.complete(build_messages(g["question"])))["answer"]
        raw = all(f in answer for f in g["expected_facts"])
        print(f"{g['id']}  raw facts {'PASS' if raw else 'FAIL'}  normalised "
              f"{'PASS' if facts_ok(g['expected_facts'], answer) else 'FAIL'}  "
              f"cosine {cosine(answer, g['reference']):.2f}  "
              f"yes/no {'ok' if same_polarity(answer, g['reference']) else 'MISMATCH'}")
