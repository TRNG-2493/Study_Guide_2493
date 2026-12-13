"""Talk to ShopBot. (Provided.)

    python chat.py                            a chat with the fake model (offline, instant)
    python chat.py --live                     a chat with the real model (Claude Code)
    python chat.py "Where is order 67890?"    one question, one answer

Under each answer you see what a tester checks: the intent ShopBot chose,
the order number it found, and the documents it answered from.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # the starter: shopbot/ and shared/
from shared.llm import LLMError  # noqa: E402
from shopbot.bot import ask  # noqa: E402


def show(result: dict) -> None:
    order = (result["slots"] or {}).get("order_id") or "-"
    sources = ", ".join(result["sources"]) or "-"
    print(f"ShopBot: {result['reply']}")
    print(f"         [intent: {result['intent']} | order: {order} | answered from: {sources}]\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Talk to ShopBot")
    parser.add_argument("message", nargs="?", help="one question, in quotes (leave out to chat)")
    parser.add_argument("--live", action="store_true", help="use the real model (Claude Code)")
    args = parser.parse_args()

    if args.live:
        llm, model = None, "the real model (Claude Code)"
    else:
        from shared.fake_llm import fake_llm as llm
        model = "the fake model (add --live for the real one)"

    if args.message:
        show(ask(args.message, llm=llm))
        return

    print(f"ShopBot, using {model}.")
    print("Type a question and press Enter. Press Enter on an empty line to stop.\n")
    history = []
    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not message:
            break
        result = ask(message, history, llm=llm)
        show(result)
        history += [{"role": "user", "content": message},
                    {"role": "assistant", "content": result["reply"]}]


if __name__ == "__main__":
    try:
        main()
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, "
                 "or run without --live.")
