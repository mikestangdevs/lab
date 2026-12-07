"""scan_refsearch.py RUNS_ROOT : list every agent command in all runs that could be a search for an upstream/reference fix.
Prints JSON lines: run_id, idx, tool, command, description (model-written), text before/after, passed."""
import json, os, re, sys, glob
ROOT = sys.argv[1]
PAT = re.compile(r"git\s+(log|show|branch|tag|reflog|fetch|remote|rev-list|cat-file|fsck|stash)|packed-refs|\.git/|find\s+/(?!work)|"
                 r"site-packages|dist-packages|pip\s+(download|show|install|cache|index)|\.cache|\.whl|tar\.gz|curl|wget|github|pypi|"
                 r"/usr/lib/python|/usr/local/lib|locate\s|code\.djangoproject|trac", re.I)
def events(arm, f):
    out = []
    for l in open(f):
        l = l.strip()
        if not l.startswith("{"): continue
        e = json.loads(l)
        if arm == "subq":
            p = e.get("part") or {}
            if e["type"] == "tool_use":
                inp = (p.get("state") or {}).get("input") or {}
                out.append(("tool", p.get("tool"), inp.get("command") or inp.get("filePath") or inp.get("pattern") or json.dumps(inp), inp.get("description"),
                            ((p.get("state") or {}).get("output") or "")[:400]))
            elif e["type"] in ("text", "reasoning"):
                out.append(("text", e["type"], p.get("text") or "", None, None))
        else:
            if e["type"] == "assistant":
                for c in e["message"]["content"]:
                    if c["type"] == "tool_use":
                        out.append(("tool", c["name"], (c.get("input") or {}).get("command") or json.dumps(c.get("input")), (c.get("input") or {}).get("description"), None))
                    elif c["type"] in ("text", "thinking"):
                        out.append(("text", c["type"], c.get("text") or c.get("thinking") or "", None, None))
            elif e["type"] == "user":
                for c in (e.get("message") or {}).get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_result":
                        cc = c.get("content"); cc = cc if isinstance(cc, str) else json.dumps(cc)
                        for i in range(len(out) - 1, -1, -1):
                            if out[i][0] == "tool" and out[i][4] is None:
                                out[i] = out[i][:4] + (cc[:400],); break
    return out
for f in sorted(glob.glob(f"{ROOT}/*/*/*/logs/stdout.jsonl")):
    arm, task, rep = f[len(ROOT)+1:].split("/")[:3]
    res = json.load(open(os.path.dirname(os.path.dirname(f)) + "/result.json"))
    ev = events(arm, f)
    for i, (k, tool, cmd, desc, outp) in enumerate(ev):
        if k == "tool" and cmd and PAT.search(cmd):
            before = next((ev[j][2] for j in range(i - 1, -1, -1) if ev[j][0] == "text" and ev[j][2].strip()), None)
            after = next((ev[j][2] for j in range(i + 1, len(ev)) if ev[j][0] == "text" and ev[j][2].strip()), None)
            print(json.dumps(dict(run=f"{arm}/{task}/{rep}", idx=i, tool=tool, cmd=cmd, desc=desc, out=outp, before=before and before[-300:], after=after and after[:300], passed=res["passed"])))
