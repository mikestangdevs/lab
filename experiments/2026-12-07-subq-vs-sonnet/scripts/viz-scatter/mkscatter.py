"""results.json -> 'speed vs fixes' scatter (HTML+SVG), styled after a launch-chart look.
x = median wall time per run (log), y = % of runs fixed with Wilson 95% CI. Every number computed from results.json.
usage: python3 mkscatter.py results.json out_dir"""
import json, sys, math, statistics as st
R = json.load(open(sys.argv[1])); OUT = sys.argv[2]
runs, S = R["runs"], R["summary"]
def mmss(s): s = round(s); return f"{s//60}:{s%60:02d}"
P = {}
for a in ("subq", "sonnet"):
    rr = [x for x in runs if x["arm"] == a]
    P[a] = dict(med=st.median(x["wall_s"] for x in rr), k=sum(x["passed"] for x in rr), n=len(rr),
                lo=S[a]["ci"][0], hi=S[a]["ci"][1],
                bugs=[(st.median(x["wall_s"] for x in rr if x["task"] == t), sum(x["passed"] for x in rr if x["task"] == t) / 3)
                      for t in dict.fromkeys(x["task"] for x in rr)])
ratio = P["subq"]["med"] / P["sonnet"]["med"]
assert f"{ratio:.1f}" == "21.3" and P["subq"]["k"] == 13 and P["sonnet"]["k"] == 12
XMIN, XMAX = 5.0, 1800.0
ZONE_X, ZONE_Y = 120.0, 0.5   # quadrant split: under 2 min and over 50% fixed
ORANGE, GRAY, GREEN = "#e4572e", "#8d8a83", "#3f9b5a"
NAMES = {"subq": ("SubQ Savant 1.4", "OpenCode", ORANGE), "sonnet": ("Sonnet 5.5", "Claude Code", GRAY)}

def plot(L):
    W, H, l, r, t, b = L["W"], L["H"], L["l"], L["r"], L["t"], L["b"]
    pw, ph = W - l - r, H - t - b
    X = lambda s: l + pw * (math.log(s) - math.log(XMIN)) / (math.log(XMAX) - math.log(XMIN))
    Y = lambda p: t + ph * (1 - p)
    o = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">',
         '<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto">'
         f'<path d="M0,1 L9,5 L0,9" fill="none" stroke="{GREEN}" stroke-width="1.6"/></marker></defs>']
    o.append(f'<rect x="{X(XMIN):.1f}" y="{Y(1):.1f}" width="{X(ZONE_X)-X(XMIN):.1f}" height="{Y(ZONE_Y)-Y(1):.1f}" fill="#d5e8d4" opacity=".75"/>')
    o.append(f'<text x="{X(XMIN)+12:.1f}" y="{Y(1)+24:.1f}" class="zl">MOST ATTRACTIVE: UNDER 2 MIN, OVER 50% FIXED</text>')
    for p in (0, .2, .4, .6, .8, 1):
        o.append(f'<line x1="{l}" x2="{l+pw}" y1="{Y(p):.1f}" y2="{Y(p):.1f}" stroke="#d3d1cb" stroke-width="1"/>')
        o.append(f'<text x="{l-12}" y="{Y(p)+5:.1f}" class="ax" text-anchor="end">{int(p*100)}%</text>')
    for s, lab in ((5, "5s"), (10, "10s"), (30, "30s"), (60, "1m"), (120, "2m"), (300, "5m"), (600, "10m"), (1800, "30m")):
        o.append(f'<line x1="{X(s):.1f}" x2="{X(s):.1f}" y1="{t}" y2="{t+ph}" stroke="#d3d1cb" stroke-width="1"/>')
        o.append(f'<text x="{X(s):.1f}" y="{t+ph+26}" class="ax" text-anchor="middle">{lab}</text>')
    o.append(f'<text x="{l+pw/2:.1f}" y="{H-14}" class="at" text-anchor="middle">Median wall time per run (log scale, faster ←)</text>')
    o.append(f'<text transform="translate({L["yt"]},{t+ph/2:.1f}) rotate(-90)" class="at" text-anchor="middle">% of 30 runs fixed</text>')
    # faint per-bug medians
    if L.get("bugs"):
        for a in ("sonnet", "subq"):
            for m, f in P[a]["bugs"]:
                o.append(f'<circle cx="{X(m):.1f}" cy="{Y(f):.1f}" r="4" fill="{NAMES[a][2]}" opacity=".28"/>')
    # connector
    sx, sy, qx, qy = X(P["sonnet"]["med"]), Y(P["sonnet"]["k"]/30), X(P["subq"]["med"]), Y(P["subq"]["k"]/30)
    o.append(f'<line x1="{sx+16:.1f}" y1="{sy-1.2:.1f}" x2="{qx-17:.1f}" y2="{qy+1.2:.1f}" stroke="{GREEN}" stroke-width="2.2" stroke-dasharray="2 6" stroke-linecap="round" marker-end="url(#ah)"/>')
    mx, my = (sx + qx) / 2, (sy + qy) / 2
    o.append(f'<text x="{mx:.1f}" y="{my-16:.1f}" class="gap" text-anchor="middle">21.3× slower median</text>')
    o.append(f'<text x="{mx:.1f}" y="{my+30:.1f}" class="gap2" text-anchor="middle">{mmss(P["sonnet"]["med"])} → {mmss(P["subq"]["med"])}</text>')
    for a, anchor, dx in (("sonnet", "start", 22), ("subq", "end", -22)):
        p = P[a]; name, harness, col = NAMES[a]; cx, cy = X(p["med"]), Y(p["k"] / p["n"])
        o.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{Y(p["hi"]):.1f}" y2="{Y(p["lo"]):.1f}" stroke="{col}" stroke-width="2.2"/>')
        for v in (p["hi"], p["lo"]):
            o.append(f'<line x1="{cx-8:.1f}" x2="{cx+8:.1f}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{col}" stroke-width="2.2"/>')
        o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="11" fill="{col}" stroke="#e6e5e0" stroke-width="3"/>')
        ly = Y(p["hi"]) - 40
        o.append(f'<text x="{cx:.1f}" y="{ly:.1f}" class="pn" text-anchor="middle" fill="{"#1b1b1b"}">{name}</text>')
        o.append(f'<text x="{cx:.1f}" y="{ly+22:.1f}" class="ps" text-anchor="middle">{harness} · {p["k"]}/{p["n"]} = {round(100*p["k"]/p["n"])}% · median {mmss(p["med"])}</text>')
    o.append("</svg>")
    return "\n".join(o)

