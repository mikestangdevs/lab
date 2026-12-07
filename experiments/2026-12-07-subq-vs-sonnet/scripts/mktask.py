"""Build + validate one mined task. Usage: python3 mktask.py TASK_ID [TASK_ID...]

For each task: clone upstream, find the pre-fix parent, split the upstream diff into gold (source)
and hidden (tests), build a per-task image from lab-v2-base, export a fresh git-initialised
workspace (no upstream history, so the fix can't be read from .git), then run the target tests
inside the image with --network none: (A) pre-fix + hidden tests, (B) pre-fix + gold + hidden tests,
each twice. FAIL_TO_PASS = fail in A and pass in B (both reps); PASS_TO_PASS = pass in all four.
"""
import json, os, pathlib, re, shutil, subprocess, sys, time, xml.etree.ElementTree as ET
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from task_specs import SPECS
EXP = pathlib.Path(__file__).resolve().parent.parent
V2 = pathlib.Path.home() / "lab/svwork"
REPOS, BUILD, WS = V2 / "repos", V2 / "build", V2 / "ws"
BASE = "lab-v2-base:2026-12-07"
UID, GID = os.getuid(), os.getgid()

def sh(cmd, cwd=None, check=True, **kw):
    p = subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), capture_output=True, text=True, **kw)
    if check and p.returncode:
        raise RuntimeError(f"{cmd} -> {p.returncode}\n{p.stdout[-2000:]}\n{p.stderr[-3000:]}")
    return p

def junit(path):
    res = {}
    if not path.exists():
        return res
    for tc in ET.parse(path).getroot().iter("testcase"):
        kids = {c.tag for c in tc}
        st = "failed" if "failure" in kids else "error" if "error" in kids else "skipped" if "skipped" in kids else "passed"
        res[f'{tc.get("classname")}::{tc.get("name")}'] = st
    return res

DJ_RE = re.compile(r"^(\w+) \(([\w.]+)\)\n?(?:[^\n]*?)? \.\.\. (ok|FAIL|ERROR|skipped[^\n]*|expected failure|unexpected success)$", re.M)

def test_cmd(spec, image, host_dir):
    """Command that runs the task's target tests offline inside the task image, with host_dir mounted at /work."""
    base = ["docker", "run", "--rm", "--network", "none", "--user", f"{UID}:{GID}", "-e", "HOME=/tmp",
            "--cpus", "2", "--memory", "6g", "-v", f"{host_dir}:/work", "-w", "/work", image, "timeout", "-k", "10", "900"]
    if spec.get("runner") == "django":
        return base + ["python", "tests/runtests.py", "--settings=test_sqlite", "--parallel", "1", "-v", "2", "--noinput"] + spec["targets"]
    return base + ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml=/work/_junit.xml"] + spec.get("pytest_args", []) + spec["targets"]

def parse_results(spec, host_dir, output):
    """test id -> passed/failed/error/skipped. pytest: junit xml. django: the runner's -v 2 lines 'name (dotted.Class.name) ... ok'."""
    if spec.get("runner") != "django":
        return junit(host_dir / "_junit.xml")
    res = {}
    for name, dotted, st in DJ_RE.findall(output):
        cls = dotted.rsplit(".", 1)[0] if dotted.endswith("." + name) else dotted
        res[f"{cls}::{name}"] = ("passed" if st in ("ok", "expected failure") else "skipped" if st.startswith("skipped")
                                 else "error" if st == "ERROR" else "failed")
    return res

def run_targets(spec, template, hidden_dir, gold=None, tag="x", image=None):
    tid = spec["id"]
    tmp = V2 / "valtmp" / f"{tid}-{tag}"
    shutil.rmtree(tmp, ignore_errors=True); tmp.parent.mkdir(exist_ok=True)
    shutil.copytree(template, tmp, symlinks=True)
    for f in spec["tests"]:
        dst = tmp / f; dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(hidden_dir / f, dst)
    if gold:
        sh(["git", "apply", "--whitespace=nowarn", str(gold)], cwd=tmp)
    cmd = test_cmd(spec, image or f"lab-sv-task:{tid}", tmp)
    t0 = time.monotonic()
    p = subprocess.run(cmd, capture_output=True, text=True)
    res = parse_results(spec, tmp, p.stdout + p.stderr)
    out = {"rc": p.returncode, "secs": round(time.monotonic() - t0, 1), "tail": p.stdout[-1500:], "res": res}
    shutil.rmtree(tmp, ignore_errors=True)
    return out

