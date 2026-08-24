#!/usr/bin/env bash
# Install single-file guidance and plugin discovery entrypoints without copying content.
set -euo pipefail

usage() {
  echo "Usage: $0 status <plugin-root> | install <plugin-root> <YYYY-MM-DD> --approved | restore <plugin-root> <backup-id> --approved | host-status <plugin-root> | local-hosts <plugin-root> <YYYY-MM-DD> --approved" >&2
  exit 64
}

fail() { echo "$*" >&2; exit 1; }

absolute_path() { (cd "$1" && pwd -P); }

home_root=${HOME:?HOME is required}
action=${1:-}

declare -a targets links
set_targets() {
  local plugin_root=$1
  targets=(
    "$home_root/.agents/AGENTS.md"
    "$home_root/.agents/references/agent-artifacts.md"
    "$home_root/.claude/CLAUDE.md"
    "$home_root/.codex/AGENTS.md"
    "$home_root/.copilot/copilot-instructions.md"
    "$home_root/.cursor/plugins/local/subrat"
  )
  links=(
    "$plugin_root/AGENTS.user.md"
    "$plugin_root/references/agent-artifacts.md"
    "../.agents/AGENTS.md"
    "../.agents/AGENTS.md"
    "../.agents/AGENTS.md"
    "$plugin_root"
  )
}

describe() {
  local path=$1
  if [ -L "$path" ]; then echo "link:$(readlink "$path")"
  elif [ -f "$path" ]; then echo "file:$(shasum -a 256 "$path" | awk '{print $1}')"
  elif [ -d "$path" ]; then echo "directory"
  elif [ -e "$path" ]; then echo "special"
  else echo "absent"; fi
}

backup_path() {
  local target=$1 date=$2 candidate="${1}.backup-${2}" number=2
  while [ -e "$candidate" ] || [ -L "$candidate" ]; do
    candidate="${target}.backup-${date}-${number}"
    number=$((number + 1))
  done
  printf '%s\n' "$candidate"
}

install_one() {
  local target=$1 link=$2 date=$3 temporary backup
  if [ -L "$target" ] && [ "$(readlink "$target")" = "$link" ]; then
    echo "already_installed=$target"
    return
  fi
  if [ -d "$target" ] && [ ! -L "$target" ]; then fail "refusing to replace directory: $target"; fi
  if [ -e "$target" ] && [ ! -f "$target" ] && [ ! -L "$target" ]; then fail "refusing to replace special file: $target"; fi
  mkdir -p "$(dirname "$target")"
  temporary="${target}.subrat-new-$$"
  [ ! -e "$temporary" ] && [ ! -L "$temporary" ] || fail "temporary target exists: $temporary"
  ln -s "$link" "$temporary"
  if [ -e "$target" ] || [ -L "$target" ]; then
    backup=$(backup_path "$target" "$date")
    mv "$target" "$backup"
    echo "backup=$backup"
  fi
  mv "$temporary" "$target"
  [ -L "$target" ] || fail "installation failed: $target is not a link"
  echo "installed=$target -> $(readlink "$target")"
}

require_guidance_root() {
  local plugin_root=$1
  [ -f "$plugin_root/AGENTS.user.md" ] || fail "missing plugin guidance: $plugin_root/AGENTS.user.md"
  [ -f "$plugin_root/references/agent-artifacts.md" ] || fail "missing artifact reference: $plugin_root/references/agent-artifacts.md"
}

require_host_plugin_root() {
  local plugin_root=$1
  require_guidance_root "$plugin_root"
  [ -f "$plugin_root/.plugin/plugin.json" ] || fail "missing plugin manifest: $plugin_root/.plugin/plugin.json"
}

host_status() {
  local plugin_root=$1 host command
  for host in claude codex copilot cursor; do
    if command -v "$host" >/dev/null 2>&1; then
      command=$(command -v "$host")
      echo "$host=available:$command"
    else
      echo "$host=missing"
    fi
  done
  echo "claude_local=persistent subrat@subrat-ai from the local directory marketplace; claude --plugin-dir $plugin_root for live sessions"
  echo "codex_local=remove and re-add subrat@subrat-ai from the local marketplace"
  echo "copilot_local=copilot --plugin-dir $plugin_root"
  echo "cursor_local=local plugin link"
  echo "published=https://github.com/<owner>/subrat-ai"
}

