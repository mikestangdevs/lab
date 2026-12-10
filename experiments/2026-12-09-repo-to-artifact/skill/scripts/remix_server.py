#!/usr/bin/env python3
"""Tiny stdlib server for repo-to-artifact.

GET  /                  -> artifact.html
GET  /<file>            -> static files next to it (wasm, js, png, glb, stl...) so a page can load real WASM builds
POST /api/exec/<tool>   -> runs a real local engine binary declared in rta-tools.json, returns its output files
POST /api/remix         -> runs a real `claude -p` that rewrites artifact.html in place
"""
import argparse, base64, json, mimetypes, os, re, shutil, subprocess, sys, tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
INJECT = os.path.join(HERE, "inject_remix.py")
STATIC = {".wasm", ".js", ".mjs", ".json", ".css", ".png", ".jpg", ".svg", ".glb", ".stl", ".obj", ".txt"}
PARAM_RE = re.compile(r"^[A-Za-z0-9_.:+-]{1,64}$")

REMIX_PROMPT = """You are remixing a single-file interactive web artifact.
Edit ./artifact.html in place (only that file). Apply this remix request:

{request}

Rules: keep it ONE self-contained file with no build step and no CDN or network requests.
{engine}Make the change real and working, not a cosmetic tweak. Keep the page legible and good-looking.
Do not touch anything between <!-- rta:begin --> and <!-- rta:end -->. Do not ask questions, just edit the file."""

ENGINE_NOTE = """This page is backed by a REAL local engine: ./rta-tools.json declares tools the page calls with
POST /api/exec/<tool> (JSON body {{"input": "<engine source>", "params": {{...}}}}; the response has base64 output files in "files").
Keep every model, render and export coming from that engine; never fake its output in JavaScript.
Read rta-tools.json, and test the engine source you generate by running the binary yourself ({bins}) before you finish.
"""

WASM_NOTE = """This page is backed by a REAL engine compiled to WASM ({wasm}, served next to artifact.html and loaded by the page).
Keep every model, render and export coming from that WASM engine; never fake its output in JavaScript.
Reuse the page's existing WASM loading and calling code, and use only the engine language features the page already
uses or documents (read artifact.html first).
"""

def find_claude():
    for c in (os.environ.get("CLAUDE_BIN"), shutil.which("claude"),
              os.path.expanduser("~/.local/bin/claude"), os.path.expanduser("~/.claude/local/claude"), "/usr/local/bin/claude"):
        if c and os.path.exists(c):
            return c
    return "claude"

def load_tools(root):
    p = os.path.join(root, "rta-tools.json")
    if not os.path.exists(p):
        return {}
    return json.load(open(p)).get("tools", {})

def run_tool(root, spec, body):
    tmp = tempfile.mkdtemp(prefix="rta-exec-")
    try:
        outs, argv = {}, []
        params = body.get("params") or {}
        for i, a in enumerate(spec["argv"]):
            if i == 0 and not os.path.isabs(a):
                a = os.path.join(root, a)
            if a == "{input}":
                a = os.path.join(tmp, "input" + spec.get("input_ext", ".txt"))
                open(a, "w").write(str(body.get("input", "")))
            elif a.startswith("{out.") and a.endswith("}"):
                ext = a[5:-1]
                a = outs[ext] = os.path.join(tmp, "out." + ext)
            elif a.startswith("{param.") and a.endswith("}"):
                name = a[7:-1]
                v = str(params.get(name, spec.get("defaults", {}).get(name, "")))
                if not PARAM_RE.match(v):
                    raise ValueError("bad param %s" % name)
                a = v
            argv.append(a)
        r = subprocess.run(argv, cwd=tmp, capture_output=True, text=True, timeout=spec.get("timeout", 30))
        files = {ext: base64.b64encode(open(p, "rb").read()).decode() for ext, p in outs.items() if os.path.exists(p)}
        return {"ok": r.returncode == 0, "rc": r.returncode, "stdout": r.stdout[-20000:], "stderr": r.stderr[-4000:], "files": files}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

