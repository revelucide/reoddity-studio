#!/usr/bin/env bash
# One command to bring the studio up in a fresh session.
#   bash tools/restore.sh                 # assets from GitHub Releases (needs the repo's GitHub access)
#   bash tools/restore.sh --from-dir DIR  # assets from a folder holding the bundle files (e.g. staged from your PC)
# The repo must live at /home/claude/work (the approved engines use that root).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
[ "$ROOT" = "/home/claude/work" ] || { echo "Repo must be at /home/claude/work (is $ROOT)"; exit 2; }
cd "$ROOT"
bash tools/setup_env.sh
python3 tools/fetch_assets.py "$@"
python3 tools/verify.py
python3 -I s6/engine/stage6_dependency_manager.py | tail -3
echo "STUDIO READY: read STUDIO/MASTER_CONTEXT.md"