install_local_hosts() {
  local plugin_root=$1 date=$2 cursor_target cursor_link repository_root marketplace_link marketplace_listing
  cursor_target="$home_root/.cursor/plugins/local/subrat"
  cursor_link="$plugin_root"
  repository_root=$(absolute_path "$plugin_root/../..")
  marketplace_link="$home_root/.agents/marketplaces/subrat-ai"
  install_one "$cursor_target" "$cursor_link" "$date"
  install_one "$marketplace_link" "$repository_root" "$date"
  if command -v claude >/dev/null 2>&1; then
    marketplace_listing=$(claude plugin marketplace list)
    if printf '%s\n' "$marketplace_listing" | grep -q '^subrat-ai$'; then
      printf '%s\n' "$marketplace_listing" | grep -Fq "Source: Directory ($marketplace_link)" || fail "refusing to replace non-local Claude marketplace: subrat-ai"
    else
      claude plugin marketplace add --scope user "$marketplace_link"
    fi
    if claude plugin list --json | grep -q '"id"[[:space:]]*:[[:space:]]*"subrat@subrat-ai"'; then
      claude plugin uninstall --scope user subrat@subrat-ai
    fi
    claude plugin install --scope user subrat@subrat-ai
  else
    echo "skipped=claude command not found"
  fi
  if command -v codex >/dev/null 2>&1; then
    if codex plugin list | grep -q '^subrat@subrat-ai'; then
      codex plugin remove subrat@subrat-ai --json
    fi
    codex plugin add subrat@subrat-ai --json
  else
    echo "skipped=codex command not found"
  fi
  host_status "$plugin_root"
}

case "$action" in
  status)
    [ "$#" = 2 ] || usage
    plugin_root=$(absolute_path "$2")
    require_guidance_root "$plugin_root"
    set_targets "$plugin_root"
    for index in "${!targets[@]}"; do
      echo "${targets[$index]}=$(describe "${targets[$index]}") expected=${links[$index]}"
    done
    ;;
  install)
    [ "$#" = 4 ] && [ "$4" = "--approved" ] || usage
    plugin_root=$(absolute_path "$2") date=$3
    [[ "$date" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || fail "backup date must use YYYY-MM-DD"
    require_guidance_root "$plugin_root"
    set_targets "$plugin_root"
    for index in "${!targets[@]}"; do install_one "${targets[$index]}" "${links[$index]}" "$date"; done
    ;;
  host-status)
    [ "$#" = 2 ] || usage
    plugin_root=$(absolute_path "$2")
    require_host_plugin_root "$plugin_root"
    host_status "$plugin_root"
    ;;
  local-hosts)
    [ "$#" = 4 ] && [ "$4" = "--approved" ] || usage
    plugin_root=$(absolute_path "$2") date=$3
    [[ "$date" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || fail "backup date must use YYYY-MM-DD"
    require_host_plugin_root "$plugin_root"
    install_local_hosts "$plugin_root" "$date"
    ;;

  restore)
    [ "$#" = 4 ] && [ "$4" = "--approved" ] || usage
    plugin_root=$(absolute_path "$2") backup_id=$3
    set_targets "$plugin_root"
    for index in "${!targets[@]}"; do
      target=${targets[$index]} link=${links[$index]}
      backup="${target}.backup-${backup_id}"
      if [ -e "$backup" ] || [ -L "$backup" ]; then
        if [ -e "$target" ] || [ -L "$target" ]; then
          [ -L "$target" ] && [ "$(readlink "$target")" = "$link" ] || fail "refusing to overwrite current target: $target"
          unlink "$target"
        fi
        mv "$backup" "$target"
        echo "restored=$target"
      elif [ -L "$target" ] && [ "$(readlink "$target")" = "$link" ]; then
        unlink "$target"
        echo "removed=$target"
      fi
    done
    ;;
  *) usage ;;
esac
