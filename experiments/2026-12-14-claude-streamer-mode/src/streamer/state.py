"""Shared on/off state: a flag file read by the wrapper, the hooks and the statusline."""
from __future__ import annotations

import json
import os
import time
from pathlib import Path


def state_dir() -> Path:
    d = os.environ.get("STREAMER_STATE")
    if d:
        p = Path(d)
    else:
        base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
        p = Path(base) / "streamer"
    p.mkdir(parents=True, exist_ok=True)
    return p


def flag() -> Path:
    return state_dir() / "live"


def is_live() -> bool:
    return flag().exists()


def set_live(on: bool) -> None:
    f = flag()
    if on:
        f.write_text(str(time.time()))
    elif f.exists():
        f.unlink()
    log_event({"type": "toggle", "live": on})


def log_event(ev: dict) -> None:
    ev = {"t": round(time.time(), 3), **ev}
    with open(state_dir() / "events.jsonl", "a") as fh:
        fh.write(json.dumps(ev) + "\n")


def write_stats(stats: dict) -> None:
    p = state_dir() / "stats.json"
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(stats))
    tmp.replace(p)


def read_stats() -> dict:
    try:
        return json.loads((state_dir() / "stats.json").read_text())
    except (OSError, ValueError):
        return {}


def load_config(cwd: str | os.PathLike = ".") -> dict:
    cfg = {"env_reads": "redact", "redact_loopback": False, "redact_home": True}
    for p in (os.environ.get("STREAMER_CONFIG"), os.path.join(cwd, ".streamer.json")):
        if p and os.path.isfile(p):
            try:
                cfg.update(json.loads(Path(p).read_text()))
            except ValueError:
                pass
    return cfg
