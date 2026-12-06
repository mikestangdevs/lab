"""Run every (rep, task) for one arm, serially, in a throwaway container per run.

Usage: python3 run_arm.py ARM [--pilot TASK] [--reps 3]
Order is identical for every arm: rep 1 t1..t8, rep 2 t1..t8, rep 3 t1..t8.
"""
import argparse
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import sys
import time
import zoneinfo

from common import EXP, IMAGE, RUNS, TASKS, TASK_IDS, GID, UID, fresh_workspace

CT = zoneinfo.ZoneInfo("America/Chicago")
WALL_LIMIT = 900          # seconds per run, enforced inside the container
OUTER_LIMIT = WALL_LIMIT + 60
MAX_STEPS = 40
HOME = pathlib.Path.home()
OPENCODE_BIN = str(HOME / ".opencode/bin/opencode")
CLAUDE_BIN = str(HOME / ".local/share/claude/versions/2.1.330")
CLAUDE_CRED = str(HOME / ".claude/.credentials.json")
CFG = str(EXP / "configs")

ARMS = {
    "tinsel": {"harness": "opencode", "model": "opencode/tinsel-alpha-free"},
    "deepseek": {"harness": "opencode", "model": "labgw/DeepSeek-V4.1-Flash-1017"},
    "opus": {"harness": "claude", "model": "opus"},
}


def now():
    return dt.datetime.now(CT)


def docker_cmd(arm, name, work, prompt):
    a = ARMS[arm]
    base = [
        "docker", "run", "--rm", "--name", name, "--user", f"{UID}:{GID}",
        "--cpus", "2", "--memory", "4g", "--pids-limit", "512",
        "-e", "HOME=/home/agent",
        "--mount", "type=tmpfs,destination=/home/agent,tmpfs-mode=1777",
        "-v", f"{work}:/work", "-w", "/work",
    ]
    if a["harness"] == "opencode":
        base += [
            "-v", f"{OPENCODE_BIN}:/usr/local/bin/opencode:ro",
            "-v", f"{CFG}:/cfg:ro",
            "-e", "OPENCODE_CONFIG=/cfg/opencode.json",
            "-e", "OPENCODE_MODELS_PATH=/cfg/models-snapshot-2026-12-05.json",
            "-e", "OPENCODE_DISABLE_MODELS_FETCH=1",
            "-e", "OPENCODE_DISABLE_AUTOUPDATE=1",
            IMAGE, "timeout", "-k", "15", str(WALL_LIMIT),
            "opencode", "run", "--format", "json", "--title", name,
            "-m", a["model"], "--auto", prompt,
        ]
    else:
        base += [
            "-v", f"{CLAUDE_BIN}:/usr/local/bin/claude:ro",
            "-v", f"{CLAUDE_CRED}:/home/agent/.claude/.credentials.json:ro",
            "-e", "DISABLE_AUTOUPDATER=1",
            "-e", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1",
            IMAGE, "timeout", "-k", "15", str(WALL_LIMIT),
            "claude", "-p", prompt, "--model", a["model"],
            "--output-format", "stream-json", "--verbose",
            "--max-turns", str(MAX_STEPS),
            "--disallowedTools", "WebFetch", "WebSearch",
            "--dangerously-skip-permissions",
        ]
    return base


def run_one(arm, task, n, kind="run"):
    rd = RUNS / arm / task / str(n)
    if (rd / "meta.json").exists():
        print(f"skip {rd} (done)", flush=True)
        return
    if rd.exists():
        shutil.rmtree(rd)
    rd.mkdir(parents=True)
    work = rd / "work"
    fresh_workspace(task, work)
    prompt = (TASKS / task / "workspace" / "TASK.md").read_text()
    name = f"lab-{arm}-{task}-{n}".replace("_", "-")
    cmd = docker_cmd(arm, name, work, prompt)
    attempts = []
    for attempt in (1, 2):
        start = now()
        t0 = time.monotonic()
        with open(rd / "stdout.jsonl", "wb") as out, open(rd / "stderr.txt", "wb") as err:
            try:
                p = subprocess.run(cmd, stdout=out, stderr=err, timeout=OUTER_LIMIT)
                rc = p.returncode
                outer_killed = False
            except subprocess.TimeoutExpired:
                subprocess.run(["docker", "kill", name], capture_output=True)
                rc = None
                outer_killed = True
        wall = time.monotonic() - t0
        end = now()
        attempts.append({"attempt": attempt, "rc": rc, "wall_s": round(wall, 3)})
        out_size = (rd / "stdout.jsonl").stat().st_size
        # Infra-only retry (same for every arm): docker itself failed to start the
        # container (exit 125/126/127) and the agent produced no output at all.
        if rc in (125, 126, 127) and out_size == 0 and attempt == 1:
            shutil.copy2(rd / "stderr.txt", rd / "stderr.attempt1.txt")
            time.sleep(30)
            continue
        break
    meta = {
        "arm": arm, "task": task, "n": n, "kind": kind,
        "harness": ARMS[arm]["harness"], "model": ARMS[arm]["model"],
        "start_ct": start.isoformat(timespec="seconds"),
        "end_ct": end.isoformat(timespec="seconds"),
        "wall_s": round(wall, 3), "exit_code": rc,
        "timed_out": rc in (124, 137) or outer_killed,
        "attempts": attempts,
    }
    (rd / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{end:%H:%M:%S} {arm} {task} #{n} rc={rc} wall={wall:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", choices=sorted(ARMS))
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--pilot", help="run one pilot of this task as run number 0")
    args = ap.parse_args()
    if args.pilot:
        run_one(args.arm, args.pilot, 0, kind="pilot")
        return
    for n in range(1, args.reps + 1):
        for task in TASK_IDS:
            run_one(args.arm, task, n)


if __name__ == "__main__":
    main()