def build(spec):
    tid, repo = spec["id"], spec["repo"]
    tdir = EXP / "tasks" / tid
    t_start = time.monotonic()
    rdir = REPOS / repo.replace("/", "__")
    if not rdir.exists():
        sh(["git", "clone", "-q", "--filter=blob:none", f"https://github.com/{repo}.git", str(rdir)])
    merge = sh(["git", "rev-parse", spec["merge"]], cwd=rdir).stdout.strip()
    parents = sh(["git", "rev-list", "--parents", "-n1", merge], cwd=rdir).stdout.split()[1:]
    base = parents[0]
    changed = sh(["git", "diff", "--name-only", base, merge], cwd=rdir).stdout.split()
    # every changed file under a tests dir is hidden (test data/fixtures too), never part of gold;
    # spec["drop"] lists upstream test changes we deliberately leave out (e.g. tests of new private helpers)
    import re
    testish = [f for f in changed if re.match(r"(tests?|testing)/", f) or "/tests/" in f]
    spec["tests"] = sorted(set(spec["tests"]) | {f for f in testish if f not in spec.get("drop", [])})
    src = [f for f in changed if f not in spec["tests"] and f not in spec.get("drop", [])]
    gitlinks = [f for f in src if sh(["git", "ls-tree", merge, "--", f], cwd=rdir).stdout.startswith("160000")]
    src = [f for f in src if f not in gitlinks]   # submodule pointer bumps are not part of the fix
    if tdir.exists(): shutil.rmtree(tdir)
    (tdir / "hidden").mkdir(parents=True)
    gold = tdir / "gold.patch"
    gold.write_text(sh(["git", "diff", "--binary", base, merge, "--"] + src, cwd=rdir).stdout)
    for f in spec["tests"]:
        d = tdir / "hidden" / f; d.parent.mkdir(parents=True, exist_ok=True)
        d.write_bytes(subprocess.run(["git", "show", f"{merge}:{f}"], cwd=rdir, capture_output=True, check=True).stdout)
    print(spec["id"], "hidden:", spec["tests"], "gold:", src, "dropped:", spec.get("drop", []), flush=True)
    bdir = BUILD / tid
    shutil.rmtree(bdir, ignore_errors=True); (bdir / "repo").mkdir(parents=True)
    subprocess.run(f"git archive {base} | tar -x -C {bdir/'repo'}", shell=True, cwd=rdir, check=True)
    envl = "".join(f"ENV {k}={v}\n" for k, v in spec.get("env", {}).items())
    dockerfile = (f"FROM {BASE}\n{envl}COPY repo /work\nWORKDIR /work\n"
                  f"RUN {spec['install']}\nRUN chmod -R a+rwX /work\n")
    (bdir / "Dockerfile").write_text(dockerfile)
    (tdir / "Dockerfile").write_text(dockerfile)
    t_b = time.monotonic()
    p = sh(["docker", "build", "-q", "-t", f"lab-sv-task:{tid}", str(bdir)], check=False)
    (tdir / "build.log").write_text(p.stdout[-3000:] + p.stderr[-6000:])
    if p.returncode:
        raise RuntimeError("docker build failed: " + p.stderr[-1500:])
    build_secs = time.monotonic() - t_b
    tpl = WS / tid / "template"
    shutil.rmtree(WS / tid, ignore_errors=True); tpl.parent.mkdir(parents=True)
    cid = sh(["docker", "create", f"lab-sv-task:{tid}"]).stdout.strip()
    sh(["docker", "cp", f"{cid}:/work", str(tpl)]); sh(["docker", "rm", cid])
    shutil.rmtree(tpl / ".git", ignore_errors=True)
    sh("git init -q && git add -A -f . && git -c user.email=lab@localhost -c user.name=lab commit -qm 'repo at task start' ", cwd=tpl)
    return dict(merge=merge, base=base, changed=changed, src=src, hidden=spec["tests"], dropped=spec.get("drop", []), build_secs=round(build_secs, 1),
                prep_secs=round(t_b - t_start, 1)), tpl, tdir

