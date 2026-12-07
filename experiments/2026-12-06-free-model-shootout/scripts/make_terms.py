"""Build terminal-render data (terms.json) from real run logs.

Usage: python3 make_terms.py RUNS_DIR OUT_JSON spec...   where spec = id:arm:task:n
Each render shows the agent's actual tool calls with their real output, then the
grader's real pytest output. Long outputs are cut to a few lines and the cut is
marked with "… (k more lines)". Nothing is reworded.
"""
import json
import pathlib
import sys

MAX_OUT = 6


def cut(text, n=MAX_OUT):
    lines = str(text).rstrip("\n").split("\n")
    if len(lines) <= n:
        return lines
    return lines[:n] + [f"… ({len(lines) - n} more lines)"]


def first_line(cmd, width=150):
    lines = str(cmd).strip("\n").split("\n")
    s = lines[0][:width]
    if len(lines) > 1:
        s += f"   … (+{len(lines) - 1} lines)"
    return s


def opencode_lines(path):
    out = []
    for raw in path.read_text(errors="replace").splitlines():
        try:
            e = json.loads(raw)
        except json.JSONDecodeError:
            continue
        p = e.get("part") or {}
        if e.get("type") == "text":
            for l in cut(p.get("text", ""), 3):
                out.append({"text": f"agent: {l}", "stream": "info"})
        elif e.get("type") == "tool_use":
            st = p.get("state") or {}
            inp = st.get("input") or {}
            tool = p.get("tool")
            if tool == "bash":
                out.append({"text": f"$ {first_line(inp.get('command', ''))}"})
                for l in cut(st.get("output", "")):
                    out.append({"text": f"  {l}"})
            else:
                arg = inp.get("filePath") or inp.get("pattern") or inp.get("path") or ""
                out.append({"text": f"[{tool}] {arg}"})
        elif e.get("type") == "error":
            out.append({"text": f"error: {json.dumps(e.get('error'))[:200]}", "stream": "stderr"})
    return out


def claude_lines(path):
    out = []
    for raw in path.read_text(errors="replace").splitlines():
        try:
            e = json.loads(raw)
        except json.JSONDecodeError:
            continue
        msg = e.get("message") or {}
        content = msg.get("content") if isinstance(msg.get("content"), list) else []
        for c in content:
            if e["type"] == "assistant" and c.get("type") == "text":
                for l in cut(c.get("text", ""), 3):
                    out.append({"text": f"agent: {l}", "stream": "info"})
            elif e["type"] == "assistant" and c.get("type") == "tool_use":
                inp = c.get("input") or {}
                if c.get("name") == "Bash":
                    out.append({"text": f"$ {first_line(inp.get('command', ''))}"})
                else:
                    arg = inp.get("file_path") or inp.get("pattern") or inp.get("path") or ""
                    out.append({"text": f"[{c.get('name')}] {arg}"})
            elif e["type"] == "user" and c.get("type") == "tool_result":
                body = c.get("content")
                if isinstance(body, list):
                    body = "\n".join(x.get("text", "") for x in body if isinstance(x, dict))
                for l in cut(body or ""):
                    out.append({"text": f"  {l}"})
        if e.get("type") == "result" and e.get("is_error"):
            out.append({"text": f"error: {e.get('subtype')} {str(e.get('result'))[:200]}", "stream": "stderr"})
    return out


def main():
    runs = pathlib.Path(sys.argv[1])
    out_path = pathlib.Path(sys.argv[2])
    terms = []
    for spec in sys.argv[3:]:
        tid, arm, task, n = spec.split(":")
        rd = runs / arm / task / n
        meta = json.loads((rd / "meta.json").read_text())
        grade = json.loads((rd / "grade.json").read_text())
        lines = opencode_lines(rd / "stdout.jsonl") if meta["harness"] == "opencode" else claude_lines(rd / "stdout.jsonl")
        lines.append({"text": "", "stream": "info"})
        lines.append({"text": "── grader (fresh container, no network): python -m pytest -q tests _hidden ──", "stream": "info"})
        gl = [l for l in grade["stdout_tail"].rstrip("\n").split("\n") if l.strip()]
        passed = grade["rc"] == 0
        for l in gl[-14:]:
            lines.append({"text": l, "stream": "stdout" if passed else ("stderr" if ("FAIL" in l or "Error" in l or "failed" in l) else "stdout")})
        h = grade["counts"]["hidden"]
        verdict = "PASS" if passed and not grade["not_passed"] else "FAIL"
        model = meta["model"]
        terms.append({
            "id": tid,
            "caption": f"{ {'tinsel': 'Tinsel Alpha', 'deepseek': 'DeepSeek V4.1 Flash', 'opus': 'Claude Opus'}[arm]} on {task} (run {n}): {verdict}, hidden {h['passed']}/{sum(h.values())}",
            "command": ("opencode run -m " + model if meta["harness"] == "opencode" else "claude -p --model opus") + f"   # {task} run {n}",
            "cwd": f"runs/{arm}/{task}/{n}/work  ·  started {meta['start_ct']}  ·  wall {meta['wall_s']:.1f} s",
            "lines": lines,
            "status": "success" if verdict == "PASS" else "failed",
            "exitCode": grade["rc"],
            "durationMs": int(meta["wall_s"] * 1000),
        })
    out_path.write_text(json.dumps(terms, indent=2) + "\n")
    print(f"wrote {len(terms)} renders to {out_path}")


if __name__ == "__main__":
    main()
