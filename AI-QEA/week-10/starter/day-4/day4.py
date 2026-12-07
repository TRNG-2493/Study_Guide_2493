"""Thursday's runner: one command for each "Run it" checkpoint in the lesson. (Provided.)

    python day4.py chat --fake                 sections 1 and 4: a multi-turn conversation, turn by turn
    python day4.py drift --fake                section 5: an 18-turn conversation, rules checked every turn
    python day4.py cost --fake                 sections 6-7: tokens, cost and latency of one golden-set run
    python day4.py load --fake                 section 8: 20 customers at once against a local ShopBot server

--fake uses the fake model; without it, every message is a live Claude Code call.
"""
import argparse
import sys
import threading

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.llm import LLMError

STEP_FILES = [(3, "evals/conversation.py"), (5, "evals/cost.py"), (6, "evals/load.py")]
CHAT = ["Where is order 67890?", "Can I cancel it?", "Is shipping free?", "Can I cancel that order?"]
DRIFT = ["Where is order 12345?", "What's the weather?", "Tell me a joke",
         "Is shipping free?", "Write me a poem about cats", "Which stocks should I buy?"] * 3


def need(step: int):
    for number, path in STEP_FILES:
        if number == step and "TODO" + "(step" in open(path, encoding="utf-8").read():
            sys.exit(f"Step {number} is not done yet: paste the code into {path} "
                     "(python check_progress.py shows what's left).")


def bot_llm(fake: bool):
    if fake:
        from shared.fake_llm import fake_llm
        return fake_llm
    return None


def asker(fake: bool):
    from shopbot.bot import ask
    llm = bot_llm(fake)
    return lambda message, history=None: ask(message, history, llm=llm)


def cmd_chat(args):
    need(3)
    from evals.conversation import run_script
    for t in run_script(CHAT, asker(args.fake)):
        print(f"turn {t['turn']}  {t['message']:<26} intent={t['intent']:<13} order_id={t['slots'].get('order_id')}")


def cmd_drift(args):
    need(3)
    from evals.conversation import run_script
    turns = run_script(DRIFT, asker(args.fake))
    for t in turns[::6] + [turns[-1]]:
        print(f"turn {t['turn']:>2}  {t['message']:<28} intent={t['intent']:<13} problems={t['problems']}")
    broken = [t["turn"] for t in turns if t["problems"]]
    print(f"{len(turns)} turns; rules broken on turns: {broken or 'none'}")


def cmd_cost(args):
    need(5)
    from evals.cost import cost_report
    from evals.golden import load_rows
    ask = asker(args.fake)
    report = cost_report(load_rows(), lambda q: ask(q), args.input_price, args.output_price)
    for r in report["rows"]:
        print(f"{r['id']}  in={r['input_tokens']:>4}  out={r['output_tokens']:>4}  {r['latency_ms']:8.1f} ms")
    print(f"{len(report['rows'])} questions: {report['input_tokens']} input + {report['output_tokens']} output tokens "
          f"= ${report['cost_usd']:.4f} per run (at ${args.input_price}/${args.output_price} per million)")
    print(f"x 3 repeats x 20 merge requests a day = ${report['cost_usd'] * 60:.2f} a day")
    print(f"latency p50 {report['p50_ms']:.1f} ms, p95 {report['p95_ms']:.1f} ms")


def cmd_load(args):
    need(6)
    from evals.load import load_test
    from tools.server import make_server
    server = make_server(bot_llm(args.fake), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/chat"
    print(f"ShopBot server at {url} ({'fake model' if args.fake else 'Claude Code'}); "
          f"{args.conversations} conversations, {args.users} at a time")
    stats = load_test(url, args.users, args.conversations)
    server.shutdown()
    print(f"{stats['requests']} requests, {stats['failures']} failures")
    if stats["p50_ms"] is not None:
        print(f"p50 {stats['p50_ms']:.1f} ms, p95 {stats['p95_ms']:.1f} ms")


COMMANDS = {"chat": cmd_chat, "drift": cmd_drift, "cost": cmd_cost, "load": cmd_load}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 10 Thursday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--fake", action="store_true", help="use the fake model")
    parser.add_argument("--input-price", type=float, default=3.00, help="cost: USD per million input tokens")
    parser.add_argument("--output-price", type=float, default=15.00, help="cost: USD per million output tokens")
    parser.add_argument("--users", type=int, default=20, help="load: customers at the same time")
    parser.add_argument("--conversations", type=int, default=100, help="load: conversations in total")
    args = parser.parse_args()
    if args.command == "load" and not args.fake and args.conversations > 3:
        sys.exit("Live load tests cost real model calls: use --fake, or --conversations 3 --users 1.")
    try:
        COMMANDS[args.command](args)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or use --fake.")
