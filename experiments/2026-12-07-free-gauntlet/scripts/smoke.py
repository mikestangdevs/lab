"""Smoke test: each free model once on the trivial clamp() task in the v2 base image, behind labfg-egress. NOT counted."""
import os, json, pathlib, shutil, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd
import metrics
EXP = pathlib.Path(__file__).resolve().parent.parent
SM = pathlib.Path.home() / "lab/fgwork/smoke"
TRIVIAL = pathlib.Path.home() / "lab/experiments/2026-12-07-hard-shootout/smoke-task"   # same smoke task as the hard shootout

def one(arm, tag=""):
    rd = SM / (arm + tag)
    if rd.exists(): subprocess.run(["docker", "run", "--rm", "-v", f"{SM}:/p", "lab-v2-base:2026-12-07", "rm", "-rf", f"/p/{rd.name}"])
    rd.mkdir(parents=True)
    shutil.copytree(TRIVIAL / "workspace", rd / "work"); (rd / "logs").mkdir()
    subprocess.run("git init -q && git add -A && git -c user.email=lab@localhost -c user.name=lab commit -qm base", shell=True, cwd=rd / "work")
    pf = TRIVIAL / "PROMPT.md"
    cmd, _ = docker_cmd(arm, f"lab-fgsmoke-{arm}{tag}", rd / "work", rd / "logs", "lab-v2-base:2026-12-07", pf, 600)
    t0 = time.monotonic()
    with open(rd / "logs/stdout.jsonl", "wb") as o, open(rd / "logs/stderr.txt", "wb") as e:
        p = subprocess.run(cmd, stdout=o, stderr=e, stdin=subprocess.DEVNULL)
    wall = time.monotonic() - t0
    diff = subprocess.run("git diff --stat", shell=True, cwd=rd / "work", capture_output=True, text=True).stdout
    tp = subprocess.run(["docker", "run", "--rm", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp", "-v", f"{rd/'work'}:/w", "-w", "/w",
                         "lab-v2-base:2026-12-07", "sh", "-c", "python -m pytest -q 2>&1 | tail -2"], capture_output=True, text=True).stdout
    m = metrics.collect("opencode", rd / "logs")
    res = {"arm": arm, "rc": p.returncode, "wall_s": round(wall, 1), "diff": diff.strip(), "pytest": tp.strip(),
           "calls": m["calls"], "output": m["output"], "errors": m["errors"][:3],
           "stderr_tail": (rd / "logs/stderr.txt").read_text(errors="replace")[-400:]}
    (rd / "smoke.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res), flush=True)
    return res

if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    arms = sys.argv[1:]
    with ThreadPoolExecutor(3) as ex: list(ex.map(one, arms))
