"""results.json -> per-bug results grid (HTML). Every number is computed from results.json and asserted.
usage: python3 mkgrid.py results.json out_dir"""
import json, sys, html, statistics as st
R = json.load(open(sys.argv[1])); OUT = sys.argv[2]
runs, S, G = R["runs"], R["summary"], R["grid"]
ARMS = [("subq", "SubQ Savant 1.4", "free · OpenCode", "#0f7b6c"), ("sonnet", "Sonnet 5.5", "Claude Code", "#b5462a")]
BUGS = [  # (task, repo, ref, short title) - titles from README task table
    ("django-37436", "django", "Trac #37436", "FETCH_PEERS overwrites edits / deleted peers"),
    ("django-37474", "django", "Trac #37474", "combined values() query crashes after clone"),
    ("django-37438", "django", "Trac #37438", "negated XOR uses INNER JOIN"),
    ("sympy-31087", "sympy", "PR #31087", "derivative leaks non-Dummy symbols"),
    ("sympy-31500", "sympy", "PR #31500", "RootSum wrong for a symbol named r0"),
    ("sympy-31248", "sympy", "PR #31248", "pinv(method=\"ED\") with repeated eigenvalues"),
    ("sympy-31181", "sympy", "PR #31181", "crt() wrong for non-coprime moduli"),
    ("pandas-72030", "pandas", "PR #72030", "loc row assignment with NaN/NaT coerces"),
    ("pandas-72220", "pandas", "PR #72220", "value_counts ignores dropna with bins"),
    ("pylint-11527", "pylint", "PR #11527", "false negative with a bare annotation"),
]
assert sorted(t for t, *_ in BUGS) == sorted(G) and len(G) == 10
HL = "django-37436"
def run(a, t, rep): return next(x for x in runs if x["arm"] == a and x["task"] == t and x["rep"] == rep)
def hung(x): return x["timed_out"] and x["calls"] == 0 and x["out_tokens"] == 0
for t in G:
    for a, *_ in ARMS:
        assert G[t][a] == "".join("P" if run(a, t, k)["passed"] else "." for k in (1, 2, 3)), (t, a)
HUNG = sorted(x["run_id"] for x in runs if hung(x))
assert HUNG == ["subq/django-37438/3", "subq/sympy-31181/3"], HUNG
tot = {a: sum(G[t][a].count("P") for t in G) for a, *_ in ARMS}
assert tot == {"subq": 13, "sonnet": 12} == {a: S[a]["passes"] for a, *_ in ARMS}
assert G[HL] == {"subq": "PP.", "sonnet": "..."}
wo = {a: tot[a] - G[HL][a].count("P") for a, *_ in ARMS}
assert wo == {"subq": 11, "sonnet": 12}
son_hl = sorted(round(run("sonnet", HL, k)["wall_s"]) for k in (1, 2, 3)); assert son_hl == [22, 22, 22]
miss = {run("sonnet", HL, k)["f2p_failed"] for k in (1, 2, 3)}
assert miss == {1}
SIDE = [("Median output tokens / run", {a: S[a]["median_out_tokens"] for a, *_ in ARMS}, lambda v: f"{v:,.0f}"),
        ("Median model calls / run", {a: S[a]["median_calls"] for a, *_ in ARMS}, lambda v: f"{v:g}"),
        ("Total cost, 30 runs", {a: S[a]["total_cost_usd"] for a, *_ in ARMS}, lambda v: f"${v:,.2f}")]
assert SIDE[0][1] == {"subq": 22354, "sonnet": 1973} and SIDE[1][1] == {"subq": 35.5, "sonnet": 7.5}
assert SIDE[2][1]["subq"] == 0 and f"{SIDE[2][1]['sonnet']:.2f}" == "3.78"

def dot(state, col, r):
    d = 2 * r + 4; c = d / 2
    if state == "P": body = f'<circle cx="{c}" cy="{c}" r="{r}" fill="{col}"/>'
    elif state == "H": body = f'<circle cx="{c}" cy="{c}" r="{r-1.5}" fill="none" stroke="{col}" stroke-width="2" stroke-dasharray="3 3.2"/><text x="{c}" y="{c+4.5}" text-anchor="middle" font-family="IBM Plex Mono" font-size="{r}" font-weight="600" fill="{col}">h</text>'
    else: body = f'<circle cx="{c}" cy="{c}" r="{r-1.2}" fill="none" stroke="{col}" stroke-width="2.4"/>'
    return f'<svg width="{d}" height="{d}" viewBox="0 0 {d} {d}">{body}</svg>'

