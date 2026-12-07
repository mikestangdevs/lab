"""Difficulty calibration: ONE DeepSeek V4.1 Flash + OpenCode attempt per task. These runs do NOT
count toward any result; they only decide which tasks go into the locked v2 set.
Usage: python3 calib.py TASK [TASK...]   (serial; one gateway request stream at a time)"""
import datetime as dt, json, pathlib, shutil, subprocess, sys, time, zoneinfo
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd
from v2common import fresh_workspace, grade, TASKS
CT = zoneinfo.ZoneInfo("America/Chicago")
OUT = pathlib.Path.home() / "lab/v2work/calibration"
WALL = 1800

def run(tid, arm="ds-opencode"):
    rd = OUT / arm / tid
    if (rd / "result.json").exists():
        print("skip", tid); return
    if rd.exists():
        subprocess.run(["docker", "run", "--rm", "-v", f"{rd.parent}:/p", "lab-v2-base:2026-12-07", "rm", "-rf", f"/p/{tid}"])
    rd.mkdir(parents=True); (rd / "logs").mkdir()
    fresh_workspace(tid, rd / "work")
    pf = TASKS / tid / "PROMPT.md"
    name = f"lab-cal-{arm}-{tid}"
    cmd, stdin = docker_cmd(arm, name, rd / "work", rd / "logs", f"lab-v2-task:{tid}", pf, WALL)
    start = dt.datetime.now(CT); t0 = time.monotonic()
    with open(rd / "logs/stdout.jsonl", "wb") as o, open(rd / "logs/stderr.txt", "wb") as e:
        try:
            p = subprocess.run(cmd, stdout=o, stderr=e, stdin=open(pf) if stdin else subprocess.DEVNULL, timeout=WALL + 90)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True); rc = None
    wall = time.monotonic() - t0
    diff = subprocess.run(["git", "diff", "--stat"], cwd=rd / "work", capture_output=True, text=True).stdout
    subprocess.run(f"git add -A . 2>/dev/null; git diff --cached > {rd/'agent.diff'}", shell=True, cwd=rd / "work")
    g = grade(tid, rd / "work", keep_dir=rd)
    res = {"task": tid, "arm": arm, "kind": "calibration (not counted)", "start_ct": start.isoformat(timespec="seconds"),
           "wall_s": round(wall, 1), "exit_code": rc, "timed_out": rc in (124, 137, None),
           "diffstat": diff.strip().splitlines()[-1:] , **{k: v for k, v in g.items() if k != "stdout_tail"}}
    (rd / "grade_stdout.txt").write_text(g["stdout_tail"])
    (rd / "result.json").write_text(json.dumps(res, indent=1))
    print(f'{dt.datetime.now(CT):%H:%M:%S} {tid} pass={g["passed"]} f2p_fail={len(g["f2p_failed"])}/{g["f2p_total"]} '
          f'p2p_fail={len(g["p2p_failed"])}/{g["p2p_total"]} wall={wall:.0f}s rc={rc}', flush=True)

if __name__ == "__main__":
    for t in sys.argv[1:]:
        run(t)
