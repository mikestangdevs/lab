#!/bin/bash
# real take 2: real Chrome (app window, 1920x1000 px at 1.5x scale) on the report claude generated; real clicks/scrolls via xdotool.
export DISPLAY=:99
REPORT=${1:-$PWD/report_claude.html}; OUT=${2:-$PWD/raw_chrome.mp4}
pkill -f "user-data-dir=/tmp/csa-chrome"; sleep 1
(google-chrome --user-data-dir=/tmp/csa-chrome --no-first-run --no-sandbox --disable-gpu --force-device-scale-factor=1.5 --window-position=0,0 --window-size=1280,667 --app=file://$REPORT >/tmp/chrome99.log 2>&1 &)
sleep 4
glide() { python3 - "$@" <<'PY'
import subprocess,sys,time
x1,y1=map(int,sys.argv[1:3]); out=subprocess.check_output(["xdotool","getmouselocation"]).decode().split()
x0,y0=int(out[0][2:]),int(out[1][2:]); n=22
for i in range(1,n+1):
    t=i/n; t=t*t*(3-2*t)
    subprocess.run(["xdotool","mousemove",str(int(x0+(x1-x0)*t)),str(int(y0+(y1-y0)*t))]); time.sleep(0.02)
PY
}
xdotool mousemove 1100 520
ffmpeg -loglevel error -y -f x11grab -draw_mouse 1 -framerate 30 -video_size 1920x1000 -i :99 -c:v libx264 -preset ultrafast -crf 12 -pix_fmt yuv420p "$OUT" &
FF=$!
sleep 1.4
glide 178 195; sleep 0.3; xdotool click 1; sleep 2.6
for i in 1 2 3 4; do xdotool click 5; sleep 0.18; done; sleep 2.4
glide 154 270; sleep 0.3; xdotool click 1; sleep 2.8
glide 150 328; sleep 0.3; xdotool click 1; sleep 2.2
for i in 1 2 3 4; do xdotool click 5; sleep 0.18; done; sleep 2.0
kill -INT $FF; wait $FF
pkill -f "user-data-dir=/tmp/csa-chrome"
