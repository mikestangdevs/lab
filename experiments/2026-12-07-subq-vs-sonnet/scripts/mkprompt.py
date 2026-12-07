"""Write tasks/<id>/PROMPT.md from the upstream issue / Django Trac ticket (title + body) with a fixed preamble
(same preamble as the hard shootout; only the test command and 'GitHub issue' vs 'Django ticket' differ by repo).
Edits are minimal and listed in EDITS: we only remove text that points at the fix itself (fixing PR/commit links,
proposed diffs). Everything else is the reporter's words, verbatim. Trac wiki markup is left as-is."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from v2common import PROMPT_TMPL, TASKS

EDITS = {}

def build(tid):
    iss = json.loads((TASKS / tid / "issue.json").read_text())
    meta = json.loads((TASKS / tid / "meta.json").read_text())
    spec = meta["spec"]
    body = (iss["body"] or "").replace("\r\n", "\n")
    for kind, a, b in EDITS.get(tid, []):
        before = body
        body = body.replace(a, b) if kind == "sub" else re.sub(a, b, body, flags=re.S)
        assert body != before, f"{tid}: edit {kind} {a[:40]!r} matched nothing"
    dj = spec.get("runner") == "django"
    p = PROMPT_TMPL.format(repo=spec["repo"], title=iss["title"], body=body.strip(),
                           testcmd="`python tests/runtests.py` (for example `python tests/runtests.py basic`)" if dj else "`python -m pytest`",
                           kind="Django ticket" if dj else "GitHub issue")
    (TASKS / tid / "PROMPT.md").write_text(p)
    return len(p)

if __name__ == "__main__":
    for t in sys.argv[1:]:
        print(t, build(t))
