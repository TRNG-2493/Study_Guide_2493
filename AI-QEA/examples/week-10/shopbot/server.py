"""Serve ShopBot over HTTP for load testing (Week 10 Day 4).

    python server.py --fake     # offline: uses fake_llm, measures the harness only
    python server.py            # live: call_llm runs Claude Code (slow: a few seconds per reply)

POST /chat  {"message": "...", "history": [...]}  ->  ShopBot's JSON reply
"""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import shopbot
from fake_llm import fake_llm

parser = argparse.ArgumentParser()
parser.add_argument("--fake", action="store_true", help="use the offline fake model")
parser.add_argument("--port", type=int, default=8765)
args = parser.parse_args()
LLM = fake_llm if args.fake else None


class ChatHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/chat":
            self.send_error(404)
            return
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        result = shopbot.ask(body["message"], body.get("history", []), llm=LLM)
        payload = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):  # keep the console quiet during load tests
        pass


class Server(ThreadingHTTPServer):
    request_queue_size = 128   # default is 5: bursts of users get "connection refused"


print(f"ShopBot listening on http://127.0.0.1:{args.port}/chat (fake={args.fake})", flush=True)
Server(("127.0.0.1", args.port), ChatHandler).serve_forever()
