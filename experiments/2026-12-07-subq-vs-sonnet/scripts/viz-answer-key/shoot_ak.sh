#!/bin/bash
# shoot_ak.sh COLS ROWS FONTSIZE FOLD OUT.png TITLE: run pane_ak.sh in a real xterm under Xvfb, capture it, add a title bar.
C=$1; R=$2; FS=$3; W=$4; OUT=$5; TITLE=$6; D=:$((90 + RANDOM % 9)); T=$(mktemp -d); H=$(cd "$(dirname "$0")" && pwd)
Xvfb $D -screen 0 2600x1600x24 >/dev/null 2>&1 & XP=$!; sleep 1
DISPLAY=$D xterm -geometry ${C}x${R}+0+0 -fa 'JetBrains Mono' -fs $FS -bg '#0f1115' -fg '#d7dae0' +sb -b 16 -bw 0 \
  -xrm 'XTerm*cursorColor: #0f1115' -e bash "$H/pane_ak.sh" $W & TP=$!
sleep 4; WID=$(DISPLAY=$D xdotool search --class xterm | head -1); DISPLAY=$D import -window "$WID" $T/t.png
kill $TP $XP 2>/dev/null; wait 2>/dev/null
WW=$(identify -format %w $T/t.png)
convert -size ${WW}x30 xc:'#1c1f26' -fill '#ff5f57' -draw 'circle 18,15 23,15' -fill '#febc2e' -draw 'circle 36,15 41,15' -fill '#28c840' -draw 'circle 54,15 59,15' \
  -font 'JetBrains-Mono' -pointsize 15 -fill '#9aa0aa' -gravity center -annotate +0+0 "$TITLE" $T/bar.png
convert $T/bar.png $T/t.png -append -depth 8 "$OUT"; identify "$OUT"; rm -rf $T
