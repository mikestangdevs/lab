"""Cut list for demo.mp4 (1920x1080). Input 0 = the real Act 1 terminal take (1280x800 x11grab),
input 1 = the real 1080p Chrome re-shoot (1920x1000 x11grab). Only trims and labelled speed-ups,
plus an 80px caption bar stacked ABOVE the footage (it never covers the browser)."""
import os, subprocess
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
CAP = os.path.abspath("cap")
CAPTIONS = {1: "/repo-to-artifact wrong-nebula/sculta", 2: "Headless Rust CLI → live 3D studio (real sculta.wasm)",
            3: 'Click "Make your own" → remix into parametric enclosure', 4: "Drag sliders live → Download real .STL"}
os.makedirs(CAP, exist_ok=True)
for k, v in CAPTIONS.items():
    open(f"{CAP}/{k}.txt", "w").write(v)
TERM = "crop=1276:784:0:0,scale=-2:950:flags=lanczos,pad=1920:1000:(ow-iw)/2:25:color=0x0a1014"
# (input, start, end, speed, beat, speed label)
segs = [(0, 4.4, 6.4, 1, 1, None), (0, 6.4, 228.0, 148, 1, "sped up 148x"), (0, 228.6, 230.2, 1, 1, None),
        (1, 61.0, 68.8, 1.6, 2, "sped up 1.6x"),
        (1, 69.2, 72.9, 1, 3, None), (1, 93.2, 95.1, 1, 3, None), (1, 95.1, 97.9, 1, 3, None), (1, 97.9, 99.1, 1, 3, None),
        (1, 112.4, 126.4, 2.8, 4, "sped up 2.8x"), (1, 126.9, 131.2, 1, 4, None)]
parts = []
for i, (inp, a, b, sp, beat, lab) in enumerate(segs):
    f = f"[{inp}:v]trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{sp},"
    f += (TERM + "," if inp == 0 else "") + "fps=30,pad=1920:1080:0:80:color=0x0b0f17"
    f += ",drawbox=x=28:y=14:w=52:h=52:color=0xd97757:t=fill"
    f += f",drawtext=fontfile={F}:text='{beat}':fontsize=36:fontcolor=white:x=28+(52-tw)/2:y=14+(52-th)/2"
    f += f",drawtext=fontfile={F}:textfile={CAP}/{beat}.txt:fontsize=38:fontcolor=white:x=100:y=(80-th)/2"
    if lab:
        f += f",drawtext=fontfile={F}:text='{lab}':fontsize=26:fontcolor=0xffb547:x=w-tw-30:y=(80-th)/2"
    parts.append(f + f"[v{i}]")
n = len(segs)
fc = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,format=yuv420p[out]"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "../build2/raw.mp4", "-i", "raw.mp4", "-filter_complex", fc,
                "-map", "[out]", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-r", "30", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "demo.mp4"], check=True)
