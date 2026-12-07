"""SENSITIVITY estimate (not the pre-registered cost): what DeepSeek arms would cost on DeepSeek's own API, whose
context cache bills a repeated prompt prefix at the cache-hit rate. The shared gateway reports no cache hits, so
the pre-registered list-price numbers bill every prompt token as a miss (an upper bound).
Model: per model call i with prompt size p_i, the miss part is p_i - p_{i-1} when the prompt grew (append-only
loop), or all of p_i when it shrank (compaction/reset). This is an optimistic lower bound (perfect prefix reuse).
Per-call prompt sizes are exact for OpenCode (step_finish), Claude Code (assistant usage per message id) and
FreeHand (trace responses). Hermes logs only totals, so its per-call sizes are reconstructed from message lengths
in state.db (cumulative chars before each call at 3.5 chars/token, plus a constant base fitted so the sum equals
Hermes's exact total prompt tokens)."""
import json, pathlib, sqlite3
PRICE = {"in": 0.30e-6, "hit": 0.006e-6, "out": 1.20e-6}

def _lines(p):
    for l in pathlib.Path(p).read_text(errors="replace").splitlines():
        try: yield json.loads(l)
        except json.JSONDecodeError: pass

def prompts(arm, logs, total_input=None):
    logs = pathlib.Path(logs)
    if arm == "ds-opencode":
        return [((e["part"].get("tokens") or {}).get("input", 0) or 0) + (((e["part"].get("tokens") or {}).get("cache") or {}).get("read", 0) or 0)
                for e in _lines(logs / "stdout.jsonl") if e.get("type") == "step_finish"]
    if arm == "ds-claude":
        seen, out = set(), []
        for e in _lines(logs / "stdout.jsonl"):
            if e.get("type") == "assistant":
                m = e["message"]; mid = m.get("id")
                if mid in seen: continue
                seen.add(mid); u = m.get("usage") or {}
                out.append((u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0))
        return out
    if arm == "ds-freehand":
        out = []
        for f in sorted((logs / "freehand_home/trace").glob("*/requests.jsonl")):
            for e in _lines(f):
                if e.get("kind") == "response" and isinstance(e.get("usage"), dict):
                    out.append(e["usage"].get("input_tokens") or 0)
        return out
    if arm == "ds-hermes":
        db = logs / "hermes_home/state.db"
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        rows = con.execute("select role, length(coalesce(content,'')) + length(coalesce(tool_calls,'')) + length(coalesce(reasoning_content,'')) from messages order by id").fetchall()
        con.close()
        cum, before = 0, []
        for role, n in rows:
            if role == "assistant": before.append(cum)
            cum += n or 0
        if not before or not total_input: return []
        r = 1 / 3.5
        base = max((total_input - r * sum(before)) / len(before), 0)
        return [base + r * b for b in before]
    return []

def estimate(arm, logs, m):
    p = prompts(arm, logs, m.get("input"))
    if not p: return None
    miss, prev = 0, 0
    for x in p:
        miss += (x - prev) if x >= prev else x
        prev = x
    tot = m["input"] if arm != "ds-claude" else m["input"] + m["cache_read"]
    miss = min(miss, tot)
    return {"calls_seen": len(p), "prompt_total": tot, "miss_est": round(miss), "hit_est": round(tot - miss),
            "cost_cache_est_usd": round(miss * PRICE["in"] + (tot - miss) * PRICE["hit"] + m["billable_output"] * PRICE["out"], 6)}
