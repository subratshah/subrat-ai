#!/usr/bin/env bash
# html-listen — start (or reuse) this session's local artifact receiver.
#
# Idempotent. Prints KEY=VALUE lines on stdout:
#   SID, LOG, PIDFILE, WATCHFILE always;
#   URL when STATUS is STARTED or ALREADY_RUNNING.
#   STATUS=STARTED | ALREADY_RUNNING | UNAVAILABLE | ERROR
#
# Self-locating: resolves server.js relative to this script, so it does not
# depend on any host-specific plugin-root variable.

set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER_JS="$SCRIPT_DIR/../server.js"
STATE_DIR="${TMPDIR:-/tmp}"

SID="${SUBRAT_ARTIFACT_SESSION_ID:-${CLAUDE_CODE_SESSION_ID:-${COPILOT_SESSION_ID:-local}}}"
SID="$(printf '%s' "$SID" | tr -c 'A-Za-z0-9._-' '-')"
BASE="$STATE_DIR/subrat-artifact-$SID"
PIDF="$BASE.pid"
LOGF="$BASE.log"
URLF="$BASE.url"
WATCHF="$BASE.watch-id"

echo "SID=$SID"
echo "LOG=$LOGF"
echo "PIDFILE=$PIDF"
echo "WATCHFILE=$WATCHF"

# Remote or sandboxed sessions cannot reach the user's browser over loopback.
if [ -n "${SUBRAT_ARTIFACT_DISABLE:-}" ] || [ -n "${CLAUDE_CODE_REMOTE_SESSION_ID:-}" ]; then
  echo "STATUS=UNAVAILABLE"
  echo "REASON=remote-or-disabled-session"
  exit 0
fi

if ! command -v node >/dev/null 2>&1; then
  echo "STATUS=UNAVAILABLE"
  echo "REASON=node-not-installed"
  exit 0
fi

if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF" 2>/dev/null)" 2>/dev/null && [ -s "$URLF" ]; then
  echo "STATUS=ALREADY_RUNNING"
  echo "URL=$(cat "$URLF")"
  exit 0
fi

# Drop state left behind by sessions that are gone.
for stale in "$STATE_DIR"/subrat-artifact-*.pid; do
  [ -f "$stale" ] || continue
  [ "$stale" = "$PIDF" ] && continue
  pid="$(cat "$stale" 2>/dev/null)"
  if [ -z "$pid" ] || ! kill -0 "$pid" 2>/dev/null; then
    base="${stale%.pid}"
    rm -f "$base.pid" "$base.log" "$base.url" "$base.watch-id"
  fi
done

if [ ! -f "$SERVER_JS" ]; then
  echo "STATUS=ERROR"
  echo "REASON=missing-server-js:$SERVER_JS"
  exit 1
fi

: > "$LOGF"
nohup node "$SERVER_JS" >> "$LOGF" 2>&1 </dev/null &
echo $! > "$PIDF"

URL=""
for _ in 1 2 3 4 5 6 7 8 9 10; do
  URL="$(grep -oE 'http://127\.0\.0\.1:[0-9]+/\?t=[^[:space:]]+' "$LOGF" 2>/dev/null | tail -1)"
  [ -n "$URL" ] && break
  sleep 0.2
done

if ! kill -0 "$(cat "$PIDF")" 2>/dev/null || [ -z "$URL" ]; then
  echo "STATUS=ERROR"
  echo "REASON=receiver-did-not-start"
  echo "--- log ---"
  cat "$LOGF" 2>/dev/null
  rm -f "$PIDF"
  exit 1
fi

printf '%s\n' "$URL" > "$URLF"
echo "STATUS=STARTED"
echo "URL=$URL"
