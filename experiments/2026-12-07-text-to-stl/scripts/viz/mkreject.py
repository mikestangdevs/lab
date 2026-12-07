"""All 30 counted runs as a QC reject wall: every STL the agents wrote, rendered by the grader's software renderer,
stamped with the grader's verdict. Columns = Sonnet r1-3 | DeepSeek r1-3, rows = specs. Data: runs.csv only."""
import csv, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
D = Path(sys.argv[1]); OUT = Path(sys.argv[2])
rows = {(r["arm"], r["spec"], int(r["rep"])): r for r in csv.DictReader(open(D / "runs.csv"))}
assert len(rows) == 30
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
f = lambda p, s: ImageFont.truetype(p, s)
SPECS = [("watch-phone", "apple watch → flip phone", "watch"), ("duo-tombstone", "RIP SCREEN TIME stand", "phone"),
         ("brick-case", "90s brick phone case", "phone"), ("duck-charger", "duck magsafe stand", "charger"),
         ("duo-gameboy", "game-console grips", "phone")]
COLS = [("sonnet", 1), ("sonnet", 2), ("sonnet", 3), ("deepseek", 1), ("deepseek", 2), ("deepseek", 3)]
T, G, LW, TOP = 270, 10, 230, 200
W = LW + 6 * T + 5 * G + 40 + 30; H = TOP + 5 * T + 4 * G + 70
im = Image.new("RGB", (W, H), (14, 15, 18)); d = ImageDraw.Draw(im)
fits = sum(r["FIT"] == "True" for r in rows.values()); stls = sum("model.stl" in r["files"] for r in rows.values())
d.text((40, 34), f"{stls} printable STLs.  {fits} fits.", font=f(B, 56), fill=(240, 240, 242))
d.text((42, 108), "one sentence each, checked against apple's own dimensional drawings", font=f(R, 26), fill=(140, 144, 152))
x0 = LW + 40
for i, (lab, sub) in enumerate([("sonnet 5.5", "claude code"), ("deepseek v4.1 flash", "opencode")]):
    x = x0 + i * 3 * (T + G); d.text((x, 156), lab, font=f(B, 24), fill=(225, 226, 230))
    d.text((x + d.textlength(lab, font=f(B, 24)) + 12, 160), sub, font=f(R, 20), fill=(120, 124, 132))
def reason(r, dev):
    g, t = r["fail_gate"], r["fail_text"]
    if r["FIT"] == "True": return "fits"
    return {"G1": "no file", "G4": f"{dev} doesn't go in" if "go in" in t else "doesn't hold the " + dev,
            "G5": "too loose", "G6": {"cameras covered": "covers the cameras", "no cable exit": "no hole for the cable"}.get(t, t)}.get(g, t)
def stamp(text, color):
    fo = f(B, 27); w = int(d.textlength(text, font=fo)) + 24
    s = Image.new("RGBA", (w, 48), (0, 0, 0, 0)); sd = ImageDraw.Draw(s)
    sd.rounded_rectangle((2, 2, w - 3, 45), 7, outline=color + (235,), width=4)
    sd.text((12, 8), text, font=fo, fill=color + (235,))
    return s.rotate(9, expand=True, resample=Image.BICUBIC)
for ri, (spec, title, dev) in enumerate(SPECS):
    y = TOP + ri * (T + G)
    l1, l2 = {"watch-phone": ("apple watch", "→ flip phone"), "duo-tombstone": ("RIP SCREEN", "TIME stand"), "brick-case": ("90s brick", "phone case"), "duck-charger": ("duck magsafe", "stand"), "duo-gameboy": ("game-console", "grips")}[spec]
    d.text((40, y + T // 2 - 30), l1, font=f(B, 23), fill=(220, 221, 225))
    d.text((40, y + T // 2), l2, font=f(B, 23), fill=(220, 221, 225))
    for ci, (arm, rep) in enumerate(COLS):
        x = x0 + ci * (T + G) + (20 if ci >= 3 else 0)
        r = rows[(arm, spec, rep)]
        tile = Image.new("RGB", (T, T), (22, 23, 27))
        png = D / "tiles" / f"{arm}_{spec}_{rep}.png"
        if png.exists():
            tile = Image.open(png).convert("RGB").resize((T, T), Image.LANCZOS)
        im.paste(tile, (x, y))
        ok = r["FIT"] == "True"
        if not png.exists():
            d.text((x + 22, y + 100), "no STL", font=f(B, 26), fill=(110, 112, 120))
            d.text((x + 22, y + 138), "thought until opencode's", font=f(R, 16), fill=(110, 112, 120))
            d.text((x + 22, y + 160), "32k output cap, then quit", font=f(R, 16), fill=(110, 112, 120))
        else:
            s = stamp("FITS" if ok else "DOESN'T FIT", (74, 222, 128) if ok else (255, 82, 82))
            im.paste(s, (x + T - s.width - 6, y + 6), s)
            why = reason(r, dev)
            if not ok:
                fo = f(R, 17); tw = d.textlength(why, font=fo)
                d.rounded_rectangle((x + 8, y + T - 36, x + 18 + tw, y + T - 9), 6, fill=(10, 11, 13))
                d.text((x + 13, y + T - 33), why, font=fo, fill=(205, 207, 212))
d.text((40, H - 46), "all 30 runs shown (5 accessories x 3 tries x 2 agents). tiles are renders of the agents' own models.",
       font=f(R, 19), fill=(105, 108, 116))
im.save(OUT); print(OUT, im.size, stls, fits)
