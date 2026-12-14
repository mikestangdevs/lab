"""Local mock of an LLM API for the streamer-mode demo.

Accepts POST /v1/messages only when x-api-key (or Bearer) equals the FAKE
ANTHROPIC_API_KEY in project/.env. So a 200 proves the agent used the real
key value even though the screen only ever showed blocks.
"""
import hashlib
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = {}
for line in (HERE / "project" / ".env").read_text().splitlines():
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        ENV[k.strip()] = v.strip()
EXPECTED = ENV["ANTHROPIC_API_KEY"]
LOG = Path(sys.argv[2]) if len(sys.argv) > 2 else None


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("content-length") or 0)
        self.rfile.read(n)
        key = self.headers.get("x-api-key") or (self.headers.get("authorization") or "").removeprefix("Bearer ").strip()
        ok = key == EXPECTED and self.path == "/v1/messages"
        code = 200 if ok else 401
        body = {"id": "msg_demo", "content": [{"type": "text", "text": "pong"}]} if ok else \
            {"error": {"type": "authentication_error", "message": "invalid x-api-key"}}
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        if LOG:
            with open(LOG, "a") as fh:
                fh.write(json.dumps({"t": time.time(), "path": self.path, "status": code,
                                     "key_sha256_8": hashlib.sha256(key.encode()).hexdigest()[:8] if key else None}) + "\n")

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8787), H).serve_forever()
