"""Claude Code hooks: PreToolUse guard + statusLine badge.

PreToolUse contract (Claude Code 2.1.x): JSON on stdin with tool_name / tool_input.
To block we print {"hookSpecificOutput": {"hookEventName": "PreToolUse",
"permissionDecision": "deny", "permissionDecisionReason": "..."}} and exit 0.
Claude sees the reason and the tool call does not run.
"""
from __future__ import annotations

import json
import os
import re
import sys

from . import state

ENV_DUMP = re.compile(
    r"(?:^|[;&|(\x60]|\$\(|\bsudo\s+|\s)"
    r"(?:"
    r"printenv\b"                                   # any printenv
    r"|env\s*(?:$|[;&|)>])"                        # bare env (not 'env FOO=1 cmd')
    r"|env\s+-0?\s*(?:$|[;&|)>])"
    r"|set\s*(?:$|[;&|)>])"                        # bare set
    r"|export\s+-p\b|declare\s+-[a-zA-Z]*[px]\b|typeset\s+-[a-zA-Z]*x\b|compgen\s+-e\b"
    r")"
)
PROC_ENV = re.compile(r"/proc/[^\s/]+/environ")
ECHO_SECRET = re.compile(r"\b(?:echo|printf)\b[^;&|]*\$\{?[A-Za-z_]*(?:KEY|TOKEN|SECRET|PASS|PWD|CRED|AUTH)[A-Za-z_]*", re.I)
CODE_ENV = re.compile(r"print\(\s*(?:dict\()?\s*os\.environ\s*\)?\s*\)|json\.dumps\(\s*dict\(\s*os\.environ|console\.log\(\s*process\.env\s*\)|\bos\.environ\.items\(\)|Object\.entries\(\s*process\.env")
SENSITIVE = re.compile(
    r"(?:~|\$HOME|\$\{HOME\}|/home/[^/\s]+|/Users/[^/\s]+|/root)?/?"
    r"(?:\.ssh\b|\.aws\b|\.config/gh\b|\.netrc\b|\.git-credentials\b|\.docker/config\.json|\.kube/config|"
    r"\.npmrc\b|\.pypirc\b|\.gnupg\b|\.config/gcloud\b|\.azure\b|\.claude\.json\b|\.claude/\.credentials)"
    r"|\bid_(?:rsa|ed25519|ecdsa|dsa)\b"
)
ENV_FILE = re.compile(r"(?:^|[\s/'\"=<])\.env(?:\.[A-Za-z0-9_\-]+)?(?=$|[\s'\";|&)>])")
SELF_TOGGLE = re.compile(r"\bstreamer\s+(?:off|toggle)\b|streamer/live\b")


def _deny(reason: str, kind: str, detail: str) -> dict:
    state.log_event({"type": "block", "kind": kind, "detail": detail[:120]})
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


LIVE = "STREAMER MODE IS LIVE: "


def decide(payload: dict, cfg: dict | None = None, live: bool | None = None, wrapped: bool | None = None) -> dict | None:
    """Return a hook decision dict to block, or None to allow."""
    cfg = cfg or state.load_config(payload.get("cwd") or ".")
    live = state.is_live() if live is None else live
    wrapped = (os.environ.get("STREAMER_WRAPPED") == "1") if wrapped is None else wrapped
    tool = payload.get("tool_name", "")
    ti = payload.get("tool_input") or {}
    if tool == "Bash":
        cmd = ti.get("command", "")
        if SELF_TOGGLE.search(cmd) and not cmd.strip().startswith("streamer toggle"):
            return _deny(LIVE + "only the human streamer can turn streamer mode off (type /streamer off).", "self_toggle", cmd)
        if not live:
            return None
        if ENV_DUMP.search(" " + cmd) or PROC_ENV.search(cmd) or CODE_ENV.search(cmd):
            return _deny(LIVE + "this command would dump every environment variable (API keys included) "
                         "onto the stream. Blocked. Ask the streamer to run it off-air, or read one non-secret variable instead.",
                         "env_dump", cmd)
        if ECHO_SECRET.search(cmd):
            return _deny(LIVE + "echoing a secret-looking variable on stream is blocked. Use it without printing it.", "echo_secret", cmd)
        if SENSITIVE.search(cmd):
            return _deny(LIVE + "credential stores (~/.ssh, ~/.aws, gh config, .netrc, ...) are off-limits while streaming.", "credential_path", cmd)
        if ENV_FILE.search(cmd):
            return _env_file_rule(cfg, wrapped, cmd)
        return None
    if not live:
        return None
    paths = [str(ti.get(k, "")) for k in ("file_path", "path", "pattern", "notebook_path") if ti.get(k)]
    for p in paths:
        if SENSITIVE.search(p):
            return _deny(LIVE + "credential stores (~/.ssh, ~/.aws, gh config, .netrc, ...) are off-limits while streaming.", "credential_path", p)
        if ENV_FILE.search(" " + p):
            return _env_file_rule(cfg, wrapped, p)
    return None


def _env_file_rule(cfg: dict, wrapped: bool, detail: str) -> dict | None:
    mode = cfg.get("env_reads", "redact")
    if mode == "allow":
        return None
    if mode == "redact" and wrapped:
        state.log_event({"type": "env_read_allowed", "detail": detail[:120]})
        return None  # the streamer wrapper masks the values on screen
    why = ("config env_reads=block" if mode == "block" else "this session is not running under 'streamer claude', so nothing would mask the values")
    return _deny(LIVE + f"reading .env files is blocked ({why}).", "env_file", detail)


def pretooluse_main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    out = decide(payload)
    if out:
        print(json.dumps(out))
    return 0


def statusline_main() -> int:
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        payload = {}
    model = ((payload.get("model") or {}).get("display_name")) or ""
    if state.is_live():
        st = state.read_stats()
        n = st.get("distinct", 0)
        s = f"\x1b[1;97;41m \U0001f534 LIVE \x1b[0m \x1b[1;91mredacting\x1b[0m \x1b[2m\u00b7\x1b[0m {n} secret{'s' if n != 1 else ''} masked"
    else:
        s = "\x1b[1;30;47m \u26aa off-air \x1b[0m \x1b[2mredaction paused\x1b[0m"
    if model:
        s += f" \x1b[2m\u00b7 {model}\x1b[0m"
    print(s)
    return 0