def validate(spec, tpl, tdir):
    hd = tdir / "hidden"
    A = [run_targets(spec, tpl, hd, None, f"A{i}") for i in (1, 2)]
    B = [run_targets(spec, tpl, hd, tdir / "gold.patch", f"B{i}") for i in (1, 2)]
    keys = set().union(*[r["res"] for r in A + B])
    f2p, p2p, broken, flaky = [], [], [], []
    for k in sorted(keys):
        a = [r["res"].get(k) for r in A]; b = [r["res"].get(k) for r in B]
        if all(x == "passed" for x in b):
            if all(x in ("failed", "error", None) for x in a): f2p.append(k)
            elif all(x == "passed" for x in a): p2p.append(k)
            else: flaky.append(k)
        elif all(x == "skipped" for x in a + b):
            pass
        elif "passed" in a:
            broken.append(k)
        elif b[0] != b[1]:
            flaky.append(k)
    return dict(f2p=f2p, p2p=p2p, broken_by_gold=broken, flaky=flaky,
                runs=[{k: v for k, v in r.items() if k != "res"} for r in A + B],
                counts={n: {s: list(r["res"].values()).count(s) for s in ("passed", "failed", "error", "skipped")} for n, r in zip(["A1", "A2", "B1", "B2"], A + B)})

def issue(spec):
    if spec.get("trac"):   # Django tracks bugs on Trac; same fields as gh issue view
        import csv, io, urllib.request
        url = f"https://code.djangoproject.com/ticket/{spec['trac']}"
        csv.field_size_limit(10**8)
        row = next(csv.DictReader(io.StringIO(urllib.request.urlopen(url + "?format=tab", timeout=60).read().decode()), delimiter="\t"))
        return {"title": row["summary"], "body": row["description"], "url": url}
    return json.loads(sh(["gh", "issue", "view", str(spec["issue"]), "-R", spec["repo"], "--json", "title,body,url"]).stdout)

if __name__ == "__main__":
    for tid in sys.argv[1:]:
        spec = next(s for s in SPECS if s["id"] == tid)
        t0 = time.monotonic()
        try:
            info, tpl, tdir = build(spec)
            iss = issue(spec)
            (tdir / "issue.json").write_text(json.dumps(iss, indent=2))
            v = validate(spec, tpl, tdir)
            ok = bool(v["f2p"]) and not v["broken_by_gold"] and not v["flaky"]
            meta = dict(spec=spec, **info, validation=v, valid=ok, total_setup_secs=round(time.monotonic() - t0, 1),
                        pr_url=f"https://github.com/{spec['repo']}/pull/{spec['pr']}", issue_url=iss["url"])
            (tdir / "tests.json").write_text(json.dumps({"targets": spec["targets"], "hidden_files": spec["tests"],
                                                         "pytest_args": spec.get("pytest_args", []), "fail_to_pass": v["f2p"], "pass_to_pass": v["p2p"]}, indent=1))
            (tdir / "meta.json").write_text(json.dumps(meta, indent=1))
            print(f"{tid}: valid={ok} f2p={len(v['f2p'])} p2p={len(v['p2p'])} broken={len(v['broken_by_gold'])} flaky={len(v['flaky'])} "
                  f"build={info['build_secs']}s total={meta['total_setup_secs']}s counts={v['counts']}", flush=True)
        except Exception as e:
            print(f"{tid}: ERROR {str(e)[:1200]}", flush=True)
