"""COUNTED muse-ember real-bugs runs (copied from the free gauntlet run_fg.py; only RUNS/LOG paths, ARMS and container-name prefix changed). Original docstring: COUNTED free-gauntlet runs (adapted from the hard shootout run_v2.py). 10 free OpenCode models x 10 tasks x 3 runs.
Resumable: a run is done when result.json exists. Scheduling: one global job order, rep-major, interleaved by
(rep, task) with the model order rotated per slot (`--order` prints it), pulled by 3 workers (<= 3 concurrent runs
total against OpenCode's free endpoint), so no model gets a systematically better window. Every job: fresh
workspace, --internal docker network behind the labfg-egress allowlist (opencode.ai:443 only), 100-step cap,
30-min wall cap, identical PROMPT.md bytes (read in place from the hard shootout's tasks/).
Retry rule: unchanged from the hard shootout README; HTTP 429 before any model response is added to the
connection-level patterns (pre-registered in this experiment's README)."""
import datetime as dt, json, pathlib, queue, shutil, subprocess, sys, threading, time, zoneinfo
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd, MAX_STEPS, MODELS
from v2common import fresh_workspace, grade, TASKS
import metrics, leakcheck
CT = zoneinfo.ZoneInfo("America/Chicago")
RUNS = pathlib.Path.home() / "lab/runs-me"
LOG = pathlib.Path.home() / "lab/mework/logs/run_me.log"
WALL = 1800
TASK_IDS = ["tomlkit-716", "tomlkit-717", "tenacity-653", "pydsettings-1006", "black-5533",
            "markdown-it-439", "markdown-1648", "pytest-15053", "tinydb-658", "sqlglot-9170"]
ARMS = ["muse-ember", "deepseek-free"]
REPS = 3
WORKERS = 3
lock = threading.Lock()

def say(msg):
    line = f"{dt.datetime.now(CT):%m-%d %H:%M:%S} {msg}"
    with lock:
        print(line, flush=True)
        with open(LOG, "a") as f: f.write(line + "\n")

def order():
    jobs = []
    for rep in range(1, REPS + 1):
        for i, t in enumerate(TASK_IDS):
            k = (i + rep) % len(ARMS)
            jobs += [(a, t, rep) for a in ARMS[k:] + ARMS[:k]]
    return jobs

def infra_failure(m, rc, stderr):
    """Infra failure = the run never reached the model: zero model calls AND zero output tokens recorded
    by the harness, AND either docker itself failed (rc 125/126/127) or the logs show a connection-level error
    (refused/reset/unreachable/DNS/proxy, or HTTP 429 rate limit) before any model response. Anything that got a model response counts."""
    if (m.get("calls") or 0) > 0 or (m.get("output") or 0) > 0:
        return None
    if rc in (125, 126, 127):
        return f"docker rc={rc}"
    low = stderr.lower()
    for pat in ("connection refused", "connecterror", "connection reset", "econnrefused", "network is unreachable",
                "name or service not known", "getaddrinfo", "enotfound", "failed to establish a new connection",
                "proxy", "connection error", "apiconnectionerror", "unable to connect",
                '"statuscode":429', '"statuscode": 429', "freeusagelimit", "rate limit", "too many requests"):
        if pat in low:
            return f"no model call; log has '{pat}'"
    return None

def attempt(arm, tid, rep, rd):
    rd.mkdir(parents=True); (rd / "logs").mkdir()
    fresh_workspace(tid, rd / "work")
    pf = TASKS / tid / "PROMPT.md"
    name = f"lab-me-{arm}-{tid}-{rep}"
    subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    cmd, _ = docker_cmd(arm, name, rd / "work", rd / "logs", f"lab-v2-task:{tid}", pf, WALL)
    (rd / "cmd.json").write_text(json.dumps(cmd))
    start = dt.datetime.now(CT); t0 = time.monotonic(); killed = False
    with open(rd / "logs/stdout.jsonl", "wb") as o, open(rd / "logs/stderr.txt", "wb") as e:
        try:
            p = subprocess.run(cmd, stdout=o, stderr=e, stdin=subprocess.DEVNULL, timeout=WALL + 90)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True); rc = None; killed = True
    wall = time.monotonic() - t0
    end = dt.datetime.now(CT)
    m = metrics.collect("opencode", rd / "logs")
    err = (rd / "logs/stderr.txt").read_text(errors="replace")[-20000:] + "\n".join(m.get("errors") or [])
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
    res = {"arm": arm, "model": MODELS[arm], "task": tid, "rep": rep, "kind": "counted", "max_steps": MAX_STEPS, "wall_cap_s": WALL,
           **info, "infra_retry": retried, **g, "leak": leak}
    (rd / "result.json").write_text(json.dumps(res, indent=1))
    m = info["metrics"]
    say(f"done  {arm} {tid} #{rep} pass={g['passed']} wall={info['wall_s']:.0f}s rc={info['exit_code']} "
        f"calls={m.get('calls')} out={m.get('output')} errs={len(m.get('errors') or [])} f2p_fail={len(g['f2p_failed'])}/{g['f2p_total']} "
        f"p2p_fail={len(g['p2p_failed'])}/{g['p2p_total']} leakflags={len(leak['flags'])}")

def worker(q):
    while True:
        try: job = q.get_nowait()
        except queue.Empty: return
        try: run(*job)
        except Exception as e:
            say(f"RUNNER ERROR {job}: {e!r}")

if __name__ == "__main__":
    jobs = order()
    if len(sys.argv) > 1 and sys.argv[1] == "--order":
        for j in jobs: print(*j)
        sys.exit()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    say(f"runner start: {len(jobs)} jobs, {WORKERS} workers")
    q = queue.Queue()
    for j in jobs: q.put(j)
    ts = [threading.Thread(target=worker, args=(q,)) for _ in range(WORKERS)]
    for t in ts: t.start(); time.sleep(5)
    for t in ts: t.join()
    say("runner finished")
