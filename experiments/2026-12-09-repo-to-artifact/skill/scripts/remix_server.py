#!/usr/bin/env python3
"""Tiny stdlib server: serves artifact.html and remixes it with a real `claude -p` call."""
import argparse, json, os, shutil, subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def find_claude():
    for c in (os.environ.get("CLAUDE_BIN"), shutil.which("claude"),
              os.path.expanduser("~/.local/bin/claude"), os.path.expanduser("~/.claude/local/claude"), "/usr/local/bin/claude"):
        if c and os.path.exists(c):
            return c
    return "claude"

HERE = os.path.dirname(os.path.abspath(__file__))
INJECT = os.path.join(HERE, "inject_remix.py")

REMIX_PROMPT = """You are remixing a single-file interactive web artifact.
Edit ./artifact.html in place (only that file). Apply this remix request:

{request}

Rules: keep it ONE self-contained file, no build step, no network requests, no external deps.
Keep the tool working. Make the change bold and unmistakable on first glance (new visual identity, not a tweak).
Do not touch anything between <!-- rta:begin --> and <!-- rta:end -->. Do not ask questions, just edit the file."""

class Handler(BaseHTTPRequestHandler):
    server_version = "rta/1"
    def log_message(self, *a):
        sys.stderr.write("%s\n" % (a[0] % a[1:]))

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/health":
            return self._send(200, json.dumps({"ok": True}))
        if path in ("/", "/artifact.html"):
            return self._send(200, open(self.server.artifact, "rb").read(), "text/html; charset=utf-8")
        self._send(404, json.dumps({"ok": False, "error": "not found"}))

    def do_POST(self):
        if self.path.split("?")[0] != "/api/remix":
            return self._send(404, json.dumps({"ok": False, "error": "not found"}))
        try:
            n = int(self.headers.get("Content-Length", 0))
            request = json.loads(self.rfile.read(n) or b"{}").get("prompt", "").strip()
        except Exception:
            return self._send(400, json.dumps({"ok": False, "error": "bad json"}))
        if not request:
            return self._send(400, json.dumps({"ok": False, "error": "empty prompt"}))
        art = self.server.artifact
        shutil.copyfile(art, os.path.join(os.path.dirname(art), "artifact.prev.html"))
        cmd = [self.server.claude, "-p", REMIX_PROMPT.format(request=request),
               "--allowed-tools", "Read", "Edit", "Write", "--permission-mode", "acceptEdits"]
        if self.server.model:
            cmd += ["--model", self.server.model]
        try:
            r = subprocess.run(cmd, cwd=os.path.dirname(art), capture_output=True, text=True, timeout=self.server.timeout)
        except subprocess.TimeoutExpired:
            return self._send(504, json.dumps({"ok": False, "error": "claude timed out"}))
        except OSError as e:
            return self._send(500, json.dumps({"ok": False, "error": "cannot run claude: %s" % e}))
        if r.returncode != 0:
            return self._send(500, json.dumps({"ok": False, "error": (r.stderr or r.stdout)[-300:]}))
        subprocess.run([sys.executable, INJECT, art], capture_output=True)  # widget always survives a remix
        self._send(200, json.dumps({"ok": True, "summary": r.stdout.strip()[-300:]}))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--model", default=os.environ.get("RTA_MODEL", ""))
    ap.add_argument("--claude", default=find_claude())
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    srv.artifact = os.path.abspath(os.path.join(a.dir, "artifact.html"))
    srv.model, srv.claude, srv.timeout = a.model, a.claude, a.timeout
    if not os.path.exists(srv.artifact):
        sys.exit("no artifact.html in " + a.dir)
    print("serving http://localhost:%d" % a.port, flush=True)
    srv.serve_forever()

if __name__ == "__main__":
    main()
