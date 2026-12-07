"""Measure honest from-scratch setup time per task, serially, with nothing cached:
fresh blobless clone + `docker build --no-cache` (to a throwaway tag, so the image the
calibration used is untouched) + one hidden-test run on the pre-fix tree.
Writes v2work/setup_timing.json. Usage: python3 setup_timing.py TASK [TASK...]"""
import json, pathlib, shutil, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from task_specs import SPECS
from mktask import V2, BUILD, run_targets, EXP
out_p = V2 / "setup_timing.json"
out = json.loads(out_p.read_text()) if out_p.exists() else {}
for tid in sys.argv[1:]:
    spec = next(s for s in SPECS if s["id"] == tid)
    meta = json.loads((EXP / "tasks" / tid / "meta.json").read_text())
    spec["tests"] = meta["hidden"]
    tmp = V2 / "timingtmp" / tid
    shutil.rmtree(tmp, ignore_errors=True); tmp.parent.mkdir(exist_ok=True)
    t0 = time.monotonic()
    subprocess.run(["git", "clone", "-q", "--filter=blob:none", f"https://github.com/{spec['repo']}.git", str(tmp)], check=True)
    subprocess.run(["git", "checkout", "-q", meta["base"]], cwd=tmp, check=True)
    t_clone = time.monotonic() - t0
    t1 = time.monotonic()
    p = subprocess.run(["docker", "build", "--no-cache", "-q", "-t", f"lab-v2-timing:{tid}", str(BUILD / tid)], capture_output=True, text=True)
    t_build = time.monotonic() - t1
    t2 = time.monotonic()
    r = run_targets(spec, V2 / "ws" / tid / "template", EXP / "tasks" / tid / "hidden", None, "timing", image=f"lab-v2-timing:{tid}")
    t_test = time.monotonic() - t2
    subprocess.run(["docker", "rmi", "-f", f"lab-v2-timing:{tid}"], capture_output=True)
    shutil.rmtree(tmp, ignore_errors=True)
    out[tid] = {"clone_s": round(t_clone, 1), "image_build_nocache_s": round(t_build, 1), "build_ok": p.returncode == 0,
                "hidden_test_run_s": round(t_test, 1), "total_s": round(t_clone + t_build + t_test, 1),
                "measured_ct": time.strftime("%Y-%m-%d %H:%M %Z")}
    out_p.write_text(json.dumps(out, indent=1))
    print(tid, out[tid], flush=True)