LEG = (f'<span><i style="display:inline-block;width:12px;height:12px;background:#d5e8d4;border:1px solid #b9d6b7"></i>Most attractive quadrant</span>'
       f'<span><i style="display:inline-block;width:26px;border-top:2.5px dotted {GREEN};vertical-align:middle"></i>Gap between medians</span>'
       f'<span><i class="dot" style="background:{ORANGE}"></i>Savant</span><span><i class="dot" style="background:{GRAY}"></i>Sonnet</span>'
       f'<span><i style="display:inline-block;width:2px;height:13px;background:#6d6a64"></i>95% Wilson CI</span>')

def page(L, fn):
    css = f"""body{{margin:0}}
#f{{width:{L['PW']}px;height:{L['PH']}px;position:relative;overflow:hidden;background-color:#efedea;
background-image:linear-gradient(#e2dfda 1px,transparent 1px),linear-gradient(90deg,#e2dfda 1px,transparent 1px);background-size:{L['tile']}px {L['tile']}px;background-position:-1px -1px}}
.card{{position:absolute;left:{L['cx']}px;top:{L['cy']}px;width:{L['cw']}px;height:{L['ch']}px;box-sizing:border-box;padding:{L['pad']};background:#e6e5e0;border-radius:14px;
box-shadow:0 1px 2px rgba(40,35,25,.08),0 18px 50px rgba(40,35,25,.14);font-family:Inter,sans-serif;color:#1b1b1b}}
.eb{{font:500 {L['eb']}px 'IBM Plex Mono',monospace;letter-spacing:.12em;color:{GREEN}}}
h1{{font:650 {L['h1']}px Inter,sans-serif;letter-spacing:-.025em;line-height:1.08;margin:10px 0 10px}}
.sub{{font:400 {L['sub']}px 'IBM Plex Mono',monospace;color:#7b7872;letter-spacing:.02em}}
.leg{{display:flex;gap:22px;flex-wrap:wrap;align-items:center;font:400 {L['leg']}px Inter;color:#55524c;margin-top:14px}}
.leg span{{display:flex;align-items:center;gap:7px}}.dot{{display:inline-block;width:11px;height:11px;border-radius:50%}}
.ax{{font:400 15px 'IBM Plex Mono';fill:#8a877f}}.at{{font:500 {L['at']}px Inter;fill:#9a978f}}
.zl{{font:500 12.5px 'IBM Plex Mono';fill:#4f8c5e;letter-spacing:.06em}}
.pn{{font:700 {L['pn']}px Inter}}.ps{{font:400 14px 'IBM Plex Mono';fill:#6d6a64}}
.gap{{font:700 {L['gap']}px Inter;fill:{GREEN}}}.gap2{{font:500 14px 'IBM Plex Mono';fill:#4f8c5e}}
.foot{{position:absolute;left:{L['fl']}px;right:{L['fl']}px;bottom:{L['fb']}px;font:400 13px 'IBM Plex Mono';color:#8a877f;display:flex;justify-content:space-between}}"""
    sub = "MEDIAN WALL TIME PER RUN VS. % OF 30 RUNS FIXED · 10 FRESH BUGS × 3 RUNS · MAINTAINERS' HIDDEN TESTS · MODEL + HARNESS"
    body = f"""<div id="f"><div class="card"><div class="eb">SPEED VS. FIXES</div>
<h1>Sold as 5x faster than Sonnet.{L['br']}It was 21.3x slower.</h1><div class="sub">{sub}</div><div class="leg">{LEG}</div>
<div style="margin-top:{L['pm']}px">{plot(L)}</div>
<div class="foot"><span>lab · 10 fresh real bugs × 3 runs · github.com/mikestangdevs/lab</span><span>Django · SymPy · pandas · pylint · 2026-12-07</span></div></div></div>"""
    open(f"{OUT}/{fn}", "w").write(f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>")

page(dict(PW=1080, PH=1080, tile=36, cx=36, cy=36, cw=1008, ch=1008, pad="38px 40px", eb=14, h1=44, sub=12, leg=14, at=17, pn=19, gap=19, br="<br>",
          pm=10, W=928, H=718, l=70, r=14, t=24, b=62, yt=16, fl=40, fb=26, bugs=False), "scatter-1x1.html")
page(dict(PW=1920, PH=1080, tile=40, cx=120, cy=40, cw=1680, ch=1000, pad="40px 56px", eb=15, h1=50, sub=13, leg=15, at=18, pn=21, gap=21, br=" ",
          pm=8, W=1568, H=765, l=76, r=18, t=24, b=64, yt=18, fl=56, fb=26, bugs=False), "scatter-16x9.html")
print({a: (round(p["med"], 1), p["k"], round(p["lo"], 3), round(p["hi"], 3)) for a, p in P.items()}, round(ratio, 2))
