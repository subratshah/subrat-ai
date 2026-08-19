#!/usr/bin/env bash
set -euo pipefail

usage() { echo "Usage: $0 plan|install <repo-root> <draft-file> <YYYY-MM-DD> [--approved]" >&2; exit 64; }
fail() { echo "agent-init: $*" >&2; exit 1; }
abs_dir() { [ -d "$1" ] || fail "repository root is not a directory: $1"; (cd "$1" && pwd -P); }
present() { [ -e "$1" ] || [ -L "$1" ]; }
valid_date() {
  case "$1" in ????-??-??) ;; *) return 1 ;; esac
  local parsed
  if parsed=$(date -j -f '%Y-%m-%d' "$1" '+%Y-%m-%d' 2>/dev/null); then
    [ "$parsed" = "$1" ] && return 0
  fi
  if parsed=$(date -d "$1" '+%Y-%m-%d' 2>/dev/null); then
    [ "$parsed" = "$1" ] && return 0
  fi
  return 1
}

action=${1:-}; [ "$action" = plan ] || [ "$action" = install ] || usage
[ "$#" -ge 4 ] || usage
repo=$(abs_dir "$2"); [ "$repo" != / ] || fail "refusing filesystem root as repository"
draft=$3; date=$4
valid_date "$date" || fail "date must be a valid calendar date using YYYY-MM-DD"
[ -f "$draft" ] && [ ! -L "$draft" ] || fail "draft must be a regular file: $draft"
[ -r "$draft" ] || fail "draft is not readable: $draft"
[ -s "$draft" ] || fail "draft is empty"
[ "$(wc -c < "$draft")" -lt 24576 ] || fail "draft must be under 24 KiB"
iconv -f UTF-8 -t UTF-8 "$draft" >/dev/null 2>&1 || fail "draft must be valid UTF-8"
if LC_ALL=C grep -Eiq '(api[_ -]?key|secret|password|token)[[:space:]]*[:=][[:space:]]*[^[:space:]]+' "$draft"; then fail "draft contains a probable credential"; fi

targets=("$repo/AGENTS.md" "$repo/CLAUDE.md" "$repo/.github/copilot-instructions.md")
links=("" "AGENTS.md" "../AGENTS.md")
if present "$repo/.cursorrules"; then targets+=("$repo/.cursorrules"); links+=("AGENTS.md"); fi
for target in "${targets[@]}"; do
  [ "$target" != "$repo" ] && [ "$target" != / ] || fail "refusing repository root as a target"
  if [ -d "$target" ] && [ ! -L "$target" ]; then fail "refusing to replace directory: $target"; fi
  if present "$target" && [ ! -f "$target" ] && [ ! -L "$target" ]; then fail "refusing to replace special file: $target"; fi
done
backup_parent="$repo/.agents/agent-init-backups"
if present "$repo/.agents" && [ ! -d "$repo/.agents" ]; then fail "refusing non-directory .agents path: $repo/.agents"; fi
if [ -L "$repo/.agents" ]; then fail "refusing symlinked .agents path: $repo/.agents"; fi
if present "$backup_parent" && [ ! -d "$backup_parent" ]; then fail "refusing non-directory backup path: $backup_parent"; fi
if [ -L "$backup_parent" ]; then fail "refusing symlinked backup path: $backup_parent"; fi
same() { local target=$1 link=$2; if [ "$target" = "$repo/AGENTS.md" ]; then [ -f "$target" ] && [ ! -L "$target" ] && cmp -s "$draft" "$target" 2>/dev/null; else [ -L "$target" ] && [ "$(readlink "$target")" = "$link" ]; fi; }

echo "repository=$repo"
echo "draft=$draft"
for i in "${!targets[@]}"; do
  if same "${targets[$i]}" "${links[$i]}"; then echo "unchanged=${targets[$i]}"
  elif present "${targets[$i]}"; then echo "replace=${targets[$i]} backup=.agents/agent-init-backups/${date}-<run-id>/${targets[$i]#"$repo"/}"
  else echo "create=${targets[$i]}"; fi
done
[ "$action" = install ] || exit 0
[ "$#" = 5 ] && [ "${5:-}" = --approved ] || usage

declare -a moved installed
needs_changes=0
for i in "${!targets[@]}"; do same "${targets[$i]}" "${links[$i]}" || needs_changes=1; done
if [ "$needs_changes" -eq 1 ]; then
  mkdir -p "$backup_parent"
  run_id=$date-$$; backup_root="$backup_parent/$run_id"
  while ! mkdir "$backup_root" 2>/dev/null; do
    run_id="$date-$$-$RANDOM"; backup_root="$backup_parent/$run_id"
  done
fi
rollback() {
  local target backup
  for target in "${installed[@]:-}"; do [ -e "$target" ] || [ -L "$target" ] || continue; rm -f "$target"; done
  for target in "${moved[@]:-}"; do backup="$backup_root/${target#"$repo"/}"; if [ -e "$backup" ] || [ -L "$backup" ]; then mkdir -p "$(dirname "$target")"; mv "$backup" "$target"; fi; done
}
trap rollback ERR
for i in "${!targets[@]}"; do
  target=${targets[$i]}; link=${links[$i]}; same "$target" "$link" && continue
  if present "$target"; then mkdir -p "$backup_root/$(dirname "${target#"$repo"/}")"; mv "$target" "$backup_root/${target#"$repo"/}"; moved+=("$target"); fi
done
for i in "${!targets[@]}"; do
  target=${targets[$i]}; link=${links[$i]}; same "$target" "$link" && continue
  mkdir -p "$(dirname "$target")"; tmp="$target.agent-init-new-$$"
  if [ "$target" = "$repo/AGENTS.md" ]; then cp "$draft" "$tmp"; else ln -s "$link" "$tmp"; fi
  mv "$tmp" "$target"; installed+=("$target")
done
trap - ERR
echo "installed=$repo"
