#!/usr/bin/env python3
"""claude code wrapped: render a stats JSON into a 1080x1350 card (HTML -> headless Chrome PNG)."""
import datetime as dt, html, json, os, shutil, subprocess, sys, tempfile

W, H = 1080, 1350


def fmt_big(n):
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if n >= div:
            v = n / div
            return (f"{v:.1f}" if v < 100 else f"{v:.0f}") + suf
    return str(int(n))


def fmt_hour(h):
    return "12am" if h == 0 else "12pm" if h == 12 else f"{h % 12}{'am' if h < 12 else 'pm'}"


def fmt_range(s):
    r = s["range"]
    if not r["first_event"]:
        return s["label"]
    a = dt.datetime.fromisoformat(r["first_event"]); b = dt.datetime.fromisoformat(r["last_event"])
    f = lambda d: d.strftime("%b ") + str(d.day)
    return f"{s['label']} · {f(a)} – {f(b)}, {b.year}".lower()


def pretty_model(m):
    return m.replace("claude-", "").replace("-", " ").replace(" 5 5", " 5.5").replace(" 4 5", " 4.5")


def redact_bar(hours, hmax):
    # width proportional to hours (like the tool bars), min 6% so tiny projects still show
    return f'<span class="redact" style="width:{max(6, hours / hmax * 92):.0f}%"></span>'


