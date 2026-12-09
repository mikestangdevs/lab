"""Side-by-side images from the graded renders. Usage: sidebyside.py SUB (counted run subdir, e.g. counted)
shots/side-by-side.png: original on top, then Ember r1-r3 and Opus r1-r3 rows. shots/median.png: original | Ember median | Opus median
(median run by full-res pixel diff). Labels carry the measured numbers from data/grades/SUB/*.json, nothing else."""
import json, sys, pathlib, statistics
from PIL import Image, ImageDraw, ImageFont
EXP = pathlib.Path(__file__).resolve().parent.parent
SUB = sys.argv[1]
R2 = len(sys.argv) > 2 and sys.argv[2] == "r2"   # round 2: Ember = r2-k-ember from counted-r2, Opus = round-1 runs; writes *-r2.png
FONT = "/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"
BG, FG, DIM, EMB, OPU = (13, 17, 23), (230, 237, 243), (139, 148, 158), (255, 166, 87), (163, 113, 247)
def font(sz, w="Bold"):
    f = ImageFont.truetype(FONT, sz)
    try: f.set_variation_by_name(w)
    except Exception: pass
    return f
NAMES = {"ember": ("muse ember 1.1 (free) · opencode", EMB), "opus": ("opus 5.5 · claude code", OPU)}
g = {p.stem: json.loads(p.read_text()) for p in (EXP / "data/grades" / SUB).glob("*.json")}
SHOTDIR = {k: SUB for k in g}
if R2:
    for p in (EXP / "data/grades/counted-r2").glob("*.json"): g[p.stem] = json.loads(p.read_text()); SHOTDIR[p.stem] = "counted-r2"
def rid_of(arm, k): return f"r2-{k}-ember" if (R2 and arm == "ember") else f"r{k}-{arm}"
def shot(rid):
    if g.get(rid, {}).get("pixel_diff_pct") is not None: return Image.open(EXP / "shots" / SHOTDIR[rid] / f"{rid}.png").convert("RGB")
    img = Image.new("RGB", (1440, 900), (22, 27, 34)); dd = ImageDraw.Draw(img)
    dd.text((720, 400), "no index.html", font=font(120), fill=(248, 81, 73), anchor="mm")
    dd.text((720, 540), "hit the 32k-token output cap mid-write", font=font(60, "Regular"), fill=DIM, anchor="mm")
    return img
def label(r): return f"{r['pixel_diff_pct']:.1f}% pixels off · {r['features']}/{r['n_features']} features work" if r.get("pixel_diff_pct") is not None else "no page · 0/12"
def tile(img, w, border):
    h = round(w * 900 / 1440); t = img.resize((w, h), Image.LANCZOS)
    c = Image.new("RGB", (w + 6, h + 6), border); c.paste(t, (3, 3)); return c

# grid: row title above each row, no left column
TW, GAP, M = 620, 28, 40
th = round(TW * 900 / 1440) + 6
W = 2 * M + 3 * (TW + 6) + 2 * GAP
RH = 56 + th + 56
H = 150 + RH * 3 + 20
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
d.text((M, 36), "one screenshot of github → rebuild it" + ("  ·  round 2" if R2 else ""), font=font(54), fill=FG)
d.text((M, 102), ("ember's output cap raised 32k → 270k, opus unchanged · same prompt · 3 runs each · pixel diff vs original + 12 feature checks" if R2 else "same prompt · 3 runs each · rendered in headless chromium 1440x900 · pixel diff vs original + 12 automated feature checks"), font=font(24, "Regular"), fill=DIM)
y = 150
x0 = M + TW + 6 + GAP
d.text((x0, y + 8), "original", font=font(32), fill=FG)
d.text((x0 + 150, y + 16), "github.com/torvalds/linux", font=font(22, "Regular"), fill=DIM)
im.paste(tile(Image.open(EXP / "target.png").convert("RGB"), TW, (80, 80, 80)), (x0, y + 56))
y += RH
for arm in ("ember", "opus"):
    name, col = NAMES[arm]
    nm, sub = name.split(" · ")
    d.text((M, y + 8), nm, font=font(32), fill=col)
    d.text((M + d.textlength(nm, font=font(32)) + 18, y + 16), sub, font=font(22, "Regular"), fill=DIM)
    for k in range(3):
        rid = rid_of(arm, k + 1); x = M + k * (TW + 6 + GAP); r = g.get(rid, {})
        im.paste(tile(shot(rid), TW, col), (x, y + 56))
        d.text((x, y + 56 + th + 12), f"run {k+1}  ·  {label(r)}", font=font(24, "Medium"), fill=FG)
    y += RH
im.save(EXP / ("shots/side-by-side-r2.png" if R2 else "shots/side-by-side.png"), optimize=True)

# median
def med(arm):
    rs = sorted((g[rid_of(arm, k)]["pixel_diff_pct"] if g[rid_of(arm, k)].get("pixel_diff_pct") is not None else 1e9, rid_of(arm, k)) for k in (1, 2, 3))
    return rs[1][1]
TW2 = 900; th2 = round(TW2 * 900 / 1440) + 6
W2 = 3 * (TW2 + 6) + 2 * GAP + 80; H2 = 150 + th2 + 110
m = Image.new("RGB", (W2, H2), BG); d = ImageDraw.Draw(m)
d.text((40, 40), "one screenshot of github → rebuild it (median run of 3)", font=font(54), fill=FG)
items = [("original", Image.open(EXP / "target.png").convert("RGB"), (80, 80, 80), "github.com/torvalds/linux", FG)]
for arm in ("ember", "opus"):
    rid = med(arm); name, col = NAMES[arm]
    items.append((name.split(" · ")[0], shot(rid), col, f"{rid.split('-')[0]} · {label(g[rid])}", col))
for i, (t, img, bc, sub, tc) in enumerate(items):
    x = 40 + i * (TW2 + 6 + GAP)
    m.paste(tile(img, TW2, bc), (x, 140))
    d.text((x, 140 + th2 + 14), t, font=font(32), fill=tc)
    d.text((x, 140 + th2 + 56), sub, font=font(24, "Regular"), fill=DIM)
m.save(EXP / ("shots/median-r2.png" if R2 else "shots/median.png"), optimize=True)
print("ok", {a: med(a) for a in ("ember", "opus")})
