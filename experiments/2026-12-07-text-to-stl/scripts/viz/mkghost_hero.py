from PIL import Image, ImageDraw, ImageFont
import numpy as np
H = "/workspace/x-growth/lab/2026-12-07-text-to-stl/ghost/hero/"
B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG = (14, 15, 18)
def crop(f, pad=30):
    im = Image.open(H + f).convert("RGB"); a = np.asarray(im).astype(int)
    m = np.abs(a - a[5, 5]).sum(-1) > 30; ys, xs = np.where(m)
    return im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, im.width), min(ys.max() + pad, im.height)))
panels = [("watch_d.png", "sonnet 5.5 · apple watch case"), ("tomb_d.png", "sonnet 5.5 · RIP tombstone stand (side cut)"),
          ("brick_d.png", "sonnet 5.5 · 90s brick case")]
W, Hh = 1920, 1080; TOP = 250; BOT = 110
im = Image.new("RGB", (W, Hh), BG); d = ImageDraw.Draw(im)
d.text((80, 52), "23 printable STLs.  1 fits.", font=ImageFont.truetype(B, 84), fill=(242, 242, 244))
d.text((84, 160), "grey = what the AI designed      red = the real device, placed where the grader tested",
       font=ImageFont.truetype(R, 34), fill=(150, 154, 162))
pw = (W - 160) // 3; ph = Hh - TOP - BOT
for i, (f, lab) in enumerate(panels):
    c = crop(f)
    if "tomb" in f: c = c.crop((0, int(c.height * 0.42), c.width, c.height))
    s = min(pw * 0.92 / c.width, ph / c.height); c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    x = 80 + i * pw + (pw - c.width) // 2; y = TOP + (ph - c.height) // 2
    im.paste(c, (x, y))
    fo = ImageFont.truetype(R, 30); tw = d.textlength(lab, font=fo)
    d.text((80 + i * pw + (pw - tw) / 2, Hh - 78), lab, font=fo, fill=(170, 174, 182))
im.save("/workspace/x-growth/lab/2026-12-07-text-to-stl/text-to-stl-ghost.png")
