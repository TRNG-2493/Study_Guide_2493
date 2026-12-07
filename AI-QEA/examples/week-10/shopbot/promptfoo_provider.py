"""Promptfoo custom provider: sends each test's question to ShopBot.

Set SHOPBOT_FAKE=1 to run offline with fake_llm (checks the harness only).
"""

import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import shopbot  # noqa: E402
from fake_llm import fake_llm  # noqa: E402


def call_api(prompt, options, context):
    llm = fake_llm if os.getenv("SHOPBOT_FAKE") == "1" else None
    result = shopbot.ask(context["vars"]["question"], llm=llm)
    return {"output": result["reply"],
            "metadata": {"intent": result["intent"], "sources": result["sources"]},
            "tokenUsage": {"prompt": result["usage"]["input_tokens"],
                           "completion": result["usage"]["output_tokens"]}}
