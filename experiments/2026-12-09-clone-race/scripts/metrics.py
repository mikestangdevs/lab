"""Token / call extraction from each harness's own logs (copied from the muse-ember real-bugs metrics.py, the opencode
and claude parsers only, unchanged)."""
import json, pathlib

def _lines(p):
    for line in pathlib.Path(p).read_text(errors="replace").splitlines():
        try: yield json.loads(line)
        except json.JSONDecodeError: continue

def opencode(logs):
    m = dict(calls=0, tool_calls=0, input=0, cache_read=0, output=0, reasoning=0, errors=[])
    for ev in _lines(logs / "stdout.jsonl"):
        t, part = ev.get("type"), ev.get("part") or {}
        if t == "step_finish":
            tok = part.get("tokens") or {}
            m["calls"] += 1; m["input"] += tok.get("input", 0) or 0; m["output"] += tok.get("output", 0) or 0
            m["reasoning"] += tok.get("reasoning", 0) or 0; m["cache_read"] += (tok.get("cache") or {}).get("read", 0) or 0
        elif t == "tool_use": m["tool_calls"] += 1
        elif t == "error": m["errors"].append(json.dumps(ev.get("error"))[:300])
    m["billable_output"] = m["output"] + m["reasoning"]
    return m

def claude(logs):
    m = dict(calls=0, tool_calls=0, input=0, cache_read=0, output=0, reasoning=0, errors=[], claude_cost_usd=None, model=None)
    for ev in _lines(logs / "stdout.jsonl"):
        t = ev.get("type")
        if t == "system" and ev.get("subtype") == "init": m["model"] = ev.get("model")
        elif t == "assistant":
            for c in (ev.get("message") or {}).get("content") or []:
                if c.get("type") == "tool_use": m["tool_calls"] += 1
        elif t == "result":
            u = ev.get("usage") or {}
            m["results"] = m.get("results", 0) + 1
            m["calls"] += ev.get("num_turns") or 0
            m["input"] += (u.get("input_tokens", 0) or 0) + (u.get("cache_creation_input_tokens", 0) or 0)
            m["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
            m["output"] += u.get("output_tokens", 0) or 0
            m["claude_cost_usd"] = ev.get("total_cost_usd")
            if ev.get("is_error"): m["errors"].append(f"{ev.get('subtype')} {str(ev.get('result'))[:300]}")
    m["billable_output"] = m["output"]
    return m

def collect(arm, logs):
    return (opencode if arm == "ember" else claude)(pathlib.Path(logs))
