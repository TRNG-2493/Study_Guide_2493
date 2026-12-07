"""Provided: serve ShopBot over HTTP, for load tests (Thursday).

    python tools/server.py --fake          offline: the fake model; measures ShopBot's own code
    python tools/server.py                 live: every reply is a Claude Code call (seconds each)

POST /chat  {"message": "...", "history": [...]}  ->  ShopBot's JSON reply
"""
import argparse
import json
import pathlib
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))   # the day folder
import starter_path  # noqa: E402,F401


def make_server(llm=None, port: int = 8765, backlog: int = 128) -> ThreadingHTTPServer:
    """A ShopBot server (not yet started). backlog: connections allowed to wait in line."""
    from shopbot.bot import ask

    class ChatHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/chat":
                self.send_error(404)
                return
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            payload = json.dumps(ask(body["message"], body.get("history", []), llm=llm)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):             # keep the console quiet during load tests
            pass

    class Server(ThreadingHTTPServer):
        request_queue_size = backlog              # Python's default is 5: a burst of users is refused

    return Server(("127.0.0.1", port), ChatHandler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fake", action="store_true", help="use the fake model")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    from shared.fake_llm import fake_llm
    print(f"ShopBot listening on http://127.0.0.1:{args.port}/chat (fake={args.fake})", flush=True)
    make_server(fake_llm if args.fake else None, args.port).serve_forever()
