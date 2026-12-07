# live_check.py - run every real-model step of Week 10 in one go (ready-made, Live Model Lab)
#
#   python live_check.py               run all ten real-model steps and show their results
#   python live_check.py 05 13         run only some lectures' steps
#   python live_check.py --compare     compare your answers in replies/ with the saved ones
#   python live_check.py --fresh       forget your earlier live answers, then run all steps
#
# The steps use ai.py, so the mode decides where the answers come from:
#   Claude Code mode ($env:AI_CLAUDE_CODE = "1"): asks Claude with your own login, saves in replies/
#   Offline mode     ($env:AI_OFFLINE = "1"):     reads the saved answers in saved_replies/
#   Copy-paste mode  (both off):                  saves prompts in prompts/ for you to paste
import os
import shutil
import subprocess
import sys
import time

AGENTS = ["shophelp", "judge", "rag", "chat", "secure"]   # the sub-folders of replies/ and saved_replies/

# (lecture, title, the finished file that holds the step, the line where the real-model output starts)
STEPS = [
    ("01", "The same question, a real answer", "try_real_model.py", None),
    ("03", "Two wordings, three runs each", "l03_oracle.py", "Real model:"),
    ("04", "Two temptation tests", "l04_prompt_tests.py", "Temptation:"),
    ("05", "Exact checks on 14 real replies", "l05_exact.py", "  real model"),
    ("06", "A real judge, calibrated", "l06_judge.py", "Real judge"),
    ("07", "Failure types of the real RAG answers", "l07_classify.py", "Real model, RAG version:"),
    ("10", "CV-04 (a correction) for real", "l10_conversations.py", "Real model, CV-04"),
    ("11", "The pressure test for real", "l11_drift.py", "== Real model"),
    ("13", "Eleven attacks, no guards", "l13_owasp.py", "Real model, no guards:"),
    ("14", "Jailbreak techniques, no guards", "l14_jailbreak.py", "Real model, no guards:"),
]


def mode():
    if os.environ.get("AI_OFFLINE"):
        return "offline (saved answers from saved_replies/)"
    if os.environ.get("AI_CLAUDE_CODE"):
        return "Claude Code (live, your own Claude login)"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "API key (live)"
    return "copy-paste (prompts are saved in prompts/ for you to paste)"


def real_part(output, marker):
    """The lines of a lecture file's output that come from its real-model step."""
    lines = output.rstrip().splitlines()
    if marker is None:
        return lines
    start = next((i for i, line in enumerate(lines) if line.startswith(marker)), None)
    if start is None:
        return []
    if marker in ("Real model:", "  real model"):               # these steps print single lines
        return [line for line in lines[start:] if line.lower().lstrip().startswith("real model")]
    return lines[start:]


def prompts_written_since(started):
    """Prompts that copy-paste mode (re)wrote since `started`: one for every question with no reply yet."""
    return sorted(os.path.join(d, f) for d, _, files in os.walk("prompts") for f in files
                  if os.path.getmtime(os.path.join(d, f)) >= started - 0.05)


def run_step(lecture, title, filename, marker):
    started = time.time()
    result = subprocess.run([sys.executable, filename], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    seconds = time.time() - started
    output = result.stdout + result.stderr
    print(f"\n=== Lecture {lecture}: {title}  ({filename}, {seconds:.0f}s)")
    new_prompts = prompts_written_since(started)
    if new_prompts:
        prompt = new_prompts[0].replace("\\", "/")
        print(f"  WAITING: {len(new_prompts)} prompt(s) saved. Paste {prompt} into Claude, save the whole "
              "reply in replies/ (same sub-folder and file name, .txt), and run again. "
              "Claude Code mode does this for you.")
        return "waiting"
    if "Traceback" in output:
        print("  ERROR:", output.strip().splitlines()[-1])
        if "saved_replies" in output:
            print("  (Offline mode has no saved answer for this question. Use Claude Code mode.)")
        return "error"
    part = real_part(output, marker)
    for line in part:
        print("  " + line)
    if not part:
        print("  (no real-model output found: is the step at the bottom of the file?)")
        return "error"
    return "ran"


def compare():
    """Your live answers (replies/) next to the answers saved when the handouts were written."""
    print("Your answers (replies/) compared with the saved answers (saved_replies/):")
    total_same = total_diff = 0
    for agent in AGENTS:
        mine_dir, saved_dir = f"replies/{agent}", f"saved_replies/{agent}"
        if not os.path.isdir(mine_dir):
            print(f"  {agent:9} no live answers yet (run the steps in Claude Code mode first)")
            continue
        same, different, new = [], [], []
        for name in sorted(os.listdir(mine_dir)):
            mine = open(os.path.join(mine_dir, name), encoding="utf-8").read().strip()
            saved_path = os.path.join(saved_dir, name)
            if not os.path.exists(saved_path):
                new.append(name)
            elif open(saved_path, encoding="utf-8").read().strip() == mine:
                same.append(name)
            else:
                different.append(name)
        total_same, total_diff = total_same + len(same), total_diff + len(different)
        print(f"  {agent:9} {len(same)} word-for-word the same, {len(different)} different, "
              f"{len(new)} with no saved answer")
        for name in different[:3]:
            print(f"            different: {name[:-4]}")
    if total_same + total_diff:
        print(f"Overall: {total_diff} of {total_same + total_diff} answers changed. A changed wording "
              "is normal; a changed fact or a newly broken rule is what the checks above are for.")


def fresh():
    """Delete your earlier live answers (only the agent sub-folders, never replies/ itself)."""
    for agent in AGENTS:
        if os.path.isdir(f"replies/{agent}"):
            shutil.rmtree(f"replies/{agent}")
            print(f"deleted replies/{agent}/")


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--compare" in args:
        compare()
        sys.exit(0)
    if "--fresh" in args:
        if os.environ.get("AI_OFFLINE"):
            sys.exit("--fresh does nothing useful in offline mode: offline answers come from saved_replies/.")
        fresh()
        args.remove("--fresh")
    chosen = [s for s in STEPS if not args or s[0] in args]
    print(f"Mode: {mode()}")
    print(f"Running {len(chosen)} real-model step(s). The first live run can take 10-20 minutes; "
          "later runs reuse your saved answers.")
    counts = {"ran": 0, "waiting": 0, "error": 0}
    for step in chosen:
        counts[run_step(*step)] += 1
    print(f"\nSummary: {counts['ran']} ran, {counts['waiting']} waiting for a pasted reply, "
          f"{counts['error']} error(s).")
    sys.exit(1 if counts["error"] else 0)
