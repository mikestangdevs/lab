#!/bin/bash
# Pre-registration commit + launch. Refuses to start unless the grader self-test log says ALL PASS.
# Runner A: sonnet + deepseek, 2 workers. Runner B: subq, 1 worker (OpenCode free-tier quota was exhausted at 15:02 CT;
# its jobs requeue every 10 min until the quota resets). Total <= 3 concurrent runs; DeepSeek <= 2 concurrent.
set -e
E=$(cd "$(dirname "$0")/.." && pwd); cd ~/lab
grep -q "SELFTEST ALL PASS" "$1" || { echo "self-test not passing: $1"; exit 1; }
mkdir -p $E/data && cp "$1" $E/data/selftest.txt
$E/scripts/record_env.sh >/dev/null
git add .gitignore $E/README.md $E/scripts $E/configs/opencode-subq.json $E/configs/opencode-deepseek.json \
        $E/configs/sonnet-model-id.txt $E/data/selftest.txt $E/data/env.txt
git commit -q -m "text-to-stl: pre-registration (README + grader + self-test log + runner), before counted runs"
SHA=$(git rev-parse HEAD); echo "$SHA" > $E/data/prereg_sha.txt; date -u +%FT%TZ > $E/data/counted_start_utc.txt
echo "prereg $SHA"
git push -q origin HEAD:main && echo pushed || echo "PUSH FAILED (commit is local)"
S=$E/scripts; PY=~/lab/cadwork/venv/bin/python
tmux new -d -s cadrunA "cd $S && $PY run_cad.py --arms sonnet,deepseek --workers 2 2>&1 | tee -a ~/lab/cadwork/logs/runA.txt"
tmux new -d -s cadrunB "cd $S && $PY run_cad.py --arms subq --workers 1 2>&1 | tee -a ~/lab/cadwork/logs/runB.txt"
tmux ls
