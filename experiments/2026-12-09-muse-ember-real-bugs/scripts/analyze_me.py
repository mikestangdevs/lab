"""Build results.md + results.json for the muse-ember real-bugs run from ~/lab/runs-me (counted runs only).
Reference arms are read (not rerun) from the hard shootout's results.json."""
import json, math, pathlib, re, statistics as st, sys, datetime as dt
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import metrics
from run_me import TASK_IDS, RUNS, ARMS
from harness import MODELS
EXP = pathlib.Path(__file__).resolve().parent.parent
HARD = pathlib.Path.home() / "lab/experiments/2026-12-07-hard-shootout"
PREREG = (EXP / "data/prereg_sha.txt").read_text().strip() if (EXP / "data/prereg_sha.txt").exists() else "?"
LABEL = {"muse-ember": "Muse Ember 1.1 (Meta)", "subq-savant": "SubQ Savant 1.4", "tinsel-alpha": "Tinsel Alpha (stealth id)", "seaglass-alpha": "Seaglass Alpha", "iceman": "Iceman",
         "flint-40b": "Flint 40B", "hy4-flash": "Hy4 Flash", "mimo-v2.6-flash": "MiMo V2.6 Flash",
         "nemotron-lightning": "Nemotron 3.5 Lightning", "nemotron-super-vl": "Nemotron 3.5 Super VL",
         "deepseek-free": "DeepSeek V4.1 Flash (free, OpenCode-hosted)"}
FLAGGED = {"pytest-15053", "tinydb-658", "sqlglot-9170"}
CLEAN = [t for t in TASK_IDS if t not in FLAGGED]
FTYPES = ["wrong/incomplete fix", "wrong fix + broke tests", "broke existing tests", "no change", "step cap", "wall-cap timeout"]

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)

def failure(r, rd):
    if r["passed"]: return None
    empty = not (rd / "agent.diff").exists() or (rd / "agent.diff").stat().st_size == 0
    if r.get("timed_out"): return "wall-cap timeout"
    if (r["metrics"].get("calls") or 0) >= 100: return "step cap"
    if empty: return "no change"
    if r["f2p_failed"]: return "wrong/incomplete fix" if not r["p2p_failed"] else "wrong fix + broke tests"
    return "broke existing tests"

def api_errs(r):
    return [e for e in (r["metrics"].get("errors") or [])]

def load_arm(arm):
    out = []
    for t in TASK_IDS:
        for rep in (1, 2, 3):
            f = RUNS / arm / t / str(rep) / "result.json"
            if f.exists():
                r = json.loads(f.read_text()); r["_dir"] = f.parent
                r["metrics"] = metrics.collect("opencode", f.parent / "logs")
                out.append(r)
    return out

def tot_tokens(m):   # OpenCode: input (uncached) + cache read + output + reasoning
    return (m.get("input") or 0) + (m.get("cache_read") or 0) + (m.get("billable_output") or 0)

def summarize(arm, rs):
    n = len(rs); k = sum(r["passed"] for r in rs)
    cl = [r for r in rs if r["task"] in CLEAN]; kc = sum(r["passed"] for r in cl)
    walls = [r["wall_s"] for r in rs]
    tok = lambda key: sum((r["metrics"].get(key) or 0) for r in rs)
    fails = {}
    for r in rs:
        f = failure(r, r["_dir"])
        if f: fails[f] = fails.get(f, 0) + 1
    grid = {t: [int(r["passed"]) for r in rs if r["task"] == t] for t in TASK_IDS}
    leaks = [(r["task"], r["rep"], r["leak"]["kinds"]) for r in rs if r.get("leak", {}).get("flags")]
    acts = []
    for r in rs:
        for f in r.get("leak", {}).get("flags", []):
            if re.search(r'"(command|cmd)\\?"\s*:|\\"command\\"', f["ctx"]):
                acts.append((r["task"], r["rep"], f["kind"], f["ctx"][:200])); break
    retries = [(r["task"], r["rep"], r["infra_retry"]["reason"]) for r in rs if r.get("infra_retry")]
    after = [(r["task"], r["rep"], r["infra_failure_after_retry"]) for r in rs if r.get("infra_failure_after_retry")]
    apierr = [(r["task"], r["rep"], r["passed"], api_errs(r)[0][:160]) for r in rs if api_errs(r)]
    rl = [x for x in apierr if re.search(r"429|rate|freeusage", x[3], re.I)]
    return dict(arm=arm, label=LABEL[arm], model=MODELS[arm], n=n, passed=k, rate=k / n if n else 0, ci=wilson(k, n),
                clean_n=len(cl), clean_passed=kc, clean_rate=kc / len(cl) if cl else 0, clean_ci=wilson(kc, len(cl)),
                median_wall_s=st.median(walls) if walls else None, total_wall_s=sum(walls),
                wall_per_fix_s=sum(walls) / k if k else None,
                median_tokens=st.median([tot_tokens(r["metrics"]) for r in rs]) if rs else None,
                total_tokens=sum(tot_tokens(r["metrics"]) for r in rs),
                input=tok("input"), cache_read=tok("cache_read"), output=tok("billable_output"), calls=tok("calls"),
                median_calls=st.median([r["metrics"].get("calls") or 0 for r in rs]) if rs else None,
                tool_calls=tok("tool_calls"), cost_total=0.0, fails=fails, grid=grid, leaks=leaks, leak_actions=acts,
                retries=retries, infra_after_retry=after, api_errors=apierr, rate_limited=rl)

