#!/usr/bin/env bash
# html-stop — stop this session's artifact receiver and clear its state.
#
# Prints KEY=VALUE lines: SID and STATUS always; WATCH_ID when the agent saved
# a background watcher identifier, so the caller can stop that watcher too.
#   STATUS=STOPPED | INACTIVE

set -u

STATE_DIR="${TMPDIR:-/tmp}"
SID="${SUBRAT_ARTIFACT_SESSION_ID:-${CLAUDE_CODE_SESSION_ID:-${COPILOT_SESSION_ID:-local}}}"
SID="$(printf '%s' "$SID" | tr -c 'A-Za-z0-9._-' '-')"
BASE="$STATE_DIR/subrat-artifact-$SID"

echo "SID=$SID"

if [ ! -f "$BASE.pid" ]; then
  rm -f "$BASE.log" "$BASE.url" "$BASE.watch-id"
  echo "STATUS=INACTIVE"
  exit 0
fi

if [ -s "$BASE.watch-id" ]; then
  echo "WATCH_ID=$(cat "$BASE.watch-id")"
fi

kill "$(cat "$BASE.pid" 2>/dev/null)" 2>/dev/null || true
rm -f "$BASE.pid" "$BASE.log" "$BASE.url" "$BASE.watch-id"
echo "STATUS=STOPPED"
