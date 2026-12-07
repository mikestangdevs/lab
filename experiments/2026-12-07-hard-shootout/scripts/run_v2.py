"""COUNTED v2 runs. 5 local arms x 10 tasks x 3 runs. Resumable: a run is done when result.json exists.
Scheduling: one global job order, interleaved by (rep, task) with the arm order rotated per slot, so no arm
gets a systematically better gateway window. DeepSeek jobs: 3 workers (gateway total concurrency <= 3).
Opus jobs: 1 worker (Anthropic API, not the gateway). Every job: fresh workspace, --internal docker
network behind the egress allowlist, 100-step cap, 30-min wall cap, identical PROMPT.md bytes.
Retry rule (same for every arm): see README 'Retry rule'; implemented in infra_failure()."""
import datetime as dt, json, pathlib, queue, shutil, subprocess, sys, threading, time, zoneinfo
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd, MAX_STEPS
from v2common import fresh_workspace, grade, TASKS
import metrics, leakcheck
CT = zoneinfo.ZoneInfo("America/Chicago")
RUNS = pathlib.Path.home() / "lab/runs-v2"
LOG = pathlib.Path.home() / "lab/v2work/logs/run_v2.log"
WALL = 1800
TASK_IDS = ["tomlkit-716", "tomlkit-717", "tenacity-653", "pydsettings-1006", "black-5533",
            "markdown-it-439", "markdown-1648", "pytest-15053", "tinydb-658", "sqlglot-9170"]
DS_ARMS = ["ds-opencode", "ds-claude", "ds-hermes", "ds-freehand"]
REPS = 3
lock = threading.Lock()

def say(msg):
    line = f"{dt.datetime.now(CT):%m-%d %H:%M:%S} {msg}"
    with lock:
        print(line, flush=True)
        with open(LOG, "a") as f: f.write(line + "\n")

def order():
    ds, op = [], []
    for rep in range(1, REPS + 1):
        for i, t in enumerate(TASK_IDS):
            k = (i + rep) % len(DS_ARMS)
            ds += [(a, t, rep) for a in DS_ARMS[k:] + DS_ARMS[:k]]
            op.append(("opus-claude", t, rep))
    return ds, op

def rmtree_docker(p):
    if p.exists():
        subprocess.run(["docker", "run", "--rm", "-v", f"{p.parent}:/p", "lab-v2-base:2026-12-07", "rm", "-rf", f"/p/{p.name}"], capture_output=True)

def infra_failure(m, rc, stderr):
    """Infra failure = the run never reached the model: zero model calls AND zero output tokens recorded
    by the harness, AND either docker itself failed (rc 125/126/127) or the logs show a connection-level error
    (refused/reset/unreachable/DNS/proxy) before any model response. Anything that got a model response counts."""
    if (m.get("calls") or 0) > 0 or (m.get("output") or 0) > 0:
        return None
    if rc in (125, 126, 127):
        return f"docker rc={rc}"
    low = stderr.lower()
    for pat in ("connection refused", "connecterror", "connection reset", "econnrefused", "network is unreachable",
                "name or service not known", "getaddrinfo", "enotfound", "failed to establish a new connection",
                "proxy", "connection error", "apiconnectionerror", "unable to connect"):
        if pat in low:
            return f"no model call; log has '{pat}'"
    return None

def attempt(arm, tid, rep, rd):
    rd.mkdir(parents=True); (rd / "logs").mkdir()
    fresh_workspace(tid, rd / "work")
    pf = TASKS / tid / "PROMPT.md"
    name = f"lab-v2-{arm}-{tid}-{rep}"
    subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    cmd, stdin = docker_cmd(arm, name, rd / "work", rd / "logs", f"lab-v2-task:{tid}", pf, WALL)
    (rd / "cmd.json").write_text(json.dumps(cmd))
    start = dt.datetime.now(CT); t0 = time.monotonic(); killed = False
    with open(rd / "logs/stdout.jsonl", "wb") as o, open(rd / "logs/stderr.txt", "wb") as e:
        try:
            p = subprocess.run(cmd, stdout=o, stderr=e, stdin=open(pf, "rb") if stdin else subprocess.DEVNULL, timeout=WALL + 90)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True); rc = None; killed = True
    wall = time.monotonic() - t0
    end = dt.datetime.now(CT)
    m = metrics.collect(arm, rd / "logs")
    err = (rd / "logs/stderr.txt").read_text(errors="replace")[-20000:] + "\n".join(m.get("errors") or [])
    if arm in ("ds-opencode", "ds-claude", "opus-claude"):
        err += (rd / "logs/stdout.jsonl").read_text(errors="replace")[-20000:]
    return dict(start_ct=start.isoformat(timespec="seconds"), end_ct=end.isoformat(timespec="seconds"),
                wall_s=round(wall, 1), exit_code=rc, timed_out=killed or rc in (124, 137), metrics=m), err

