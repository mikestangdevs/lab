"""Build results.md + results.json from runs-v2 (counted runs only)."""
import json, math, pathlib, statistics as st, sys, datetime as dt
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import metrics, cachesim
from run_v2 import TASK_IDS, RUNS
EXP = pathlib.Path(__file__).resolve().parent.parent
ARMS = ["ds-opencode", "ds-claude", "ds-hermes", "ds-freehand", "opus-claude"]
LABEL = {"ds-opencode": "DeepSeek · OpenCode", "ds-claude": "DeepSeek · Claude Code", "ds-hermes": "DeepSeek · Hermes",
         "ds-freehand": "DeepSeek · FreeHand", "opus-claude": "Opus · Claude Code", "grokbuild": "Grok Build"}
FLAGGED = {"pytest-15053", "tinydb-658", "sqlglot-9170"}
CLEAN = [t for t in TASK_IDS if t not in FLAGGED]

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)

def step_capped(arm, r):
    m = r["metrics"]; e = " ".join(m.get("errors") or []).lower()
    return ("max_turns" in e or "max turns" in e or "stopped_max" in e or "iteration" in e and "max" in e
            or (arm == "ds-opencode" and (m.get("calls") or 0) >= 100))

def failure(arm, r, rd):
    if r["passed"]: return None
    empty = not (rd / "agent.diff").exists() or (rd / "agent.diff").stat().st_size == 0
    if r.get("timed_out"): return "wall-cap timeout"
    if step_capped(arm, r): return "step cap"
    if empty: return "no change"
    if r["f2p_failed"]: return "wrong/incomplete fix" if not r["p2p_failed"] else "wrong fix + broke tests"
    return "broke existing tests"

def cost(arm, m):
    return m.get("est_cost_usd_peak") if arm.startswith("ds-") else m.get("claude_cost_usd")

def load_arm(arm, reps=(1, 2, 3)):
    out = []
    for t in TASK_IDS:
        for rep in reps:
            f = RUNS / arm / t / str(rep) / "result.json"
            if f.exists():
                r = json.loads(f.read_text()); r["_dir"] = f.parent
                if arm in metrics.PARSERS: r["metrics"] = metrics.collect(arm, f.parent / "logs")   # re-parse with the current parser
                out.append(r)
    return out

def summarize(arm, rs):
    n = len(rs); k = sum(r["passed"] for r in rs)
    cl = [r for r in rs if r["task"] in CLEAN]; kc = sum(r["passed"] for r in cl)
    walls = [r["wall_s"] for r in rs]
    tok = lambda key: sum((r["metrics"].get(key) or 0) for r in rs)
    costs = [cost(arm, r["metrics"]) for r in rs]
    tc = sum(c or 0 for c in costs)
    if arm.startswith("ds-"):
        ests = [cachesim.estimate(arm, r["_dir"] / "logs", r["metrics"]) for r in rs]
        cache_est = sum((e or {}).get("cost_cache_est_usd", 0) for e in ests); cache_missing = sum(e is None for e in ests)
    else:
        cache_est, cache_missing = tc, 0
    fails = {}
    for r in rs:
        f = failure(arm, r, r["_dir"])
        if f: fails[f] = fails.get(f, 0) + 1
    grid = {t: [int(r["passed"]) for r in rs if r["task"] == t] for t in TASK_IDS}
    leaks = [(r["task"], r["rep"], r["leak"]["kinds"]) for r in rs if r.get("leak", {}).get("flags")]
    import re as _re
    acts = []   # flags whose context is an actual tool call (a command the agent ran), not text it read or thought
    for r in rs:
        for f in r.get("leak", {}).get("flags", []):
            if _re.search(r'"(command|cmd)\\?"\s*:|\\"command\\"', f["ctx"]):
                acts.append((r["task"], r["rep"], f["kind"], f["ctx"][:200])); break
    retries = [(r["task"], r["rep"], r["infra_retry"]["reason"]) for r in rs if r.get("infra_retry")]
    models = sorted({r["metrics"].get("model") for r in rs if r["metrics"].get("model")})
    def _tok(r):
        m = r["metrics"]; inc = arm in ("ds-hermes", "ds-freehand")
        return (m.get("input") or 0) + (0 if inc else (m.get("cache_read") or 0)) + (m.get("billable_output") or 0)
    return dict(arm=arm, label=LABEL[arm], n=n, median_tokens=st.median([_tok(r) for r in rs]) if rs else None, passed=k, rate=k / n if n else 0, ci=wilson(k, n),
                clean_n=len(cl), clean_passed=kc, clean_rate=kc / len(cl) if cl else 0, clean_ci=wilson(kc, len(cl)),
                median_wall_s=st.median(walls) if walls else None, total_wall_s=sum(walls),
                median_wall_pass_s=st.median([r["wall_s"] for r in rs if r["passed"]]) if k else None,
                input=tok("input"), cache_read=tok("cache_read"), output=tok("billable_output"), calls=tok("calls"),
                tool_calls=sum((r["metrics"].get("tool_calls") or 0) for r in rs),
                cost_total=tc, cost_per_fix=(tc / k) if k else None,
                cache_est_total=cache_est, cache_est_per_fix=(cache_est / k) if k else None, cache_est_missing=cache_missing, cost_per_run=tc / n if n else None,
                fails=fails, grid=grid, leaks=leaks, leak_actions=acts, retries=retries, models=models,
                wall_per_fix_s=sum(walls) / k if k else None)

