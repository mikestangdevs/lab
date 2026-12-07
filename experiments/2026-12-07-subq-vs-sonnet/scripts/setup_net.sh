#!/bin/bash
# Creates the two internal networks and the two allowlist proxies (idempotent). Logs: ~/lab/svwork/egress-{oc,cc}/egress.jsonl
set -e
S=$(cd "$(dirname "$0")" && pwd)
ANTH="api.anthropic.com,console.anthropic.com,platform.claude.com,claude.ai,mcp-proxy.anthropic.com"
for a in oc cc; do
  docker network inspect labsv-$a-int >/dev/null 2>&1 || docker network create --internal labsv-$a-int
  mkdir -p ~/lab/svwork/egress-$a
  if ! docker inspect labsv-egress-$a >/dev/null 2>&1; then
    allow=$([ $a = oc ] && echo opencode.ai || echo $ANTH)
    docker run -d --name labsv-egress-$a --restart unless-stopped --user $(id -u):$(id -g) -e EGRESS_ALLOW=$allow \
      -v $S/egress.py:/egress.py:ro -v ~/lab/svwork/egress-$a:/log lab-v2-base:2026-12-07 python -u /egress.py
    docker network connect labsv-$a-int labsv-egress-$a
  fi
done
docker ps --filter name=labsv-egress --format '{{.Names}} {{.Status}}'
