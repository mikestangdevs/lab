"""Per-harness token / call / cost extraction from each run's own logs.
Wall time comes from the runner (monotonic clock around `docker run`), the same for every harness.
Dollar cost is NOT what we paid (the gateway is internal and free to call); it is what the logged
tokens would cost at DeepSeek's public list price for deepseek-flash (= DeepSeek-V4.1-Flash-1017),
PEAK rates, read 2026-12-06 from https://api-docs.deepseek.com/quick_start/pricing :
  input cache miss $0.30/M, input cache hit $0.006/M, output $1.20/M (off-peak is exactly half).
Opus runs use Claude Code's own reported total_cost_usd (list-price estimate; the user's plan is flat-rate)."""
import json, pathlib
PRICE = {"in": 0.30e-6, "hit": 0.006e-6, "out": 1.20e-6}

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
    m["billable_output"] = m["output"] + m["reasoning"]   # OpenCode reports reasoning separately from output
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
            # Claude Code can emit several result events in one run (e.g. a background task finishing triggers
            # another turn). usage/num_turns are per segment -> sum; total_cost_usd is cumulative -> keep the last.
            u = ev.get("usage") or {}
            m["results"] = m.get("results", 0) + 1
            m["calls"] += ev.get("num_turns") or 0
            m["input"] += (u.get("input_tokens", 0) or 0) + (u.get("cache_creation_input_tokens", 0) or 0)
            m["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
            m["output"] += u.get("output_tokens", 0) or 0
            m["claude_cost_usd"] = ev.get("total_cost_usd")
            m.setdefault("first_result_ms", ev.get("duration_ms"))
            if ev.get("is_error"): m["errors"].append(f"{ev.get('subtype')} {str(ev.get('result'))[:300]}")
    m["billable_output"] = m["output"]
    return m

def hermes(logs):
    m = dict(calls=0, tool_calls=None, input=0, cache_read=0, output=0, reasoning=0, errors=[])
    f = logs / "hermes-usage.json"
    if f.exists():
        u = json.loads(f.read_text())
        tot = u.get("total_including_auxiliary") or {}
        aux = u.get("auxiliary") or {}
        m.update(calls=tot.get("api_calls", u.get("api_calls", 0)),
                 input=(u.get("input_tokens", 0) or 0) + (aux.get("input_tokens", 0) or 0),
                 cache_read=(u.get("cache_read_tokens", 0) or 0) + (aux.get("cache_read_tokens", 0) or 0),
                 output=(u.get("output_tokens", 0) or 0) + (aux.get("output_tokens", 0) or 0),
                 reasoning=u.get("reasoning_tokens", 0) or 0)
        if u.get("failed"): m["errors"].append(str(u.get("turn_exit_reason")))
    else:
        m["errors"].append("no usage file")
    db = logs / "hermes_home" / "state.db"   # HERMES_HOME is mounted under the run's logs dir
    if db.exists():
        import sqlite3
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        m["tool_calls"] = con.execute("select count(*) from messages where role='tool'").fetchone()[0]
        con.close()
    m["billable_output"] = m["output"]   # OpenAI-style completion_tokens already include reasoning
    return m

def freehand(logs):
    m = dict(calls=0, tool_calls=0, input=0, cache_read=0, output=0, reasoning=0, errors=[])
    for ev in _lines(logs / "stdout.jsonl"):
        if ev.get("type") == "result":
            u = ev.get("usage") or {}
            m.update(calls=u.get("model_calls", 0), tool_calls=u.get("tool_calls", 0), input=u.get("input_tokens", 0),
                     cache_read=u.get("cached_tokens", 0), output=u.get("output_tokens", 0))
            if ev.get("status") != "done": m["errors"].append(str(ev.get("status")))
        elif ev.get("type") == "retry": m["errors"].append("retry " + str(ev.get("reason"))[:200])
    m["billable_output"] = m["output"]
    return m

PARSERS = {"opencode": opencode, "ds-opencode": opencode, "ds-claude": claude, "ds-hermes": hermes, "ds-freehand": freehand, "opus-claude": claude}

def cost_usd(m):
    miss = max(m["input"] - m["cache_read"], 0) if m.get("input_includes_cache") else m["input"]
    return round(miss * PRICE["in"] + m["cache_read"] * PRICE["hit"] + m["billable_output"] * PRICE["out"], 6)

def collect(arm, logs):
    m = PARSERS[arm](pathlib.Path(logs))
    # Whether 'input' already includes cached tokens differs by harness: OpenCode and Claude Code report
    # uncached input and cache reads separately; Hermes and FreeHand report total prompt tokens incl. cached.
    m["input_includes_cache"] = arm in ("ds-hermes", "ds-freehand")
    m["est_cost_usd_peak"] = cost_usd(m) if arm.startswith("ds-") else None
    return m

if __name__ == "__main__":
    import sys
    for arm, logs in zip(sys.argv[1::2], sys.argv[2::2]):
        print(arm, json.dumps(collect(arm, logs)))
