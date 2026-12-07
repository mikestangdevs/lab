#!/bin/bash
# Copy run artefacts from ~/lab/v2work (gitignored scratch) into the experiment folder's data/.
set -eu
EXP=$HOME/lab/experiments/2026-12-07-hard-shootout-draft
V2=$HOME/lab/v2work
D=$EXP/data; rm -rf $D; mkdir -p $D/calibration $D/calibration-superseded $D/smoke
gzip -c $V2/cands.json > $D/mined_prs.json.gz
cp $V2/setup_timing.json $D/
clean_diff() { (cd "$1" && git add -A . >/dev/null 2>&1; git diff --cached -- $(git diff --cached --name-only | grep -vE '__pycache__|\.pyc$|\.pytest_cache|\.hypothesis|_junit\.xml' ) ) ; }
for src in $V2/calibration/ds-opencode $V2/calibration/superseded-prompt-v1; do
  dst=$D/calibration; [ "$(basename $src)" = superseded-prompt-v1 ] && dst=$D/calibration-superseded
  for rd in $src/*/; do t=$(basename $rd); o=$dst/$t; mkdir -p $o
    cp $rd/result.json $rd/grade_stdout.txt $o/
    [ -f $rd/grade_junit.xml ] && gzip -c $rd/grade_junit.xml > $o/grade_junit.xml.gz
    gzip -c $rd/logs/stdout.jsonl > $o/stdout.jsonl.gz; cp $rd/logs/stderr.txt $o/
    clean_diff $rd/work > $o/agent.diff || true
  done
done
for a in $V2/smoke/*/; do n=$(basename $a); mkdir -p $D/smoke/$n
  cp $a/smoke.json $a/logs/stdout.jsonl $a/logs/stderr.txt $D/smoke/$n/
  [ -f $a/logs/hermes-usage.json ] && cp $a/logs/hermes-usage.json $D/smoke/$n/ || true
done
mkdir -p $D/recordings; cp $V2/recordings/*.cast $V2/recordings/*.gif $D/recordings/
du -sh $D
