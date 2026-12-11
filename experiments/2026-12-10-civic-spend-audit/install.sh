#!/bin/sh
# install the civic-spend-audit skill into Claude Code: sh install.sh
set -e
dest="${CLAUDE_HOME:-$HOME/.claude}/skills/civic-spend-audit"
mkdir -p "$dest"
cp -R "$(dirname "$0")/skill/." "$dest/"
echo "installed -> $dest"
echo "use it in Claude Code: /civic-spend-audit <path-or-url-to-csv>"
