"""Render a REAL run log as an asciinema v2 cast (then agg -> GIF). Lines come straight from the run's own log
(Claude Code stream-json or the Hermes state.db); long outputs are cut and marked. Pacing is synthetic
(compressed), and the banner says so. Usage: python3 logreplay.py ARM RUN_DIR OUT.cast "TITLE" """
import json, pathlib, sqlite3, sys, textwrap
W, H = 110, 34
DIM, RST, B, G, R, C, Y = "\x1b[2m", "\x1b[0m", "\x1b[1m", "\x1b[32m", "\x1b[31m", "\x1b[36m", "\x1b[33m"

def cut(s, n=6, w=W - 4):
    lines = [l[:w] for l in (s or "").splitlines()]
    return lines[:n] + ([f"{DIM}… {len(lines) - n} more lines{RST}"] if len(lines) > n else [])

def claude_events(rd):
    for l in (rd / "logs/stdout.jsonl").read_text(errors="replace").splitlines():
        try: e = json.loads(l)
        except json.JSONDecodeError: continue
        if e.get("type") == "assistant":
            for c in e["message"].get("content") or []:
                if c.get("type") == "text" and c["text"].strip():
                    yield "say", c["text"].strip()
                elif c.get("type") == "tool_use":
                    i = c.get("input") or {}
                    yield "tool", f'{c["name"]}: ' + (i.get("command") or i.get("file_path") or i.get("pattern") or json.dumps(i)[:200])
        elif e.get("type") == "user":
            for c in (e.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    v = c.get("content"); v = v if isinstance(v, str) else "\n".join(x.get("text", "") for x in v or [] if isinstance(x, dict))
                    yield "out", v
        elif e.get("type") == "result":
            yield "end", f'{e.get("subtype")} · {e.get("num_turns")} turns · {e.get("duration_ms", 0)/1000:.0f} s'

def hermes_events(rd):
    con = sqlite3.connect(f"file:{rd/'logs/hermes_home/state.db'}?mode=ro", uri=True)
    for role, content, tcs in con.execute("select role, content, tool_calls from messages where role in ('assistant','tool') order by id"):
        if role == "assistant":
            if content and content.strip(): yield "say", content.strip()
            for tc in json.loads(tcs or "[]"):
                f = tc.get("function") or {}
                try: a = json.loads(f.get("arguments") or "{}")
                except json.JSONDecodeError: a = {}
                yield "tool", f'{f.get("name")}: ' + (a.get("command") or a.get("path") or a.get("pattern") or json.dumps(a)[:200])
        else:
            try: v = json.loads(content); v = v.get("output") or v.get("content") or content
            except Exception: v = content
            yield "out", str(v)

def main():
    arm, rd, out, title = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4]
    res = json.loads((rd / "result.json").read_text())
    ev = list(claude_events(rd) if "claude" in arm else hermes_events(rd))
    t = 0.0; frames = []
    def emit(s, dt=0.05):
        nonlocal t; t += dt; frames.append([round(t, 3), "o", s.replace("\n", "\r\n") + "\r\n"])
    emit(f"{B}{title}{RST}", 0)
    emit(f"{DIM}LOG REPLAY of a counted run: real lines from the run's own log, outputs cut, pacing compressed. Not a live recording.{RST}")
    emit(f"{DIM}task {res['task']} · run #{res['rep']} · real wall time {res['wall_s']/60:.1f} min{RST}\n", 0.8)
    for kind, s in ev:
        if kind == "say":
            for l in textwrap.wrap(s.replace("\n", " "), W - 4)[:4]: emit(f"{C}{l}{RST}", 0.25)
        elif kind == "tool":
            emit(f"{Y}❯{RST} {B}{s.splitlines()[0][:W-4]}{RST}", 0.6)
        elif kind == "out":
            for l in cut(s): emit(f"  {DIM}{l}{RST}", 0.03)
        elif kind == "end":
            emit(f"{DIM}{s}{RST}", 0.5)
    verdict = f"{G}PASS{RST}" if res["passed"] else f"{R}FAIL{RST}"
    emit(f"\n{B}hidden tests:{RST} {verdict} · FAIL_TO_PASS failed {len(res['f2p_failed'])}/{res['f2p_total']} · PASS_TO_PASS failed {len(res['p2p_failed'])}/{res['p2p_total']}", 1.0)
    emit("", 3.0)
    hdr = {"version": 2, "width": W, "height": H, "title": title, "env": {"TERM": "xterm-256color"}}
    out.write_text(json.dumps(hdr) + "\n" + "\n".join(json.dumps(f, ensure_ascii=False) for f in frames) + "\n")
    print(out, len(frames), "frames", f"{t:.0f}s")

if __name__ == "__main__":
    main()
