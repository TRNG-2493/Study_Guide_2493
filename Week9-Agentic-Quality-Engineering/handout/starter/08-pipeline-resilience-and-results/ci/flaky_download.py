# ci/flaky_download.py - pretends to download test data over an unreliable network (ready-made)
# Its first attempt fails; an attempt within the next minute succeeds, like a real network hiccup.
import os
import sys
import time

MARKER = "ci/.last_failure"
if os.path.exists(MARKER) and time.time() - os.path.getmtime(MARKER) < 60:
    os.remove(MARKER)
    print("  downloaded test data")
    sys.exit(0)
open(MARKER, "w").close()
print("  error: connection reset by peer")
sys.exit(1)
