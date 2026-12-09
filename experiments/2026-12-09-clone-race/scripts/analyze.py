"""Build the results table from data/grades/SUB/*.json + data/metrics-SUB.json -> data/results-SUB.json + markdown table on stdout."""
import json, sys, pathlib, statistics as st
EXP = pathlib.Path(__file__).resolve().parent.parent; SUB = sys.argv[1]
g = {p.stem: json.loads(p.read_text()) for p in (EXP / "data/grades" / SUB).glob("*.json")}
m = json.loads((EXP / f"data/metrics-{SUB}.json").read_text())
rows = []
for arm in ("ember", "opus"):
    for k in (1, 2, 3):
        rid = f"r{k}-{arm}"; a, b = g[rid], m[rid]
        rows.append(dict(rid=rid, arm=arm, run=k, px=a["pixel_diff_pct"], ssim=a["ssim"], px8=a["pixel_diff_pct_1_8"],
                         ssim8=a["ssim_1_8"], feat=a["features"], n=a["n_features"], wall=b["wall_s"], calls=b["calls"],
                         tool_calls=b["tool_calls"], inp=b["input"], cache=b["cache_read"], out=b["output"], reasoning=b["reasoning"],
                         cost=b.get("claude_cost_usd"), exit=b["exit_code"], killed=b["hard_killed"], model=b.get("model"),
                         blocked=len(a["blocked_requests"]), console_errors=len(a["console_errors"]), errors=b["errors"],
                         failed=[c for c, v in a["checks"].items() if not v["pass"]], index_bytes=b["index_bytes"]))
def f(v, p=2): return "—" if v is None else (f"{v:.{p}f}" if isinstance(v, float) else str(v))
print("| model | run | pixel diff % (full) | SSIM (full) | pixel diff % (1/8) | SSIM (1/8) | features | wall | model calls | output tok (+reasoning) | cost est. |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    tok = f"{r['out']:,}" + (f" (+{r['reasoning']:,})" if r['reasoning'] else "")
    print(f"| {r['arm']} | {r['run']} | {f(r['px'])} | {f(r['ssim'],4)} | {f(r['px8'])} | {f(r['ssim8'],4)} | {r['feat']}/{r['n']} | {r['wall']/60:.1f} min | {r['calls']} | {tok} | {'$0' if r['arm']=='ember' else ('$'+format(r['cost'],'.2f') if r['cost'] is not None else '—')} |")
summ = {}
for arm in ("ember", "opus"):
    rs = [r for r in rows if r["arm"] == arm]
    mean = lambda k: st.mean(r[k] for r in rs if r[k] is not None) if any(r[k] is not None for r in rs) else None
    summ[arm] = {k: mean(k) for k in ("px", "ssim", "px8", "ssim8", "feat", "wall", "calls", "out", "reasoning")}
    summ[arm]["cost_total"] = sum(r["cost"] or 0 for r in rs)
    s = summ[arm]
    print(f"| **{arm} mean** | 1-3 | **{s['px']:.2f}** | **{s['ssim']:.4f}** | **{s['px8']:.2f}** | **{s['ssim8']:.4f}** | **{s['feat']:.2f}/12** | {s['wall']/60:.1f} min | {s['calls']:.1f} | {s['out']:,.0f} | {'$0' if arm=='ember' else '$'+format(s['cost_total'],'.2f')+' total'} |")
(EXP / f"data/results-{SUB}.json").write_text(json.dumps({"rows": rows, "means": summ}, indent=1))
for r in rows: print(r["rid"], "failed:", r["failed"], "exit", r["exit"], "killed", r["killed"], "blocked", r["blocked"], "console_err", r["console_errors"], "model", r["model"], "errors", r["errors"][:2])
