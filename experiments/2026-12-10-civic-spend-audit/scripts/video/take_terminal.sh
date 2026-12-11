#!/bin/bash
# real take 1: xfce4-terminal in Xvfb -> ssh -> tmux -> real claude code running /civic-spend-audit. x11grab only, no rendering.
export DISPLAY=:99 XDG_CONFIG_HOME=$PWD/cfg
S=${SPARK_SSH:?set SPARK_SSH=user@host of the machine running claude code}
OUT=${1:-$PWD/raw_term.mp4}
CMD='/civic-spend-audit austin-pcard.csv --name "City of Austin P-Card" --source-url https://data.austintexas.gov/d/qtgj-aaqy'
ssh -o BatchMode=yes $S 'tmux kill-session -t csa 2>/dev/null; cd /tmp/civic-demo && rm -f civic-audit* && ls'
(pgrep -f "Xvfb :99" >/dev/null) || { Xvfb :99 -screen 0 1920x1000x24 -ac +extension GLX +render -noreset >/tmp/xvfb99.log 2>&1 & sleep 1; }
xfce4-terminal --disable-server --geometry=140x40+0+0 -e "ssh -t -o BatchMode=yes $S 'tmux -f /tmp/csa.conf new-session -s csa -c /tmp/civic-demo \"TZ=UTC claude\"'" >/tmp/xt.log 2>&1 &
sleep 3
W=$(xdotool search --onlyvisible --class xfce4-terminal | head -1)
xsetroot -solid "#0b0f17"; xdotool windowsize $W 1856 1000; xdotool windowmove $W 32 0; xdotool windowfocus $W
for i in $(seq 1 30); do sleep 1; ssh -o BatchMode=yes $S 'tmux capture-pane -t csa -p' 2>/dev/null | grep -q "auto mode" && break; done
sleep 1.5
ffmpeg -loglevel error -y -f x11grab -draw_mouse 0 -framerate 30 -video_size 1920x1000 -i :99 -c:v libx264 -preset ultrafast -crf 12 -pix_fmt yuv420p "$OUT" &
FF=$!
sleep 1.5
xdotool type --delay 18 "$CMD"
sleep 0.8
xdotool key Return
# wait for claude to finish: pane shows the final line and no 'esc to interrupt'
sleep 8
for i in $(seq 1 120); do
  sleep 1
  P=$(ssh -o BatchMode=yes $S 'tmux capture-pane -t csa -p' 2>/dev/null)
  echo "$P" | grep -q "esc to interrupt" || { echo "$P" | grep -q "anomaly" && break; }
done
echo "done after ~$((i+8))s" >&2
sleep 3
kill -INT $FF; wait $FF
ssh -o BatchMode=yes $S 'tmux capture-pane -t csa -p -S -3000' > "${OUT%.mp4}.pane.txt"
ssh -o BatchMode=yes $S 'tmux kill-session -t csa 2>/dev/null'
pkill -f "xfce4-terminal --disable-server"
