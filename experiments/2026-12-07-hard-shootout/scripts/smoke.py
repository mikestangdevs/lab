"""Smoke test: each harness once on a trivial task in the v2 base image. NOT counted anywhere."""
import os, json, pathlib, shutil, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd
EXP = pathlib.Path(__file__).resolve().parent.parent
SM = pathlib.Path.home() / "lab/v2work/smoke-egress"
TRIVIAL = EXP / "smoke-task"
for arm in sys.argv[1:]:
    rd = SM / arm
    shutil.rmtree(rd, ignore_errors=True); rd.mkdir(parents=True)
    shutil.copytree(TRIVIAL / "workspace", rd / "work"); (rd / "logs").mkdir()
    subprocess.run("git init -q && git add -A && git -c user.email=lab@localhost -c user.name=lab commit -qm base", shell=True, cwd=rd / "work")
    pf = TRIVIAL / "PROMPT.md"
    cmd, stdin = docker_cmd(arm, f"lab-smoke-{arm}", rd / "work", rd / "logs", "lab-v2-base:2026-12-07", pf, 600)
    t0 = time.monotonic()
    with open(rd / "logs/stdout.jsonl", "wb") as o, open(rd / "logs/stderr.txt", "wb") as e:
        p = subprocess.run(cmd, stdout=o, stderr=e, stdin=open(pf) if stdin else subprocess.DEVNULL)
    wall = time.monotonic() - t0
    diff = subprocess.run("git diff --stat", shell=True, cwd=rd / "work", capture_output=True, text=True).stdout
    tp = subprocess.run(["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp", "-v", f"{rd/'work'}:/w", "-w", "/w",
                         "lab-v2-base:2026-12-07", "sh", "-c", "pip -q install --user pytest >/dev/null 2>&1; python -m pytest -q 2>&1 | tail -2"],
                        capture_output=True, text=True).stdout
    res = {"arm": arm, "rc": p.returncode, "wall_s": round(wall, 1), "diff": diff.strip(), "pytest": tp.strip()}
    (rd / "smoke.json").write_text(json.dumps(res, indent=2))
    print(json.dumps(res), flush=True)
