#!/bin/bash
# render scatter-{1x1,16x9}.html to PNG with headless Chrome: shoot.sh [out_dir]
D=$(cd "$(dirname "$0")" && pwd); O=${1:-$D}
google-chrome --headless=new --no-sandbox --hide-scrollbars --force-device-scale-factor=1 --window-size=1080,1080 --screenshot="$O/subq-vs-sonnet-scatter-1x1.png" "file://$D/scatter-1x1.html" 2>/dev/null
google-chrome --headless=new --no-sandbox --hide-scrollbars --force-device-scale-factor=1 --window-size=1920,1080 --screenshot="$O/subq-vs-sonnet-scatter-16x9.png" "file://$D/scatter-16x9.html" 2>/dev/null
ls -la "$O"/subq-vs-sonnet-scatter-*.png
