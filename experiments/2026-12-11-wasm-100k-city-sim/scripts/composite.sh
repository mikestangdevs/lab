#!/bin/bash
# Stack an 80px caption bar above the 1920x1000 raw capture -> 1920x1080. Captions timed from raw.json marks.
set -e
D=/workspace/x-growth/lab/wasm-100k-city-sim
F=/workspace/x-growth/lab/wasm-100k-city-sim/tools/Inter.ttf
read B2 B3 B4 END < <(python3 -c "import json;d=json.load(open('$D/raw.json'));o=d['frames'][0]['ts']-d['t0s'];m={x['n']:x['t']-o for x in d['marks']};print(m['beat2'],m['beat3'],m['beat4'],m['end'])")
T=/workspace/x-growth/lab/wasm-100k-city-sim/tools/cap
cap() { echo "drawtext=fontfile=$F:textfile=$T/$1.txt:expansion=none:fontcolor=white:fontsize=38:x=48:y=(80-th)/2:enable='between(t,$2,$3)'"; }
VF="pad=1920:1080:0:80:color=0x090d16,$(cap 1 0 $B2),$(cap 2 $B2 $B3),$(cap 3 $B3 $B4),$(cap 4 $B4 99)"
ffmpeg -y -loglevel error -i $D/raw.mp4 -vf "$VF" -c:v libx264 -preset medium -crf 16 -pix_fmt yuv420p $D/demo_hq.mp4
ffmpeg -y -loglevel error -i $D/raw.mp4 -vf "$VF" -c:v libx264 -preset slow -b:v 3300k -pass 1 -passlogfile /tmp/wc2p -an -f mp4 /dev/null && ffmpeg -y -loglevel error -i $D/raw.mp4 -vf "$VF" -c:v libx264 -preset slow -b:v 3300k -maxrate 4500k -bufsize 9000k -pass 2 -passlogfile /tmp/wc2p -pix_fmt yuv420p -movflags +faststart $D/demo.mp4
ffmpeg -y -loglevel error -i $D/demo_hq.mp4 -vf "select='between(t,7,10)+between(t,15.5,22)+between(t,27,29.5)',setpts=N/FRAME_RATE/TB,fps=10,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=48:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle" $D/demo.gif
python3 - <<PY
import json,subprocess
d=json.load(open('$D/raw.json'));o=d['frames'][0]['ts']-d['t0s'];m={x['n']:x['t']-o for x in d['marks']}
ts=[m['beat1']+3, m['beat2']+4.5, m['allred']+1.2, m['greenwave']+1.8, m['end']-1]
for i,t in enumerate(ts,1): subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',str(t),'-i','$D/demo.mp4','-frames:v','1','$D/verify_%02d.png'%i],check=True)
subprocess.run(['ffmpeg','-y','-loglevel','error','-ss',str(m['beat2']+5),'-i','$D/demo_hq.mp4','-frames:v','1','$D/hero.png'],check=True)
PY
ls -la $D/demo_hq.mp4 $D/demo.mp4 $D/demo.gif $D/hero.png $D/verify_*.png
ffprobe -v error -show_entries stream=width,height,r_frame_rate:format=duration -of compact $D/demo.mp4
