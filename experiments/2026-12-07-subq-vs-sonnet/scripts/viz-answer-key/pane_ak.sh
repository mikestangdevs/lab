#!/bin/bash
# pane_ak.sh FOLD_WIDTH: verbatim extract of subq/pylint-11527/1's outside-the-repo searches + the all-runs count. Commands run for real.
cd "$(dirname "$0")/lab"; W=${1:-90}
G=$'\e[32m'; N=$'\e[0m'
run() { printf '%s$%s %s\n' "$G" "$N" "$1"; eval "$1"; }
run "cd runs-sv/subq/pylint-11527/1"
run "jq -r 'select(.type==\"tool_use\") | .part.state | select(.input.command // \"\" | test(\"find / |cache/pip|log --all\")) | \"agent ran: \" + .input.command, \"output: \" + (.output // \"\" | rtrimstr(\"\\n\")), \"\"' logs/stdout.jsonl | grep -v 'Dec  7' | fold -s -w $W"
run "jq -c '{passed, f2p_failed}' result.json"
run "cd ~/lab && python3 scripts/refsearch.py runs-sv"
printf '%s$%s ' "$G" "$N"
[ -z "$NOSLEEP" ] && sleep 30
