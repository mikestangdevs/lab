"""COUNTED text-to-STL runs: 3 arms x 5 specs x 3 reps = 45. Resumable (a run is done when result.json exists).
One global order, rep-major, specs in a fixed order, arm order rotated by (rep + spec index) within each slot; 3 workers
pull from it (<= 3 concurrent runs in total, so the DeepSeek gateway never sees more than 3). No randomness in the runner
(seed: none needed; model sampling is not seedable through these harnesses). Each job: fresh /work with PROMPT.md and an
empty out/, per-arm --internal network whose only exit is that arm's allowlist proxy, 20-min wall (+90 s hard kill).
Retry rule (same as subq-vs-sonnet): only a run that never reached the model (0 calls and 0 output tokens AND docker rc
125-127 or a connection-level / 429 error before any model response) is archived and rerun once.
Usage: python3 run_cad.py [--order | --smoke ARM SPEC]"""
import datetime as dt, json, pathlib, queue, shutil, subprocess, sys, threading, time, zoneinfo
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from harness import docker_cmd, MODELS, HARNESS, ARMS, WALL, MAX_STEPS
from specs import ORDER, prompt
import metrics, leakcheck, grade
CT = zoneinfo.ZoneInfo("America/Chicago")
RUNS = pathlib.Path.home() / "lab/runs-cad"
LOG = pathlib.Path.home() / "lab/cadwork/logs/run_cad.log"
REPS, WORKERS = 3, 3
QUOTA_MSG = "Free usage limit reached"
QUOTA_WAIT_S, QUOTA_MAX = 600, 72      # SubQ free-tier limit: requeue the job, at most 72 times (~12 h of waiting)
quota_tries = {}

class QuotaWait(Exception):
    pass
lock = threading.Lock()

def say(msg):
    line = f"{dt.datetime.now(CT):%m-%d %H:%M:%S} {msg}"
    with lock:
        print(line, flush=True)
        with open(LOG, "a") as f: f.write(line + "\n")

def order():
    jobs = []
    for rep in range(1, REPS + 1):
        for i, s in enumerate(ORDER):
            k = (rep + i) % 3
            jobs += [(a, s, rep) for a in ARMS[k:] + ARMS[:k]]
    return jobs

INFRA_PATS = ("connection refused", "connecterror", "connection reset", "econnrefused", "network is unreachable",
              "name or service not known", "getaddrinfo", "enotfound", "failed to establish a new connection",
              "connection error", "apiconnectionerror", "unable to connect",
              '"statuscode":429', '"statuscode": 429', "freeusagelimit", "rate limit", "too many requests")

def infra_failure(m, rc, text):
    if (m.get("calls") or 0) > 0 or (m.get("output") or 0) > 0: return None
    if rc in (125, 126, 127): return f"docker rc={rc}"
    low = text.lower()
    for pat in INFRA_PATS:
        if pat in low: return f"no model call; log has '{pat}'"
    return None

CRED = pathlib.Path.home() / ".claude/.credentials.json"
cred_lock = threading.Lock()

def ensure_claude_token(min_left_s=1800):
    """Same rule as subq-vs-sonnet: the container's creds are read-only; if < 30 min are left, the host's Claude Code
    refreshes them with a 1-turn, no-tools call. Only expiresAt is read; the token is never read or logged."""
    with cred_lock:
        left = json.loads(CRED.read_text())["claudeAiOauth"]["expiresAt"] / 1000 - time.time()
        if left > min_left_s: return
        d = pathlib.Path.home() / "lab/cadwork/refresh"; d.mkdir(parents=True, exist_ok=True)
        p = subprocess.run([str(pathlib.Path.home() / ".local/bin/claude"), "-p", "Reply with the single word: ok", "--model",
                            MODELS["sonnet"], "--max-turns", "1", "--output-format", "json", "--tools", ""],
                           cwd=d, capture_output=True, text=True, timeout=180)
        new_left = json.loads(CRED.read_text())["claudeAiOauth"]["expiresAt"] / 1000 - time.time()
        say(f"TOKEN refresh: {left/60:.0f} min were left; host claude rc={p.returncode}; now {new_left/60:.0f} min left")

