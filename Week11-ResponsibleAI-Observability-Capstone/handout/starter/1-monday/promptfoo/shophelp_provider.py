# promptfoo/shophelp_provider.py
"""Promptfoo Python provider: sends the rendered prompt (the customer's question) to ShopHelp."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.chdir(os.path.dirname(HERE))                    # ShopHelp reads prompts/ and recordings/ from here
from app import ShopHelp, load_config               # noqa: E402
from call_model import InfraError                   # noqa: E402

APP = ShopHelp(load_config(prompt_version=os.environ.get("SHOP_PROMPT_VERSION")))


def call_api(prompt, options, context):
    try:
        return {"output": APP.ask(prompt)["answer"]}
    except InfraError as e:
        return {"error": str(e)}                   # Promptfoo reports provider errors separately
