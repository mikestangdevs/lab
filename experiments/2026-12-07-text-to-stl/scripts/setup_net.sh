#!/bin/bash
# Sonnet/SubQ reuse the subq-vs-sonnet allowlist proxies (labsv-egress-cc: Anthropic hosts; labsv-egress-oc: opencode.ai).
# DeepSeek gets its own: internal net labcad-gw-int, proxy labcad-egress-gw = TCP :8000 -> gateway only, no CONNECT allowed.
set -e
S=$(cd "$(dirname "$0")" && pwd)
docker ps --format '{{.Names}}' | grep -qx labsv-egress-cc
docker ps --format '{{.Names}}' | grep -qx labsv-egress-oc
docker network inspect labcad-gw-int >/dev/null 2>&1 || docker network create --internal labcad-gw-int
mkdir -p ~/lab/cadwork/egress-gw
if ! docker inspect labcad-egress-gw >/dev/null 2>&1; then
  docker run -d --name labcad-egress-gw --restart unless-stopped --user $(id -u):$(id -g) \
    -v $S/egress_gw.py:/egress.py:ro -v ~/lab/cadwork/egress-gw:/log lab-v2-base:2026-12-07 python -u /egress.py
  docker network connect labcad-gw-int labcad-egress-gw
fi
docker ps --filter name=egress --format '{{.Names}} {{.Status}}'
