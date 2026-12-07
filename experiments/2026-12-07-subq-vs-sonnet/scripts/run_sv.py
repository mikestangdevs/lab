"""COUNTED SubQ-vs-Sonnet runs. 2 arms x 10 tasks x 3 runs = 60.
Resumable: a run is done when result.json exists. One global job order, rep-major, tasks in a fixed order, and within each
(rep, task) slot the arm order alternates (`--order` prints it), pulled by 3 workers (<= 3 concurrent runs total), so neither
arm gets a systematically better window. Every job: fresh workspace (single commit, no upstream history), per-arm --internal
docker network whose only exit is that arm's allowlist proxy, 100-step / 100-max-turn cap, 30-min wall cap, identical PROMPT.md.
The runner reads the agent's stdout line by line and stamps each line with seconds since `docker run` started
(logs/stdout_times.tsv), which is what time-to-first-edit is measured from.
Retry rule (pre-registered in README): a run that never reached the model (0 model calls and 0 output tokens, AND docker rc
125-127 or a connection-level / HTTP 429 error before any model response) is archived under _infra_retries and rerun once.
Usage: python3 run_sv.py [--order | --smoke ARM TASK]"""
import datetime as dt, json, pathlib, queue, shutil, subprocess, sys, threading, time, zoneinfo
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd, MAX_STEPS, MODELS, HARNESS
from v2common import fresh_workspace, grade, TASKS
import metrics, leakcheck
CT = zoneinfo.ZoneInfo("America/Chicago")
RUNS = pathlib.Path.home() / "lab/runs-sv"
LOG = pathlib.Path.home() / "lab/svwork/logs/run_sv.log"
WALL = 1800
TASK_IDS = ["django-37436", "sympy-31087", "pandas-72030", "pylint-11527", "django-37474", "sympy-31500",
            "pandas-72220", "sympy-31248", "django-37438", "sympy-31181"]
ARMS = ["subq", "sonnet"]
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
            arms = ARMS if (i + rep) % 2 == 0 else ARMS[::-1]
            jobs += [(a, t, rep) for a in arms]
    return jobs

INFRA_PATS = ("connection refused", "connecterror", "connection reset", "econnrefused", "network is unreachable",
              "name or service not known", "getaddrinfo", "enotfound", "failed to establish a new connection",
              "proxy", "connection error", "apiconnectionerror", "unable to connect",
              '"statuscode":429', '"statuscode": 429', "freeusagelimit", "rate limit", "too many requests")

def infra_failure(m, rc, stderr):
    if (m.get("calls") or 0) > 0 or (m.get("output") or 0) > 0:
        return None
    if rc in (125, 126, 127):
        return f"docker rc={rc}"
    low = stderr.lower()
    for pat in INFRA_PATS:
        if pat in low:
            return f"no model call; log has '{pat}'"
    return None

CRED = pathlib.Path.home() / ".claude/.credentials.json"
cred_lock = threading.Lock()

def ensure_claude_token(min_left_s=2700):
    """Claude Code in the container gets Michael's OAuth credentials read-only, so it cannot refresh an expired access
    token itself (smoke test 2026-12-07 10:48 CT: 'OAuth access token has expired'). Before each Sonnet run, if fewer
    than 45 min are left, let the host's own Claude Code refresh it with a 1-turn, no-tools call (Claude Code's normal
    refresh; nothing is edited by hand, the token is never read or logged). Only expiresAt is inspected."""
    with cred_lock:
        left = json.loads(CRED.read_text())["claudeAiOauth"]["expiresAt"] / 1000 - time.time()
        if left > min_left_s:
            return
        d = pathlib.Path.home() / "lab/svwork/refresh"; d.mkdir(parents=True, exist_ok=True)
        p = subprocess.run([str(pathlib.Path.home() / ".local/bin/claude"), "-p", "Reply with the single word: ok", "--model", MODELS["sonnet"],
                            "--max-turns", "1", "--output-format", "json", "--tools", ""], cwd=d, capture_output=True, text=True, timeout=180)
        new_left = json.loads(CRED.read_text())["claudeAiOauth"]["expiresAt"] / 1000 - time.time()
        say(f"TOKEN refresh: {left/60:.0f} min were left; host claude rc={p.returncode}; now {new_left/60:.0f} min left")

