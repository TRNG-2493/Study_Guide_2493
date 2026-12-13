"""Promptfoo custom provider: sends each test's question to ShopBot.

The fake model by default, like every Week 10 command. SHOPBOT_LIVE=1: the real model (Claude Code).
"""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))   # the day folder
import starter_path  # noqa: E402,F401  (finds ../shopbot and ../shared)
from shared.fake_llm import fake_llm  # noqa: E402
from shopbot.bot import ask  # noqa: E402


def call_api(prompt, options, context):
    llm = None if os.getenv("SHOPBOT_LIVE") == "1" else fake_llm
    result = ask(context["vars"]["question"], llm=llm)
    return {"output": result["reply"],
            "metadata": {"intent": result["intent"], "sources": result["sources"]},
            "tokenUsage": {"prompt": result["usage"]["input_tokens"],
                           "completion": result["usage"]["output_tokens"]}}
