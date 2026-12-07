"""Typographic poster. Numbers asserted against data/results.json and data/cost_subq.json.
usage: python3 mkposter.py results.json cost_subq.json out_dir"""
import json, sys
R = json.load(open(sys.argv[1])); C = json.load(open(sys.argv[2])); OUT = sys.argv[3]
S = R["summary"]
tq, ts = S["subq"]["median_out_tokens"], S["sonnet"]["median_out_tokens"]
assert (tq, ts) == (22354, 1973) and f"{tq/ts:.2f}" == "11.33"
assert (S["subq"]["passes"], S["sonnet"]["passes"], S["subq"]["n"], S["sonnet"]["n"]) == (13, 12, 30, 30)
best = C["subq"]["lower_cache_free"]["ratio_sonnet_over_subq_per_fix"]; worst = C["subq"]["upper_cache_at_input_price"]["ratio_sonnet_over_subq_per_fix"]
assert f"{best:.4f}" == "3.5436" and f"{worst:.4f}" == "0.6484" and worst < 1
TEAL, RUST = "#19b39b", "#e0603c"
def page(L, fn):
    css = f"""body{{margin:0}}*{{box-sizing:border-box}}
#f{{width:{L['W']}px;height:{L['H']}px;background:#0d0d0c;color:#f3efe6;padding:{L['pad']};display:flex;flex-direction:column;justify-content:space-between;font-family:'IBM Plex Sans',sans-serif}}
.lab{{font:500 {L['lab']}px 'IBM Plex Mono';letter-spacing:.08em;text-transform:uppercase;color:#9b968b;margin-bottom:{L['labm']}px}}
.lab b{{color:#f3efe6;font-weight:600}}
.big{{white-space:nowrap;font:400 {L['big']}px/0.92 'Archivo Black',sans-serif;letter-spacing:-.035em}}
.rule{{height:2px;background:#2c2b28;margin:{L['rm']}px 0}}
.res{{font:400 {L['res']}px/1.1 'Archivo Black',sans-serif;letter-spacing:-.015em}}
.res .t{{color:{TEAL}}}.res .r{{color:{RUST}}}.res .g{{color:#9b968b}}
.fix{{font:500 {L['fix']}px/1.35 'IBM Plex Mono';color:#d8d3c8;margin-top:{L['fixm']}px}}.fix span{{color:#9b968b}}
.foot{{font:400 {L['foot']}px 'IBM Plex Mono';color:#7d786e;border-top:1px solid #2c2b28;padding-top:14px}}"""
    body = f"""<div id="f"><div>
<div class="lab">their claim · SubQ launch post</div><div class="big" style="color:{TEAL}">20x cheaper{L['br']}per token</div>
<div class="rule"></div>
<div class="lab">our runs · median output tokens per run, <b>{int(tq):,}</b> vs <b>{int(ts):,}</b></div><div class="big" style="color:{RUST}">11x more{L['br']}tokens</div>
</div><div>
<div class="res"><span class="t">SubQ Savant {S['subq']['passes']}/30</span> <span class="g">·</span> <span class="r">Sonnet 5.5 {S['sonnet']['passes']}/30</span> <span class="g">·</span> tied</div>
<div class="fix">per fix: {best:.1f}x cheaper at best, maybe pricier <span>(cache-read price unpublished)</span></div>
</div><div class="foot">10 real bugs × 3 tries · maintainers’ hidden tests · github.com/mikestangdevs/lab</div></div>"""
    open(f"{OUT}/{fn}", "w").write(f"<!doctype html><html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>")
page(dict(W=1080, H=1080, pad="64px 64px 44px", lab=19, labm=14, big=124, br="<br>", rm=40, res=37, fix=20, fixm=16, foot=16), "poster-1x1.html")
page(dict(W=1920, H=1080, pad="70px 110px 46px", lab=19, labm=12, big=138, br=" ", rm=40, res=62, fix=29, fixm=16, foot=17), "poster-16x9.html")
print("ok", round(tq/ts, 4), round(best, 4), round(worst, 4))
