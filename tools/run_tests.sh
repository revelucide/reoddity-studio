#!/usr/bin/env bash
# Every automated test, four at a time (about 5 s). Logs: test_out/. Exit code 0 = all passed.
#   bash tools/run_tests.sh                # unit and Blender tests
#   bash tools/run_tests.sh --regression   # also builds the EP_BENCH test episode through scene and technical QC (about 4 min)
# Needs the restored assets (tools/restore.sh) and the repo at /home/claude/work.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1 LOGS="$ROOT/test_out"; rm -rf "$LOGS"; mkdir -p "$LOGS"
one() { local log="$LOGS/$(basename "$1" .py).log"; if timeout 300 python3 -I "$1" > "$log" 2>&1; then echo "PASS $1"; else echo "FAIL $1"; grep -E "^FAIL|Error" "$log" | head -5; return 1; fi; }
export -f one
rc=0
ls tests/*/test_*.py | xargs -P 4 -I{} bash -c 'one {}' || rc=1
if [ "${1:-}" = "--regression" ]; then
  EP=s6/episodes/EP_BENCH; rm -rf "$EP"; mkdir -p s6/episodes; cp -r s6/fixtures/EP_BENCH "$EP"
  python3 -I s6/engine/stage6_episode_runner.py run "$EP" --until TECHNICAL_QC 2>&1 | tee "$LOGS/regression.log"; [ "${PIPESTATUS[0]}" = 0 ] || rc=1
fi
[ $rc = 0 ] && echo "ALL TESTS PASS" || echo "TESTS FAILED (see $LOGS)"
exit $rc
