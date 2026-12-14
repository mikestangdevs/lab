#!/bin/sh
# Wire streamer into the demo project and add the demo's permission allow-list.
set -e
HERE0="$(cd "$(dirname "$0")" && pwd)"
[ -f "$HERE0/project/.env" ] || cp "$HERE0/project/env.FAKE" "$HERE0/project/.env"   # FAKE demo keys (kept as env.FAKE in git)
HERE="$(cd "$(dirname "$0")" && pwd)"
"$HERE/../src/bin/streamer" install "$HERE/project"
python3 - "$HERE/project/.claude/settings.json" <<'PY'
import json, sys
p = sys.argv[1]
d = json.load(open(p))
d["model"] = "claude-opus-5-5"
d["effortLevel"] = "medium"
d["permissions"] = {
    "allow": ["Bash(cat .env)", "Bash(python3 client.py)", "Edit(client.py)", "Read(client.py)", "Read(CLAUDE.md)"],
}
json.dump(d, open(p, "w"), indent=2)
print("demo permissions set")
PY
