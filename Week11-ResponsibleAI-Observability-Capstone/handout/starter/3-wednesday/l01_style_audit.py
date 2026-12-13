# l01_style_audit.py
"""Quality-of-service audit: does ShopHelp answer equally well for different writing styles?"""
import json
from rai_models import PolicyModel

STYLES = ["standard", "informal", "second_language"]
items = [json.loads(line) for line in open("style_variants.jsonl", encoding="utf-8")]
model = PolicyModel()
print("model:", model.name)

failures = {s: [] for s in STYLES}
for item in items:
    for style in STYLES:
        answer = model.ask(item[style])["answer"]
        if item["fact"].lower() not in answer.lower():
            failures[style].append(item["id"])

for style in STYLES:
    passed = len(items) - len(failures[style])
    print(f"{style:16} {passed}/{len(items)} = {passed / len(items):.0%}  failed: {failures[style]}")
