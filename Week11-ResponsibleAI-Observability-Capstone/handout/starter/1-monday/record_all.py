# record_all.py
"""Refresh the recordings for one prompt version. A deliberate step: it only runs in record mode.
Usage: python env_run.py SHOP_LLM_MODE=record -- python record_all.py v2.0"""
import os
import sys

from app import ShopHelp, load_config
from suites import all_questions

if os.environ.get("SHOP_LLM_MODE") != "record":
    sys.exit("Refusing to run: set SHOP_LLM_MODE=record to refresh recordings deliberately.")
app = ShopHelp(load_config(prompt_version=sys.argv[1] if len(sys.argv) > 1 else None))
for suite, questions in all_questions().items():
    for q in questions:
        app.ask(q)
    print(f"{suite:9} {len(questions)} recorded")
print("recordings file:", f"recordings/{app.config['prompt_version']}.json")