def fmt_t(s):
    return "–" if s is None else (f"{s/60:.1f} min" if s >= 60 else f"{s:.0f} s")

def main():
    S = {a: summarize(a, load_arm(a)) for a in ARMS}
    gb = load_arm("grokbuild", reps=(1,))
    G = None
    if gb:
        G = dict(n=len(gb), passed=sum(r["passed"] for r in gb), ci=wilson(sum(r["passed"] for r in gb), len(gb)), grid={t: [int(r["passed"]) for r in gb if r["task"] == t] for t in TASK_IDS})
    L = ["# v2 results: same model, different harness (counted runs)", "",
         f"Generated {dt.datetime.now().astimezone():%Y-%m-%d %H:%M %Z}. Plan pre-registered at main@4142147e (README.md). "
         "10 tasks x 3 runs per local arm. Calibration/smoke/showcase runs are not included.", "",
         "## Headline", "", "| Arm | ALL-10 pass | 95% CI | CLEAN-7 pass | 95% CI | Median wall | Total wall | Wall per fix | Cost (list) | Cost per fixed bug |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for a in ARMS:
        s = S[a]
        L.append(f"| {s['label']} | **{s['passed']}/{s['n']}** ({s['rate']:.0%}) | {s['ci'][0]:.0%}–{s['ci'][1]:.0%} | "
                 f"{s['clean_passed']}/{s['clean_n']} ({s['clean_rate']:.0%}) | {s['clean_ci'][0]:.0%}–{s['clean_ci'][1]:.0%} | "
                 f"{fmt_t(s['median_wall_s'])} | {s['total_wall_s']/3600:.2f} h | {fmt_t(s['wall_per_fix_s'])} | ${s['cost_total']:.2f} | "
                 + (f"${s['cost_per_fix']:.3f}" if s['cost_per_fix'] is not None else "–") + " |")
    L.append(f"| Grok Build (1 run/task, not leak-proof) | " + (f"{G['passed']}/{G['n']}" if G else "pending") + " | | | | | | | | |")
    L += ["", "## Cost sensitivity: DeepSeek with its API's prefix cache (estimate, not pre-registered)", "",
          "The shared gateway reports zero cache hits, so the pre-registered DeepSeek cost bills every prompt token as a cache miss "
          "(upper bound). DeepSeek's own API bills a repeated prompt prefix at $0.006/M. `scripts/cachesim.py` estimates that "
          "(optimistic: perfect prefix reuse; Hermes per-call sizes reconstructed). Opus already includes Anthropic caching.", "",
          "| Arm | Cost, pre-registered (no cache) | Cost per fix | Cost with prefix cache (est.) | Per fix (est.) |", "|---|---|---|---|---|"]
    for a in ARMS:
        s = S[a]
        L.append(f"| {s['label']} | ${s['cost_total']:.2f} | " + (f"${s['cost_per_fix']:.3f}" if s['cost_per_fix'] else "–") +
                 f" | ${s['cache_est_total']:.2f} | " + (f"${s['cache_est_per_fix']:.3f}" if s['cache_est_per_fix'] else "–") + " |")
    L.append("")
    L += ["", "## Tokens", "", "| Arm | Model calls | Tool calls | Input (uncached) | Cache read | Output (incl. reasoning) |", "|---|---|---|---|---|---|"]
    for a in ARMS:
        s = S[a]
        inp = s["input"] - s["cache_read"] if a in ("ds-hermes", "ds-freehand") else s["input"]
        L.append(f"| {s['label']} | {s['calls']:,} | {s['tool_calls']:,} | {inp:,} | {s['cache_read']:,} | {s['output']:,} |")
    L += ["", "Hermes and FreeHand report total prompt tokens incl. cache; shown here as uncached = total − cache read. "
          "OpenCode reports reasoning separately; it's added to output. Claude Code arms: input includes cache-creation tokens.", "",
          "## Per-task grid (passes out of 3)", "",
          "| Task | " + " | ".join(S[a]["label"] for a in ARMS) + " | Grok Build |", "|---|" + "---|" * (len(ARMS) + 1)]
    for t in TASK_IDS:
        row = [f"{sum(S[a]['grid'][t])}/{len(S[a]['grid'][t])}" for a in ARMS]
        gbc = (f"{sum(G['grid'][t])}/{len(G['grid'][t])}" if G and G["grid"][t] else "pending")
        L.append(f"| {t}{' ⚑' if t in FLAGGED else ''} | " + " | ".join(row) + f" | {gbc} |")
    L += ["", "## Failure types", "", "| Arm | " + " | ".join(["wrong/incomplete fix", "wrong fix + broke tests", "broke existing tests", "no change", "step cap", "wall-cap timeout"]) + " |", "|---|" + "---|" * 6]
    for a in ARMS:
        f = S[a]["fails"]
        L.append(f"| {S[a]['label']} | " + " | ".join(str(f.get(k, 0)) for k in ["wrong/incomplete fix", "wrong fix + broke tests", "broke existing tests", "no change", "step cap", "wall-cap timeout"]) + " |")
    L += ["", "## Leak check and retries", ""]
    eg = pathlib.Path.home() / "lab/v2work/egress/egress.jsonl"
    den = [json.loads(l) for l in eg.read_text().splitlines() if '"ok": false' in l and "2026-12-07T01:19" not in l]
    L.append(f"Egress allowlist: {len(den)} denied connection attempts during counted runs" + (": " + "; ".join(sorted({d.get('req', d.get('err', ''))[:80] for d in den})) if den else "."))
    for a in ARMS:
        s = S[a]
        L.append(f"- {s['label']}: leak-grep flags on {len(s['leaks'])} runs" + (": " + "; ".join(f"{t}#{r} {k}" for t, r, k in s["leaks"]) if s["leaks"] else "") +
                 f"; of those, runs where a flagged string was inside a command the agent ran: {len(s['leak_actions'])}" +
                 (" (" + "; ".join(f"{t}#{r} {k}" for t, r, k, _ in s["leak_actions"]) + ")" if s["leak_actions"] else "") +
                 f"; infra retries: {len(s['retries'])}" + (" (" + "; ".join(f"{t}#{r}: {w}" for t, r, w in s["retries"]) + ")" if s["retries"] else ""))
    ab = pathlib.Path(RUNS / "_aborted")
    L.append(f"- Runner-interruption reruns (archived half-done runs): {len(list(ab.iterdir())) if ab.exists() else 0}")
    L += ["", "## Models", ""] + [f"- {S[a]['label']}: {', '.join(S[a]['models']) or 'DeepSeek-V4.1-Flash-1017 (gateway)'}" for a in ARMS]
    notes = EXP / "results_notes.md"
    if notes.exists(): L += ["", notes.read_text().rstrip()]
    (EXP / "results.md").write_text("\n".join(L) + "\n")
    js = {a: {k: v for k, v in S[a].items()} for a in ARMS}
    js["grokbuild"] = G
    (EXP / "results.json").write_text(json.dumps(js, indent=1, default=str))
    print("\n".join(L[:14]))

if __name__ == "__main__":
    main()
