"""Clone-race runner. Usage: run_cr.py RUNS_ROOT PROMPT TARGET run_id:arm [run_id:arm ...]
Each job: fresh work dir with only target.png, docker run (harness.py), wall time from a monotonic clock around
docker run, hard kill at wall+90 s, meta.json + stdout.jsonl/stderr.log in RUNS_ROOT/<run_id>/logs. Jobs given together
start together (one thread each)."""
import sys, json, time, shutil, subprocess, pathlib, threading
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import harness
WALL = 1800

def job(root, prompt, target, rid, arm):
    d = pathlib.Path(root) / rid; work, logs = d / "work", d / "logs"
    if d.exists(): raise SystemExit(f"{d} exists, refusing to overwrite")
    work.mkdir(parents=True); logs.mkdir(parents=True)
    shutil.copy(target, work / "target.png")
    name = f"labcr-{rid}"
    cmd = harness.docker_cmd(arm, name, work, logs, pathlib.Path(prompt).resolve(), WALL)
    (logs / "cmd.json").write_text(json.dumps(cmd))
    t0 = time.time(); m0 = time.monotonic(); killed = False
    with open(logs / "stdout.jsonl", "w") as out, open(logs / "stderr.log", "w") as err:
        p = subprocess.Popen(cmd, stdout=out, stderr=err)
        try: rc = p.wait(timeout=WALL + 90)
        except subprocess.TimeoutExpired:
            killed = True; subprocess.run(["docker", "kill", name], capture_output=True); rc = p.wait()
    meta = dict(run_id=rid, arm=arm, model=harness.ARMS[arm], exit_code=rc, hard_killed=killed,
                wall_s=round(time.monotonic() - m0, 1), start_epoch=t0, end_epoch=time.time(), wall_cap_s=WALL,
                step_cap=harness.MAX_STEPS)
    (logs / "meta.json").write_text(json.dumps(meta, indent=1)); print(json.dumps(meta), flush=True)

if __name__ == "__main__":
    root, prompt, target = sys.argv[1:4]
    ts = [threading.Thread(target=job, args=(root, prompt, target, *j.split(":"))) for j in sys.argv[4:]]
    for t in ts: t.start()
    for t in ts: t.join()
