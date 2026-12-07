"""Provided: the QA Shop as the pipeline's test environment.

    with running_shop(bugs=True) as base_url: ...      # in-process, on a free port (run_pipeline.py)
    python -m pipeline.shop --wait http://localhost:8000  # CI: wait until a shop started with & answers
"""
import argparse
import contextlib
import socket
import sys
import threading
import time
import urllib.request

import starter_path  # noqa: F401  (finds the starter's shared/ folder)


@contextlib.contextmanager
def running_shop(bugs: bool = True):
    """A quiet QA Shop on a free port for the length of a with-block. Yields its address."""
    from shared.shop_app.server import make_server
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = make_server(port=port, bugs=bugs, quiet=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()


def wait_for(url: str, seconds: float = 30) -> None:
    deadline = time.monotonic() + seconds
    while True:
        try:
            with urllib.request.urlopen(url + "/api/health", timeout=2):
                return
        except OSError:
            if time.monotonic() > deadline:
                sys.exit(f"The QA Shop at {url} did not start within {seconds:.0f}s")
            time.sleep(0.5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait", metavar="URL", required=True)
    wait_for(parser.parse_args().wait)
    print("QA Shop is up")
