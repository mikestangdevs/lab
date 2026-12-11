#!/bin/bash
# gameplay capture: real third-person play, scripted inputs (--gameplay-rec), Movie Maker 1500f @ 60
export DISPLAY=:77
E=$HOME/lab/godot-mcp-orbital-mech; G=$E/bin/Godot_v4.8-stable_linux.arm64
N=${1:-1500}; OUT=${2:-gameplay}; RES=${3:-1920x1080}
cd $E/project && mkdir -p $E/rec && rm -f $E/rec/$OUT.avi
( time timeout 900 $G --path . --rendering-driver vulkan --resolution $RES --write-movie $E/rec/$OUT.avi --fixed-fps 60 --quit-after $N -- --gameplay-rec ) > $E/rec/$OUT.log 2>&1
echo "rc=$?" >> $E/rec/$OUT.log
