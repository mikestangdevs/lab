#!/bin/bash
# Real capture of xqc-proof firing inside a real Claude Code session. Nothing is rendered: x11grab of a real terminal.
# Needs: Xvfb, xfce4-terminal (font set via $XDG_CONFIG_HOME/xfce4/terminal/terminalrc), tmux, xdotool, ffmpeg,
# and an ssh target with Claude Code logged in plus ~/xqc-demo/run.sh that does:
#   export XQC_THRESHOLD_USD=0.01 XQC_TTY=1 TZ=UTC
#   exec claude --settings <settings with this script as statusLine + Stop hook> --model opus --permission-mode default
# and a tmux.conf with: set -g status off / set -g focus-events on
set -e
: "${SSH_TARGET:?set SSH_TARGET=user@host}"
export DISPLAY=:99 XDG_CONFIG_HOME=${XDG_CONFIG_HOME:-/tmp/xqc-cfg}
OUT=${1:-raw.mp4}; PROMPT=${2:-"write a python fizzbuzz one-liner"}
pgrep -f "Xvfb :99" >/dev/null || { Xvfb :99 -screen 0 1280x800x24 -nolisten tcp & sleep 1; }
ssh "$SSH_TARGET" 'tmux kill-session -t demo 2>/dev/null; rm -rf ~/xqc-demo/.state'
xfce4-terminal --disable-server --geometry=80x25+0+0 -e "ssh -t $SSH_TARGET 'tmux -f ~/xqc-demo/tmux.conf new-session -s demo ~/xqc-demo/run.sh'" &
sleep 2; W=$(xdotool search --onlyvisible --class xfce4-terminal | head -1)
xdotool windowsize "$W" 1280 800; xdotool windowmove "$W" 0 0; xdotool windowfocus "$W"; sleep 8
ffmpeg -loglevel error -y -f x11grab -draw_mouse 0 -framerate 60 -video_size 1280x800 -i :99 -c:v libx264 -preset ultrafast -crf 10 -pix_fmt yuv420p "$OUT" &
FF=$!; sleep 2
xdotool type --delay 90 "$PROMPT"; sleep 0.6; xdotool key Return; sleep 24
kill -INT $FF; wait $FF || true
ssh "$SSH_TARGET" 'tmux kill-session -t demo 2>/dev/null'; pkill -f "xfce4-terminal --disable-server" || true
