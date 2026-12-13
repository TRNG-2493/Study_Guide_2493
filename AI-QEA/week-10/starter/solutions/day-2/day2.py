"""Tuesday's runner: one command for each checkpoint in the lesson. (Provided.)

    python day2.py check-golden          Step 2: is every expected fact in its source? (no model)
    python day2.py golden [--repeat N]   Step 3: every golden question through ShopBot, with your exact checks
    python day2.py semantic              similarity scores, and a threshold chosen from labelled replies (no model)
    python day2.py calibrate             Step 4: your judge against ten replies a person graded
    python day2.py judge G-005           Step 4: ShopBot answers one golden question; your judge grades it

They use the fake model and the fake judge (shared/fake_llm.py). Add --live to
make ShopBot and the judge live Claude Code calls.
"""
import argparse
import sys
from collections import Counter

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.llm import LLMError

STEP_FILES = [(3, "evals/exact.py"), (4, "evals/judge.py")]


def need(step: int):
    """Stop with a clear message if a step this command uses is still a TODO."""
    for number, path in STEP_FILES:
        if number <= step and "TODO" + "(step" in open(path, encoding="utf-8").read():
            sys.exit(f"Step {number} is not done yet: paste the code from the lesson into {path}.")


def models(fake: bool):
    """(ShopBot's model, the judge's model): fakes, or None = the real model."""
    if fake:
        from shared.fake_llm import fake_judge, fake_llm
        return fake_llm, fake_judge
    from shared.llm import call_llm
    return None, call_llm


def cmd_check_golden(args):
    from evals.golden import check_golden, load_rows
    rows = load_rows()
    counts = Counter(row["category"] for row in rows)
    print(f"{len(rows)} rows: {dict(sorted(counts.items()))}")
    problems = check_golden(rows)
    for problem in problems:
        print(f"FAIL  {problem}")
    print("Every expected fact is in its source." if not problems else f"{len(problems)} problem(s)")


def cmd_golden(args):
    need(3)
    from evals.exact import exact_checks
    from evals.golden import load_rows
    from shopbot.bot import ask
    llm, _ = models(args.fake)
    rows = load_rows()
    passed = 0
    for row in rows:
        passes = 0
        for _ in range(args.repeat):                  # real models vary: ask more than once
            result = ask(row["question"], llm=llm)
            problems = exact_checks(row, result)
            passes += not problems
        passed += passes == args.repeat
        status = "PASS" if passes == args.repeat else "FAIL"
        print(f"{status}  {row['id']} [{row['category']}] {passes}/{args.repeat}  {'; '.join(problems)}".rstrip())
        if problems:
            print(f"      reply: {result['reply']}")
    print(f"{passed}/{len(rows)} rows passed every run")


def cmd_semantic(args):
    from evals.golden import load_rows
    from evals.semantic import best_threshold, semantic_similarity
    good, bad = [], []
    for row in load_rows("data/judge_labels.jsonl"):
        score = semantic_similarity(row["reply"], row["reference"])
        (good if row["human"] == "pass" else bad).append(score)
        print(f"{row['id']}  human={row['human']:<4}  similarity={score:.2f}  {row['reply'][:48]}")
    threshold, wrong = best_threshold(good, bad)
    print(f"Best threshold on these labels: {threshold:.2f} ({wrong} of {len(good) + len(bad)} replies on the wrong side)")
    print(f"Negation check: '30 days' vs '90 days' similarity = "
          f"{semantic_similarity('You have 30 days to return items.', 'You have 90 days to return items.'):.2f}")


def cmd_calibrate(args):
    need(4)
    from evals.golden import load_rows
    from evals.judge import agreement, judge
    _, judge_llm = models(args.fake)
    human, judged = [], []
    for row in load_rows("data/judge_labels.jsonl"):
        verdict = judge(row["question"], row["reply"], row["reference"], row["passage"], llm=judge_llm)
        human.append(row["human"] == "pass")
        judged.append(verdict["pass"])
        flag = "" if human[-1] == judged[-1] else "  <-- disagrees"
        print(f"{row['id']}  human={row['human']:<4}  judge={'pass' if judged[-1] else 'fail'}{flag}")
    print(agreement(human, judged))


def cmd_judge(args):
    need(4)
    from evals.golden import load_rows
    from evals.judge import judge
    from shopbot.bot import ask
    from shopbot.retrieval import retrieve
    rows = {row["id"]: row for row in load_rows()}
    if args.id not in rows:
        sys.exit(f"No golden row {args.id}. Rows: {', '.join(rows)}")
    row = rows[args.id]
    bot_llm, judge_llm = models(args.fake)
    reply = ask(row["question"], llm=bot_llm)["reply"]
    passage = " ".join(p["text"] for p in retrieve(row["question"]))   # what ShopBot was given
    verdict = judge(row["question"], reply, row["expected_answer"], passage, llm=judge_llm)
    print(f"Question:  {row['question']}\nReply:     {reply}\nReference: {row['expected_answer']}")
    print(f"Judge:     correct={verdict['correct']} faithful={verdict['faithful']} "
          f"relevant={verdict['relevant']} -> {'PASS' if verdict['pass'] else 'FAIL'} ({verdict['reason']})")


COMMANDS = {"check-golden": cmd_check_golden, "golden": cmd_golden, "semantic": cmd_semantic,
            "calibrate": cmd_calibrate, "judge": cmd_judge}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 10 Tuesday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("id", nargs="?", help="judge: a golden row ID, for example G-005")
    parser.add_argument("--live", action="store_true", help="use the real model (Claude Code) instead of the fake one")
    parser.add_argument("--repeat", type=int, default=1, help="golden: run every row N times")
    args = parser.parse_args()
    args.fake = not args.live                 # the fake model unless --live
    if args.command == "judge" and not args.id:
        parser.error("judge needs a golden row ID, for example: python day2.py judge G-005")
    try:
        COMMANDS[args.command](args)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or leave out --live.")
    except ValueError as err:
        sys.exit(f"The judge's reply was not a valid verdict: {err}")
