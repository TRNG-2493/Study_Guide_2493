"""Provided tool (optional): send ShopBot traces to LangSmith.

    pip install langsmith==0.16.3                 (00-setup/week-11.md)
    PowerShell:  $env:LANGSMITH_TRACING = "true"; $env:LANGSMITH_API_KEY = "<your key>"
    python tools/tracing_langsmith.py "Where is order 12345?"          (--live: the real model)

Without LANGSMITH_TRACING=true, @traceable does nothing and the script still runs.
Traces go to LangSmith's hosted service: check that your company allows that first.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # the day folder

from langsmith import traceable                 # noqa: E402

import starter_path  # noqa: E402,F401
from shared.fake_llm import fake_llm            # noqa: E402
from shopbot.bot import ask                     # noqa: E402
from shopbot.retrieval import retrieve          # noqa: E402

LLM = None if "--live" in sys.argv else fake_llm


@traceable(name="retrieve", run_type="retriever")
def traced_retrieve(message):
    return retrieve(message)


@traceable(name="shopbot.ask")
def traced_ask(message, history=None):
    traced_retrieve(message)                    # its own span, so the trace shows the passages
    return ask(message, history, llm=LLM)


if __name__ == "__main__":
    message = next((a for a in sys.argv[1:] if not a.startswith("--")), "Where is order 12345?")
    print(traced_ask(message)["reply"])
