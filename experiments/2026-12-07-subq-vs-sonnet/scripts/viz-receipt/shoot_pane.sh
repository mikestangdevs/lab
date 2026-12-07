#!/bin/bash
# shoot_pane.sh ARM COLS ROWS FONTSIZE OUT.png : run pane.sh in a real xterm under Xvfb and capture the xterm window.
ARM=$1; C=$2; R=$3; FS=$4; OUT=$5; D=:$((90 + RANDOM % 9))
Xvfb $D -screen 0 2400x1400x24 >/dev/null 2>&1 & XP=$!; sleep 1
DISPLAY=$D xterm -geometry ${C}x${R}+0+0 -fa 'JetBrains Mono' -fs $FS -bg '#0f1115' -fg '#d7dae0' -bc +sb -b 14 -bw 0 \
  -xrm 'XTerm*cursorColor: #0f1115' -xrm 'XTerm*color2: #4ec9a0' -T "$ARM" -e bash "$(dirname "$0")/pane.sh" $ARM & TP=$!
sleep 4
WID=$(DISPLAY=$D xdotool search --class xterm | head -1)
DISPLAY=$D import -window "$WID" "$OUT"
kill $TP $XP 2>/dev/null; wait 2>/dev/null
identify "$OUT"
