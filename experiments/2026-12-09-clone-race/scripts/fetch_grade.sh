#!/bin/sh
# fetch_grade.sh RUNS_SUBDIR RUN_ID : copy a run's /work (minus target.png) from the Spark to the box and grade it
set -e
H=hypermike@spark-61ed-1.tailece0c5.ts.net; EXP=$(cd "$(dirname "$0")/.." && pwd); SUB=$1; R=$2
G=$EXP/../grading/$SUB/$R; rm -rf "$G"; mkdir -p "$G"
ssh -o BatchMode=yes $H "cd ~/lab/runs-cr/$SUB/$R/work && tar czf - --exclude=./target.png ." | tar xzf - -C "$G"
mkdir -p "$EXP/data/grades/$SUB" "$EXP/shots/$SUB"
"$EXP/../venv/bin/python" "$EXP/scripts/grade.py" "$EXP/target.png" "$G" "$EXP/data/grades/$SUB/$R.json" "$EXP/shots/$SUB/$R.png"
