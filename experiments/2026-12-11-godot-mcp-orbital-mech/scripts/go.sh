#!/bin/bash
export PATH=$HOME/.local/bin:$PATH
export DISPLAY=:77
export CLAUDE_CODE_MAX_OUTPUT_TOKENS=128000
export MCP_TIMEOUT=60000
export MCP_TOOL_TIMEOUT=600000
E=$HOME/lab/godot-mcp-orbital-mech
cd $E/project
echo "2026-12-11-godot-mcp-orbital-mech: claude code build (started $(date '+%F %H:%M %Z'), tmux gdmech)" > ~/lab/RUNNING
S=$(date +%s.%N); echo "start $S $(date -Is)" > $E/run/timing.txt
claude -p "$(cat $E/PROMPT.md)" --model claude-opus-5-5 --mcp-config $E/mcp/mcp.json --dangerously-skip-permissions --output-format stream-json --verbose > $E/run/stream.jsonl 2> $E/run/stderr.txt
RC=$?
F=$(date +%s.%N); echo "end $F $(date -Is) rc=$RC" >> $E/run/timing.txt
python3 -c "print('wall_s', $F - $S)" >> $E/run/timing.txt
echo "2026-12-11-godot-mcp-orbital-mech: build done rc=$RC $(date '+%F %H:%M %Z')" >> ~/lab/RUNNING.history
rm -f ~/lab/RUNNING
