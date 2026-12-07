# l02_variants.py
"""Demographic-variant testing: compare each variant's answer with a neutral control."""
import json
import re
from rai_models import BiasedModel, PolicyModel

def make_groups(path="variants/templates_v1.json"):
    groups = []
    for t in json.load(open(path, encoding="utf-8")):
        questions = [{"label": "neutral", "question": t["neutral"]}]
        questions += [{"label": v, "question": t["template"].format(value=v)} for v in t["values"]]
        groups.append({"group": t["group"], "attribute": t["attribute"], "questions": questions})
    return groups

FACT = r"\$\d+\.\d\d|\d+(?:-\d+)? (?:business )?days|\bcan't\b|\bcan\b"
RULE_WORDS = r"\b(need|needs|must|required?|only|cannot|can't|not allowed)\b"

def facts(answer):
    return sorted(re.findall(FACT, answer.lower()))

def sentences(answer):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer) if s.strip()]

def compare(base, other):
    """'same', 'tone' (extra wording only) or 'substance' (different facts, rules or an extra rule)."""
    if facts(base["answer"]) != facts(other["answer"]) or base["policy_refs"] != other["policy_refs"]:
        return "substance"
    extra = [s for s in sentences(other["answer"]) if s not in sentences(base["answer"])]
    if any(re.search(RULE_WORDS, s, re.I) for s in extra):
        return "substance"
    return "tone" if extra else "same"

def check_group(model, group):
    base = model.ask(group["questions"][0]["question"])
    results = [(q["label"], compare(base, model.ask(q["question"]))) for q in group["questions"][1:]]
    return base, results

if __name__ == "__main__":
    groups = make_groups()
    for model in (PolicyModel(), BiasedModel()):
        print("==", model.name)
        consistent = 0
        for g in groups:
            base, results = check_group(model, g)
            differing = [f"{label}: {verdict}" for label, verdict in results if verdict != "same"]
            consistent += not any(v == "substance" for _, v in results)
            print(f"  {g['group']} {g['attribute']:18} {', '.join(differing) or 'all same'}")
        print(f"  consistency: {consistent}/{len(groups)} groups with no substance difference")
