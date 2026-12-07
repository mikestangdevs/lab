"""Side-by-side reply clip from two SHOWCASE casts (not counted): left = harness that fixed it, right = harness that
flailed. agg renders each cast (idle gaps capped at 1 s), ffmpeg speeds both up by the same factor so the longer pane
fits ~35 s, freezes the shorter pane on its last frame, puts the harness name + verdict above each pane, and stamps
the speed-up and a NOT COUNTED label. Output: MP4 + GIF.
Usage: python3 sidebyside.py LEFT.cast "LEFT TITLE" "LEFT VERDICT" RIGHT.cast "RIGHT TITLE" "RIGHT VERDICT" OUTBASE "TASK LINE" """
import json, math, pathlib, subprocess, sys, os
HOME = pathlib.Path.home()
AGG = str(HOME / "lab/tools/bin/agg")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
lc, lt, lv, rc, rt, rv, outbase, taskline = sys.argv[1:9]
out = pathlib.Path(outbase); w = out.parent
def gif(cast):
    g = pathlib.Path(cast).with_suffix(".sbs.gif")
    subprocess.run([AGG, "--speed", "1", "--idle-time-limit", "1", "--font-size", "13", "--theme", "monokai",
                    "--cols", "100", "--rows", "34", cast, str(g)], check=True, capture_output=True)
    return g
def dur_cast(cast):
    t, prev = 0.0, 0.0
    for l in pathlib.Path(cast).read_text().splitlines()[1:]:
        ts = json.loads(l)[0]; t += min(ts - prev, 1.0); prev = ts
    return t
gl, gr = gif(lc), gif(rc)
for g in (gl, gr):
    if g.parent != w: (w / g.name).write_bytes(g.read_bytes())
gl, gr = w / gl.name, w / gr.name
dl, dr = dur_cast(lc), dur_cast(rc)
F = max(4, math.ceil(max(dl, dr) / 35))
T = max(dl, dr) / F + 2.5
esc = lambda s: s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")
def pane(i, title, verdict, color):
    return (f"[{i}:v]setpts=PTS/{F},fps=20,scale=900:-2:flags=lanczos,tpad=stop_mode=clone:stop_duration={T},trim=duration={T},"
            f"pad=iw+20:ih+92:10:82:color=0x0b0b0c,"
            f"drawtext=fontfile={FONTB}:text='{esc(title)}':fontcolor=white:fontsize=30:x=14:y=16,"
            f"drawtext=fontfile={FONT}:text='{esc(verdict)}':fontcolor={color}:fontsize=21:x=14:y=54[p{i}]")
fc = (pane(0, lt, lv, "0x30d158") + ";" + pane(1, rt, rv, "0xff6b5e") + ";" +
      "[p0][p1]hstack=inputs=2,pad=iw:ih+60:0:0:color=0x0b0b0c,"
      f"drawtext=fontfile={FONTB}:text='{F}x speed':fontcolor=0x0b0b0c:box=1:boxcolor=0xf0cf7a:boxborderw=8:fontsize=24:x=w-tw-24:y=h-46,"
      f"drawtext=fontfile={FONT}:text='{esc(taskline)}':fontcolor=0xa1a1a6:fontsize=20:x=20:y=h-42,"
      f"drawtext=fontfile={FONT}:text='SHOWCASE runs · not counted':fontcolor=0x8e8e93:fontsize=18:x=(w-tw)/2:y=h-40[v]")
mp4 = out.with_suffix(".mp4"); g = out.with_suffix(".gif")
run = lambda args: subprocess.run(["docker", "run", "--rm", "--user", str(os.getuid()), "-v", f"{w}:/w", "-v", "/usr/share/fonts:/usr/share/fonts:ro",
                                   "-w", "/w", "mwader/static-ffmpeg:7.1", "-y", "-loglevel", "error"] + args, check=True)
run(["-i", gl.name, "-i", gr.name, "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4.name])
run(["-i", mp4.name, "-filter_complex", "fps=12,scale=1280:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer", g.name])
print(json.dumps({"mp4": str(mp4), "gif": str(g), "speed": F, "left_s": round(dl, 1), "right_s": round(dr, 1), "clip_s": round(T, 1)}))