def run(arm, tid, rep):
    rd = RUNS / arm / tid / str(rep)
    if (rd / "result.json").exists():
        return
    if rd.exists():   # left half-done by an interrupted runner: infra by definition; archive, then rerun
        dst = RUNS / "_aborted" / f"{arm}__{tid}__{rep}__{time.strftime('%Y%m%d-%H%M%S')}"
        dst.parent.mkdir(exist_ok=True); shutil.move(str(rd), dst)
        say(f"ARCHIVED half-done {arm} {tid} #{rep} -> {dst.name}")
    say(f"start {arm} {tid} #{rep}")
    info, err = attempt(arm, tid, rep, rd)
    retried = None
    why = infra_failure(info["metrics"], info["exit_code"], err)
    if why:
        dst = RUNS / "_infra_retries" / f"{arm}__{tid}__{rep}__{time.strftime('%Y%m%d-%H%M%S')}"
        dst.parent.mkdir(exist_ok=True); shutil.move(str(rd), dst)
        say(f"INFRA {arm} {tid} #{rep}: {why}; retrying once in 60s")
        time.sleep(60)
        info, err = attempt(arm, tid, rep, rd)
        retried = {"reason": why, "archived": dst.name}
        why2 = infra_failure(info["metrics"], info["exit_code"], err)
        if why2: info["infra_failure_after_retry"] = why2
    subprocess.run(f"git add -A . 2>/dev/null; git diff --cached > {rd/'agent.diff'}", shell=True, cwd=rd / "work")
    g = grade(tid, rd / "work", keep_dir=rd)
    (rd / "grade_stdout.txt").write_text(g.pop("stdout_tail"))
    leak = leakcheck.check(arm, tid, rd)
    res = {"arm": arm, "task": tid, "rep": rep, "kind": "counted", "max_steps": MAX_STEPS, "wall_cap_s": WALL,
           **info, "infra_retry": retried, **g, "leak": leak}
    (rd / "result.json").write_text(json.dumps(res, indent=1))
    m = info["metrics"]
    say(f"done  {arm} {tid} #{rep} pass={g['passed']} wall={info['wall_s']:.0f}s rc={info['exit_code']} "
        f"calls={m.get('calls')} out={m.get('output')} f2p_fail={len(g['f2p_failed'])}/{g['f2p_total']} "
        f"p2p_fail={len(g['p2p_failed'])}/{g['p2p_total']} leakflags={len(leak['flags'])}")

def worker(q):
    while True:
        try: job = q.get_nowait()
        except queue.Empty: return
        try: run(*job)
        except Exception as e:
            say(f"RUNNER ERROR {job}: {e!r}")

if __name__ == "__main__":
    ds, op = order()
    if len(sys.argv) > 1 and sys.argv[1] == "--order":
        for j in ds: print(*j)
        sys.exit()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    say(f"runner start: {len(ds)} DeepSeek jobs (3 workers), {len(op)} Opus jobs (1 worker)")
    qd, qo = queue.Queue(), queue.Queue()
    for j in ds: qd.put(j)
    for j in op: qo.put(j)
    ts = [threading.Thread(target=worker, args=(qd,)) for _ in range(3)] + [threading.Thread(target=worker, args=(qo,))]
    for t in ts: t.start(); time.sleep(5)
    for t in ts: t.join()
    say("runner finished")
