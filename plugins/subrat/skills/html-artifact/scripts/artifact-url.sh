#!/usr/bin/env bash
# Print a Zed-clickable loopback URL for one generated HTML artifact.

set -eu

if [ "$#" -ne 1 ] || [ ! -f "$1" ]; then
  echo "usage: artifact-url.sh <generated-html-file>" >&2
  exit 2
fi

STATE_DIR="${TMPDIR:-/tmp}"
SID="${SUBRAT_ARTIFACT_SESSION_ID:-${CLAUDE_CODE_SESSION_ID:-${COPILOT_SESSION_ID:-local}}}"
SID="$(printf '%s' "$SID" | tr -c 'A-Za-z0-9._-' '-')"
URLF="$STATE_DIR/subrat-artifact-$SID.url"

if [ ! -s "$URLF" ]; then
  echo "artifact receiver is not running for session $SID" >&2
  exit 1
fi

node -e '
const base = new URL(require("node:fs").readFileSync(process.argv[1], "utf8").trim());
const browser = new URL("/artifact", base);
browser.searchParams.set("path", require("node:path").resolve(process.argv[2]));
process.stdout.write(`BROWSER_URL=${browser.href}\n`);
' "$URLF" "$1"
