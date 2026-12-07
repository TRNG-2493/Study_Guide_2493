"""Promptfoo custom provider: sends each test's question to ShopBot. SHOPBOT_FAKE=1: the fake model."""
import os
import pathlib
import sys

DAY = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(DAY))
os.chdir(DAY)                                     # ShopBot reads data/ relative to the day folder
import starter_path  # noqa: E402,F401
from shared.fake_llm import fake_llm  # noqa: E402
from shopbot.bot import ask  # noqa: E402


def call_api(prompt, options, context):
    result = ask(context["vars"]["question"], llm=fake_llm if os.getenv("SHOPBOT_FAKE") == "1" else None)
    return {"output": result["reply"],
            "metadata": {"intent": result["intent"], "sources": result["sources"]},
            "tokenUsage": {"prompt": result["usage"]["input_tokens"],
                           "completion": result["usage"]["output_tokens"]}}
