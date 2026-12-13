"""Provided tool (optional): send ShopBot traces to a local Arize Phoenix server, with OpenTelemetry spans.

    pip install arize-phoenix-otel==0.17.3 uv     (00-setup/week-11.md)
    uvx arize-phoenix serve            (in another terminal: Phoenix at http://localhost:6006)
    python tools/tracing_phoenix.py "Where is order 12345?"          (--live: the real model)

call_llm runs Claude Code as a separate program, which no instrumentor can see,
so the spans are added by hand. A self-hosted Phoenix keeps prompts and replies
inside your network.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # the day folder

from phoenix.otel import register               # noqa: E402

import starter_path  # noqa: E402,F401
from monitoring.audit import PROMPT_VERSION     # noqa: E402
from shared.fake_llm import fake_llm            # noqa: E402
from shopbot.bot import ask                     # noqa: E402

tracer = register(project_name="shopbot").get_tracer(__name__)
LLM = None if "--live" in sys.argv else fake_llm


def traced_ask(message, history=None):
    with tracer.start_as_current_span("shopbot.ask") as span:
        span.set_attribute("input.value", message)
        span.set_attribute("shopbot.prompt_version", PROMPT_VERSION)
        result = ask(message, history, llm=LLM)
        span.set_attribute("output.value", result["reply"])
        span.set_attribute("shopbot.intent", result["intent"])
        span.set_attribute("shopbot.sources", result["sources"])
        span.set_attribute("llm.token_count.prompt", result["usage"]["input_tokens"])
        span.set_attribute("llm.token_count.completion", result["usage"]["output_tokens"])
        return result


if __name__ == "__main__":
    message = next((a for a in sys.argv[1:] if not a.startswith("--")), "Where is order 12345?")
    print(traced_ask(message)["reply"])