def collect(arm, logs):
    m = metrics.claude(logs) if arm == "sonnet" else metrics.opencode(logs)
    if arm == "deepseek":
        P = metrics.PRICE
        m["list_cost_usd"] = round((m["input"] - m["cache_read"]) * P["in"] + m["cache_read"] * P["hit"] + m["billable_output"] * P["out"], 4)
    elif arm == "subq":
        m["list_cost_usd"] = 0.0
    else:
        m["list_cost_usd"] = m.get("claude_cost_usd")
    return m

def attempt(arm, spec, rep, rd):
    if arm == "sonnet": ensure_claude_token()
    rd.mkdir(parents=True); (rd / "logs").mkdir(); (rd / "work/out").mkdir(parents=True)
    pf = rd / "PROMPT.md"; pf.write_text(prompt(spec)); shutil.copy(pf, rd / "work/PROMPT.md")
    name = f"lab-cad-{arm}-{spec}-{rep}"
    subprocess.run(["docker", "rm", "-f", name], capture_output=True)
    cmd = docker_cmd(arm, name, rd / "work", rd / "logs", pf)
    (rd / "cmd.json").write_text(json.dumps(cmd))
    start = dt.datetime.now(CT); t0 = time.monotonic(); killed = False
    with open(rd / "logs/stdout.jsonl", "wb") as o, open(rd / "logs/stdout_times.tsv", "w") as ts, open(rd / "logs/stderr.txt", "wb") as e:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=e, stdin=subprocess.DEVNULL)
        def pump():
            for i, line in enumerate(iter(p.stdout.readline, b"")):
                o.write(line); o.flush(); ts.write(f"{i}\t{time.monotonic() - t0:.3f}\n"); ts.flush()
        th = threading.Thread(target=pump); th.start()
        quota = False
        while True:   # poll; OpenCode's free tier reports "Free usage limit reached" only in its own log, then hangs
            try:
                rc = p.wait(timeout=10); break
            except subprocess.TimeoutExpired:
                if time.monotonic() - t0 > WALL + 90:
                    subprocess.run(["docker", "kill", name], capture_output=True); rc = p.wait(); killed = True; break
                if arm == "subq" and (rd / "logs/stdout.jsonl").stat().st_size == 0 and any(
                        QUOTA_MSG in f.read_text(errors="replace") for f in (rd / "logs/opencode-data").rglob("*.log")):
                    subprocess.run(["docker", "kill", name], capture_output=True); rc = p.wait(); quota = True; break
        th.join()
    wall = time.monotonic() - t0
    m = collect(arm, rd / "logs")
    txt = (rd / "logs/stderr.txt").read_text(errors="replace")[-20000:] + "\n".join(m.get("errors") or []) + \
          (rd / "logs/stdout.jsonl").read_text(errors="replace")[-20000:]
    return dict(start_ct=start.isoformat(timespec="seconds"), end_ct=dt.datetime.now(CT).isoformat(timespec="seconds"),
                wall_s=round(wall, 1), exit_code=rc, timed_out=killed or rc in (124, 137), metrics=m, quota_hit=quota), txt

