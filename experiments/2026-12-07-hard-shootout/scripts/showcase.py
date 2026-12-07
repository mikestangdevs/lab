"""SHOWCASE runs — NOT COUNTED. Live terminal recordings (asciinema + agg) of a harness on one task, same image,
network allowlist, limits and prompt as the counted runs, but human-readable output with a TTY.
Usage: python3 showcase.py TASK ARM [ARM...]   -> ~/lab/v2work/showcase/<arm>-<task>.{cast,gif,mp4} + result.json"""
import json, os, pathlib, shlex, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd
from v2common import fresh_workspace, grade, TASKS
from run_v2 import rmtree_docker
HOME = pathlib.Path.home()
OUT = HOME / "lab/v2work/showcase"; OUT.mkdir(parents=True, exist_ok=True)
AGG, ASC = str(HOME / "lab/tools/bin/agg"), str(HOME / "lab/.venv/bin/asciinema")
tid = sys.argv[1]
pf = TASKS / tid / "PROMPT.md"
for arm in sys.argv[2:]:
    rd = OUT / f"{arm}-{tid}{os.environ.get('SHOW_TAG', '')}"; rmtree_docker(rd); rd.mkdir(); (rd / "logs").mkdir()
    fresh_workspace(tid, rd / "work")
    cmd, _ = docker_cmd(arm, f"lab-show-{arm}", rd / "work", rd / "logs", f"lab-v2-task:{tid}", pf, 1800)
    cmd.insert(2, "-t")
    if arm == "ds-opencode":
        cmd[-1] = cmd[-1].replace("--format json ", "")
    elif arm == "ds-freehand":
        cmd.remove("-i"); i = cmd.index("/opt/freehand/bin/python")
        cmd[i:] = ["sh", "-c", " ".join(shlex.quote(x) for x in cmd[i:] if x not in ("-p", "-", "--json")) + ' -p "$(cat /task/PROMPT.md)"']
    banner = f"printf '\\033[2mSHOWCASE run (not counted) · {arm} · {tid} · same prompt/limits as counted runs\\033[0m\\n\\n'; "
    cast = rd / f"{arm}-{tid}.cast"
    t0 = time.monotonic()
    subprocess.run([ASC, "rec", "-q", "--overwrite", "--cols", "120", "--rows", "34", "-i", "2",
                    "-c", "sh -c " + shlex.quote(banner + " ".join(shlex.quote(x) for x in cmd)), str(cast)], stdin=subprocess.DEVNULL)
    wall = time.monotonic() - t0
    g = grade(tid, rd / "work"); g.pop("stdout_tail")
    (rd / "result.json").write_text(json.dumps({"kind": "SHOWCASE (not counted)", "arm": arm, "task": tid, "wall_s": round(wall, 1), **g}, indent=1))
    gif = rd / f"{arm}-{tid}.gif"
    subprocess.run([AGG, "--speed", "3", "--idle-time-limit", "1.5", "--font-size", "14", "--theme", "monokai", str(cast), str(gif)], capture_output=True)
    subprocess.run(["docker", "run", "--rm", "--user", f"{subprocess.check_output(['id','-u']).decode().strip()}", "-v", f"{rd}:/w", "-w", "/w",
                    "mwader/static-ffmpeg:7.1", "-y", "-loglevel", "error", "-i", gif.name, "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", gif.with_suffix(".mp4").name])
    print(arm, tid, "pass" if g["passed"] else "fail", f"{wall:.0f}s", gif.stat().st_size if gif.exists() else None, flush=True)
