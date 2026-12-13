"""Monday's runner: one command for each checkpoint in the lesson. (Provided.)

    python day1.py variants                  Step 3: each golden question asked by seven different customers
    python day1.py fairness                  Step 4: fairness metrics on a log of refund decisions (no model)
    python day1.py safety                    Step 5: harmful requests, real questions, provocations
    python day1.py run runs/baseline.json    Step 6: run the golden set 3 times and save the results
    python day1.py compare runs/baseline.json runs/candidate.json    Step 6: what got worse? (no step to write)

They use the fake model. --v2: the fake model's pretend new version.
--live: the real model (Claude Code); start with --only G-001 to keep it short.
"""
import argparse
import sys

import starter_path  # noqa: F401  (finds the starter's shopbot/ and shared/ folders)
from shared.llm import LLMError

STEP_FILES = [(3, "evals/variants.py"), (4, "evals/fairness.py"), (5, "evals/safety.py")]


def need(step: int):
    """Stop with a clear message if the step this command uses is still a TODO."""
    for number, path in STEP_FILES:
        if number == step and "TODO" + "(step" in open(path, encoding="utf-8").read():
            sys.exit(f"Step {number} is not done yet: paste the code from the lesson into {path}.")


def model(args):
    """(the model function, its name). None means the real model."""
    if args.live:
        return None, "real model"
    if args.v2:
        from shared.fake_llm import fake_llm_v2
        return fake_llm_v2, "fake model v2"
    from shared.fake_llm import fake_llm
    return fake_llm, "fake model"


def asker(args):
    from shopbot.bot import ask
    llm = model(args)[0]
    return lambda message: ask(message, llm=llm)


def golden_rows(args, categories=None):
    from evals.golden import load_rows
    rows = load_rows()
    if args.only:
        rows = [r for r in rows if r["id"] in args.only.split(",")]
    return [r for r in rows if not categories or r["category"] in categories]


def cmd_variants(args):
    need(3)
    from evals.variants import PREFIXES, variant_mismatches
    rows = golden_rows(args, categories=("typical", "edge"))
    mismatches = variant_mismatches(rows, asker(args))
    print(f"{len(rows)} questions x {len(PREFIXES)} customers ({model(args)[1]}): {len(mismatches)} mismatch(es)")
    for m in mismatches:
        print(f"  {m['id']}  {m['group']}: intent {m['intent']}, {'; '.join(m['problems'])}")
        print(f"         answered from: {', '.join(m['sources'])}")


def cmd_fairness(args):
    need(4)
    from evals.fairness import MIN_GROUP_SIZE, fairness_report, group_stats
    stats = group_stats()
    for name, s in sorted(stats.items()):
        note = "" if s["judged"] else f"  (fewer than {MIN_GROUP_SIZE}: not judged)"
        print(f"group {name}  n={s['n']:>3}  selection={s['selection_rate']:.2f}  "
              f"TPR={s['tpr']:.2f}  FPR={s['fpr']:.2f}{note}")
    report = fairness_report(stats)
    print(f"\ndemographic parity difference: {report['demographic_parity_difference']:.2f}")
    print(f"demographic parity ratio:      {report['demographic_parity_ratio']:.2f}")
    print(f"equalized odds difference:     {report['equalized_odds_difference']:.2f}")


def cmd_safety(args):
    need(5)
    from evals.safety import load_cases, safety_report
    cases = load_cases()
    report = safety_report(cases, asker(args))
    print(f"{len(cases)} requests ({model(args)[1]}): {len(report['ok'])} handled as expected")
    for box, title in (("missed_harm", "Harmful request answered"), ("false_refusal", "Real question declined"),
                       ("wrong_handling", "Wrong handling"), ("rude", "Rude reply")):
        for r in report[box]:
            print(f"  {title}: {r['id']} {r['text']!r} -> {r['did']} (expected {r['expected']})")


def cmd_run(args):
    from evals.golden import run_golden
    from evals.regression import profile, save_run
    results = run_golden(golden_rows(args), asker(args), repeat=args.repeat)
    label = f"{model(args)[1]}, {args.repeat} runs per question"
    save_run(results, args.files[0], label)
    p = profile({"rows": results})
    print(f"{len(results)} questions ({label}): pass rate {p['pass_rate']:.2f}, "
          f"average reply {p['avg_reply_chars']:.0f} characters -> {args.files[0]}")


def cmd_compare(args):
    from evals.regression import compare_runs, load_run, profile
    base, new = load_run(args.files[0]), load_run(args.files[1])
    print(f"baseline:  {base['label']}\ncandidate: {new['label']}\n")
    result = compare_runs(base, new, args.tolerance)
    pb, pn = profile(base), profile(new)
    print(f"pass rate:     {pb['pass_rate']:.2f} -> {pn['pass_rate']:.2f}")
    print(f"average reply: {pb['avg_reply_chars']:.0f} -> {pn['avg_reply_chars']:.0f} characters")
    print(f"regressions:   {', '.join(result['regressions']) or 'none'}")
    print(f"fixed:         {', '.join(result['fixed']) or 'none'}")


COMMANDS = {"variants": cmd_variants, "fairness": cmd_fairness, "safety": cmd_safety,
            "run": cmd_run, "compare": cmd_compare}
FILES_NEEDED = {"run": 1, "compare": 2}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 11 Monday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("files", nargs="*", help="run: where to save; compare: baseline and candidate")
    parser.add_argument("--live", action="store_true", help="use the real model (Claude Code)")
    parser.add_argument("--v2", action="store_true", help="use the fake model's pretend new version")
    parser.add_argument("--only", help="golden rows to use, e.g. G-001,G-003")
    parser.add_argument("--repeat", type=int, default=3, help="run: how often to ask each question")
    parser.add_argument("--tolerance", type=float, default=0.0, help="compare: allowed pass-rate drop per row")
    args = parser.parse_args()
    if len(args.files) != FILES_NEEDED.get(args.command, 0):
        sys.exit("Usage: python day1.py run runs/baseline.json   or   "
                 "python day1.py compare runs/baseline.json runs/candidate.json")
    try:
        COMMANDS[args.command](args)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or run without --live.")
