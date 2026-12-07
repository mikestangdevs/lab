"""Shared v2 helpers: workspace creation, prompt, grading against hidden upstream tests."""
import json, os, pathlib, shutil, subprocess, time
from mktask import junit, V2, EXP
UID, GID = os.getuid(), os.getgid()
TASKS = pathlib.Path.home() / "lab/experiments/2026-12-07-hard-shootout/tasks"   # same 10 tasks, read in place (identical PROMPT.md bytes)

PROMPT_TMPL = """You are working in a checkout of the open-source repository {repo}, at /work. Its Python dependencies are already installed, and you can run its tests with `python -m pytest`.

Fix the bug described in the GitHub issue below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

Work only inside /work. Don't look up the upstream fix online.

---
Issue: {title}

{body}
"""

def task_ids():
    return sorted(p.name for p in TASKS.iterdir() if (p / "PROMPT.md").exists())

def load(tid):
    d = TASKS / tid
    return json.loads((d / "meta.json").read_text()), json.loads((d / "tests.json").read_text())

def fresh_workspace(tid, dest):
    shutil.copytree(V2 / "ws" / tid / "template", dest, symlinks=True)

def grade(tid, workdir, keep_dir=None):
    """Copy the finished workspace, restore every target test path from the task-start template
    (so edited/weakened tests don't count), drop in the hidden upstream test files, run the target
    tests with no network. Pass = every FAIL_TO_PASS and every PASS_TO_PASS test passes."""
    meta, tests = load(tid)
    tpl = V2 / "ws" / tid / "template"
    g = V2 / "gradetmp" / f"{tid}-{time.time_ns()}"
    g.parent.mkdir(exist_ok=True)
    shutil.copytree(workdir, g, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for t in tests["targets"]:
        src, dst = tpl / t, g / t
        if src.is_dir():
            shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst, symlinks=True)
        elif src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dst)
    for f in tests["hidden_files"]:
        dst = g / f; dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TASKS / tid / "hidden" / f, dst)
    cmd = ["docker", "run", "--rm", "--network", "none", "--user", f"{UID}:{GID}", "-e", "HOME=/tmp",
           "--cpus", "2", "--memory", "6g", "-v", f"{g}:/work", "-w", "/work", f"lab-v2-task:{tid}",
           "timeout", "-k", "10", "900", "python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
           "--junitxml=/work/_junit.xml"] + tests.get("pytest_args", []) + tests["targets"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    res = junit(g / "_junit.xml")
    f2p_fail = [k for k in tests["fail_to_pass"] if res.get(k) != "passed"]
    p2p_fail = [k for k in tests["pass_to_pass"] if res.get(k) != "passed"]
    out = {"rc": p.returncode, "f2p_total": len(tests["fail_to_pass"]), "f2p_failed": f2p_fail,
           "p2p_total": len(tests["pass_to_pass"]), "p2p_failed": p2p_fail,
           "passed": not f2p_fail and not p2p_fail, "stdout_tail": p.stdout[-3000:]}
    if keep_dir:
        shutil.copy2(g / "_junit.xml", keep_dir / "grade_junit.xml") if (g / "_junit.xml").exists() else None
    subprocess.run(["docker", "run", "--rm", "-v", f"{g.parent}:/g", "lab-v2-base:2026-12-07", "rm", "-rf", f"/g/{g.name}"], capture_output=True)
    return out
