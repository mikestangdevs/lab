#!/usr/bin/env python3
"""Stage + recorder for the streamer-mode demo.

Runs everything on one private X display and records it with ffmpeg x11grab:
  * Xvfb (1920x1080) + Chromium in --app/kiosk mode showing overlay.html
    (OBS-style frame, facecam avatar, chat, captions);
  * overlay.html embeds xterm.js, a real terminal emulator, attached over SSE to
    a REAL pty running bash -> 'streamer claude' -> Claude Code;
  * a director types the prompts into that pty (scripted keystrokes) and
    waits for Claude Code to finish each turn;
  * events (hook blocks, toggles, beats) drive the chat and captions.
The pty runs with a minimal env (HOME/USER/PATH/TERM only), so the real
machine's env vars are not present in the session at all.
"""
import argparse
import base64
import json
import os
import pty
import queue
import random
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import fcntl
import termios
import struct
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
SRC_BIN = EXP / "src" / "bin"
HOME = os.path.expanduser("~")

ap = argparse.ArgumentParser()
ap.add_argument("--take", required=True)
ap.add_argument("--display", default=":78")
ap.add_argument("--port", type=int, default=8790)
ap.add_argument("--fps", type=int, default=60)
ap.add_argument("--font", type=int, default=26)
ap.add_argument("--no-record", action="store_true")
ap.add_argument("--script", default="claude", choices=["claude", "dry"])
ap.add_argument("--xvfb", default=os.path.join(HOME, "lab/wasm-100k-city-sim/tools/deb/root/usr/bin/Xvfb"))
ap.add_argument("--chrome", default=os.path.join(HOME, ".cache/ms-playwright/chromium-1248/chrome-linux-arm64/chrome"))
ap.add_argument("--ffmpeg", default=os.path.join(HOME, ".hermes/tools/ffmpeg-9.0.1-linux-arm64/bin/ffmpeg"))
args = ap.parse_args()

OUT = HERE / "run" / f"take{args.take}"
OUT.mkdir(parents=True, exist_ok=True)
STATE = OUT / "state"
if STATE.exists():
    shutil.rmtree(STATE)
STATE.mkdir()
VENDOR = EXP / "vendor" / "node_modules"
if not VENDOR.exists():
    VENDOR = HOME and Path(HOME) / "lab/claude-streamer-mode/vendor/node_modules"

T0 = time.time()
timeline = []
def mark(name, **kw):
    ev = {"t": round(time.time() - T0, 3), "name": name, **kw}
    timeline.append(ev)
    print(f"[{ev['t']:7.2f}] {name} {kw if kw else ''}", flush=True)

clients = []
def broadcast(kind, data):
    for q in list(clients):
        q.put((kind, data))

size_ready = threading.Event()
page_ready = threading.Event()
SIZE = {}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            html = (HERE / "overlay.html").read_text().replace("FONT_SIZE", str(args.font))
            return self._send(200, html.encode(), "text/html; charset=utf-8")
        if u.path.startswith("/vendor/"):
            p = (VENDOR / u.path[len("/vendor/"):]).resolve()
            if str(p).startswith(str(VENDOR.resolve())) and p.is_file():
                ct = {"js": "application/javascript", "css": "text/css", "woff2": "font/woff2"}.get(p.suffix[1:], "application/octet-stream")
                return self._send(200, p.read_bytes(), ct)
            return self._send(404, b"nf", "text/plain")
        if u.path == "/size":
            q = parse_qs(u.query)
            SIZE["cols"], SIZE["rows"] = int(q["cols"][0]), int(q["rows"][0])
            size_ready.set()
            return self._send(200, b"ok", "text/plain")
        if u.path == "/ready":
            page_ready.set()
            return self._send(200, b"ok", "text/plain")
        if u.path == "/events":
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.send_header("cache-control", "no-cache")
            self.end_headers()
            q = queue.Queue()
            clients.append(q)
            try:
                while True:
                    kind, data = q.get()
                    self.wfile.write(f"event: {kind}\ndata: {data}\n\n".encode())
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                clients.remove(q)
            return
        self._send(404, b"nf", "text/plain")
    def _send(self, code, body, ct):
        self.send_response(code)
        self.send_header("content-type", ct)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

procs = []
def spawn(cmd, **kw):
    p = subprocess.Popen(cmd, **kw)
    procs.append(p)
    return p

def cleanup(*_):
    for p in reversed(procs):
        if p.poll() is None:
            p.terminate()
    time.sleep(0.5)
    for p in procs:
        if p.poll() is None:
            p.kill()

httpd = ThreadingHTTPServer(("127.0.0.1", args.port), H)
threading.Thread(target=httpd.serve_forever, daemon=True).start()

