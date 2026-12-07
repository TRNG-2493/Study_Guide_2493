"""Report word count and estimated read time for every lesson file.

Usage:  python scripts/read_time.py            # print table
        python scripts/read_time.py --check    # exit 1 if any file exceeds the cap

Read time = words students read (prose + visible code, counted like `wc -w`) / 200 wpm.
Code inside collapsible <details> blocks is the code students paste into the
starter files, not reading: it is counted separately in the "Code" column and
does not count towards the read time. The cap is 30 minutes (6,000 words) per file.
"""
import math
import pathlib
import re
import sys

WPM = 200
CAP_MINUTES = 30
ROOT = pathlib.Path(__file__).resolve().parent.parent
DETAILS = re.compile(r"<details>.*?</details>", re.S)

rows, too_long = [], []
for path in sorted(ROOT.glob("week-*/*.md")):
    text = path.read_text(encoding="utf-8")
    code_words = sum(len(block.split()) for block in DETAILS.findall(text))
    words = len(DETAILS.sub("", text).split())
    minutes = math.ceil(words / WPM)
    rows.append((str(path.relative_to(ROOT)), words, minutes, code_words))
    if minutes > CAP_MINUTES:
        too_long.append(path.name)

print(f"{'File':<55} {'Words':>6} {'Min':>4} {'Code':>6}")
for name, words, minutes, code_words in rows:
    print(f"{name:<55} {words:>6} {minutes:>4} {code_words or '':>6}")

if "--check" in sys.argv and too_long:
    print(f"\nOver {CAP_MINUTES} min: {', '.join(too_long)}")
    sys.exit(1)
