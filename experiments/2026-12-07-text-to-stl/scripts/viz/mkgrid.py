"""Dark results grid: rows = arms, columns = specs. Each tile = the best-scoring run of that cell (FIT first, then the run
that got furthest through the gates, then the lowest rep), rendered from the grader's own re-export (software GL).
Badge = FIT / NO FIT + the failing gate in plain words, plus that cell's FIT count out of 3. Right column = FIT x/15.
usage: mkgrid.py out_dir"""
import html, json, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import analyze
from specs import ORDER
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
ARMS = [("sonnet", "Sonnet 5.5", "Claude Code"), ("subq", "SubQ Savant 1.4", "OpenCode · free"),
        ("deepseek", "DeepSeek V4.1 Flash", "OpenCode")]
SPEC_TITLE = {"watch-phone": ("Watch → flip phone", "Apple Watch S12 46mm"), "duo-tombstone": ("RIP tombstone stand", "iPhone Duo, closed"),
              "brick-case": ("90s brick case", "iPhone 18 Pro"), "duck-charger": ("Duck charger stand", "MagSafe puck"),
              "duo-gameboy": ("Game-console grips", "iPhone Duo, open")}
DEVICE = {"watch-phone": "watch", "duo-tombstone": "phone", "brick-case": "phone", "duck-charger": "puck", "duo-gameboy": "phone"}

def reason(r):
    if r["FIT"]: return "fits"
    g, t = r["fail_gate"], (r["fail_text"] or "")
    d = DEVICE[r["spec"]]
    return {"G1": "doesn't compile", "G2": "not one solid", "G3": "too big to print",
            "G4": f"{d} doesn't fit" if "not held" not in t else f"{d} not held",
            "G5": "too loose"}.get(g, t or g)

rows = analyze.load()
cells = {}
for r in rows:
    k = (r["arm"], r["spec"])
    key = (analyze.furthest({"FIT": r["FIT"], "fail_gate": r["fail_gate"]}), -r["rep"])
    if k not in cells or key > cells[k][0]: cells[k] = (key, r)
tiles = {}
for (a, s), (_, r) in cells.items():
    stl = pathlib.Path(r["dir"]) / "out/regrade.stl"; png = OUT / f"tile_{a}_{s}.png"
    if stl.exists() and not png.exists():
        subprocess.run([str(HERE.parent / "render.sh"), str(stl), str(png), "640"], capture_output=True)
    tiles[(a, s)] = (png if png.exists() else None, r, sum(x["FIT"] for x in rows if x["arm"] == a and x["spec"] == s),
                     sum(1 for x in rows if x["arm"] == a and x["spec"] == s))
tot = {a: (sum(x["FIT"] for x in rows if x["arm"] == a), sum(1 for x in rows if x["arm"] == a)) for a, *_ in ARMS}

css = """*{box-sizing:border-box;margin:0}body{background:#0a0b0d;color:#e8e9ed;font-family:Inter,'DejaVu Sans',sans-serif;
width:1920px;height:1080px;padding:52px 60px}h1{font-size:40px;font-weight:700;letter-spacing:-.5px}
.sub{color:#8a8f98;font-size:20px;margin-top:8px}.g{display:grid;grid-template-columns:200px repeat(5,1fr) 150px;gap:14px;margin-top:30px}
.ch{font-size:17px;font-weight:600;padding:0 4px}.ch span{display:block;color:#6b7079;font-weight:400;font-size:14px;margin-top:3px}
.rl{display:flex;flex-direction:column;justify-content:center;font-size:21px;font-weight:650}.rl span{color:#6b7079;font-size:15px;font-weight:400;margin-top:4px}
.t{position:relative;height:262px;border-radius:14px;background:#121317;border:1px solid #1e2026;overflow:hidden}
.t img{width:100%;height:100%;object-fit:cover}.b{position:absolute;left:10px;top:10px;padding:5px 10px;border-radius:7px;font-size:14px;font-weight:700;letter-spacing:.4px}
.fit{background:#123b2a;color:#4ade80;border:1px solid #1f6b47}.no{background:#3a1418;color:#ff7a7a;border:1px solid #6b2027}
.why{position:absolute;left:10px;bottom:10px;right:10px;font-size:15px;color:#c9ccd3;background:rgba(10,11,13,.72);padding:6px 9px;border-radius:7px}
.why b{color:#8a8f98;font-weight:500;float:right}.tot{display:flex;flex-direction:column;justify-content:center;align-items:center}
.tot .n{font-size:46px;font-weight:750}.tot .l{color:#6b7079;font-size:15px;margin-top:2px}.none{display:flex;align-items:center;justify-content:center;color:#555;height:100%}"""
h = [f"<html><head><meta charset=utf-8><style>{css}</style></head><body>",
     "<h1>Does the 3D-printable accessory actually fit the device?</h1>",
     "<div class=sub>One plain sentence per accessory, 3 tries each, checked against Apple's dimensional drawings. Tile = best of 3.</div>",
     "<div class=g><div></div>"]
for s in ORDER:
    t, d = SPEC_TITLE[s]; h.append(f"<div class=ch>{html.escape(t)}<span>{html.escape(d)}</span></div>")
h.append("<div class=ch style='text-align:center'>FIT</div>")
for a, name, harness in ARMS:
    h.append(f"<div class=rl>{html.escape(name)}<span>{html.escape(harness)}</span></div>")
    for s in ORDER:
        if (a, s) not in tiles:
            h.append("<div class=t><div class=none>not run</div></div>"); continue
        png, r, k, n = tiles[(a, s)]
        img = f"<img src='{png.name}'>" if png else "<div class=none>no STL</div>"
        badge = "<div class='b fit'>FIT</div>" if r["FIT"] else "<div class='b no'>NO FIT</div>"
        h.append(f"<div class=t>{img}{badge}<div class=why>{html.escape(reason(r))}<b>{k}/{n} fit</b></div></div>")
    k, n = tot[a]
    h.append(f"<div class=tot><div class=n>{k}/{n}</div><div class=l>fit</div></div>")
h.append("</div></body></html>")
(OUT / "grid.html").write_text("\n".join(h))
subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=1", "--window-size=1920,1080", f"--screenshot={OUT / 'text-to-stl-grid.png'}",
                f"file://{OUT / 'grid.html'}"], capture_output=True)
print(OUT / "text-to-stl-grid.png", tot)