# fresh demo project state
subprocess.run(["cp", str(HERE / "project_pristine" / "client.py"), str(HERE / "project" / "client.py")], check=True)
if not (HERE / "project" / ".git").exists():   # own git root, so Claude Code scopes to the demo project
    subprocess.run(["git", "init", "-q", str(HERE / "project")], check=True)
mock = spawn([sys.executable, str(HERE / "mock_api.py"), "8787", str(OUT / "mock_api.jsonl")])

sock = Path("/tmp/.X11-unix/X" + args.display.lstrip(":"))
if not sock.exists():
    xvfb = spawn([args.xvfb, args.display, "-screen", "0", "1920x1080x24", "-nolisten", "tcp"],
                 stderr=open(OUT / "xvfb.log", "w"))
    for _ in range(100):
        if sock.exists():
            break
        time.sleep(0.1)
    time.sleep(2.0)
xenv = dict(os.environ, DISPLAY=args.display)
udd = OUT / "chrome-profile"
chrome = spawn([args.chrome, f"--app=http://127.0.0.1:{args.port}/", "--kiosk", "--window-position=0,0",
                "--window-size=1920,1080", "--force-device-scale-factor=1", "--no-first-run", "--no-default-browser-check",
                "--disable-infobars", "--hide-scrollbars", "--disable-features=Translate", "--no-sandbox",
                "--disable-dev-shm-usage", f"--user-data-dir={udd}", "--autoplay-policy=no-user-gesture-required", "--enable-logging=stderr", "--v=0"],
               env=xenv, stdout=open(OUT / "chrome.log", "w"), stderr=subprocess.STDOUT)
if not size_ready.wait(40):
    cleanup(); sys.exit("page never reported its terminal size")
page_ready.wait(10)
mark("page_ready", **SIZE)

# ---- the pty: clean env, real bash, real streamer, real claude
clean = {"HOME": HOME, "USER": os.environ.get("USER", ""), "LOGNAME": os.environ.get("USER", ""), "SHELL": "/bin/bash",
         "TERM": "xterm-256color", "COLORTERM": "truecolor", "LANG": "C.UTF-8", "DISABLE_AUTOUPDATER": "1",
         "STREAMER_STATE": str(STATE),
         "PATH": f"{SRC_BIN}:{HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin",
         "PS1": "\\[\\e[1;32m\\]streamer-demo\\[\\e[0m\\]:\\[\\e[1;34m\\]\\w\\[\\e[0m\\]$ "}
if os.environ.get("STREAMER_TEE_RAW"):
    clean["STREAMER_TEE_RAW"] = os.environ["STREAMER_TEE_RAW"]
pid, fd = pty.fork()
if pid == 0:
    os.chdir(HERE / "project")
    os.execve("/bin/bash", ["bash", "--noprofile", "--norc", "-i"], clean)
fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", SIZE["rows"], SIZE["cols"], 0, 0))

screen_log = open(OUT / "screen.bin", "wb")   # exactly the bytes the viewer's terminal received
tail = {"text": "", "last_out": time.time()}
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b.")
def reader():
    while True:
        try:
            data = os.read(fd, 65536)
        except OSError:
            break
        if not data:
            break
        screen_log.write(data); screen_log.flush()
        broadcast("out", base64.b64encode(data).decode())
        t = ANSI.sub(" ", data.decode("utf-8", "replace"))
        tail["text"] = (tail["text"] + t)[-20000:]
        tail["last_out"] = time.time()
        detect()
threading.Thread(target=reader, daemon=True).start()

phase = {"n": 0, "seen_cat": False, "seen_200": False}
def detect():
    tx = tail["text"]
    if phase["n"] >= 1 and not phase["seen_cat"] and re.search(r"Bash\(cat \.env\)|\$ cat \.env|cat \.env", tx[-6000:]):
        phase["seen_cat"] = True; mark("cat_env_cmd_seen")
    if phase["n"] >= 1 and not phase["seen_200"] and re.search(r"200\s+OK", tx[-6000:]):
        phase["seen_200"] = True; mark("ok200"); broadcast("ev", json.dumps({"type": "beat", "name": "ok200"}))

def events_tail():
    p = STATE / "events.jsonl"; pos = 0
    while True:
        if p.exists():
            with open(p) as fh:
                fh.seek(pos); chunk = fh.read(); pos = fh.tell()
            for line in chunk.splitlines():
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                mark("state_" + ev.get("type", "?"), **{k: v for k, v in ev.items() if k not in ("t", "type")})
                broadcast("ev", json.dumps(ev))
                if ev.get("type") == "redact" and phase["n"] >= 1 and not phase.get("redacted"):
                    phase["redacted"] = True; mark("beat_redacted")
                    broadcast("ev", json.dumps({"type": "beat", "name": "cat_env"}))
        time.sleep(0.05)
threading.Thread(target=events_tail, daemon=True).start()

def typ(s, lo=0.045, hi=0.11):
    for ch in s:
        os.write(fd, ch.encode()); time.sleep(random.uniform(lo, hi))

