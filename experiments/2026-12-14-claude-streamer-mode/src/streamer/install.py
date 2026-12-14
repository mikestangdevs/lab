"""streamer install / uninstall: wire hooks, statusLine and /streamer into Claude Code settings."""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from .wrap import BIN_DIR

MARK = "streamer-mode"
BT = chr(96)


def _cmd(sub: str) -> str:
    return f"{BIN_DIR}/streamer {sub}"


COMMAND_MD = (
    "---\n"
    "description: Streamer mode on/off/status (redaction + guard hooks)\n"
    "argument-hint: on | off | status\n"
    "allowed-tools: Bash(streamer toggle:*)\n"
    "disable-model-invocation: true\n"
    "---\n"
    f"!{BT}streamer toggle $ARGUMENTS{BT}\n\n"
    "Reply with exactly the line above and nothing else. Do not run any tools.\n"
)


def _claude_dir(target: Path, project: bool) -> Path:
    return target / ".claude" if project else Path.home() / ".claude"


def install(target: Path, project: bool = True) -> list[str]:
    claude_dir = _claude_dir(target, project)
    claude_dir.mkdir(parents=True, exist_ok=True)
    settings = claude_dir / "settings.json"
    data: dict = {}
    if settings.exists():
        data = json.loads(settings.read_text() or "{}")
        shutil.copy(settings, settings.with_suffix(f".json.bak-{int(time.time())}"))
    hooks = data.setdefault("hooks", {})
    pre = [h for h in hooks.get("PreToolUse", []) if MARK not in json.dumps(h)]
    pre.append({
        "matcher": "Bash|Read|Grep|Glob|NotebookRead",
        "hooks": [{"type": "command", "command": _cmd("hook pretooluse"), "timeout": 10, "statusMessage": MARK}],
    })
    hooks["PreToolUse"] = pre
    data["statusLine"] = {"type": "command", "command": _cmd("statusline"), "padding": 0, "refreshInterval": 1}
    settings.write_text(json.dumps(data, indent=2) + "\n")
    cmd_dir = claude_dir / "commands"
    cmd_dir.mkdir(exist_ok=True)
    (cmd_dir / "streamer.md").write_text(COMMAND_MD)
    return [str(settings), str(cmd_dir / "streamer.md")]


def uninstall(target: Path, project: bool = True) -> None:
    claude_dir = _claude_dir(target, project)
    settings = claude_dir / "settings.json"
    if settings.exists():
        data = json.loads(settings.read_text() or "{}")
        if "hooks" in data:
            data["hooks"]["PreToolUse"] = [h for h in data["hooks"].get("PreToolUse", []) if MARK not in json.dumps(h)]
        if "streamer statusline" in json.dumps(data.get("statusLine", {})):
            data.pop("statusLine")
        settings.write_text(json.dumps(data, indent=2) + "\n")
    (claude_dir / "commands" / "streamer.md").unlink(missing_ok=True)
