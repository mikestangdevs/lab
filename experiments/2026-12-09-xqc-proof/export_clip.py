#!/usr/bin/env python3
"""raw 60fps x11grab capture -> 30fps clip. Only real captured frames are used: for each 30fps slot, take source frame 2i,
or 2i+1 if 2i was caught mid-repaint (tearing: red and dark samples in the same frame). Crops the 16px unpainted strip."""
import subprocess, sys, numpy as np
src, dst, start, dur = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
W, H, CH = 1280, 800, 784
dec = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(start), "-t", str(dur), "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{CH}", "-r", "30", "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", dst], stdin=subprocess.PIPE)
ys, xs = list(range(40, 730, 40)), [24, 1256]
WIN = (float(sys.argv[5]), float(sys.argv[6]))   # source-time window where the popup strobe runs
def torn(f):
    cls = {bool(f[y, x, 0] > 150 and f[y, x, 1] < 60) for y in ys for x in xs}
    return len(cls) > 1
def read():
    b = dec.stdout.read(W * H * 3)
    return np.frombuffer(b, np.uint8).reshape(H, W, 3) if len(b) == W * H * 3 else None
n = swapped = bad = 0
last = None
while True:
    a, b = read(), read()
    if a is None: break
    pick = a
    if WIN[0] <= start + n * 2 / 60 <= WIN[1] and torn(a):
        if b is not None and not torn(b): pick, swapped = b, swapped + 1
        else:
            bad += 1
            if last is not None: pick = last        # repeat the previous real frame
    last = pick
    enc.stdin.write(pick[:CH].tobytes()); n += 1
enc.stdin.close(); enc.wait()
print(f"{n} frames, {swapped} torn frames swapped for the next real frame, {bad} torn with no clean neighbour (previous real frame repeated)")