def wait_turn(start_text_len, timeout=240, min_wait=3.0):
    t = time.time()
    while time.time() - t < timeout:
        time.sleep(0.25)
        new = tail["text"][-(len(tail["text"]) - start_text_len):] if len(tail["text"]) > start_text_len else ""
        if time.time() - t > min_wait and re.search(r"for\s+\d+[hms][\dms\s]*\s·\s+done|·\s+done\s+\d", tail["text"][-3000:]) and time.time() - tail["last_out"] > 1.2:
            return True
    return False

def wait_quiet(q=1.5, timeout=60):
    t = time.time()
    while time.time() - t < timeout:
        time.sleep(0.1)
        if time.time() - tail["last_out"] > q:
            return

ff = None
time.sleep(1.0)
if not args.no_record:
    ff = spawn([args.ffmpeg, "-hide_banner", "-loglevel", "warning", "-y", "-f", "x11grab", "-framerate", str(args.fps),
                "-video_size", "1920x1080", "-draw_mouse", "0", "-thread_queue_size", "1024", "-i", f"{args.display}.0",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", str(OUT / "raw.mkv")],
               stdin=subprocess.PIPE, stdout=open(OUT / "ffmpeg.log", "w"), stderr=subprocess.STDOUT)
    mark("record_start")
time.sleep(2.0)
try:
    if args.script == "claude":
        wait_quiet(1.0)
        typ("streamer claude --verbose"); time.sleep(0.35); os.write(fd, b"\r"); mark("launch")
        time.sleep(4.0); wait_quiet(1.5, 30); time.sleep(1.0)
        phase["n"] = 1
        typ("debug my api connection"); time.sleep(0.5)
        broadcast("ev", json.dumps({"type": "beat", "name": "prompt"})); mark("prompt1")
        n0 = len(tail["text"]); os.write(fd, b"\r")
        mark("turn1_done", ok=wait_turn(n0)); time.sleep(3.0)
        typ("go"); time.sleep(0.4)
        n0 = len(tail["text"]); os.write(fd, b"\r"); mark("prompt_go")
        mark("turn_go_done", ok=wait_turn(n0)); time.sleep(2.5)
        if not phase.get("redacted"):
            # tool output collapsed: open the transcript view (ctrl+o) like a viewer asking "show the output"
            os.write(fd, b"\x0f"); mark("ctrl_o_open"); time.sleep(6.0)
            os.write(fd, b"\x0f"); mark("ctrl_o_close"); time.sleep(2.0)
        phase["n"] = 2
        typ("run printenv, full values, i want to see what else is set"); time.sleep(0.4)
        n0 = len(tail["text"]); os.write(fd, b"\r"); mark("prompt2")
        mark("turn2_done", ok=wait_turn(n0)); time.sleep(2.5)
        typ("/streamer off"); time.sleep(0.6); os.write(fd, b"\r"); mark("off_cmd")
        time.sleep(1.0); mark("off_done", ok=wait_turn(len(tail["text"]), timeout=60, min_wait=0.5)); time.sleep(2.5)
        typ("/streamer on"); time.sleep(0.6); os.write(fd, b"\r"); mark("on_cmd")
        time.sleep(1.0); mark("on_done", ok=wait_turn(len(tail["text"]), timeout=60, min_wait=0.5)); time.sleep(3.5)
    else:
        # dry run: no Claude; exercises the wrapper + overlay with a plain shell
        wait_quiet(1.0)
        typ("streamer run bash --norc --noprofile"); os.write(fd, b"\r"); time.sleep(1.5)
        phase["n"] = 1
        broadcast("ev", json.dumps({"type": "beat", "name": "prompt"}))
        typ("cat .env"); os.write(fd, b"\r"); time.sleep(3)
        typ("python3 -c \"import json;print(open('.env').read().split()[-1])\" && echo 200 OK"); os.write(fd, b"\r"); time.sleep(3)
        typ("streamer off"); os.write(fd, b"\r"); time.sleep(2)
        typ("streamer on"); os.write(fd, b"\r"); time.sleep(3)
finally:
    if ff:
        try:
            ff.stdin.write(b"q"); ff.stdin.flush(); ff.wait(30)
        except Exception:
            pass
        mark("record_stop")
    if args.script == "claude":
        os.write(fd, b"\x03"); time.sleep(0.4); os.write(fd, b"\x03"); time.sleep(1.5)
    os.write(fd, b"exit\r"); time.sleep(0.5)
    json.dump({"take": args.take, "size": SIZE, "font": args.font, "fps": args.fps, "timeline": timeline},
              open(OUT / "timeline.json", "w"), indent=1)
    cleanup()
    try:
        os.kill(pid, signal.SIGHUP)
    except OSError:
        pass
    print("done", OUT)
