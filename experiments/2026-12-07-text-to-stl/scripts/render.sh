#!/bin/bash
# software GL only: OSMesa from libosmesa6 25.1.7 (extracted, no sudo) under ~/lab/cadwork/gfx-root
export LD_LIBRARY_PATH=$HOME/lab/cadwork/gfx-root/usr/lib/aarch64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
export PYOPENGL_PLATFORM=osmesa CUDA_VISIBLE_DEVICES=
exec $HOME/lab/cadwork/venv/bin/python "$(dirname "$0")/render.py" "$@"
