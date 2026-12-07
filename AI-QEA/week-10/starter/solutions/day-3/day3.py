"""Wednesday's runner: one command for each "Run it" checkpoint in the lesson. (Provided.)

    python day3.py retrieve "Can I return a gift card?"   section 1: what the retriever returns (no model)
    python day3.py retrieval                              section 3: retrieval metrics for every golden row (no model)
    python day3.py hallucination --fake                   section 2: faithfulness of three crafted replies
    python day3.py report --fake                          section 7: the full RAG evaluation report

--fake uses the fake model and the fake claims judge in shared/fake_llm.py;
without it, ShopBot and the judge are live Claude Code calls.
"""
import argparse
import sys

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.llm import LLMError

STEP_FILES = [(3, "evals/retrieval_metrics.py"), (4, "evals/faithfulness.py"), (5, "evals/report.py")]
CRAFTED = [  # (kind, reply): answers to G-001, "How long do I have to return something?"
    ("faithful", "You can return most items within 30 days of delivery for a full refund."),
    ("context inconsistency", "You can return most items within 90 days of delivery."),
    ("fabrication", "You can return most items within 30 days of delivery. We also offer a lifetime warranty."),
]


def need(step: int):
    for number, path in STEP_FILES:
        if number <= step and "TODO" + "(step" in open(path, encoding="utf-8").read():
            sys.exit(f"Step {number} is not done yet: paste the code into {path} "
                     "(python check_progress.py shows what's left).")


def models(fake: bool):
    """(ShopBot's model, the judge's model)."""
    if fake:
        from shared.fake_llm import fake_claims_judge, fake_llm
        return fake_llm, fake_claims_judge
    from shared.llm import call_llm
    return None, call_llm


def cmd_retrieve(args):
    from shopbot.retrieval import retrieve
    for passage in retrieve(args.text):
        print(f"[{passage['source']}] {passage['text']}")


def cmd_retrieval(args):
    need(3)
    from evals.golden import load_rows
    from evals.retrieval_metrics import retrieval_scores
    for row in load_rows():
        if not (row["source_doc"] or "").endswith(".md"):
            continue
        s = retrieval_scores(row)
        fact = "-" if s["fact_recall"] is None else f"{s['fact_recall']:.1f}"
        print(f"{row['id']}  expected={row['source_doc']:<13} retrieved={', '.join(s['retrieved']):<24} "
              f"doc_recall={s['doc_recall']:.1f}  doc_precision={s['doc_precision']:.1f}  fact_recall={fact}")


def cmd_hallucination(args):
    need(4)
    from evals.faithfulness import faithfulness
    from shopbot.retrieval import retrieve
    _, judge_llm = models(args.fake)
    context = [p["text"] for p in retrieve("How long do I have to return something?")]
    for kind, reply in CRAFTED:
        result = faithfulness(reply, context, judge_llm)
        print(f"{kind:<22} faithfulness={result['score']:.2f}  unsupported={result['unsupported']}")


def cmd_report(args):
    need(5)
    from evals.golden import load_rows
    from evals.report import evaluate, write_report
    from shopbot.bot import ask
    bot_llm, judge_llm = models(args.fake)
    results = evaluate(load_rows(), lambda q: ask(q, llm=bot_llm), judge_llm)
    print(write_report(results, "fake model + fake judge" if args.fake else "Claude Code"), end="")
    print("Wrote reports/rag_eval.json and reports/rag_eval.md")


COMMANDS = {"retrieve": cmd_retrieve, "retrieval": cmd_retrieval,
            "hallucination": cmd_hallucination, "report": cmd_report}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 10 Wednesday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("text", nargs="?", help="retrieve: the question, in quotes")
    parser.add_argument("--fake", action="store_true", help="use the fake model and the fake judge")
    args = parser.parse_args()
    if args.command == "retrieve" and not args.text:
        parser.error('retrieve needs a question, for example: python day3.py retrieve "Can I return a gift card?"')
    try:
        COMMANDS[args.command](args)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or use --fake.")
    except ValueError as err:
        sys.exit(f"The judge's reply was not valid: {err}")
