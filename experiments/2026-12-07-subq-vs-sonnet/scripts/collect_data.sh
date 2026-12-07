#!/bin/bash
# Copy curated per-run artifacts from ~/lab/runs-sv into data/runs/<arm>/<task>/<rep>/: result.json, agent.diff,
# grade_stdout.txt, stdout_times.tsv, and the agent's stdout gzipped (truncated to 20 MB first if larger). Also egress logs.
set -e
E=$(cd "$(dirname "$0")/.." && pwd)
for rd in ~/lab/runs-sv/*/*/*/; do
  [ -f "$rd/result.json" ] || continue
  rel=${rd#$HOME/lab/runs-sv/}; d="$E/data/runs/$rel"; mkdir -p "$d"
  cp "$rd/result.json" "$rd/agent.diff" "$rd/grade_stdout.txt" "$d/" 2>/dev/null || true
  cp "$rd/logs/stdout_times.tsv" "$d/" 2>/dev/null || true
  head -c 20000000 "$rd/logs/stdout.jsonl" | gzip -9 > "$d/stdout.jsonl.gz"
  [ -s "$rd/logs/stderr.txt" ] && tail -c 200000 "$rd/logs/stderr.txt" | gzip -9 > "$d/stderr.txt.gz" || true
done
for a in oc cc; do gzip -9 -c ~/lab/svwork/egress-$a/egress.jsonl > "$E/data/egress-$a.jsonl.gz"; done
cp ~/lab/svwork/logs/run_sv.log "$E/data/run_sv.log"
du -sh "$E/data"
