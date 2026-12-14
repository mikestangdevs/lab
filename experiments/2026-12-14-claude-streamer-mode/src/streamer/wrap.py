"""streamer claude: pty passthrough that redacts what reaches the screen.

Keystrokes go to the child untouched and the child's environment is untouched,
so the agent still sees and uses the real secrets. Only the bytes written to
*your* terminal (the one being streamed) pass through the redactor.
"""
from __future__ import annotations

import codecs
import fcntl
import os
import pty
import select
import signal
import sys
import termios
import time
import tty
from pathlib import Path

from . import state
from .redact import Redactor

BIN_DIR = str(Path(__file__).resolve().parent.parent / "bin")


def _write_all(fd: int, data: bytes) -> None:
    while data:
        n = os.write(fd, data)
        data = data[n:]


def run(argv: list[str], start_live: bool = True) -> int:
    cwd = os.getcwd()
    cfg = state.load_config(cwd)
    sdir = state.state_dir()
    if start_live:
        state.set_live(True)
    mk = lambda: Redactor.for_cwd(cwd, redact_loopback=cfg["redact_loopback"], redact_home=cfg["redact_home"])
    red = mk()
    env_mtime = _env_mtime(cwd)
    env = os.environ.copy()
    env.update(STREAMER_WRAPPED="1", STREAMER_STATE=str(sdir), PATH=BIN_DIR + os.pathsep + env.get("PATH", ""))
    tee = os.environ.get("STREAMER_TEE_RAW")  # dev only: raw (unredacted) child output for tests
    tee_fh = open(tee, "ab") if tee else None

    pid, fd = pty.fork()
    if pid == 0:
        try:
            os.execvpe(argv[0], argv, env)
        except OSError as e:
            sys.stderr.write(f"streamer: cannot exec {argv[0]}: {e}\n")
            os._exit(127)

    stdin_tty = os.isatty(0)

    def sync_winsize(*_):
        if stdin_tty:
            try:
                ws = fcntl.ioctl(0, termios.TIOCGWINSZ, b"\0" * 8)
                fcntl.ioctl(fd, termios.TIOCSWINSZ, ws)
            except OSError:
                pass

    signal.signal(signal.SIGWINCH, sync_winsize)
    sync_winsize()
    old = termios.tcgetattr(0) if stdin_tty else None
    if stdin_tty:
        tty.setraw(0)
    dec = codecs.getincrementaldecoder("utf-8")("replace")
    live, live_checked = state.is_live(), 0.0
    last_stats = None
    status = 0
    try:
        while True:
            timeout = 0.02 if red.has_pending() else 0.25
            try:
                r, _, _ = select.select([fd, 0] if stdin_tty or not sys.stdin.closed else [fd], [], [], timeout)
            except InterruptedError:
                continue
            now = time.time()
            if now - live_checked > 0.1:
                was, live, live_checked = live, state.is_live(), now
                if was and not live:
                    _write_all(1, red.flush().encode())
                elif live and not was:
                    red.reset_context()
                m = _env_mtime(cwd)
                if m != env_mtime:
                    env_mtime, old_red = m, red
                    red = mk()
                    red.seen, red.pending = old_red.seen, old_red.pending
            if fd in r:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    data = b""
                if not data:
                    break
                if tee_fh:
                    tee_fh.write(data)
                    tee_fh.flush()
                text = dec.decode(data)
                out = red.feed(text) if live else text
                _write_all(1, out.encode())
            if 0 in r:
                try:
                    d = os.read(0, 65536)
                except OSError:
                    d = b""
                if d:
                    _write_all(fd, d)
            if not r and red.has_pending():
                _write_all(1, (red.flush() if live else red.pending).encode())
                if not live:
                    red.pending = ""
            stats = {"distinct": red.distinct, "hits": red.hits, "kinds": {k: len(v) for k, v in red.seen.items()}}
            if stats != last_stats:
                state.write_stats(stats)
                if last_stats is not None and stats["distinct"] > last_stats["distinct"]:
                    new = [k for k, v in stats["kinds"].items() if v > last_stats["kinds"].get(k, 0)]
                    state.log_event({"type": "redact", "kinds": new, "distinct": stats["distinct"]})
                last_stats = stats
        _write_all(1, (red.flush() if live else red.pending).encode())
    finally:
        if old is not None:
            termios.tcsetattr(0, termios.TCSAFLUSH, old)
        if tee_fh:
            tee_fh.close()
        try:
            _, st = os.waitpid(pid, 0)
            status = os.waitstatus_to_exitcode(st)
        except ChildProcessError:
            pass
    return status


def _env_mtime(cwd: str) -> float:
    t = 0.0
    for p in Path(cwd).glob(".env*"):
        try:
            t = max(t, p.stat().st_mtime)
        except OSError:
            pass
    return t
