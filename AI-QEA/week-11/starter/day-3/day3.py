"""Wednesday's runner: one command for each checkpoint in the lesson. (Provided.)

    python day3.py traffic      Step 3: 40 pretend customers talk to ShopBot through the audit trail
    python day3.py dashboard    Step 4: monitoring numbers and alerts, from the audit log
    python day3.py review       Step 5: the queue of conversations for a person to review
    python day3.py feedback     Step 5: a reviewer's verdicts become draft golden questions
                                (add a file name to use your own: reports/review_queue.csv)
    python day3.py golden       Step 5: the golden set through ShopBot, with exact checks (no step needed)

They use the fake model. traffic --live: the real model (Claude Code), 2 customers at most.
"""
import argparse
import csv
import json
import pathlib
import sys
from collections import Counter

import starter_path  # noqa: F401  (finds the starter's shopbot/ and shared/ folders)
from shared.llm import LLMError

STEP_FILES = [(3, "monitoring/audit.py"), (4, "monitoring/dashboard.py"), (5, "monitoring/review.py")]
LOG = pathlib.Path("logs/audit.jsonl")
VERDICTS = pathlib.Path("data/review_verdicts.csv")


def need(*steps: int):
    """Stop with a clear message if a step this command uses is still a TODO."""
    for number, path in STEP_FILES:
        if number in steps and "TODO" + "(step" in open(path, encoding="utf-8").read():
            sys.exit(f"Step {number} is not done yet: paste the code from the lesson into {path}.")


def read_records():
    from monitoring.audit import read_log
    if not LOG.exists():
        sys.exit("No audit log yet: run  python day3.py traffic  first.")
    return read_log(LOG)


def cmd_traffic(args):
    need(3)
    from evals.golden import load_rows
    from monitoring.audit import monitored_ask
    from shared.fake_llm import fake_llm
    llm, model = (None, "call_llm") if args.live else (fake_llm, "fake_llm")
    questions = [row["question"] for row in load_rows()]
    LOG.unlink(missing_ok=True)
    for n in range(args.sessions):                      # pretend customers, up to 3 messages each
        history = []
        for message in questions[n % len(questions):][:3]:
            result = monitored_ask(message, history, f"customer-{n}", llm=llm, model=model, log=LOG)
            history += [{"role": "user", "content": message},
                        {"role": "assistant", "content": result["reply"]}]
    lines = LOG.read_text(encoding="utf-8").splitlines()
    print(f"{args.sessions} customers: wrote {len(lines)} records to {LOG.as_posix()}. The first one:")
    print(json.dumps(json.loads(lines[0]), indent=2))


def cmd_dashboard(args):
    need(3, 4)
    from monitoring.dashboard import alerts, metrics
    values = metrics(read_records())
    for name, value in values.items():
        print(f"{name:20} {value:.3f}" if isinstance(value, float) else f"{name:20} {value}")
    print("\n".join(alerts(values)) or "No alerts.")


def cmd_review(args):
    need(3, 5)
    from monitoring.review import review_queue, write_queue
    records = read_records()
    queue = review_queue(records)
    pathlib.Path("reports").mkdir(exist_ok=True)
    write_queue(queue, "reports/review_queue.csv")
    print(f"{len(queue)} of {len(records)} replies queued for review -> reports/review_queue.csv")
    for reason, count in Counter(q["reason"] for q in queue).items():
        print(f"  {count:>3}  {reason}")
    for q in queue:
        if q["reason"] == "random sample":
            print(f"  sample: {q['message']!r} -> {q['reply'][:50]!r}...")


def cmd_feedback(args):
    need(5)
    from monitoring.review import golden_drafts
    with open(args.file or VERDICTS, encoding="utf-8") as f:
        reviewed = [row for row in csv.DictReader(f) if row["verdict"]]
    drafts = golden_drafts(reviewed)
    print(f"Replies with a verdict: {len(reviewed)}. Marked wrong or unsafe: {len(drafts)}.")
    pathlib.Path("reports").mkdir(exist_ok=True)
    with open("reports/golden_drafts.jsonl", "w", encoding="utf-8") as f:
        for draft in drafts:
            f.write(json.dumps(draft) + "\n")
            print(f"  {draft['id']} {draft['category']}: {draft['question']!r}")
            print(f"     found by {draft['found_by']}")
    print("-> reports/golden_drafts.jsonl: complete the TODOs, then add the rows to data/golden.jsonl")


def cmd_golden(args):
    from evals.golden import load_rows, run_golden
    from shared.fake_llm import fake_llm
    from shopbot.bot import ask
    results = run_golden(load_rows(), lambda message: ask(message, llm=fake_llm))
    for r in results:
        problems = "; ".join(r["runs"][0]["problems"])
        print(f"{'PASS' if r['pass_rate'] == 1 else 'FAIL'}  {r['id']} [{r['category']}]  {problems}".rstrip())
    print(f"{sum(r['pass_rate'] == 1 for r in results)}/{len(results)} golden questions passed")


COMMANDS = {"traffic": cmd_traffic, "dashboard": cmd_dashboard, "review": cmd_review,
            "feedback": cmd_feedback, "golden": cmd_golden}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 11 Wednesday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("file", nargs="?", help="feedback: the reviewed CSV (default data/review_verdicts.csv)")
    parser.add_argument("--live", action="store_true", help="traffic: use the real model (Claude Code)")
    parser.add_argument("--sessions", type=int, help="traffic: how many pretend customers (default 40; 2 with --live)")
    args = parser.parse_args()
    if args.sessions is None:
        args.sessions = 2 if args.live else 40
    if args.live and args.sessions > 2:
        sys.exit("Live traffic costs real model calls: --live allows 2 customers at most (6 calls).")
    try:
        COMMANDS[args.command](args)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or run without --live.")
