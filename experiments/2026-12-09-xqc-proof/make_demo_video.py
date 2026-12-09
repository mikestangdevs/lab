#!/usr/bin/env python3
"""Render demo.mp4 from the REAL xqc-proof renderers (demo_canvas -> Pillow -> ffmpeg). Needs Pillow, numpy, ffmpeg."""
import importlib.util, os, subprocess, sys, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("xqc", os.path.join(HERE, "xqc-proof.py"))
xqc = importlib.util.module_from_spec(spec); spec.loader.exec_module(xqc)

W = H = 1080; FPS = 30; DUR = 15.0
COLS, ROWS = 62, 26
FS = 27; CW = 16.25; CH = 36
TITLE_H = 60; M = 22                      # outer margin
PAD_X = 12
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf"
fr, fb = ImageFont.truetype(FONT % "", FS), ImageFont.truetype(FONT % "-Bold", FS)
ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
BGW = (13, 17, 23)

def render(cv):
    img = Image.new("RGB", (W, H), (1, 4, 9))
    d = ImageDraw.Draw(img)
    base = cv.cells[0][0][2] or BGW
    d.rounded_rectangle((M, M, W - M, H - M), 22, fill=base, outline=(48, 54, 61), width=2)
    d.rounded_rectangle((M, M, W - M, M + TITLE_H), 22, fill=(22, 27, 34))
    d.rectangle((M, M + 30, W - M, M + TITLE_H), fill=(22, 27, 34))
    d.line((M, M + TITLE_H, W - M, M + TITLE_H), fill=(48, 54, 61), width=2)
    for i, c in enumerate(((255, 95, 86), (255, 189, 46), (39, 201, 63))):
        x = M + 34 + i * 40; d.ellipse((x - 11, M + 19, x + 11, M + 41), fill=c)
    title = "claude — xqc-proof"
    d.text((W / 2, M + TITLE_H / 2), title, font=ft, fill=(139, 148, 158), anchor="mm")
    ox, oy = M + PAD_X + (W - 2 * M - 2 * PAD_X - COLS * CW) / 2, M + TITLE_H + 14
    for r, row in enumerate(cv.cells):
        y = oy + r * CH
        for c, (ch, fg, bg, bold) in enumerate(row):
            x = ox + c * CW
            if bg and bg != base:
                d.rectangle((int(x), int(y), int(x + CW + 0.99), int(y + CH)), fill=bg)
            if ch == " ":
                continue
            if ch in "─│":
                cx, cy = x + CW / 2, y + CH / 2
                d.line((x, cy, x + CW + 1, cy) if ch == "─" else (cx, y, cx, y + CH + 1), fill=fg, width=2)
            elif ch in "█▓":
                col = fg if ch == "█" else tuple((a * 3 + (bg or base)[i]) // 4 for i, a in enumerate(fg))
                d.rectangle((int(x), int(y), int(x + CW + 0.99), int(y + CH)), fill=col)
            else:
                d.text((x, y + CH / 2), ch, font=fb if bold else fr, fill=fg, anchor="lm")
    return img

# ---------------------------------------------------------------- audio
SR = 44100
WAV = os.path.join(tempfile.gettempdir(), "xqc-proof-audio.wav")
def audio():
    n = int(SR * DUR); a = np.zeros(n); rng = np.random.default_rng(7)
    def add(t0, sig, g=1.0):
        i = int(t0 * SR); j = min(n, i + len(sig))
        if i < n: a[i:j] += g * sig[:j - i]
    def click(f, ms=14, noise=0.6):
        t = np.arange(int(SR * ms / 1000)) / SR
        return (np.sin(2 * np.pi * f * t) + noise * rng.standard_normal(len(t))) * np.exp(-t * 400)
    tt = 0.1                                            # calm typing
    while tt < 2.5:
        add(tt, click(rng.uniform(1500, 2400), 10), 0.5); tt += rng.uniform(0.05, 0.2)
    t = 2.5                                             # ticker accelerates, pitch climbs
    while t < 5.6:
        k = (t - 2.5) / 3.1
        add(t, click(700 + 2400 * k, 16, 0.3), 0.9); t += 0.16 - 0.135 * k
    add(5.6, np.sin(2 * np.pi * np.linspace(300, 1400, int(SR * .4)) * np.arange(int(SR * .4)) / SR) * 0.0, 0)
    ts = np.arange(int(SR * 0.4)) / SR                  # rising riser while red-lined
    add(5.6, np.sin(2 * np.pi * (300 * ts + 1100 * ts ** 2 / 0.8)) * np.linspace(0.05, 0.4, len(ts)), 1)
    # BOOM + klaxon 6.0 -> 12.5
    tb = np.arange(int(SR * 0.9)) / SR
    add(6.0, (np.sin(2 * np.pi * 55 * tb) + 0.5 * rng.standard_normal(len(tb)) * np.exp(-tb * 14)) * np.exp(-tb * 5), 0.9)
    tk = np.arange(int(SR * 6.5)) / SR
    f = 760 + 280 * np.sign(np.sin(2 * np.pi * 4 * tk)) * 0 + 300 * np.sin(2 * np.pi * 2 * tk)   # wailing siren
    ph = 2 * np.pi * np.cumsum(f) / SR
    horn = np.tanh(2.2 * (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)))
    pulse = 0.65 + 0.35 * (np.sin(2 * np.pi * 4 * tk) > 0)    # amplitude pulses with the strobe
    env = np.minimum(1, tk / 0.03) * np.minimum(1, (6.5 - tk) / 0.15)
    add(6.0, horn * pulse * env, 0.4)
    tc = np.arange(int(SR * 1.2)) / SR                  # end card: thud + soft ding
    add(12.5, np.sin(2 * np.pi * 70 * tc) * np.exp(-tc * 7), 0.6)
    add(12.62, np.sin(2 * np.pi * 1318 * tc) * np.exp(-tc * 4), 0.25)
    a = np.tanh(a * 1.1) * 0.8
    pcm = (a * 32767).astype("<i2")
    with wave.open(WAV, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

def main(out):
    audio()
    wav = WAV
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-movflags", "+faststart", "-c:a", "aac", "-b:a", "160k", "-shortest", "-t", str(DUR), out], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        p.stdin.write(render(xqc.demo_canvas(i / FPS, COLS, ROWS)).tobytes())
    p.stdin.close(); p.wait()

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--png":      # --png <t> <file>
        render(xqc.demo_canvas(float(sys.argv[2]), COLS, ROWS)).save(sys.argv[3])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "demo.mp4")
