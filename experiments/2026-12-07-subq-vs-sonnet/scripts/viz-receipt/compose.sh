#!/bin/bash
# compose.sh OUT_DIR : capture both panes (rep 1) in real xterms and place them side by side with a title bar each.
set -e; H=$(cd "$(dirname "$0")" && pwd); O=$1; T=$(mktemp -d)
"$H/shoot_pane.sh" subq 102 48 10.75 $T/subq.png >/dev/null
"$H/shoot_pane.sh" sonnet 102 48 10.75 $T/sonnet.png >/dev/null
bar() { convert -size 952x28 xc:'#1c1f26' -fill '#ff5f57' -draw 'circle 18,14 23,14' -fill '#febc2e' -draw 'circle 36,14 41,14' -fill '#28c840' -draw 'circle 54,14 59,14' \
  -font 'JetBrains-Mono' -pointsize 14 -fill '#9aa0aa' -gravity center -annotate +0+0 "$1" $T/$2-bar.png; }
fc-list | grep -q "JetBrainsMono" || true
bar "opencode · subq-savant-1.4-free · django #37474 rep 1" subq
bar "claude code · claude-sonnet-5-5 · django #37474 rep 1" sonnet
for a in subq sonnet; do
  convert $T/$a.png -background '#0f1115' -gravity northwest -extent 952x1052 $T/$a-x.png
  convert $T/$a-bar.png $T/$a-x.png -append $T/$a-pane.png
done
convert -size 1920x1080 xc:'#050506' $T/subq-pane.png -geometry +0+0 -composite $T/sonnet-pane.png -geometry +968+0 -composite -depth 8 "$O/subq-vs-sonnet-receipt-16x9.png"
identify "$O/subq-vs-sonnet-receipt-16x9.png"; rm -rf $T
