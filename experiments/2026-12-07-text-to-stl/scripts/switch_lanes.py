"""One-shot: switch cadrunA (2 mixed workers) to the lanes runner at a safe moment.
Safe moment = no sonnet/deepseek job is grading (container exited, result.json not yet written) and every in-flight job
is either a Sonnet job or started < 120 s ago. Then: SIGTERM the old runner, docker kill its in-flight containers (they
are archived to _aborted/ and rerun by the new runner's existing half-done rule), confirm no gateway container is left,
start the lanes runner in tmux session cadrunA with the same tee log. Never touches cadrunB or subq containers."""
import datetime as dt, os, re, signal, subprocess, sys, time, zoneinfo
from pathlib import Path
CT = zoneinfo.ZoneInfo("America/Chicago"); H = Path.home()
LOG, OUT = H / "lab/cadwork/logs/run_cad.log", H / "lab/cadwork/logs/switch.log"
OLD_PID = int(sys.argv[1]); SINCE = "12-07 15:35:07"
S = H / "lab/experiments/2026-12-07-text-to-stl/scripts"; PY = H / "lab/cadwork/venv/bin/python"
def note(m):
    l = f"{dt.datetime.now(CT):%m-%d %H:%M:%S} {m}"; print(l, flush=True); open(OUT, "a").write(l + "\n")
def state():
    inflight = {}
    for line in LOG.read_text().splitlines():
        if line[:14] < SINCE: continue
        m = re.match(r"(\S+ \S+) (start|done) +(sonnet|deepseek) (\S+) #(\d)", line)
        if not m: continue
        k = (m[3], m[4], m[5]); t = dt.datetime.strptime("2026-" + m[1], "%Y-%m-%d %H:%M:%S").replace(tzinfo=CT)
        if m[2] == "start": inflight[k] = t
        else: inflight.pop(k, None)
    up = set(subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split())
    return inflight, up
deadline = time.time() + 40 * 60
while True:
    if not Path(f"/proc/{OLD_PID}").exists(): note("old runner already gone; abort, nothing done"); sys.exit(1)
    inflight, up = state(); now = dt.datetime.now(CT); ok = True; desc = []
    for (arm, spec, rep), t in inflight.items():
        age = (now - t).total_seconds(); running = f"lab-cad-{arm}-{spec}-{rep}" in up
        if not running and age > 15: ok = False; desc.append(f"{arm} {spec}#{rep} GRADING")
        elif arm != "sonnet" and age >= 120: ok = False; desc.append(f"{arm} {spec}#{rep} {age:.0f}s")
        else: desc.append(f"{arm} {spec}#{rep} {age:.0f}s ok")
    if ok: break
    if time.time() > deadline: note("no safe moment in 40 min; abort, nothing done: " + "; ".join(desc)); sys.exit(1)
    time.sleep(2)
note("SAFE MOMENT: " + ("; ".join(desc) or "nothing in flight"))
os.kill(OLD_PID, signal.SIGTERM)
for _ in range(50):
    if not Path(f"/proc/{OLD_PID}").exists(): break
    time.sleep(0.2)
note(f"old runner pid {OLD_PID} gone={not Path(f'/proc/{OLD_PID}').exists()}")
for (arm, spec, rep) in inflight:
    n = f"lab-cad-{arm}-{spec}-{rep}"; r = subprocess.run(["docker", "kill", n], capture_output=True, text=True)
    note(f"docker kill {n}: rc={r.returncode}")
for _ in range(60):
    up = [n for n in subprocess.run(["docker", "ps", "--format", "{{.Names}}"], capture_output=True, text=True).stdout.split()
          if n.startswith(("lab-cad-sonnet-", "lab-cad-deepseek-"))]
    if not up: break
    time.sleep(1)
if up: note(f"containers still up {up}; NOT starting lanes runner"); sys.exit(1)
for _ in range(30):
    if subprocess.run(["tmux", "has-session", "-t", "cadrunA"], capture_output=True).returncode: break
    time.sleep(1)
else:
    note("tmux cadrunA still exists; NOT starting"); sys.exit(1)
cmd = f"cd {S} && {PY} run_cad_lanes.py --lane sonnet=3 --lane deepseek=3 2>&1 | tee -a {H}/lab/cadwork/logs/runA.txt"
subprocess.run(["tmux", "new", "-d", "-s", "cadrunA", cmd], check=True)
note("started lanes runner in tmux cadrunA: sonnet=3 deepseek=3")
