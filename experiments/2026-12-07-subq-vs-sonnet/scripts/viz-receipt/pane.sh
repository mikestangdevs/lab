#!/bin/bash
# pane.sh ARM: echo each command after a "$ " prompt, run it for real, then idle so the window can be captured.
cd "$(dirname "$0")/lab"
ARM=$1; R=runs-sv/$ARM/django-37474/1
G=$'\e[32m'; N=$'\e[0m'
run() { printf '%s$%s %s\n' "$G" "$N" "$1"; eval "$1"; }
if [ "$ARM" = subq ]; then
run "cd $R"
run "jq -r 'select(.type==\"tool_use\") | .part.tool + \"  \" + (.part.state.input.command|tostring|gsub(\"\\n\";\" \"))' logs/stdout.jsonl | cut -c1-100"
run "jq -r 'select(.type==\"text\") | .part.text' logs/stdout.jsonl | fold -s -w 100"
run "jq -c 'select(.type==\"step_finish\") | .part.tokens' logs/stdout.jsonl | tail -n 1"
else
run "cd $R"
run "jq -r 'select(.type==\"assistant\") | .message.content[] | select(.type==\"tool_use\") | .name + \"  \" + (.input.command|tostring|gsub(\"\\n\";\" \"))' logs/stdout.jsonl | cut -c1-100"
run "jq -r 'select(.type==\"result\") | .result' logs/stdout.jsonl | fold -s -w 100 | head -n 4"
run "jq -c 'select(.type==\"result\") | .usage | {input_tokens, cache_read_input_tokens, output_tokens, output_tokens_details}' logs/stdout.jsonl"
fi
run "python3 ~/lab/scripts/tally.py ."
printf '%s$%s ' "$G" "$N"
sleep 30