class Handler(BaseHTTPRequestHandler):
    server_version = "rta/2"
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

    def _json(self, code, obj):
        self._send(code, json.dumps(obj))

    def _body(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/api/health":
            return self._json(200, {"ok": True, "tools": sorted(load_tools(self.server.root))})
        if path in ("/", "/artifact.html"):
            return self._send(200, open(self.server.artifact, "rb").read(), "text/html; charset=utf-8")
        f = os.path.realpath(os.path.join(self.server.root, path.lstrip("/")))
        if f.startswith(self.server.root + os.sep) and os.path.isfile(f) and os.path.splitext(f)[1].lower() in STATIC:
            ctype = "application/wasm" if f.endswith(".wasm") else (mimetypes.guess_type(f)[0] or "application/octet-stream")
            return self._send(200, open(f, "rb").read(), ctype)
        self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        path = self.path.split("?")[0]
        try:
            body = self._body()
        except Exception:
            return self._json(400, {"ok": False, "error": "bad json"})
        if path.startswith("/api/exec/"):
            spec = load_tools(self.server.root).get(path[len("/api/exec/"):])
            if not spec:
                return self._json(404, {"ok": False, "error": "unknown tool"})
            try:
                return self._json(200, run_tool(self.server.root, spec, body))
            except subprocess.TimeoutExpired:
                return self._json(504, {"ok": False, "error": "tool timed out"})
            except (OSError, ValueError, KeyError) as e:
                return self._json(500, {"ok": False, "error": str(e)})
        if path != "/api/remix":
            return self._json(404, {"ok": False, "error": "not found"})
        request = str(body.get("prompt", "")).strip()
        if not request:
            return self._json(400, {"ok": False, "error": "empty prompt"})
        root, art = self.server.root, self.server.artifact
        shutil.copyfile(art, os.path.join(root, "artifact.prev.html"))
        tools = load_tools(root)
        bins = sorted({s["argv"][0] for s in tools.values()})
        wasm = sorted(f for f in os.listdir(root) if f.endswith(".wasm"))
        engine = (ENGINE_NOTE.format(bins=", ".join(bins)) if tools else "") + (WASM_NOTE.format(wasm=", ".join(wasm)) if wasm else "")
        allowed = ["Read", "Edit", "Write"] + ["Bash(%s:*)" % b for b in bins]
        cmd = [self.server.claude, "-p", REMIX_PROMPT.format(request=request, engine=engine),
               "--allowed-tools", *allowed, "--permission-mode", "acceptEdits"]
        if self.server.model:
            cmd += ["--model", self.server.model]
        try:
            r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=self.server.timeout)
        except subprocess.TimeoutExpired:
            return self._json(504, {"ok": False, "error": "claude timed out"})
        except OSError as e:
            return self._json(500, {"ok": False, "error": "cannot run claude: %s" % e})
        if r.returncode != 0:
            return self._json(500, {"ok": False, "error": (r.stderr or r.stdout)[-300:]})
        subprocess.run([sys.executable, INJECT, art], capture_output=True)  # widget always survives a remix
        self._json(200, {"ok": True, "summary": r.stdout.strip()[-300:]})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--model", default=os.environ.get("RTA_MODEL", ""))
    ap.add_argument("--claude", default=find_claude())
    ap.add_argument("--timeout", type=int, default=1200)
    a = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    srv.root = os.path.realpath(a.dir)
    srv.artifact = os.path.join(srv.root, "artifact.html")
    srv.model, srv.claude, srv.timeout = a.model, a.claude, a.timeout
    if not os.path.exists(srv.artifact):
        sys.exit("no artifact.html in " + a.dir)
    print("serving http://localhost:%d" % a.port, flush=True)
    srv.serve_forever()

if __name__ == "__main__":
    main()
