#!/bin/bash
export PATH=$HOME/.local/bin:$PATH DISPLAY=:77
E=$HOME/lab/godot-mcp-orbital-mech; G=$E/bin/Godot_v4.8-stable_linux.arm64
cd $E/project
mkdir -p $E/rec; rm -f $E/rec/demo.avi $E/rec/demo.wav
$G --headless --import --path . > $E/rec/import.log 2>&1
( time timeout 600 $G --path . --rendering-driver vulkan --write-movie $E/rec/demo.avi --fixed-fps 60 --quit-after 1500 -- --demo ) > $E/rec/movie.log 2>&1
echo "movie rc=$?" >> $E/rec/movie.log
timeout 120 $G --path . --rendering-driver vulkan -- --bench > $E/rec/bench.log 2>&1
echo "bench rc=$?" >> $E/rec/bench.log
uptime >> $E/rec/bench.log
rm -rf $E/web && mkdir -p $E/web
timeout 300 $G --headless --path . --export-release "Web" $E/web/index.html > $E/rec/export.log 2>&1
echo "export rc=$?" >> $E/rec/export.log
ls -la $E/web >> $E/rec/export.log
cd $E/web && (setsid python3 -m http.server 8791 --bind 127.0.0.1 >/dev/null 2>&1 &) ; sleep 1
node $E/bin/webtest.cjs http://127.0.0.1:8791/index.html $E/rec/web.png 15000 > $E/rec/webtest.log 2>&1
pkill -f "http.server 8791"
echo CAPTURE_DONE >> $E/rec/movie.log
