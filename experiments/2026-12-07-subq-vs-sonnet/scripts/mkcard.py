"""data/results.json -> sv-results.json for the leaderboard image (adds card text; every number computed here)."""
import json, sys
r = json.load(open(sys.argv[1]))
S = r["summary"]; a, b = S["subq"], S["sonnet"]
ratio = a["median_wall_s"] / b["median_wall_s"]
fast, slow = ("sonnet", "subq") if ratio > 1 else ("subq", "sonnet")
x = ratio if ratio > 1 else 1 / ratio
fe = a["median_first_edit_s"] / b["median_first_edit_s"]
card = dict(
    title=sys.argv[3] if len(sys.argv) > 3 else "\"5x faster than Sonnet\"? I timed both on 10 fresh bugs",
    sub=f"SubQ Savant 1.4 in OpenCode vs Sonnet 5.5 in Claude Code · Django, SymPy, pandas, pylint · {a['n'] + b['n']} runs · maintainers' hidden tests",
    callout=sys.argv[4] if len(sys.argv) > 4 else "",
    calloutTask=None,
    speedNote={fast: f"{x:.1f}× faster", slow: "baseline"},
    foot1="PRs merged Oct–Dec 2026 · 130k–815k-line repos · 3 runs/bug · no web · history cut at parent · Wilson 95% CI · 30-min cap",
    foot2="out tokens incl. reasoning · Sonnet $ = Claude Code total_cost_usd (list price) · github.com/mikestangdevs/lab",
)
out = dict(summary=S, grid=r["grid"], flags=r["flags"], card=card)
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps(card, indent=1), f"wall ratio subq/sonnet={ratio:.2f} first-edit ratio={fe:.2f}")
