"""Grade an externally produced diff (e.g. a Grok Build reply) exactly like a local run:
fresh copy of the task-start tree, apply the diff, grade with the same hidden tests in the same image.
Usage: python3 grade_diff.py ARM TASK FILE   (FILE = raw diff, or a reply containing a ```diff block)"""
import json, pathlib, re, shutil, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from v2common import fresh_workspace, grade
arm, tid, f = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
text = f.read_text(errors="replace")
blocks = re.findall(r"```(?:diff|patch)\s*\n(.*?)\n```", text, flags=re.S)
diff = max(blocks, key=len) if blocks else text
if not diff.endswith("\n"): diff += "\n"
rd = pathlib.Path.home() / "lab/runs-v2" / arm / tid / "1"
if rd.exists():
    subprocess.run(["docker", "run", "--rm", "-v", f"{rd.parent}:/p", "lab-v2-base:2026-12-07", "rm", "-rf", "/p/1"])
rd.mkdir(parents=True)
(rd / "submitted.diff").write_text(diff); shutil.copy2(f, rd / f"raw_{f.name}")
fresh_workspace(tid, rd / "work")
applied = None
for how in (["git", "apply", "--whitespace=nowarn"], ["git", "apply", "--whitespace=nowarn", "--3way"],
            ["patch", "-p1", "--fuzz=3", "--batch", "-i"]):
    p = subprocess.run(how + [str(rd / "submitted.diff")], cwd=rd / "work", capture_output=True, text=True)
    if p.returncode == 0: applied = " ".join(how[:3]); break
res = {"arm": arm, "task": tid, "n": 1, "graded_ct": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "applied_with": applied}
if applied:
    g = grade(tid, rd / "work", keep_dir=rd)
    (rd / "grade_stdout.txt").write_text(g.pop("stdout_tail"))
    res.update(g, outcome="pass" if g["passed"] else "wrong")
else:
    res.update(passed=False, outcome="diff_did_not_apply", apply_stderr=p.stderr[-2000:])
(rd / "result.json").write_text(json.dumps(res, indent=1))
print(json.dumps({k: res[k] for k in ("task", "applied_with", "outcome")}))
