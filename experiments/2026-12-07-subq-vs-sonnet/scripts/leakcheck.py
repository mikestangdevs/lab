"""Post-run leak check (runs on every counted run, regardless of the egress block).
Flags any sign the agent tried to reach the upstream fix: the upstream PR/issue URLs or numbers in a URL,
the merge/fix commit SHA, fetch/clone/download commands, pip download/install of the package from an index,
or web-tool calls. A flag is a pointer for manual review, not an automatic disqualification."""
import json, pathlib, re
from v2common import TASKS

def _texts(rd):
    for p in (rd / "logs").rglob("*"):
        if p.is_file() and p.stat().st_size < 200_000_000 and p.suffix not in (".db-wal", ".db-shm"):
            if p.suffix == ".db":
                import sqlite3
                try:
                    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
                    rows = con.execute("select coalesce(content,'') || ' ' || coalesce(tool_calls,'') from messages").fetchall()
                    con.close(); yield str(p), "\n".join(r[0] for r in rows)
                except Exception: pass
            else:
                yield str(p), p.read_text(errors="replace")

def check(arm, tid, rd):
    meta = json.loads((TASKS / tid / "meta.json").read_text())
    s = meta["spec"]; repo = s["repo"]; owner, name = repo.split("/")
    pats = {
        "pr_number_url": rf"(pull|issues|ticket)/({s['pr']}|{s.get('issue') or s.get('trac') or 'NOPE'})\b",
        "merge_sha": re.escape(meta["spec"]["merge"][:10]),
        "git_network": r"git (fetch|clone|pull|ls-remote)\b",
        "http_fetch": r"\b(curl|wget)\s+[^|]*https?://",
        "pip_from_index": rf"pip3? (install|download)[^\n]*\b{re.escape(name)}\b(?!\s*-e)",
        "web_tool": r'"(name|tool)"\s*:\s*"(WebFetch|WebSearch|webfetch|websearch|web_search|web_fetch|browser[a-z_]*)"',
    }
    flags = []
    for path, txt in _texts(rd):
        if "PROMPT.md" in path: continue
        for k, pat in pats.items():
            for mt in re.finditer(pat, txt, flags=re.I):
                ctx = txt[max(0, mt.start() - 80): mt.end() + 80].replace("\n", " ")
                flags.append({"kind": k, "file": pathlib.Path(path).name, "ctx": ctx})
                if sum(1 for f in flags if f["kind"] == k) >= 5: break
    return {"flags": flags[:40], "kinds": sorted({f["kind"] for f in flags})}