def build_html(s, demo=False, redact=False):
    e = html.escape
    tools = s["top_tools"][:5]
    tmax = max([c for _, c in tools] or [1])
    tool_rows = "".join(
        f'<div class="row"><span class="nm">{e(n)}</span><span class="bar"><i style="width:{max(4, c / tmax * 100):.0f}%"></i></span><span class="ct">{fmt_big(c)}</span></div>'
        for n, c in tools)
    hmax = max([h for _, h in s["top_projects"][:5]] or [1]) or 1
    proj_rows = "".join(
        f'<div class="prow"><span class="rk">{i}</span><span class="pn">{redact_bar(h, hmax) if redact else e(p)}</span><span class="ph">{"&lt;1" if h < 1 else f"{h:,.0f}"}h</span></div>'
        for i, (p, h) in enumerate(s["top_projects"][:5], 1))
    hist = s["hour_histogram"]; hmax = max(hist) or 1
    bh = s["busiest_hour"]
    bars = "".join(
        f'<i class="{"hot" if h == bh else ""}" style="height:{max(3, v / hmax * 100):.0f}%"></i>' for h, v in enumerate(hist))
    meme = s["meme"]
    top_word = meme["by_word"][0] if meme["by_word"] else None
    if top_word:
        meme_html = (f'<div class="memebig">{meme["total"]:,}</div><div class="memetxt">times you told it '
                     + ", ".join(f'<b>"{e(w)}"</b>' for w, _ in meme["by_word"][:3])
                     + (" & friends" if len(meme["by_word"]) > 3 else "") + '</div>')
    else:
        meme_html = '<div class="memebig">0</div><div class="memetxt">times you told it <b>"no"</b>. saint behavior.</div>'
    models = s.get("models") or []
    mtot = sum(c for _, c in models) or 1
    model_line = " · ".join(f"{e(pretty_model(m))} {c / mtot * 100:.0f}%" for m, c in models[:3] if c / mtot >= 0.01)
    tk = s["tokens"]
    demo_badge = '<div class="demo">DEMO · SYNTHETIC DATA</div>' if demo else ""
    ls = s["longest_session"]
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{W}px;height:{H}px;overflow:hidden}}
body{{font-family:'Inter',sans-serif;color:#f5efe9;background:#0b0710;position:relative}}
.bg{{position:absolute;inset:0;background:
 radial-gradient(900px 700px at 105% -10%,rgba(217,119,87,.55),transparent 60%),
 radial-gradient(800px 700px at -15% 45%,rgba(168,85,247,.38),transparent 60%),
 radial-gradient(700px 600px at 90% 115%,rgba(236,72,153,.35),transparent 60%),
 linear-gradient(160deg,#170b1f 0%,#0b0710 55%,#120814 100%)}}
.grain{{position:absolute;inset:0;opacity:.06;background-image:url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='%23ffffff'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/svg%3E")}}
.wrap{{position:absolute;inset:0;padding:64px 72px 56px;display:flex;flex-direction:column}}
.top{{display:flex;justify-content:space-between;align-items:center}}
.wm{{font-family:'Geist Mono',monospace;font-size:24px;letter-spacing:.5px;color:#f5efe9}}
.wm b{{color:#e8875f;font-weight:700}}
.rng{{font-family:'Geist Mono',monospace;font-size:19px;color:rgba(245,239,233,.6)}}
.demo{{position:absolute;top:22px;left:50%;transform:translateX(-50%);font:700 16px 'Geist Mono',monospace;letter-spacing:3px;color:#0b0710;background:#fde047;padding:6px 14px;border-radius:6px}}
.hero{{margin-top:52px}}
.kick{{font-size:30px;font-weight:600;color:rgba(245,239,233,.75)}}
.big{{font-size:200px;font-weight:900;line-height:.9;letter-spacing:-8px;margin-top:10px;
 background:linear-gradient(95deg,#ffb38a 0%,#e8875f 35%,#ec4899 75%,#c084fc 100%);-webkit-background-clip:text;color:transparent}}
.big small{{font-size:72px;letter-spacing:-2px;margin-left:12px}}
.sub{{font-size:28px;color:rgba(245,239,233,.75);margin-top:14px}}
.sub b{{color:#fff}}
.tiles{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:40px}}
.tile{{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:22px;padding:22px 24px}}
.tv{{font-size:56px;font-weight:800;letter-spacing:-2px;line-height:1}}
.tl{{font-size:19px;color:rgba(245,239,233,.6);margin-top:8px;text-transform:lowercase}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:40px;margin-top:40px}}
h3{{font:600 17px 'Geist Mono',monospace;letter-spacing:2.5px;color:#e8875f;text-transform:uppercase;margin-bottom:16px}}
.row{{display:grid;grid-template-columns:150px 1fr 76px;align-items:center;gap:12px;height:40px}}
.nm{{font-size:23px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.bar{{height:12px;background:rgba(255,255,255,.08);border-radius:6px;overflow:hidden}}
.bar i{{display:block;height:100%;border-radius:6px;background:linear-gradient(90deg,#e8875f,#ec4899)}}
.ct{{font:500 20px 'Geist Mono',monospace;text-align:right;color:rgba(245,239,233,.8)}}
.prow{{display:grid;grid-template-columns:34px 1fr auto;align-items:center;height:40px;gap:10px}}
.rk{{font:700 20px 'Geist Mono',monospace;color:rgba(245,239,233,.4)}}
.pn{{font-size:23px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.redact{{display:inline-block;height:22px;vertical-align:middle;border-radius:4px;background:repeating-linear-gradient(135deg,#f5efe9 0 10px,#d9cfc6 10px 20px);opacity:.85}}
.ph{{font:500 20px 'Geist Mono',monospace;color:rgba(245,239,233,.8)}}
.clock{{margin-top:38px;display:grid;grid-template-columns:1fr 330px;gap:30px;align-items:end}}
.hist{{display:flex;align-items:flex-end;gap:5px;height:96px}}
.hist i{{flex:1;background:rgba(255,255,255,.16);border-radius:4px 4px 1px 1px}}
.hist i.hot{{background:linear-gradient(180deg,#ffb38a,#ec4899)}}
.hl{{display:flex;justify-content:space-between;font:500 15px 'Geist Mono',monospace;color:rgba(245,239,233,.45);margin-top:8px}}
.peak .tv{{font-size:50px}}
.meme{{margin-top:auto;display:flex;align-items:center;gap:28px;background:linear-gradient(95deg,rgba(236,72,153,.22),rgba(168,85,247,.14));border:1px solid rgba(236,72,153,.35);border-radius:26px;padding:24px 32px}}
.memebig{{font-size:96px;font-weight:900;letter-spacing:-4px;line-height:1;color:#ff8fc7}}
.memetxt{{font-size:28px;line-height:1.3;color:rgba(245,239,233,.85)}}
.memetxt b{{color:#fff}}
.foot{{display:flex;justify-content:space-between;margin-top:22px;font:500 17px 'Geist Mono',monospace;color:rgba(245,239,233,.5)}}
</style></head><body><div class="bg"></div><div class="grain"></div>{demo_badge}
<div class="wrap">
 <div class="top"><div class="wm">claude code <b>wrapped</b></div><div class="rng">{e(fmt_range(s))}</div></div>
 <div class="hero"><div class="kick">you spent</div>
  <div class="big">{s['active_hours']:,.0f}<small>hours</small></div>
  <div class="sub">in claude code · <b>{s['longest_streak_days']}-day</b> streak · longest session <b>{ls['hours']:g}h</b></div></div>
 <div class="tiles">
  <div class="tile"><div class="tv">{s['sessions']:,}</div><div class="tl">sessions</div></div>
  <div class="tile"><div class="tv">{fmt_big(tk['total'])}</div><div class="tl">tokens burned</div></div>
  <div class="tile"><div class="tv">{fmt_big(s['tool_calls'])}</div><div class="tl">tool calls</div></div>
 </div>
 <div class="cols"><div><h3>top tools</h3>{tool_rows}</div><div><h3>top projects{" (redacted)" if redact else ""}</h3>{proj_rows}</div></div>
 <div class="clock"><div><h3>when you code</h3><div class="hist">{bars}</div><div class="hl"><span>12am</span><span>6am</span><span>12pm</span><span>6pm</span><span>11pm</span></div></div>
  <div class="tile peak"><div class="tv">{e(s['busiest_weekday'] or '-')}s</div><div class="tl">peak hour: {fmt_hour(bh) if bh is not None else '-'}</div></div></div>
 <div class="meme" style="margin-top:36px">{meme_html}</div>
 <div class="foot"><span>{model_line}</span><span>{fmt_big(tk['output'])} output tokens</span></div>
</div></body></html>"""


def chrome():
    for c in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        if shutil.which(c):
            return shutil.which(c)
    sys.exit("need google-chrome or chromium on PATH to render the PNG")


def render(stats, png, demo=False, html_out=None, redact=False):
    page = build_html(stats, demo, redact)
    with tempfile.TemporaryDirectory() as td:
        hp = os.path.join(td, "card.html")
        open(hp, "w").write(page)
        if html_out:
            open(html_out, "w").write(page)
        subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        f"--window-size={W},{H}", "--force-device-scale-factor=1", "--virtual-time-budget=2000",
                        f"--screenshot={os.path.abspath(png)}", "file://" + hp],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return png


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("stats_json"); ap.add_argument("--png", default="card.png"); ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    render(json.load(open(a.stats_json)), a.png, a.demo)
    print(a.png)
