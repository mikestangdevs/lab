#!/bin/bash
# Pinned versions + hardware -> data/env.txt (no secrets: versions, ids and hardware only)
E=$(cd "$(dirname "$0")/.." && pwd); mkdir -p $E/data; O=$E/data/env.txt
{
echo "recorded: $(date '+%Y-%m-%d %H:%M:%S %Z')"
echo "host: $(hostname) | $(uname -srm)"
echo "cpu: $(lscpu | awk -F: '/Model name/{gsub(/^ +/,"",$2);print $2; exit}') x $(nproc --all) cores"
echo "mem: $(free -g | awk '/Mem:/{print $2" GB"}')"
echo "gpu: not used (grader + renders are CPU / software GL only)"
echo "image lab-cad:2026-12-07: $(docker image inspect lab-cad:2026-12-07 -f '{{.Id}}')"
echo "openscad (in image): $(docker run --rm --network none lab-cad:2026-12-07 openscad --version 2>&1 | tail -1)"
echo "claude code: $(~/.local/share/claude/versions/2.1.330 --version 2>/dev/null) ; sonnet model id: $(cat $E/configs/sonnet-model-id.txt)"
echo "opencode: $(~/.opencode/bin/opencode --version 2>/dev/null) ; models snapshot sha256: $(sha256sum $E/configs/models-snapshot-2026-12-07.json | cut -c1-16)"
echo "deepseek: labgw/DeepSeek-V4.1-Flash-1017 via gateway (self-hosted)"
echo "grader python: $(~/lab/cadwork/venv/bin/python -c 'import sys,trimesh,manifold3d,shapely,numpy,pyrender,OpenGL;print(sys.version.split()[0],"trimesh",trimesh.__version__,"manifold3d 3.x" ,"shapely",shapely.__version__,"numpy",numpy.__version__,"pyrender",pyrender.__version__,"pyopengl",OpenGL.__version__)')"
echo "runner seed: none (no randomness; fixed rotation order, see run_cad.py --order)"
} > $O
cat $O
