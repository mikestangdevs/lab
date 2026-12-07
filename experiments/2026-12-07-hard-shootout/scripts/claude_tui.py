"""Headless recording of Claude Code's INTERACTIVE TUI (showcase only, not counted). Pre-seeds onboarding/trust in a
fresh tmpfs HOME and installs a Stop hook that ends the container when the agent finishes its turn.
Usage: python3 claude_tui.py ARM TASK|smoke   (ARM = ds-claude | opus-claude)"""
import json, os, pathlib, shlex, shutil, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd, EXP
from v2common import fresh_workspace, grade, TASKS
from run_v2 import rmtree_docker
HOME = pathlib.Path.home()
OUT = HOME / "lab/v2work/showcase"; OUT.mkdir(parents=True, exist_ok=True)
AGG, ASC = str(HOME / "lab/tools/bin/agg"), str(HOME / "lab/.venv/bin/asciinema")
arm, tid = sys.argv[1], sys.argv[2]
rd = OUT / f"{arm}-tui-{tid}{os.environ.get('SHOW_TAG', '')}"; rmtree_docker(rd); rd.mkdir(); (rd / "logs").mkdir()
if tid == "smoke":
    shutil.copytree(EXP / "smoke-task/workspace", rd / "work"); pf = EXP / "smoke-task/PROMPT.md"; image = "lab-v2-base:2026-12-07"
else:
    fresh_workspace(tid, rd / "work"); pf = TASKS / tid / "PROMPT.md"; image = f"lab-v2-task:{tid}"
seed = rd / "seed"; seed.mkdir()
(seed / "claude.json").write_text(json.dumps({"hasCompletedOnboarding": True, "bypassPermissionsModeAccepted": True,
    "theme": "dark", "projects": {"/work": {"hasTrustDialogAccepted": True, "hasCompletedProjectOnboarding": True}}}))
(seed / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Bash", "Edit", "Write", "Read", "Glob", "Grep", "MultiEdit", "NotebookEdit", "TodoWrite", "Task"],
    "deny": ["WebFetch", "WebSearch"]}, "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "sleep 3; kill -TERM 1"}]}]}}))
cmd, _ = docker_cmd(arm, f"lab-tui-{arm}", rd / "work", rd / "logs", image, pf, 1800)
cmd.insert(2, "-t")
j = cmd.index(image); cmd[j:j] = ["-v", f"{seed}:/seed:ro"]
i = cmd.index("sh")
model = "deepseek-flash" if arm == "ds-claude" else "opus"
cmd[i:] = ["sh", "-c", "mkdir -p ~/.claude && cp /seed/claude.json ~/.claude.json && cp /seed/settings.json ~/.claude/settings.json && "
           f'printf "\\033[2mSHOWCASE run (not counted) · Claude Code interactive · {arm} · {tid}\\033[0m\\n"; sleep 1; '
           f'exec claude --model {model} --max-turns 100 "$(cat /task/PROMPT.md)"']
(rd / "cmd.json").write_text(json.dumps(cmd))
cast = rd / f"{arm}-{tid}.cast"; t0 = time.monotonic()
subprocess.run([ASC, "rec", "-q", "--overwrite", "--cols", "120", "--rows", "34", "-i", "2", "-c", " ".join(shlex.quote(x) for x in cmd), str(cast)], stdin=subprocess.DEVNULL)
wall = time.monotonic() - t0
if tid != "smoke":
    g = grade(tid, rd / "work"); g.pop("stdout_tail")
else:
    g = {"passed": None}
(rd / "result.json").write_text(json.dumps({"kind": "SHOWCASE (not counted)", "arm": arm, "task": tid, "wall_s": round(wall, 1), **g}, indent=1))
gif = cast.with_suffix(".gif")
subprocess.run([AGG, "--speed", "3", "--idle-time-limit", "1.5", "--font-size", "14", "--theme", "monokai", str(cast), str(gif)], capture_output=True)
print(arm, tid, g.get("passed"), f"{wall:.0f}s", gif.stat().st_size if gif.exists() else None)
