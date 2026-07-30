#!/usr/bin/env bash
# Link one existing global Claude/Codex guidance file into the other host.
# This helper deliberately never reads or links the plugin's own AGENTS.md.
set -euo pipefail

usage() {
  {
    echo "Usage:"
    echo "  $0 status <claude|codex>"
    echo "  $0 create <claude|codex> --approved"
    echo "  $0 replace <claude|codex> <YYYYMMDDHHMMSS> --approved"
  } >&2
  exit 64
}

fail() {
  echo "$*" >&2
  exit 1
}

action=${1:-}
source_host=${2:-}
action_value=${3:-}
approval=${4:-}

case "$source_host" in
  claude)
    source_path="$HOME/.claude/CLAUDE.md"
    target_path="$HOME/.codex/AGENTS.md"
    ;;
  codex)
    source_path="$HOME/.codex/AGENTS.md"
    target_path="$HOME/.claude/CLAUDE.md"
    ;;
  *) usage ;;
esac

describe_path() {
  local candidate=$1

  if [ -L "$candidate" ]; then
    if [ -e "$candidate" ]; then
      echo "symlink -> $(readlink "$candidate")"
    else
      echo "dangling symlink -> $(readlink "$candidate")"
    fi
  elif [ -f "$candidate" ]; then
    echo "regular file"
  elif [ -d "$candidate" ]; then
    echo "directory"
  elif [ -e "$candidate" ]; then
    echo "special file"
  else
    echo "absent"
  fi
}

canonicalize_path() {
  local candidate=$1
  local destination_dir
  local destination_name

  destination_dir=$(dirname "$candidate")
  destination_name=$(basename "$candidate")
  if [ -d "$destination_dir" ]; then
    destination_dir=$(cd "$destination_dir" && pwd -P)
  fi
  echo "$destination_dir/$destination_name"
}

resolve_path() {
  local current
  local current_canonical
  local destination
  local visited="|"
  local hops=0

  current=$(canonicalize_path "$1")
  while [ -L "$current" ]; do
    current_canonical=$(canonicalize_path "$current")
    case "$visited" in
      *"|$current_canonical|"*) return 1 ;;
    esac
    visited="${visited}${current_canonical}|"
    destination=$(readlink "$current")
    current=$(normalize_link_destination "$current" "$destination")
    hops=$((hops + 1))
    if [ "$hops" -gt 40 ]; then
      return 1
    fi
  done

  [ -e "$current" ] || return 1
  canonicalize_path "$current"
}

