"""Shared v2 helpers: workspace creation, prompt, grading against hidden upstream tests."""
import json, os, pathlib, shutil, subprocess, time
from mktask import junit, V2, EXP, test_cmd, parse_results
UID, GID = os.getuid(), os.getgid()
TASKS = EXP / "tasks"

PROMPT_TMPL = """You are working in a checkout of the open-source repository {repo}, at /work. Its Python dependencies are already installed, and you can run its tests with {testcmd}.

Fix the bug described in the {kind} below. Change the library's source code so the reported behaviour is fixed; you may add or update tests. When you finish, the maintainers' tests for this issue (which you can't see) will be run against your code, together with the repository's existing tests.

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
    restore = tests["targets"] if meta["spec"].get("runner") != "django" else [f"tests/{t.split('.')[0]}" for t in tests["targets"]]
    for t in restore:
        src, dst = tpl / t, g / t
        if src.is_dir():
            shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst, symlinks=True)
        elif src.exists():
            dst.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(src, dst)
    for f in tests["hidden_files"]:
        dst = g / f; dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(TASKS / tid / "hidden" / f, dst)
    spec = dict(meta["spec"], targets=tests["targets"], pytest_args=tests.get("pytest_args", []))
    p = subprocess.run(test_cmd(spec, f"lab-sv-task:{tid}", g), capture_output=True, text=True)
    res = parse_results(spec, g, p.stdout + p.stderr)
    f2p_fail = [k for k in tests["fail_to_pass"] if res.get(k) != "passed"]
    p2p_fail = [k for k in tests["pass_to_pass"] if res.get(k) != "passed"]
    out = {"rc": p.returncode, "f2p_total": len(tests["fail_to_pass"]), "f2p_failed": f2p_fail,
           "p2p_total": len(tests["pass_to_pass"]), "p2p_failed": p2p_fail,
           "passed": not f2p_fail and not p2p_fail, "stdout_tail": (p.stdout + p.stderr)[-3000:]}
    if keep_dir:
        shutil.copy2(g / "_junit.xml", keep_dir / "grade_junit.xml") if (g / "_junit.xml").exists() else None
    subprocess.run(["docker", "run", "--rm", "-v", f"{g.parent}:/g", "lab-v2-base:2026-12-07", "rm", "-rf", f"/g/{g.name}"], capture_output=True)
    return out