def run(arm, spec, rep, runs=RUNS, kind="counted"):
    rd = runs / arm / spec / str(rep)
    if (rd / "result.json").exists(): return
    if rd.exists():
        dst = runs / "_aborted" / f"{arm}__{spec}__{rep}__{time.strftime('%Y%m%d-%H%M%S')}"
        dst.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(rd), dst)
        say(f"ARCHIVED half-done {arm} {spec} #{rep} -> {dst.name}")
    say(f"start {arm} {spec} #{rep}")
    info, txt = attempt(arm, spec, rep, rd)
    if info.get("quota_hit") and kind == "counted":
        n = quota_tries[(arm, spec, rep)] = quota_tries.get((arm, spec, rep), 0) + 1
        dst = runs / "_quota_waits" / f"{arm}__{spec}__{rep}__{time.strftime('%Y%m%d-%H%M%S')}"
        dst.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(rd), dst)
        if n < QUOTA_MAX:
            say(f"QUOTA {arm} {spec} #{rep}: free usage limit before any model output (try {n}); requeued")
            raise QuotaWait()
        say(f"QUOTA {arm} {spec} #{rep}: still limited after {n} tries; recording as broken")
        info, txt = attempt(arm, spec, rep, rd)
    retried = None
    why = infra_failure(info["metrics"], info["exit_code"], txt)
    if why and kind == "counted":
        dst = runs / "_infra_retries" / f"{arm}__{spec}__{rep}__{time.strftime('%Y%m%d-%H%M%S')}"
        dst.parent.mkdir(parents=True, exist_ok=True); shutil.move(str(rd), dst)
        say(f"INFRA {arm} {spec} #{rep}: {why}; retrying once in 60s"); time.sleep(60)
        info, txt = attempt(arm, spec, rep, rd)
        retried = {"reason": why, "archived": dst.name}
        why2 = infra_failure(info["metrics"], info["exit_code"], txt)
        if why2: info["infra_failure_after_retry"] = why2
    out = rd / "work/out"
    keep = rd / "out"; shutil.copytree(out, keep)       # keep the agent's deliverables
    try:
        g = grade.grade(spec, str(keep))
    except Exception as e:
        g = {"FIT": False, "fail_gate": "GRADER_ERROR", "fail_text": repr(e)[:200]}
    leak = leakcheck.check(rd)
    res = {"arm": arm, "harness": HARNESS[arm], "model": MODELS[arm], "spec": spec, "rep": rep, "kind": kind,
           "max_steps": MAX_STEPS, "wall_cap_s": WALL, **info, "infra_retry": retried, "grade": g, "leak": leak,
           "files": sorted(p.name for p in out.iterdir())}
    (rd / "result.json").write_text(json.dumps(res, indent=1, default=str))
    m = info["metrics"]
    say(f"done  {arm} {spec} #{rep} FIT={g.get('FIT')} gate={g.get('fail_gate')} ({g.get('fail_text')}) wall={info['wall_s']:.0f}s "
        f"rc={info['exit_code']} calls={m.get('calls')} out={m.get('output')} cost={m.get('list_cost_usd')} leak={leak['kinds']}")
    shutil.rmtree(rd / "work", ignore_errors=True)

def worker(q):
    while True:
        try: job = q.get_nowait()
        except queue.Empty: return
        try: run(*job)
        except QuotaWait:
            q.put(job); time.sleep(QUOTA_WAIT_S)
        except Exception as e: say(f"RUNNER ERROR {job}: {e!r}")

if __name__ == "__main__":
    jobs = order(); LOG.parent.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == "--order":
        for j in jobs: print(*j)
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == "--smoke":
        run(sys.argv[2], sys.argv[3], 1, runs=pathlib.Path.home() / "lab/cadwork/smoke", kind="smoke"); sys.exit()
    if "--arms" in sys.argv:
        keep = sys.argv[sys.argv.index("--arms") + 1].split(",")
        jobs = [j for j in jobs if j[0] in keep]
    if "--workers" in sys.argv:
        WORKERS = int(sys.argv[sys.argv.index("--workers") + 1])
    say(f"runner start: {len(jobs)} jobs, {WORKERS} workers, arms={sorted({j[0] for j in jobs})}")
    q = queue.Queue()
    for j in jobs: q.put(j)
    ts = [threading.Thread(target=worker, args=(q,)) for _ in range(WORKERS)]
    for t in ts: t.start(); time.sleep(5)
    for t in ts: t.join()
    say("runner finished")
