#!/usr/bin/env bash
# Pinned production environment (the versions the approved stages were built and validated with).
# Safe to re-run: already-installed pins are skipped.
set -euo pipefail
PY=python3
need() { $PY - "$1" "$2" <<'EOF'
import sys, importlib.metadata as m
try: sys.exit(0 if m.version(sys.argv[1]) == sys.argv[2] else 1)
except m.PackageNotFoundError: sys.exit(1)
EOF
}
PINS="bpy==5.3.0 numpy==2.5.3 pillow==12.3.0 jsonschema==4.26.0 pocketsphinx==5.1.1 scipy==1.18.1"
for p in $PINS; do n=${p%%==*}; v=${p##*==}
  if need "$n" "$v"; then echo "[ok] $p"; else echo "[install] $p"; $PY -m pip install --quiet --break-system-packages "$p"; fi
done
command -v ffmpeg >/dev/null || { echo "[install] ffmpeg"; (apt-get update -qq && apt-get install -y -qq ffmpeg) >/dev/null; }
command -v espeak-ng >/dev/null || { echo "[optional] espeak-ng (synthetic test fixtures only)"; (apt-get install -y -qq espeak-ng >/dev/null 2>&1) || echo "  espeak-ng unavailable: real narration still works"; }
$PY -c "import bpy; assert bpy.app.version_string.startswith('5.3'), bpy.app.version_string; print('[ok] Blender module', bpy.app.version_string)"
ffmpeg -version | head -1
