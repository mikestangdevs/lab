"""render summary-card.png (1600x900) from report.json produced by audit_spend.py. numbers come only from the json."""
import json, subprocess, sys, html
rj, out = sys.argv[1], sys.argv[2]
r = json.load(open(rj))
s, sp, cp, ca, rd, cl = r["summary"], r["splits"]["summary"], r["captive"], r["calendar"], r["round"], r["cliffs"]
m = lambda x: f"${x:,.0f}"
c5 = [c for c in cl if c["threshold"] == 5000][0]
hol = ca["holidays"][0]
bu = r["bursts"][0]
bars = ""
for c in cl:
    ex = c["excess_vs_baseline"]
    hot = ex >= 1.5
    w = min(ex / 2.2, 1) * 100
    bars += f"""<div class="row"><div class="lab">{m(c['threshold'])}</div><div class="track"><div class="fill {'hot' if hot else ''}" style="width:{w:.0f}%"></div><div class="one"></div></div>
    <div class="val {'hotc' if hot else ''}">{c['below']} under · {c['above']} over</div></div>"""
html_doc = f"""<!doctype html><meta charset=utf-8><style>
*{{box-sizing:border-box;margin:0}}body{{width:1600px;height:900px;background:#0b0f17;color:#e6edf7;font-family:Inter,sans-serif;padding:44px 52px;position:relative}}
.top{{display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:18px}}
h1{{font-size:46px;font-weight:700;letter-spacing:-.5px}}.sub{{color:#8a97ad;font-size:23px;margin-top:8px}}
.pill{{border:1px solid #5a4415;background:#2a2110;color:#ffb547;padding:10px 18px;border-radius:999px;font-weight:700;font-size:22px;white-space:nowrap}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}
.p{{background:#111826;border:1px solid #1f2a3d;border-radius:16px;padding:24px 28px;height:318px}}
.k{{color:#8a97ad;font-size:19px;font-weight:600;letter-spacing:.8px;text-transform:uppercase;margin-bottom:12px}}
.big{{font-size:64px;font-weight:800;line-height:1.05;letter-spacing:-1px}}.hotc{{color:#ffb547}}.mut{{color:#8a97ad}}
.t{{font-size:24px;color:#c4cee0;margin-top:9px;line-height:1.35}}.t b{{color:#fff}}
.row{{display:flex;align-items:center;gap:14px;margin:13px 0;font-size:23px}}.lab{{width:96px;font-weight:700}}
.track{{position:relative;flex:1;height:22px;background:#0e1420;border-radius:11px}}.fill{{height:100%;border-radius:11px;background:#46608f}}.fill.hot{{background:#ffb547}}
.one{{position:absolute;left:{100/2.2:.1f}%;top:-5px;bottom:-5px;width:2px;background:#8a97ad}}.val{{width:250px;text-align:right;color:#c4cee0}}
.legend{{color:#8a97ad;font-size:19px;margin-top:6px}}
.foot{{position:absolute;left:52px;right:52px;bottom:20px;display:flex;justify-content:space-between;color:#8a97ad;font-size:20px;border-top:1px solid #1f2a3d;padding-top:14px}}
</style>
<div class="top"><div><h1>City of Austin p-card spending, audited</h1>
<div class="sub">City Purchasing Card Transactions · {s['purchases']:,} purchases ({s['line_items']:,} lines) · {s['dense_first']} → {s['dense_last']} · {m(s['gross_spend'])}</div></div>
<div class="pill">anomaly ≠ fraud</div></div>
<div class="grid">
<div class="p"><div class="k">1 · Threshold cliffs (just under vs just over each limit)</div>{bars}
<div class="legend">bar = bunching vs typical ( | = normal). $5,000: {c5['below']} under vs {c5['above']} over = {c5['ratio']:.1f}× (typical {c5['baseline_ratio']:.1f}×). other 3 limits: no cliff.</div></div>
<div class="p"><div class="k">2 · Split-purchase clusters</div><div class="big hotc">{sp['clusters']} <span class="mut" style="font-size:34px">clusters</span></div>
<div class="t">same buyer + same vendor within 7 days, every charge under a limit, total over it: <b>{m(sp['dollars'])}</b>. {sp['same_day']} of them are same-day ({m(sp['same_day_dollars'])}).</div>
<div class="t mut" style="font-size:21px">often ordinary: hotel room blocks, parts runs, multi-line invoices.</div></div>
<div class="p"><div class="k">3 · Captive vendors (≥$10k, ≥5 purchases)</div><div class="big hotc">{cp['n_single_actor']} <span class="mut" style="font-size:34px">of {cp['eligible_vendors']} vendors</span></div>
<div class="t">are paid by exactly <b>1 cardholder</b>. {cp['n_single_dept']} are paid by exactly <b>1 department</b>. the biggest single-cardholder vendor: <b>{m(cp['single_actor'][0]['spend'])}</b> over {cp['single_actor'][0]['n']} purchases.</div>
<div class="t mut" style="font-size:21px">usually a team's regular supplier. cardholders shown only as anonymous staffer #N.</div></div>
<div class="p"><div class="k">4 · Weekend, holiday, round-dollar, bursts</div>
<div class="t" style="margin-top:2px"><b class="hotc">{ca['weekend_n']:,}</b> weekend purchases ({ca['weekend_share_n']:.1%}), {m(ca['weekend_spend'])}</div>
<div class="t"><b class="hotc">{rd['round_n']}</b> of {rd['eligible']:,} purchases ≥$500 are exact multiples of $100 ({rd['round_share']:.1%}), {m(rd['round_spend'])}</div>
<div class="t">Columbus Day (federal holiday): <b>{hol['n']}</b> purchases, <b>{hol['vs_avg_weekday']}×</b> a normal weekday</div>
<div class="t">biggest burst: <b>{bu['vendor'].title()}</b> {m(bu['week_spend'])} in 7 days, <b class="hotc">{bu['ratio']}×</b> its average week</div></div>
</div>
<div class="foot"><div>Source: data.austintexas.gov (qtgj-aaqy) · Statistical anomalies in public data ≠ fraud</div><div>civic-spend-audit · names redacted</div></div>"""
open("/tmp/card.html", "w").write(html_doc)
subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--window-size=1600,900", f"--screenshot={out}", "file:///tmp/card.html"], check=True, capture_output=True)
