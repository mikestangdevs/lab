"""Shared paths and helpers for the 2026-12-06 free-model shootout."""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

EXP = pathlib.Path(__file__).resolve().parent.parent
LAB = EXP.parent.parent
TASKS = EXP / "tasks"
RUNS = LAB / "runs"
IMAGE = "lab-sbx:2026-12-06"
UID = os.getuid()
GID = os.getgid()
TASK_IDS = sorted(p.name for p in TASKS.iterdir() if p.is_dir() and p.name.startswith("t"))


def fresh_workspace(task, dest):
    """Copy a task's agent-visible workspace (never the hidden tests) to dest."""
    shutil.copytree(TASKS / task / "workspace", dest)


def grade(task, workdir):
    """Grade a finished workspace with the hidden + visible tests.

    The grader copies the workspace, restores the original visible test file and
    pytest.ini (so an agent can't weaken them), adds the hidden suite, and runs
    pytest in the sandbox image with no network. Returns a dict.
    """
    workdir = pathlib.Path(workdir)
    with tempfile.TemporaryDirectory(prefix="grade-", dir=str(RUNS)) as tmp:
        g = pathlib.Path(tmp) / "g"
        shutil.copytree(workdir, g, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        src = TASKS / task / "workspace"
        (g / "tests").mkdir(exist_ok=True)
        shutil.copy2(src / "tests" / "test_visible.py", g / "tests" / "test_visible.py")
        shutil.copy2(src / "pytest.ini", g / "pytest.ini")
        (g / "_hidden").mkdir()
        shutil.copy2(TASKS / task / "hidden" / "test_hidden.py", g / "_hidden" / "test_hidden.py")
        cmd = [
            "docker", "run", "--rm", "--network", "none", "--user", f"{UID}:{GID}",
            "--cpus", "1", "--memory", "1g", "--pids-limit", "256",
            "-e", "PYTHONPATH=/g", "-e", "PYTHONDONTWRITEBYTECODE=1",
            "-v", f"{g}:/g", "-w", "/g", IMAGE,
            "timeout", "-k", "5", "180",
            "python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
            "--junitxml=/g/_junit.xml", "tests", "_hidden",
        ]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        res = {"rc": p.returncode, "stdout_tail": p.stdout[-4000:], "stderr_tail": p.stderr[-2000:]}
        counts = {"hidden": {"passed": 0, "failed": 0, "error": 0, "skipped": 0},
                  "other": {"passed": 0, "failed": 0, "error": 0, "skipped": 0}}
        failed_names = []
        junit = g / "_junit.xml"
        if junit.exists():
            for tc in ET.parse(junit).getroot().iter("testcase"):
                bucket = "hidden" if tc.get("classname", "").startswith("_hidden") else "other"
                kids = {c.tag for c in tc}
                if "failure" in kids:
                    k = "failed"
                elif "error" in kids:
                    k = "error"
                elif "skipped" in kids:
                    k = "skipped"
                else:
                    k = "passed"
                counts[bucket][k] += 1
                if k != "passed":
                    failed_names.append(f'{tc.get("classname")}::{tc.get("name")}')
        res["counts"] = counts
        res["not_passed"] = failed_names
        return res


def expected_hidden():
    path = TASKS / "expected_hidden_counts.json"
    return json.loads(path.read_text()) if path.exists() else {}


def is_pass(task, g):
    exp = expected_hidden().get(task)
    c = g["counts"]
    return (
        g["rc"] == 0
        and exp is not None
        and c["hidden"]["passed"] == exp
        and sum(c["hidden"][k] for k in ("failed", "error", "skipped")) == 0
        and c["other"]["passed"] >= 1
        and sum(c["other"][k] for k in ("failed", "error", "skipped")) == 0
    )
