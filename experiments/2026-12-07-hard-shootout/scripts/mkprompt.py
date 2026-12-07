"""Write tasks/<id>/PROMPT.md from the upstream issue (title + body) with a fixed preamble.
Edits are minimal and listed per task in EDITS (also copied into candidates.md): we only remove text
that points at the fix itself (the fixing PR number, proposed diffs, 'suggested fix' sections, links
to the upstream fix commit). Everything else is the reporter's words, verbatim."""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from v2common import PROMPT_TMPL, TASKS

def cut(body, start, end=None):
    i = body.index(start)
    j = body.index(end, i) if end else len(body)
    return body[:i] + body[j:]

EDITS = {
 "black-5533": [("sub", " I opened #5533 with a fix", "")],
 "markdown-it-439": [("sub", " The JS fix is commit [5e9b1cc](https://github.com/markdown-it/markdown-it/commit/5e9b1cc830), \"Rework backticks cache to remove side effects\", released in markdown-it 15.0.1.", ""),
                     ("sub", "Port 5e9b1cc. It builds", "Build"),
                     ("sub", "The commit adds five fixtures to", "Five fixtures should be added to"),
                     ("sub", "[988c82b](https://github.com/markdown-it/markdown-it/commit/988c82be47), ", "")],
 "sqlglot-9436": [("re", r"```diff.*?```\n*", ""),
                  ("re", r"With this change on main, the first three queries.*?SQLGlot's test suite\.\n*", ""),
                  ("sub", " Canonicalising only when the pattern matches the whole string keeps `ago`:", "")],
 "pydsettings-1006": [("sub", " The correction and expanded regression coverage are in #1006.", ""),
                      ("sub", " The corrected examples and current verification are above; revision-specific test results and dependency limitations are retained in #1006.", "")],
}

def build(tid):
    iss = json.loads((TASKS / tid / "issue.json").read_text())
    meta = json.loads((TASKS / tid / "meta.json").read_text())
    body = (iss["body"] or "").replace("\r\n", "\n")
    for kind, a, b in EDITS.get(tid, []):
        before = body
        if kind == "sub": body = body.replace(a, b)
        elif kind == "re": body = re.sub(a, b, body, flags=re.S)
        elif kind == "cut": body = cut(body, a, b)
        assert body != before, f"{tid}: edit {kind} {a[:40]!r} matched nothing"
    p = PROMPT_TMPL.format(repo=meta["spec"]["repo"], title=iss["title"], body=body.strip())
    (TASKS / tid / "PROMPT.md").write_text(p)
    return len(p)

if __name__ == "__main__":
    for t in sys.argv[1:]:
        print(t, build(t))
