#!/bin/sh
# install the repo-to-artifact skill into Claude Code: sh install.sh
set -e
dest="${CLAUDE_HOME:-$HOME/.claude}/skills/repo-to-artifact"
mkdir -p "$dest"
cp -R "$(dirname "$0")/skill/." "$dest/"
echo "installed -> $dest"
echo "use it in Claude Code: /repo-to-artifact <path-or-github-url>"