def attempt(arm, tid, rep, rd):
    if arm == "sonnet":
        ensure_claude_token()
    rd.mkdir(parents=True); (rd / "logs").mkdir()
    fresh_workspace(tid, rd / "work")
    pf = TASKS / tid / "PROMPT.md"
    name = f"lab-sv-{arm}-{tid}-{rep}"
    subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    cmd = docker_cmd(arm, name, rd / "work", rd / "logs", f"lab-sv-task:{tid}", pf, WALL)
    (rd / "cmd.json").write_text(json.dumps(cmd))
    start = dt.datetime.now(CT); t0 = time.monotonic(); killed = False
    with open(rd / "logs/stdout.jsonl", "wb") as o, open(rd / "logs/stdout_times.tsv", "w") as ts, open(rd / "logs/stderr.txt", "wb") as e:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=e, stdin=subprocess.DEVNULL)
        def pump():
            for i, line in enumerate(iter(p.stdout.readline, b"")):
                o.write(line); o.flush(); ts.write(f"{i}\t{time.monotonic() - t0:.3f}\n"); ts.flush()
        th = threading.Thread(target=pump); th.start()
        ip = {}
        def get_ip():   # container IP, to attribute egress-log lines (allowed or denied) to this run
            for _ in range(40):
                q = subprocess.run(["docker", "inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", name],
                                   capture_output=True, text=True)
                if q.returncode == 0 and q.stdout.strip():
                    ip["ip"] = q.stdout.strip(); return
                time.sleep(0.5)
        threading.Thread(target=get_ip, daemon=True).start()
        try:
            rc = p.wait(timeout=WALL + 90)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "kill", name], capture_output=True); rc = p.wait(); killed = True
        th.join()
    wall = time.monotonic() - t0
    end = dt.datetime.now(CT)
    m = metrics.collect(arm, rd / "logs")
    err = (rd / "logs/stderr.txt").read_text(errors="replace")[-20000:] + "\n".join(m.get("errors") or [])
    err += (rd / "logs/stdout.jsonl").read_text(errors="replace")[-20000:]
    return dict(start_ct=start.isoformat(timespec="seconds"), end_ct=end.isoformat(timespec="seconds"),
                wall_s=round(wall, 1), container_ip=ip.get("ip"), exit_code=rc, timed_out=killed or rc in (124, 137), metrics=m), err

def run(arm, tid, rep, runs=RUNS, kind="counted"):
    rd = runs / arm / tid / str(rep)
    if (rd / "result.json").exists():
        return
    if rd.exists():   # left half-done by an interrupted runner: infra by definition; archive, then rerun
        dst = runs / "_aborted" / f"{arm}__{tid}__{rep}__{time.strftime('%Y%m%d-%H%M%S')}"
        dst.parent.mkdir(exist_ok=True); shutil.move(str(rd), dst)
        say(f"ARCHIVED half-done {arm} {tid} #{rep} -> {dst.name}")
    say(f"start {arm} {tid} #{rep}")
    info, err = attempt(arm, tid, rep, rd)
    retried = None
    why = infra_failure(info["metrics"], info["exit_code"], err)
    if why and kind == "counted":
        dst = runs / "_infra_retries" / f"{arm}__{tid}__{rep}__{time.strftime('%Y%m%d-%H%M%S')}"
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
    res = {"arm": arm, "harness": HARNESS[arm], "model": MODELS[arm], "task": tid, "rep": rep, "kind": kind, "max_steps": MAX_STEPS,
           "wall_cap_s": WALL, **info, "infra_retry": retried, **g, "leak": leak}
    (rd / "result.json").write_text(json.dumps(res, indent=1))
    m = info["metrics"]
    say(f"done  {arm} {tid} #{rep} pass={g['passed']} wall={info['wall_s']:.0f}s rc={info['exit_code']} model={m.get('model')} "
        f"calls={m.get('calls')} out={m.get('output')} errs={len(m.get('errors') or [])} f2p_fail={len(g['f2p_failed'])}/{g['f2p_total']} "
        f"p2p_fail={len(g['p2p_failed'])}/{g['p2p_total']} leakflags={len(leak['flags'])}")
    # disk: the graded diff + logs are what we keep; the workspace copy is deleted (it is the template + agent.diff)
    shutil.rmtree(rd / "work", ignore_errors=True)

def worker(q):
    while True:
        try: job = q.get_nowait()
        except queue.Empty: return
        try: run(*job)
        except Exception as e:
            say(f"RUNNER ERROR {job}: {e!r}")

if __name__ == "__main__":
    jobs = order()
    LOG.parent.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--order":
        for j in jobs: print(*j)
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == "--smoke":   # uncounted, outside runs-sv
        run(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 1, runs=pathlib.Path.home() / "lab/svwork/smoke", kind="smoke")
        sys.exit()
    say(f"runner start: {len(jobs)} jobs, {WORKERS} workers")
    q = queue.Queue()
    for j in jobs: q.put(j)
    ts = [threading.Thread(target=worker, args=(q,)) for _ in range(WORKERS)]
    for t in ts: t.start(); time.sleep(5)
    for t in ts: t.join()
    say("runner finished")
