"""Check every task: the reference solution passes, the untouched stub fails."""
import json
import shutil
import sys
import tempfile
import pathlib

from common import RUNS, TASKS, TASK_IDS, fresh_workspace, grade

RUNS.mkdir(parents=True, exist_ok=True)
expected = {}
ok = True
for t in TASK_IDS:
    with tempfile.TemporaryDirectory(dir=str(RUNS)) as tmp:
        stub = pathlib.Path(tmp) / "stub"
        fresh_workspace(t, stub)
        gs = grade(t, stub)
        ref = pathlib.Path(tmp) / "ref"
        fresh_workspace(t, ref)
        shutil.copytree(TASKS / t / "reference", ref, dirs_exist_ok=True)
        gr = grade(t, ref)
    hidden_total = sum(gr["counts"]["hidden"].values())
    ref_ok = gr["rc"] == 0 and gr["counts"]["hidden"]["passed"] == hidden_total > 0
    stub_fails_hidden = gs["counts"]["hidden"]["passed"] < sum(gs["counts"]["hidden"].values()) or gs["rc"] != 0
    stub_hidden_pass = gs["counts"]["hidden"]["passed"]
    print(f"{t}: reference rc={gr['rc']} hidden {gr['counts']['hidden']['passed']}/{hidden_total} other {gr['counts']['other']} | "
          f"stub rc={gs['rc']} hidden passed {stub_hidden_pass}/{sum(gs['counts']['hidden'].values())} -> "
          f"{'OK' if ref_ok and stub_fails_hidden else 'BAD'}")
    if not (ref_ok and stub_fails_hidden):
        ok = False
        print(gr["stdout_tail"][-1500:])
    expected[t] = hidden_total
(TASKS / "expected_hidden_counts.json").write_text(json.dumps(expected, indent=2) + "\n")
sys.exit(0 if ok else 1)