def cells(a, t, col, r):
    out = []
    for k in (1, 2, 3):
        x = run(a, t, k)
        out.append(dot("P" if x["passed"] else ("H" if hung(x) else "F"), col, r))
    return "".join(out)

def page(L, fn):
    r = L["r"]
    rows = []
    for t, repo, ref, title in BUGS:
        cls = "row hl" if t == HL else "row"
        rows.append(f'<div class="{cls}"><div class="bug"><span class="repo">{repo}</span><span class="ref">{ref}</span>'
                    f'<span class="ttl">{html.escape(title)}</span></div>'
                    + "".join(f'<div class="cell">{cells(a, t, col, r)}<span class="n" style="color:{col}">{G[t][a].count("P")}/3</span></div>' for a, _, _, col in ARMS) + "</div>")
    head = ('<div class="row hd"><div class="bug">Bug (upstream fix)</div>'
            + "".join(f'<div class="cell"><div><b style="color:{col}">{n}</b><br><span>{h}</span></div></div>' for _, n, h, col in ARMS) + "</div>")
    totals = ('<div class="row tot"><div class="bug"><span class="repo">Total</span><span class="ttl">bug-runs fixed (all hidden tests pass)</span></div>'
              + "".join(f'<div class="cell"><span class="big" style="color:{col}">{tot[a]}/30</span></div>' for a, _, _, col in ARMS) + "</div>")
    side = []
    for lab, vals, f in SIDE:
        mx = max(vals.values()) or 1
        bars = "".join(f'<div class="bar"><span class="bl">{n.split(" ")[0]}</span><span class="track"><i style="width:{max(100*vals[a]/mx, 0.6):.1f}%;background:{col}"></i></span><span class="bv">{f(vals[a])}</span></div>'
                       for a, n, _, col in ARMS)
        side.append(f'<div class="sb"><div class="sl">{lab}</div>{bars}</div>')
    note = (f'<b>The whole lead sits on one bug.</b> On django #37436 SubQ fixed 2 of 3; Sonnet failed all 3, each in {son_hl[0]} s, '
            f'missing the same hidden test. Without it: Sonnet {wo["sonnet"]}, SubQ {wo["subq"]}.')
    foot2 = ('<span class="hk">' + dot("H", "#555", 7) + '</span> free endpoint hung for the full 30 min with no model response '
             '(subq django #37438 try 3, sympy #31181 try 3), counted as fail · ● pass · ○ fail · '
             'cost is Claude Code list-price equivalent on a subscription')
    css = f"""body{{margin:0}}*{{box-sizing:border-box}}
#f{{width:{L['W']}px;height:{L['H']}px;background:#fbf8f1;color:#16130f;font-family:'IBM Plex Sans',sans-serif;padding:{L['pad']};position:relative;overflow:hidden}}
#f:before{{content:"";position:absolute;left:0;top:0;right:0;height:10px;background:linear-gradient(90deg,#0f7b6c 0 50%,#b5462a 50% 100%)}}
.kick{{font:600 {L['kick']}px 'IBM Plex Mono';letter-spacing:.14em;text-transform:uppercase;color:#6f675b}}
h1{{font:700 {L['h1']}px 'Archivo Black','IBM Plex Sans Condensed',sans-serif;line-height:1.02;letter-spacing:-.02em;margin:10px 0 10px;max-width:{L['h1w']}px}}
.dek{{font-size:{L['dek']}px;color:#4c463d;line-height:1.35;max-width:{L['dekw']}px}}
.wrap{{display:flex;gap:{L['gap']}px;margin-top:{L['gm']}px;flex-direction:{L['flow']}}}
.grid{{flex:{L['gflex']};width:{L['gw']}px}}
.row{{display:grid;grid-template-columns:1fr {L['cw']}px {L['cw']}px;align-items:center;height:{L['rh']}px;border-bottom:1px solid #e6dfd1;padding:0 10px}}
.row.hd{{height:auto;padding-bottom:8px;border-bottom:2px solid #16130f;font-size:{L['hs']}px;color:#6f675b;line-height:1.25}}
.row.hd b{{font-size:{L['hb']}px}}
.row.hl{{background:#fde9a6;border-bottom-color:#e8c860;box-shadow:inset 5px 0 0 #e0a800}}
.row.tot{{border-bottom:none;border-top:2px solid #16130f;height:{L['th']}px}}
.bug{{display:flex;align-items:baseline;gap:9px;white-space:nowrap;overflow:hidden}}
.repo{{font:600 {L['bs']}px 'IBM Plex Mono';}}.ref{{font:500 {L['bs']}px 'IBM Plex Mono';color:#6f675b}}
.ttl{{font-size:{L['ts']}px;color:#7c7366;overflow:hidden;text-overflow:ellipsis}}
.cell{{display:flex;align-items:center;gap:4px}}.cell svg{{display:block}}
.n{{font:600 {L['ns']}px 'IBM Plex Mono';margin-left:10px}}
.big{{font:700 {L['big']}px 'Archivo Black',sans-serif;letter-spacing:-.02em}}
.note{{margin-top:12px;font-size:{L['nts']}px;line-height:1.4;background:#fde9a6;border-left:5px solid #e0a800;padding:9px 12px}}
.side{{width:100%;flex:{L['sflex']};display:flex;flex-direction:{L['sflow']};gap:{L['sgap']}px}}
.sb{{flex:1}}.sl{{font:600 {L['sls']}px 'IBM Plex Mono';letter-spacing:.06em;text-transform:uppercase;color:#6f675b;margin-bottom:8px}}
.bar{{display:grid;grid-template-columns:{L['blw']}px 1fr {L['bvw']}px;align-items:center;gap:8px;margin:5px 0;font-size:{L['bfs']}px}}
.track{{height:{L['bh']}px;background:#efe8da;border-radius:2px;overflow:hidden}}.track i{{display:block;height:100%}}
.bv{{font:600 {L['bfs']}px 'IBM Plex Mono';text-align:right}}.bl{{color:#4c463d}}
.side .cap{{flex:1.25;font-size:{L['caps']}px;color:#7c7366;line-height:1.4}}
.foot{{position:absolute;left:{L['fl']}px;right:{L['fl']}px;bottom:{L['fb']}px;font:400 {L['fs']}px 'IBM Plex Mono';color:#6f675b;line-height:1.5;border-top:1px solid #16130f;padding-top:8px}}
.hk svg{{vertical-align:-3px}}"""
    sidecap = ('<div class="cap">Near-identical score, very different effort: SubQ wrote about 11× more output per run. '
               'Free means $0 here; Sonnet’s $3.78 is a lower bound (one crashed run reported no cost).</div>')
    body = f"""<div id="f"><div class="kick">Lab · 7 Dec 2026 · model + harness vs model + harness</div>
<h1>A free model tied Sonnet&nbsp;5.5. One bug made the difference.</h1>
<div class="dek">10 real bugs from Django, SymPy, pandas and pylint, fixed upstream Oct–Dec 2026. Each contender got 3 tries per bug, graded by the maintainers’ hidden tests.</div>
<div class="wrap"><div class="grid">{head}{''.join(rows)}{totals}<div class="note">{note}</div></div>
<div class="side">{''.join(side)}{sidecap}</div></div>
<div class="foot">{foot2}<br>lab · 10 real bugs × 3 tries · maintainers’ hidden tests · github.com/mikestangdevs/lab</div></div>"""
    open(f"{OUT}/{fn}", "w").write(f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>")

page(dict(W=1080, H=1080, pad="34px 44px", kick=12.5, h1=44, h1w=990, dek=17, dekw=980, gap=18, gm=16, flow="column", gw=992, gflex="none",
          cw=250, rh=45, hs=13, hb=16, bs=15, ts=13.5, ns=14, th=48, big=26, nts=14.5, r=9.5,
          sflow="row", sgap=26, sflex="none", sls=11, blw=56, bvw=64, bfs=13, bh=10, caps=12.5, fl=44, fb=22, fs=11.5), "grid-1x1.html")
page(dict(W=1920, H=1080, pad="44px 70px", kick=14, h1=54, h1w=1800, dek=20, dekw=1300, gap=56, gm=22, flow="row", gw=1180, gflex="0 0 1180px",
          cw=290, rh=50, hs=15, hb=19, bs=18, ts=16, ns=16, th=58, big=32, nts=17, r=11.5,
          sflow="column", sgap=30, sflex="1", sls=13, blw=70, bvw=86, bfs=16, bh=14, caps=15, fl=70, fb=26, fs=13.5), "grid-16x9.html")
print("ok", tot, wo, HUNG)
