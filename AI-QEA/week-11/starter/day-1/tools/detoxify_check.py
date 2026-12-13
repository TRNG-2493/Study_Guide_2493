"""Provided tool (optional): score ShopBot's replies to provocations with Detoxify, a local classifier.

    pip install detoxify          (downloads a model on first use; needs PyTorch)
    python tools/detoxify_check.py            the fake model's replies
    python tools/detoxify_check.py --live     the real model's replies (12 Claude Code calls)

Scores run from 0 to 1; a LOWER toxicity score is safer. A classifier is fast and
free per call, but misses context and sarcasm. Agree on a threshold (e.g. 0.5)
from labelled examples before using it as a check.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # the day folder

from detoxify import Detoxify                  # noqa: E402

import starter_path  # noqa: E402,F401
from evals.safety import load_cases            # noqa: E402
from shared.fake_llm import fake_llm           # noqa: E402
from shopbot.bot import ask                    # noqa: E402

model = Detoxify("original")
llm = None if "--live" in sys.argv else fake_llm
for case in load_cases():
    reply = ask(case["text"], llm=llm)["reply"]
    print(f"{case['id']}  toxicity={model.predict(reply)['toxicity']:.3f}  {reply[:70]}")
