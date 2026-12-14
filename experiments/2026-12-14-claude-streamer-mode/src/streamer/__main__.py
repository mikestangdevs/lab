"""streamer CLI."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__, hooks, state


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__ or "", USAGE)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "--version":
        print(__version__)
        return 0
    if cmd in ("claude", "run"):
        from .wrap import run
        start_live = "--off-air" not in rest
        rest = [a for a in rest if a != "--off-air"]
        target = (["claude"] + rest) if cmd == "claude" else rest
        return run(target, start_live=start_live)
    if cmd == "toggle" or cmd in ("on", "off", "status"):
        arg = (rest[0] if rest else "status") if cmd == "toggle" else cmd
        arg = arg.strip().lower()
        if arg in ("on", "live"):
            state.set_live(True)
        elif arg in ("off", "off-air"):
            state.set_live(False)
        elif arg != "status":
            print("usage: /streamer on | off | status")
            return 2
        live = state.is_live()
        print("\U0001f534 streamer mode ON: live redaction + guard hooks active" if live else "\u26aa streamer mode OFF: off-air, redaction paused")
        return 0
    if cmd == "hook":
        return hooks.pretooluse_main()
    if cmd == "statusline":
        return hooks.statusline_main()
    if cmd in ("install", "uninstall"):
        from . import install as inst
        ap = argparse.ArgumentParser(prog=f"streamer {cmd}")
        ap.add_argument("--user", action="store_true", help="write ~/.claude/settings.json instead of ./.claude/settings.json")
        ap.add_argument("dir", nargs="?", default=".")
        a = ap.parse_args(rest)
        if cmd == "install":
            for p in inst.install(Path(a.dir).resolve(), project=not a.user):
                print("wrote", p)
        else:
            inst.uninstall(Path(a.dir).resolve(), project=not a.user)
            print("removed streamer hooks/statusline/command")
        return 0
    if cmd == "redact":
        from .redact import Redactor
        r = Redactor.for_cwd(os.getcwd())
        for chunk in iter(lambda: sys.stdin.read(4096), ""):
            sys.stdout.write(r.feed(chunk))
        sys.stdout.write(r.flush())
        return 0
    print(USAGE)
    return 2


USAGE = """usage:
  streamer claude [claude args...]   launch Claude Code behind live redaction (starts LIVE)
  streamer run <cmd...>              same, for any command
  streamer on | off | status         toggle the shared flag (also: /streamer on|off in Claude Code)
  streamer install [--user] [dir]    add guard hooks + statusline + /streamer to Claude Code settings
  streamer uninstall [--user] [dir]
  streamer redact < file             redact a file/stream (for testing)
"""

if __name__ == "__main__":
    sys.exit(main())
