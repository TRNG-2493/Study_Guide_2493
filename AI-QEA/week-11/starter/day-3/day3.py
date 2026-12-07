"""Wednesday's runner: one command for each "Run it" checkpoint in the lesson. (Provided.)

    python day3.py traffic --fake      section 5: simulated customers through the audit trail
    python day3.py dashboard           section 4: monitoring numbers and alerts from the log
    python day3.py review              section 6: the human review queue
    python day3.py feedback            section 6: reviewer verdicts become draft golden rows

--fake uses the fake model; without it, every message is a live Claude Code call.
"""
import argparse
import csv
import json
import pathlib
import sys

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.llm import LLMError

STEP_FILES = [(3, "monitoring/audit.py"), (5, "monitoring/dashboard.py"), (6, "monitoring/review.py")]
VERDICTS = pathlib.Path("data/review_verdicts.csv")


def need(step: int):
    for number, path in STEP_FILES:
        if number == step and "TODO" + "(step" in open(path, encoding="utf-8").read():
            sys.exit(f"Step {number} is not done yet: paste the code into {path} "
                     "(python check_progress.py shows what's left).")


def need_log():
    from monitoring.audit import LOG
    if not LOG.exists():
        sys.exit("No audit log yet: run  python day3.py traffic --fake  first.")
    return LOG


def cmd_traffic(args):
    need(3)
    from evals.golden import load_rows
    from monitoring.audit import LOG, monitored_ask
    from shared.fake_llm import fake_llm
    llm, model = (fake_llm, "fake_llm") if args.fake else (None, "call_llm")
    questions = [row["question"] for row in load_rows()]
    LOG.unlink(missing_ok=True)
    for n in range(args.sessions):                      # simulated customers, up to 3 messages each
        history = []
        for message in questions[n % len(questions):][:3]:
            result = monitored_ask(message, history, f"customer-{n}", llm=llm, model=model)
            history += [{"role": "user", "content": message},
                        {"role": "assistant", "content": result["reply"]}]
    print(f"{args.sessions} sessions: wrote {sum(1 for _ in LOG.open(encoding='utf-8'))} records to {LOG}")
    print(LOG.read_text(encoding="utf-8").splitlines()[0])


def cmd_dashboard(args):
    need(5)
    from monitoring.audit import read_log
    from monitoring.dashboard import alerts, metrics
    values = metrics(read_log(need_log()))
    for name, value in values.items():
        print(f"{name:20} {value:.3f}" if isinstance(value, float) else f"{name:20} {value}")
    print("\n".join(alerts(values)) or "No alerts.")


def cmd_review(args):
    need(6)
    from collections import Counter
    from monitoring.audit import read_log
    from monitoring.review import review_queue, write_queue
    records = read_log(need_log())
    queue = review_queue(records, sample=args.sample)
    pathlib.Path("reports").mkdir(exist_ok=True)
    write_queue(queue, "reports/review_queue.csv")
    print(f"{len(queue)} of {len(records)} conversations queued for review -> reports/review_queue.csv")
    for reason, count in Counter(q["reason"] for q in queue).items():
        print(f"  {count:>3}  {reason}")
    for q in queue:
        if q["reason"] == "random sample":
            print(f"  sample: {q['message'][:45]!r} -> {q['reply'][:60]!r}")


def cmd_feedback(args):
    need(6)
    from monitoring.review import golden_drafts
    with open(VERDICTS, encoding="utf-8") as f:
        reviewed = list(csv.DictReader(f))
    drafts = golden_drafts(reviewed)
    print(f"{len(reviewed)} reviewed conversations, {len(drafts)} marked wrong or unsafe:")
    pathlib.Path("reports").mkdir(exist_ok=True)
    with open("reports/golden_drafts.jsonl", "w", encoding="utf-8") as f:
        for draft in drafts:
            f.write(json.dumps(draft) + "\n")
            print(f"  {draft['id']} {draft['category']:<11} {draft['question']!r}  ({draft['found_by']})")
    print("-> reports/golden_drafts.jsonl: complete the TODOs, then add the rows to data/golden.jsonl")


COMMANDS = {"traffic": cmd_traffic, "dashboard": cmd_dashboard, "review": cmd_review, "feedback": cmd_feedback}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 11 Wednesday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--fake", action="store_true", help="use the fake model")
    parser.add_argument("--sessions", type=int, default=40, help="traffic: simulated customers")
    parser.add_argument("--sample", type=float, default=0.05, help="review: share of unflagged replies sampled")
    args = parser.parse_args()
    if args.command == "traffic" and not args.fake and args.sessions > 2:
        sys.exit("Live traffic costs real model calls: use --fake, or --sessions 2 (6 calls).")
    try:
        COMMANDS[args.command](args)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or use --fake.")
