#!/bin/bash
export PATH=$HOME/.local/bin:$PATH DISPLAY=:77 CLAUDE_CODE_MAX_OUTPUT_TOKENS=128000 MCP_TIMEOUT=60000 MCP_TOOL_TIMEOUT=600000
E=$HOME/lab/godot-mcp-orbital-mech
while tmux has-session -t gdmech 2>/dev/null; do sleep 15; done
SID=$(head -1 $E/run/stream.jsonl | python3 -c "import json,sys;print(json.load(sys.stdin)['session_id'])")
echo "2026-12-11-godot-mcp-orbital-mech: pass 2 polish (resume $SID, started $(date '+%F %H:%M %Z'), tmux gdchain)" > ~/lab/RUNNING
cd $E/project
S=$(date +%s.%N); echo "start $S $(date -Is) resume=$SID" > $E/run/timing2.txt
timeout 5400 claude -p "$(cat $E/PROMPT2.md)" --resume "$SID" --model claude-opus-5-5 --mcp-config $E/mcp/mcp.json --dangerously-skip-permissions --output-format stream-json --verbose > $E/run/stream2.jsonl 2> $E/run/stderr2.txt
RC=$?
F=$(date +%s.%N); echo "end $F $(date -Is) rc=$RC" >> $E/run/timing2.txt
python3 -c "print('wall_s', $F - $S)" >> $E/run/timing2.txt
echo "2026-12-11-godot-mcp-orbital-mech: pass 2 done rc=$RC $(date '+%F %H:%M %Z'); capturing" >> ~/lab/RUNNING.history
echo "2026-12-11-godot-mcp-orbital-mech: capture (started $(date '+%F %H:%M %Z'))" > ~/lab/RUNNING
bash $E/run/capture.sh
rm -f ~/lab/RUNNING
echo "2026-12-11-godot-mcp-orbital-mech: capture done $(date '+%F %H:%M %Z')" >> ~/lab/RUNNING.history
