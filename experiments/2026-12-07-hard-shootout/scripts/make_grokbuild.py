"""Prepare the Grok Build (cloud agent) packets: per task, the identical PROMPT.md bytes followed by
run instructions (clone at the parent SHA, no later history, output a unified diff)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from v2common import TASKS
OUT = pathlib.Path.home() / "lab/v2work/grokbuild"
TASK_IDS = ["tomlkit-716", "tomlkit-717", "tenacity-653", "pydsettings-1006", "black-5533",
            "markdown-it-439", "markdown-1648", "pytest-15053", "tinydb-658", "sqlglot-9170"]
EXTRA = """

---
## How to run this task (Grok Build cloud agent)

The task text above is byte-identical to what every other arm gets. In your environment, `/work` means a clone of the upstream repo at the parent commit:

```sh
git clone https://github.com/{repo}.git work && cd work && git checkout --detach {sha}
{install}
```

Rules:
- Work only from commit `{sha}`. Do not fetch, read, check out or diff against any later commit, branch, tag, release or pull request of {repo}, and don't read the issue's comments or linked PRs. Don't look up the upstream fix anywhere online.
- Fix the issue in the library source. You may add or edit tests; the grader replaces the maintainers' tests with its own hidden versions.
- When you finish, output your complete change as ONE unified diff against `{sha}` (the output of `git diff {sha}` run from the repo root, paths like `a/...` and `b/...`), inside a single fenced block that starts with ```diff. Nothing after the diff block is graded.
"""
for tid in TASK_IDS:
    meta = json.loads((TASKS / tid / "meta.json").read_text())
    d = OUT / tid; d.mkdir(parents=True, exist_ok=True)
    install = meta["spec"]["install"].replace("--no-cache-dir ", "")
    prompt = (TASKS / tid / "PROMPT.md").read_text() + EXTRA.format(repo=meta["spec"]["repo"], sha=meta["base"], install=install)
    (d / "prompt.md").write_text(prompt)
    (d / "repo.txt").write_text(f"repo_url: https://github.com/{meta['spec']['repo']}.git\nparent_sha: {meta['base']}\n"
                                f"upstream_pr: https://github.com/{meta['spec']['repo']}/pull/{meta['spec']['pr']}\n")
(OUT / "README.md").write_text("""# v2 hard shootout: Grok Build packets (1 run per task)

Each folder has `prompt.md` (the identical task prompt + clone/diff instructions) and `repo.txt` (repo URL + parent SHA).
Launch one Grok Build cloud agent per task with prompt.md as the task. Save each agent's final reply (or just its diff)
as `<task>.diff` or `<task>.md` and send it back; on the Spark it is graded with:

    python3 ~/lab/experiments/2026-12-07-hard-shootout/scripts/grade_diff.py grokbuild <task> <file>

which applies the diff to the same task-start tree in the same container image and runs the same hidden tests.
Caveat: these runs are not leak-proof (the agent clones full history and has the open web).
""")
print("ok", len(TASK_IDS))
