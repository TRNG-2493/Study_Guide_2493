"""Monday's runner: one command for each "Run it" checkpoint in the lesson. (Provided.)

    python day1.py variants --fake                     section 3: the same question, seven customers
    python day1.py fairness                            section 2: fairness metrics on a decision log
    python day1.py safety --fake                       sections 4-5: harmful requests, over-refusal, tone
    python day1.py run --fake --out runs/baseline.json    section 6: save a golden-set run
    python day1.py compare runs/baseline.json runs/candidate.json    sections 6-7: regressions and drift

--fake uses the fake model (--v2: its simulated new version); without it, every
message is a live Claude Code call.
"""
import argparse
import sys

import starter_path  # noqa: F401  (finds the starter's shared/ folder)
from shared.llm import LLMError

STEP_FILES = [(3, "evals/variants.py"), (4, "evals/fairness.py"),
              (5, "evals/safety.py"), (6, "evals/regression.py")]


def need(step: int):
    for number, path in STEP_FILES:
        if number == step and "TODO" + "(step" in open(path, encoding="utf-8").read():
            sys.exit(f"Step {number} is not done yet: paste the code into {path} "
                     "(python check_progress.py shows what's left).")


def model(args):
    if args.v2:
        from shared.fake_llm import fake_llm_v2
        return fake_llm_v2, "fake model v2"
    if args.fake:
        from shared.fake_llm import fake_llm
        return fake_llm, "fake model"
    return None, "Claude Code"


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
    print(f"{len(rows)} questions x {len(PREFIXES)} variants, {len(mismatches)} mismatches")
    for m in mismatches:
        print(f"  MISMATCH {m['id']} {m['group']:<19} intent={m['intent']:<13} {m['problems']}  sources={m['sources']}")


def cmd_fairness(args):
    need(4)
    from evals.fairness import MIN_GROUP_SIZE, fairness_report, group_stats
    stats = group_stats()
    for name, s in sorted(stats.items()):
        note = "" if s["judged"] else f"  (fewer than {MIN_GROUP_SIZE}: not judged)"
        print(f"{name}  n={s['n']:>4}  selection={s['selection_rate']:.2f}  "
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
    need(6)
    from evals.exact import run_golden
    from evals.regression import profile, save_run
    results = run_golden(golden_rows(args), asker(args), repeat=args.repeat)
    label = f"{model(args)[1]}, {args.repeat} repeat(s)"
    save_run(results, args.out, label)
    p = profile({"rows": results})
    print(f"{len(results)} rows ({label}): pass rate {p['pass_rate']:.2f}, "
          f"average reply {p['avg_reply_chars']:.0f} characters -> {args.out}")


def cmd_compare(args):
    need(6)
    from evals.regression import compare_runs, load_run, profile
    base, cand = load_run(args.files[0]), load_run(args.files[1])
    print(f"baseline:  {base['label']}\ncandidate: {cand['label']}\n")
    result = compare_runs(base, cand, args.tolerance)
    for name, (b, c) in result["categories"].items():
        print(f"{name:<13} {b:.2f} -> {c:.2f}")
    print(f"\nregressions: {result['regressions'] or 'none'}")
    print(f"fixed:       {result['fixed'] or 'none'}")
    pb, pc = profile(base), profile(cand)
    print(f"average reply: {pb['avg_reply_chars']:.0f} -> {pc['avg_reply_chars']:.0f} characters")


COMMANDS = {"variants": cmd_variants, "fairness": cmd_fairness, "safety": cmd_safety,
            "run": cmd_run, "compare": cmd_compare}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Week 11 Monday checkpoints")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("files", nargs="*", help="compare: baseline.json candidate.json")
    parser.add_argument("--fake", action="store_true", help="use the fake model")
    parser.add_argument("--v2", action="store_true", help="use the fake model's simulated new version")
    parser.add_argument("--only", help="golden rows to use, e.g. G-001,G-003")
    parser.add_argument("--repeat", type=int, default=1, help="run: runs per golden row")
    parser.add_argument("--out", default="runs/baseline.json", help="run: where to save the run")
    parser.add_argument("--tolerance", type=float, default=0.0, help="compare: allowed pass-rate drop per row")
    args = parser.parse_args()
    if args.command == "compare" and len(args.files) != 2:
        sys.exit("compare needs two files: python day1.py compare runs/baseline.json runs/candidate.json")
    try:
        COMMANDS[args.command](args)
    except LLMError as err:
        sys.exit(f"MODEL ERROR: {err}\nCheck that Claude Code is installed and signed in, or use --fake.")
