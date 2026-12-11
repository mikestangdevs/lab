"""cut list for demo.mp4 (1920x1080). input 0 = real terminal take (1920x1000 x11grab), input 1 = real Chrome take (1920x1000 x11grab).
only trims and one labelled speed-up; an 80px caption bar is stacked ABOVE the footage (never covers UI)."""
import os, subprocess, sys
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CAP = os.path.abspath("cap"); os.makedirs(CAP, exist_ok=True)
CAPTIONS = {1: "/civic-spend-audit on real City of Austin p-card data",
            2: "Threshold cliffs & split-purchase clusters",
            3: "Captive vendors, weekend & round-$ flags (anomaly \u2260 fraud)"}
for k, v in CAPTIONS.items():
    open(f"{CAP}/{k}.txt", "w").write(v)
# (input, start, end, speed, beat, label)
segs = [(0, 1.9, 4.9, 1, 1, None), (0, 4.9, 31.9, 9, 1, "sped up 9x"), (0, 31.9, 35.3, 1, 1, None),
        (1, 1.0, 7.0, 1, 2, None),
        (1, 7.6, 14.6, 1, 3, None)]
parts = []
for i, (inp, a, b, sp, beat, lab) in enumerate(segs):
    f = f"[{inp}:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{sp},fps=30,pad=1920:1080:0:80:color=0x0b0f17"
    f += ",drawbox=x=28:y=14:w=52:h=52:color=0x6ea8ff:t=fill"
    f += f",drawtext=fontfile={F}:text='{beat}':fontsize=36:fontcolor=0x0b0f17:x=28+(52-tw)/2:y=14+(52-th)/2"
    f += f",drawtext=fontfile={F}:textfile={CAP}/{beat}.txt:fontsize=38:fontcolor=white:x=100:y=(80-th)/2"
    if lab:
        f += f",drawtext=fontfile={F}:text='{lab}':fontsize=28:fontcolor=0xffb547:x=w-tw-30:y=(80-th)/2"
    parts.append(f + f"[v{i}]")
n = len(segs)
fc = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,format=yuv420p[out]"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "raw_term.mp4", "-i", "raw_chrome.mp4", "-filter_complex", fc,
                "-map", "[out]", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-r", "30", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "demo.mp4"], check=True)
