"""Side-by-side images from the graded renders. Usage: sidebyside.py SUB (counted run subdir, e.g. counted)
shots/side-by-side.png: original on top, then Ember r1-r3 and Opus r1-r3 rows. shots/median.png: original | Ember median | Opus median
(median run by full-res pixel diff). Labels carry the measured numbers from data/grades/SUB/*.json, nothing else."""
import json, sys, pathlib, statistics
from PIL import Image, ImageDraw, ImageFont
EXP = pathlib.Path(__file__).resolve().parent.parent
SUB = sys.argv[1]
FONT = "/usr/share/fonts/truetype/sand-box/google/Inter/Inter-VariableFont_opsz,wght.ttf"
BG, FG, DIM, EMB, OPU = (13, 17, 23), (230, 237, 243), (139, 148, 158), (255, 166, 87), (163, 113, 247)
def font(sz, w="Bold"):
    f = ImageFont.truetype(FONT, sz)
    try: f.set_variation_by_name(w)
    except Exception: pass
    return f
NAMES = {"ember": ("muse ember 1.1 (free) · opencode", EMB), "opus": ("opus 5.5 · claude code", OPU)}
g = {p.stem: json.loads(p.read_text()) for p in (EXP / "data/grades" / SUB).glob("*.json")}
def shot(rid): return Image.open(EXP / "shots" / SUB / f"{rid}.png").convert("RGB")
def label(r): return f"{r['pixel_diff_pct']:.1f}% px off · {r['features']}/{r['n_features']} features" if r.get("pixel_diff_pct") is not None else "no page"
def tile(img, w, border):
    h = round(w * 900 / 1440); t = img.resize((w, h), Image.LANCZOS)
    c = Image.new("RGB", (w + 6, h + 6), border); c.paste(t, (3, 3)); return c

# grid
TW, GAP, LW, TOP = 620, 28, 300, 150
th = round(TW * 900 / 1440) + 6
W = LW + 3 * (TW + 6) + 2 * GAP + 60
H = TOP + (th + 70) * 3 + 40
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
d.text((40, 40), "one screenshot of github → rebuild it", font=font(54), fill=FG)
d.text((40, 105), "same prompt · 3 runs each · rendered in headless chromium 1440x900 · pixel diff vs original + 12 automated feature checks", font=font(24, "Regular"), fill=DIM)
y = TOP + 20
x0 = LW + TW + 6 + GAP
im.paste(tile(Image.open(EXP / "target.png").convert("RGB"), TW, (80, 80, 80)), (x0, y))
d.text((40, y + th // 2 - 20), "original", font=font(34), fill=FG)
y += th + 70
for arm in ("ember", "opus"):
    name, col = NAMES[arm]
    d.text((40, y + th // 2 - 40), name.split(" · ")[0], font=font(30), fill=col)
    d.text((40, y + th // 2 + 2), name.split(" · ")[1], font=font(22, "Regular"), fill=DIM)
    for k in range(3):
        rid = f"r{k+1}-{arm}"; x = LW + k * (TW + 6 + GAP)
        r = g.get(rid, {})
        img = shot(rid) if r.get("pixel_diff_pct") is not None else Image.new("RGB", (1440, 900), (40, 40, 40))
        im.paste(tile(img, TW, col), (x, y))
        d.text((x, y + th + 10), f"run {k+1}  ·  {label(r)}", font=font(24, "Medium"), fill=FG)
    y += th + 70
im.save(EXP / "shots/side-by-side.png", optimize=True)

# median
def med(arm):
    rs = sorted((g[f"r{k}-{arm}"]["pixel_diff_pct"] if g[f"r{k}-{arm}"].get("pixel_diff_pct") is not None else 1e9, f"r{k}-{arm}") for k in (1, 2, 3))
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
m.save(EXP / "shots/median.png", optimize=True)
print("ok", {a: med(a) for a in ("ember", "opus")})
