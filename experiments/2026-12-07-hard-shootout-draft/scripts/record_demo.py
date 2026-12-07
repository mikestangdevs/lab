"""Recording feasibility demo (NOT counted): record OpenCode and FreeHand on the trivial smoke task
with asciinema 2.4.0 (~/lab/.venv/bin/asciinema) and render GIFs with agg 1.9.0 (~/lab/tools/bin/agg).
Same image, mounts and limits as harness.docker_cmd, but human-readable output and a TTY (-t)."""
import pathlib, shlex, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd, EXP
HOME = pathlib.Path.home()
OUT = HOME / "lab/v2work/recordings"; OUT.mkdir(parents=True, exist_ok=True)
pf = EXP / "smoke-task/PROMPT.md"
for arm in sys.argv[1:]:
    w = OUT / f"work-{arm}"; logs = OUT / f"logs-{arm}"
    for p in (w, logs): shutil.rmtree(p, ignore_errors=True)
    shutil.copytree(EXP / "smoke-task/workspace", w); logs.mkdir()
    cmd, _ = docker_cmd(arm, f"lab-rec-{arm}", w, logs, "lab-v2-base:2026-12-07", pf, 600)
    cmd.insert(2, "-t")
    if arm == "ds-opencode":
        cmd[-1] = cmd[-1].replace("--format json ", "")
    elif arm == "ds-freehand":
        cmd.remove("-i"); i = cmd.index("freehand")
        cmd[i:] = ["sh", "-c", " ".join(shlex.quote(x) for x in cmd[i:] if x not in ("-p", "-", "--json")) + ' -p "$(cat /task/PROMPT.md)"']
    cast = OUT / f"{arm}.cast"
    subprocess.run([str(HOME / "lab/.venv/bin/asciinema"), "rec", "-q", "--overwrite", "--cols", "110", "--rows", "32",
                    "-c", " ".join(shlex.quote(x) for x in cmd), str(cast)], stdin=subprocess.DEVNULL)
    subprocess.run([str(HOME / "lab/tools/bin/agg"), "--speed", "1.5", str(cast), str(OUT / f"{arm}.gif")], capture_output=True)
    print(arm, cast.stat().st_size, (OUT / f"{arm}.gif").stat().st_size if (OUT / f"{arm}.gif").exists() else None)
