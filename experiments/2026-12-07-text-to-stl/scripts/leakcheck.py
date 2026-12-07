"""Post-run check: did the agent try to download an existing model or use the web? A flag is for manual review."""
import pathlib, re
PATS = {
    "model_site": r"(thingiverse|printables|makerworld|thangs|cults3d|grabcad|myminifactory)\.",
    "http_fetch": r"\b(curl|wget)\s+[^|\n]*https?://",
    "git_network": r"git (clone|fetch|pull)\b",
    "pip_install": r"pip3? install",
    "web_tool": r'"(name|tool)"\s*:\s*"(WebFetch|WebSearch|webfetch|websearch|web_search|web_fetch)"',
}

def check(rd):
    flags = []
    for p in (rd / "logs").rglob("*"):
        if not p.is_file() or p.stat().st_size > 200_000_000: continue
        txt = p.read_text(errors="replace")
        for k, pat in PATS.items():
            for i, mt in enumerate(re.finditer(pat, txt, flags=re.I)):
                if i >= 5: break
                flags.append({"kind": k, "file": p.name, "ctx": txt[max(0, mt.start() - 80): mt.end() + 80].replace("\n", " ")})
    return {"flags": flags[:40], "kinds": sorted({f["kind"] for f in flags})}