normalize_link_destination() {
  local link_path=$1
  local destination=$2

  case "$destination" in
    /*) ;;
    *) destination="$(dirname "$link_path")/$destination" ;;
  esac

  canonicalize_path "$destination"
}

source_chain_reaches_target() {
  local current=$source_path
  local current_canonical
  local destination
  local target_canonical
  local visited="|"
  local hops=0

  target_canonical=$(canonicalize_path "$target_path")
  while [ -L "$current" ]; do
    current_canonical=$(canonicalize_path "$current")
    if [ "$current_canonical" = "$target_canonical" ]; then
      return 0
    fi
    case "$visited" in
      *"|$current_canonical|"*) return 0 ;;
    esac
    visited="${visited}${current_canonical}|"
    destination=$(readlink "$current")
    current=$(normalize_link_destination "$current" "$destination")
    hops=$((hops + 1))
    if [ "$hops" -gt 40 ]; then
      return 0
    fi
  done

  current_canonical=$(canonicalize_path "$current")
  [ "$current_canonical" = "$target_canonical" ]
}

validate_source() {
  if [ -L "$source_path" ] && [ ! -e "$source_path" ]; then
    fail "Selected source is a dangling or cyclic symlink: $source_path"
  fi
  if [ ! -e "$source_path" ]; then
    fail "Selected source does not exist: $source_path"
  fi
  if [ -d "$source_path" ]; then
    fail "Selected source is a directory, not a guidance file: $source_path"
  fi
  if [ ! -f "$source_path" ]; then
    fail "Selected source is not a regular file: $source_path"
  fi
  if source_chain_reaches_target; then
    fail "Selected source resolves through the target and would create a cycle: $source_path"
  fi
}

is_expected_link() {
  local source_resolved
  local target_resolved

  [ -L "$target_path" ] || return 1
  source_resolved=$(resolve_path "$source_path") || return 1
  target_resolved=$(resolve_path "$target_path") || return 1
  [ "$target_resolved" = "$source_resolved" ]
}

warn_codex_override() {
  local override_path="$HOME/.codex/AGENTS.override.md"
  if [ -e "$override_path" ] || [ -L "$override_path" ]; then
    echo "warning=$override_path takes precedence over $HOME/.codex/AGENTS.md"
  fi
}

validate_target_for_replace() {
  if [ -d "$target_path" ] && [ ! -L "$target_path" ]; then
    fail "Refusing to replace a directory: $target_path"
  fi
  if [ -e "$target_path" ] && [ ! -f "$target_path" ] && [ ! -L "$target_path" ]; then
    fail "Refusing to replace a special file: $target_path"
  fi
}

verify_link() {
  if ! is_expected_link; then
    fail "Verification failed: $target_path does not point to $source_path"
  fi
  echo "verified=$target_path -> $source_path"
}

case "$action" in
  status)
    [ -z "$action_value" ] && [ -z "$approval" ] || usage
    echo "source=$source_path"
    echo "source_status=$(describe_path "$source_path")"
    echo "target=$target_path"
    echo "target_status=$(describe_path "$target_path")"
    warn_codex_override
    ;;
  create)
    [ "$action_value" = "--approved" ] && [ -z "$approval" ] || usage
    validate_source
    warn_codex_override
    if is_expected_link; then
      echo "already_linked=$target_path"
      verify_link
      exit 0
    fi
    if [ -e "$target_path" ] || [ -L "$target_path" ]; then
      fail "Target already exists; inspect it and use replace only after explicit approval: $target_path"
    fi
    if [ -e "$(dirname "$target_path")" ] && [ ! -d "$(dirname "$target_path")" ]; then
      fail "Target parent is not a directory: $(dirname "$target_path")"
    fi
    mkdir -p "$(dirname "$target_path")"
    ln -s "$source_path" "$target_path"
    verify_link
    ;;
  replace)
    [ "$approval" = "--approved" ] || usage
    case "$action_value" in
      [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]) ;;
      *) fail "Backup timestamp must use YYYYMMDDHHMMSS: $action_value" ;;
    esac
    validate_source
    warn_codex_override
    if is_expected_link; then
      echo "already_linked=$target_path"
      verify_link
      exit 0
    fi
    if [ ! -e "$target_path" ] && [ ! -L "$target_path" ]; then
      fail "Target is absent; use create instead: $target_path"
    fi
    validate_target_for_replace

    backup_path="${target_path}.subrat-backup-${action_value}"
    temporary_link="${target_path}.subrat-new-${action_value}-$$"
    if [ -e "$backup_path" ] || [ -L "$backup_path" ]; then
      fail "Backup path already exists: $backup_path"
    fi
    if [ -e "$temporary_link" ] || [ -L "$temporary_link" ]; then
      fail "Temporary link path already exists: $temporary_link"
    fi

    ln -s "$source_path" "$temporary_link"
    if ! mv "$target_path" "$backup_path"; then
      unlink "$temporary_link"
      fail "Could not create backup: $backup_path"
    fi
    if ! mv "$temporary_link" "$target_path"; then
      mv "$backup_path" "$target_path"
      unlink "$temporary_link" 2>/dev/null || true
      fail "Could not install link; original target was restored"
    fi

    echo "backup=$backup_path"
    verify_link
    ;;
  *) usage ;;
esac
