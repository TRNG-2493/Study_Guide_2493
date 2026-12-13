# save_for_offline.py
"""FOR THE TRAINER (ready-made, Live Model Lab): copy your live answers (replies/shophelp/) into
saved_replies/shophelp/, so the lab also runs in offline mode ($env:AI_OFFLINE = "1").
Run the lab's scripts once in Claude Code mode first, then run this. Existing saved answers are kept
unless you add --replace."""
import os
import shutil
import sys

SOURCE, TARGET = "replies/shophelp", "saved_replies/shophelp"

if __name__ == "__main__":
    if not os.path.isdir(SOURCE):
        sys.exit(f"No live answers in {SOURCE}/ yet: run the lab in Claude Code mode first.")
    replace = "--replace" in sys.argv
    os.makedirs(TARGET, exist_ok=True)
    copied = kept = 0
    for name in sorted(os.listdir(SOURCE)):
        if not name.endswith(".txt"):
            continue
        if os.path.exists(os.path.join(TARGET, name)) and not replace:
            kept += 1
            continue
        shutil.copyfile(os.path.join(SOURCE, name), os.path.join(TARGET, name))
        copied += 1
    print(f"copied {copied} answer(s) to {TARGET}/, kept {kept} that were already there")