def fmt_t(s):
    return "–" if s is None else (f"{s/60:.1f} min" if s >= 60 else f"{s:.0f} s")

def ref_arms():
    j = json.loads((HARD / "results.json").read_text())
    out = {}
    for a, lab in (("opus-claude", "Opus 5.5 · Claude Code (ref, hard shootout)"), ("ds-opencode", "DeepSeek V4.1 Flash · our gateway (ref, hard shootout)")):
        s = j[a]; s["label"] = lab
        s["total_tokens"] = (s["input"] or 0) + (s["cache_read"] or 0) + (s["output"] or 0)
        out[a] = s
    return out

def main():
    S = {a: summarize(a, load_arm(a)) for a in ARMS}
    S = {a: s for a, s in S.items() if s["n"]}
    R = ref_arms()
    order = sorted(S, key=lambda a: (-S[a]["passed"], -S[a]["clean_passed"]))
    full = [a for a in order if S[a]["n"] == 30]; part = [a for a in order if S[a]["n"] < 30]
    L = ["# Muse Ember 1.1 vs its stealth id on 10 real bugs (counted runs)", "",
         f"Generated {dt.datetime.now().astimezone():%Y-%m-%d %H:%M %Z}. Plan pre-registered at main@{PREREG[:8]} (README.md). "
         "10 tasks x 3 runs per arm, OpenCode 1.19.6, free models on OpenCode's hosted endpoint. Smoke runs are not included. "
         "Reference rows are copied from the hard shootout (counted 2026-12-06 evening), not rerun.", "",
         "## Headline", "",
         "| Rank | Model (OpenCode, free) | ALL-10 pass | 95% CI | CLEAN-7 pass | 95% CI | Median wall/run | Total wall | Median tokens/run | Cost |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    rank = 0; prev = None
    for i, a in enumerate(full):
        s = S[a]; key = (s["passed"], s["clean_passed"])
        if key != prev: rank = i + 1; prev = key
        L.append(f"| {rank} | {s['label']} (`{s['model']}`) | **{s['passed']}/{s['n']}** ({s['rate']:.0%}) | {s['ci'][0]:.0%}–{s['ci'][1]:.0%} | "
                 f"{s['clean_passed']}/{s['clean_n']} ({s['clean_rate']:.0%}) | {s['clean_ci'][0]:.0%}–{s['clean_ci'][1]:.0%} | "
                 f"{fmt_t(s['median_wall_s'])} | {s['total_wall_s']/3600:.2f} h | {s['median_tokens']/1e6:.2f}M | $0 |")
    for a in part:
        s = S[a]
        L.append(f"| – (incomplete, n={s['n']}) | {s['label']} (`{s['model']}`) | {s['passed']}/{s['n']} | {s['ci'][0]:.0%}–{s['ci'][1]:.0%} | "
                 f"{s['clean_passed']}/{s['clean_n']} | | {fmt_t(s['median_wall_s'])} | {s['total_wall_s']/3600:.2f} h | {s['median_tokens']/1e6:.2f}M | $0 |")
    for a, s in R.items():
        L.append(f"| ref | {s['label']} | {s['passed']}/{s['n']} ({s['rate']:.0%}) | {s['ci'][0]:.0%}–{s['ci'][1]:.0%} | "
                 f"{s['clean_passed']}/{s['clean_n']} ({s['clean_rate']:.0%}) | {s['clean_ci'][0]:.0%}–{s['clean_ci'][1]:.0%} | "
                 f"{fmt_t(s['median_wall_s'])} | {s['total_wall_s']/3600:.2f} h | {s['median_tokens']/1e6:.2f}M | ${s['cost_total']:.2f} (list) |")
    L += ["", "Median tokens/run = input + cache read + output incl. reasoning, per run, median over the arm's runs. "
          "Free arms cost $0 (OpenCode reports cost 0 for every step). Reference costs are the hard shootout's list-price numbers.", "",
          "## Tokens", "", "| Model | Model calls (median/run) | Tool calls | Input (uncached) | Cache read | Output (incl. reasoning) | Total |", "|---|---|---|---|---|---|---|"]
    for a in full + part:
        s = S[a]
        L.append(f"| {s['label']} | {s['calls']:,} ({s['median_calls']:.0f}) | {s['tool_calls']:,} | {s['input']:,} | {s['cache_read']:,} | {s['output']:,} | {s['total_tokens']:,} |")
    L += ["", "## Per-task grid (passes out of 3)", "",
          "| Task | " + " | ".join(S[a]["label"] for a in full + part) + " | Opus (ref) | DeepSeek gateway (ref) |", "|---|" + "---|" * (len(full) + len(part) + 2)]
    for t in TASK_IDS:
        row = [f"{sum(S[a]['grid'][t])}/{len(S[a]['grid'][t])}" for a in full + part]
        row += [f"{sum(R[a]['grid'][t])}/{len(R[a]['grid'][t])}" for a in ("opus-claude", "ds-opencode")]
        L.append(f"| {t}{' ⚑' if t in FLAGGED else ''} | " + " | ".join(row) + " |")
    L += ["", "## Failure types", "", "| Model | " + " | ".join(FTYPES) + " | runs with an API error event (of which failed) |", "|---|" + "---|" * (len(FTYPES) + 1)]
    for a in full + part:
        s = S[a]; f = s["fails"]
        L.append(f"| {s['label']} | " + " | ".join(str(f.get(k, 0)) for k in FTYPES) +
                 f" | {len(s['api_errors'])} ({sum(1 for x in s['api_errors'] if not x[2])}) |")
    L += ["", "API error events (OpenCode `error` events, e.g. upstream errors or rate limits) are listed per run below. "
          "Step cap = the run used all 100 steps.", "", "## API errors, rate limits, retries, leak check", ""]
    eg = pathlib.Path.home() / "lab/mework/egress/egress.jsonl"
    rows = [json.loads(l) for l in eg.read_text().splitlines()]
    start = (EXP / "data/counted_start_utc.txt").read_text().strip() if (EXP / "data/counted_start_utc.txt").exists() else "2026-12-07T16:16"
    den = [d for d in rows if d.get("ok") is False and d["t"] >= start]
    from collections import Counter
    c = Counter(d.get("req", d.get("kind")).split(" HTTP")[0] for d in den)
    L.append(f"Egress: {sum(1 for d in rows if d.get('ok') and d['t'] >= start)} allowed tunnels (all opencode.ai:443) and {len(den)} denied attempts during counted runs: "
             + "; ".join(f"{k} ×{v}" for k, v in c.most_common()))
    for a in full + part:
        s = S[a]
        L.append(f"- **{s['label']}**: API-error runs {len(s['api_errors'])}" +
                 (" (" + "; ".join(f"{t}#{r} {'pass' if p else 'fail'}: {e}" for t, r, p, e in s["api_errors"][:12]) + (" …" if len(s["api_errors"]) > 12 else "") + ")" if s["api_errors"] else "") +
                 f"; rate-limit errors after a model response: {len(s['rate_limited'])}" +
                 f"; infra retries: {len(s['retries'])}" + (" (" + "; ".join(f"{t}#{r}: {w}" for t, r, w in s["retries"]) + ")" if s["retries"] else "") +
                 (f"; still no model response after retry (counted as fail): " + "; ".join(f"{t}#{r}: {w}" for t, r, w in s["infra_after_retry"]) if s["infra_after_retry"] else "") +
                 f"; leak-grep flags on {len(s['leaks'])} runs" + (": " + "; ".join(f"{t}#{r} {k}" for t, r, k in s["leaks"]) if s["leaks"] else "") +
                 f"; flagged string inside a command the agent ran: {len(s['leak_actions'])}" +
                 (" (" + "; ".join(f"{t}#{r} {k}" for t, r, k, _ in s["leak_actions"]) + ")" if s["leak_actions"] else ""))
    ab = RUNS / "_aborted"
    L.append(f"- Runner-interruption reruns (archived half-done runs): {len(list(ab.iterdir())) if ab.exists() else 0}")
    notes = EXP / "results_notes.md"
    if notes.exists(): L += ["", notes.read_text().rstrip()]
    (EXP / "results.md").write_text("\n".join(L) + "\n")
    js = {a: {k: v for k, v in S[a].items()} for a in S}
    js["_ref"] = {a: {k: R[a][k] for k in ("label", "n", "passed", "rate", "ci", "clean_n", "clean_passed", "median_wall_s", "median_tokens", "total_tokens", "cost_total", "grid")} for a in R}
    js["_order"] = full + part
    (EXP / "results.json").write_text(json.dumps(js, indent=1, default=str))
    print("\n".join(L[:20]))

if __name__ == "__main__":
    main()
