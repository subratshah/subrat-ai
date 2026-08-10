#!/usr/bin/env python3
"""Project the shared MCP registry onto every agent host.

One registry (``mcp/servers.json``) plus one bridge (``mcp/bridge.mjs``) give
Claude Code, Codex, Copilot CLI and Cursor the same MCP connections.
Host configuration files only ever reference the bridge, so credentials stay in
the environment instead of being copied into four different files.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = PLUGIN_ROOT / "mcp" / "servers.json"
BRIDGE_PATH = PLUGIN_ROOT / "mcp" / "bridge.mjs"
MANAGED_PREFIX = "subrat-"
MANAGED_BEGIN = "# subrat:managed:begin"
MANAGED_END = "# subrat:managed:end"
# Legacy opening marker: it was a prefix of the closing marker, so a plain search
# could anchor on the wrong one and duplicate the managed block.
LEGACY_BEGIN = "# subrat:managed\n"
SECRET_PATTERN = re.compile(r"\$\{([A-Z0-9_]+)\}")
SECRET_KEY_PATTERN = re.compile(r"token|key|secret|password|authorization|pat\b", re.IGNORECASE)

HOSTS = ("claude", "codex", "copilot", "cursor")


def host_paths(home: Path) -> dict[str, Path]:
    return {
        "claude": home / ".claude.json",
        "codex": home / ".codex" / "config.toml",
        "copilot": home / ".copilot" / "mcp-config.json",
        "cursor": home / ".cursor" / "mcp.json",
    }


def load_registry(path: Path) -> dict:
    base = json.loads(path.read_text(encoding="utf-8"))
    overlay_path = path.with_name(path.name.replace(".json", ".local.json"))
    if not overlay_path.exists():
        return base
    return deep_merge(base, json.loads(overlay_path.read_text(encoding="utf-8")))


def deep_merge(base: object, overlay: object) -> object:
    if not isinstance(overlay, dict) or not isinstance(base, dict):
        return overlay if overlay is not None else base
    merged = dict(base)
    for key, value in overlay.items():
        merged[key] = deep_merge(base[key], value) if key in base else value
    return merged


def enabled_servers(registry: dict) -> dict[str, dict]:
    return {
        name: entry
        for name, entry in registry.get("servers", {}).items()
        if entry.get("enabled", True)
    }


def required_env(entry: dict) -> list[str]:
    return sorted(set(SECRET_PATTERN.findall(json.dumps(entry))))


def keychain_service(spec: dict) -> str | None:
    return spec.get("keychain") if isinstance(spec, dict) else None


def keychain_read(service: str, account: str) -> str | None:
    result = subprocess.run(
        ["security", "find-generic-password", "-a", account, "-s", service, "-w"],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def keychain_write(service: str, account: str, value: str) -> None:
    subprocess.run(
        ["security", "add-generic-password", "-a", account, "-s", service, "-w", value, "-U"],
        capture_output=True,
        text=True,
        check=True,
    )


def resolvable(
    name: str,
    env: dict,
    secret_sources: dict,
    account: str | None = None,
    settings: dict | None = None,
) -> bool:
    if env.get(name):
        return True
    if (settings or {}).get(name):
        return True
    spec = secret_sources.get(name)
    if not spec:
        return False
    service = keychain_service(spec)
    if service:
        return keychain_read(service, account or env.get("USER", "")) is not None
    command = spec.get("command") if isinstance(spec, dict) else spec
    return bool(command) and shutil.which(command[0]) is not None


# Secret hygiene --------------------------------------------------------------


def find_plaintext_secrets(document: object, path: str = "") -> list[str]:
    """Return config paths whose value looks like a stored credential."""
    hits: list[str] = []
    if isinstance(document, dict):
        for key, value in document.items():
            here = f"{path}.{key}" if path else key
            if isinstance(value, str) and SECRET_KEY_PATTERN.search(key):
                if value and not SECRET_PATTERN.search(value) and value != "******":
                    hits.append(here)
            else:
                hits.extend(find_plaintext_secrets(value, here))
    elif isinstance(document, list):
        for index, value in enumerate(document):
            hits.extend(find_plaintext_secrets(value, f"{path}[{index}]"))
    return hits


def servers_for_host(registry: dict, host: str) -> dict[str, dict]:
    default_hosts = registry.get("defaults", {}).get("hosts", list(HOSTS))
    return {
        name: entry
        for name, entry in enabled_servers(registry).items()
        if host in entry.get("hosts", default_hosts)
    }


def bridge_command(node: str, name: str) -> list[str]:
    return [node, str(BRIDGE_PATH), "--server", name]


def managed_name(name: str) -> str:
    return f"{MANAGED_PREFIX}{name}"


def is_managed(name: str) -> bool:
    return name.startswith(MANAGED_PREFIX)


# Renderers -------------------------------------------------------------------


def runtime_env(registry: dict, env: dict | None = None) -> dict[str, str]:
    """Environment the bridge needs that a host may not inherit from a shell."""
    settings = registry.get("settings", {})
    source = env if env is not None else os.environ
    resolved = {}
    for name in registry.get("runtime", {}).get("env", []):
        value = settings.get(name) or source.get(name)
        if value:
            resolved[name] = value
    return resolved


def bridge_env(registry: dict, server: dict, env: dict | None = None) -> dict[str, str]:
    """Env for one bridged server: shared runtime vars plus non-secret settings.

    Host-spawned bridges sometimes fail to read ``servers.local.json`` (cwd /
    sandbox). Non-secret ``${SETTINGS}`` placeholders are therefore also written
    into the host entry. Values declared under ``secrets`` stay in the keychain
    and are resolved by the bridge at runtime.
    """
    resolved = dict(runtime_env(registry, env))
    settings = registry.get("settings", {})
    source = env if env is not None else os.environ
    secret_names = set(registry.get("secrets", {}))
    for name in SECRET_PATTERN.findall(json.dumps(server)):
        if name in secret_names or name in resolved:
            continue
        value = settings.get(name) or source.get(name)
        if value:
            resolved[name] = value
    return resolved


def render_json_host(host: str, registry: dict, node: str, env: dict | None = None) -> dict[str, dict]:
    entries: dict[str, dict] = {}
    for name, server in servers_for_host(registry, host).items():
        if server.get("delivery") == "native":
            # The host owns the OAuth session; proxying would break the pinned redirect URI.
            entries[managed_name(name)] = {"type": "http", "url": server["url"]}
            continue
        command, *args = bridge_command(node, name)
        entry: dict = {"command": command, "args": args}
        extra = bridge_env(registry, server, env)
        if extra:
            entry["env"] = extra
        if host == "copilot":
            entry = {"type": "stdio", "tools": ["*"], **entry}
        entries[managed_name(name)] = entry
    return entries


def write_json_config(path: Path, container_key: str, entries: dict, apply: bool) -> str:
    document: dict = {}
    if path.exists():
        document = json.loads(path.read_text(encoding="utf-8") or "{}")
    servers = document.get(container_key)
    if not isinstance(servers, dict):
        servers = {}
    existing = {name: value for name, value in servers.items() if is_managed(name)}
    if existing == entries:
        return "current"
    if not apply:
        return "stale"
    preserved = {name: value for name, value in servers.items() if not is_managed(name)}
    document[container_key] = {**preserved, **entries}
    if path.exists():
        shutil.copyfile(path, path.with_suffix(path.suffix + ".subrat-backup"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return "written"


def render_codex_block(registry: dict, node: str, env: dict | None = None) -> str:
    lines = [MANAGED_BEGIN]
    for name, server in servers_for_host(registry, "codex").items():
        lines.append(f'[mcp_servers."{managed_name(name)}"]')
        if server.get("delivery") == "native":
            # The host owns the OAuth session; proxying would break the pinned redirect URI.
            lines.append(f'url = {json.dumps(server["url"])}')
            lines.append("")
            continue
        command, *args = bridge_command(node, name)
        rendered = ", ".join(json.dumps(argument) for argument in args)
        lines.append(f"command = {json.dumps(command)}")
        lines.append(f"args = [{rendered}]")
        extra = bridge_env(registry, server, env)
        if extra:
            lines.append(f'[mcp_servers."{managed_name(name)}".env]')
            for key, value in extra.items():
                lines.append(f"{key} = {json.dumps(value)}")
        lines.append("")
    lines.append(MANAGED_END)
    return "\n".join(lines)


def strip_managed_tables(text: str) -> str:
    """Drop any managed mcp_servers tables left outside the marked block."""
    kept: list[str] = []
    skipping = False
    for line in text.splitlines(keepends=True):
        header = re.match(r'\s*\[+mcp_servers\.(?:"([^"]+)"|([\w.-]+))', line)
        if header:
            skipping = is_managed(header.group(1) or header.group(2))
        elif re.match(r"\s*\[", line):
            skipping = False
        if not skipping:
            kept.append(line)
    return "".join(kept)


def write_codex_config(path: Path, block: str, apply: bool) -> str:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    start = text.find(MANAGED_BEGIN)
    end = text.find(MANAGED_END)
    if start != -1 and end != -1 and end > start:
        current = text[start : end + len(MANAGED_END)]
        if current == block and strip_managed_tables(text[:start] + text[end:]) == (
            text[:start] + text[end:]
        ):
            return "current"
        updated = text[:start] + block + text[end + len(MANAGED_END) :]
    else:
        # No usable marker pair: remove stray managed tables, then append a fresh block.
        cleaned = strip_managed_tables(text.replace(LEGACY_BEGIN, "").replace(MANAGED_END, ""))
        separator = "" if cleaned.endswith("\n") or not cleaned else "\n"
        updated = f"{cleaned.rstrip()}{separator}\n\n{block}\n" if cleaned.strip() else f"{block}\n"
    if not apply:
        return "stale"
    if path.exists():
        shutil.copyfile(path, path.with_suffix(path.suffix + ".subrat-backup"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(updated, encoding="utf-8")
    return "written"


# Commands --------------------------------------------------------------------


def sync(registry: dict, home: Path, node: str, apply: bool) -> dict[str, str]:
    paths = host_paths(home)
    results: dict[str, str] = {}
    results["claude"] = write_json_config(
        paths["claude"], "mcpServers", render_json_host("claude", registry, node), apply
    )
    results["copilot"] = write_json_config(
        paths["copilot"], "mcpServers", render_json_host("copilot", registry, node), apply
    )
    results["cursor"] = write_json_config(
        paths["cursor"], "mcpServers", render_json_host("cursor", registry, node), apply
    )
    results["codex"] = write_codex_config(
        paths["codex"], render_codex_block(registry, node), apply
    )
    return results


def command_status(registry: dict, home: Path, node: str, env: dict) -> int:
    print(f"registry: {REGISTRY_PATH}")
    print(f"bridge:   {BRIDGE_PATH}")
    print("")
    print("servers:")
    secret_sources = registry.get("secrets", {})
    settings = registry.get("settings", {})
    for name, entry in registry.get("servers", {}).items():
        state = "enabled" if entry.get("enabled", True) else "disabled"
        needed = required_env(entry)
        missing = [
            key for key in needed if not resolvable(key, env, secret_sources, None, settings)
        ]
        deferred = [key for key in needed if not env.get(key) and key not in missing]
        if missing:
            secrets = f"missing {','.join(missing)}"
        elif deferred:
            secrets = f"vault {','.join(deferred)}"
        else:
            secrets = "env"
        tools = ",".join(entry.get("tools", ["*"]))
        print(f"  {name:<12} {state:<9} secrets={secrets:<26} tools={tools}")
    print("")
    print("hosts:")
    for host, state in sync(registry, home, node, apply=False).items():
        print(f"  {host:<8} {host_paths(home)[host]} -> {state}")
    return 0


def command_apply(registry: dict, home: Path, node: str, approved: bool) -> int:
    if not approved:
        print("refusing to write host configuration without --approved", file=sys.stderr)
        return 64
    for host, state in sync(registry, home, node, apply=True).items():
        print(f"{host}={state}")
    return 0


def audit_hosts(home: Path) -> dict[str, list[str]]:
    findings: dict[str, list[str]] = {}
    for host, path in host_paths(home).items():
        if not path.exists() or path.suffix == ".toml":
            continue
        try:
            document = json.loads(path.read_text(encoding="utf-8") or "{}")
        except json.JSONDecodeError:
            continue
        hits = find_plaintext_secrets(document.get("mcpServers", {}))
        if hits:
            findings[host] = hits
    return findings


def command_audit(home: Path) -> int:
    findings = audit_hosts(home)
    if not findings:
        print("no plaintext MCP credentials found in host configuration")
        return 0
    for host, hits in findings.items():
        print(f"{host}: {host_paths(home)[host]}")
        for hit in hits:
            print(f"  plaintext secret at mcpServers.{hit}")
    print("\nrun `mcp_sync.py scrub --approved` to move these into the keychain and remove them")
    return 1


def collect_plaintext_values(document: object, hits: list[str]) -> dict[str, str]:
    values: dict[str, str] = {}
    for hit in hits:
        cursor: object = document
        for part in hit.split("."):
            if isinstance(cursor, dict):
                cursor = cursor.get(part)
        if isinstance(cursor, str):
            values[hit] = cursor
    return values


def command_scrub(registry: dict, home: Path, approved: bool, env: dict) -> int:
    findings = audit_hosts(home)
    if not findings:
        print("nothing to scrub")
        return 0
    if not approved:
        return command_audit(home)

    account = env.get("USER", "")
    secret_sources = registry.get("secrets", {})
    keychain_by_env = {
        name: keychain_service(spec)
        for name, spec in secret_sources.items()
        if keychain_service(spec)
    }

    for host, hits in findings.items():
        path = host_paths(home)[host]
        document = json.loads(path.read_text(encoding="utf-8"))
        servers = document.get("mcpServers", {})
        values = collect_plaintext_values(servers, hits)

        for hit, value in values.items():
            leaf = hit.split(".")[-1]
            env_name = next((name for name in keychain_by_env if name.endswith(leaf.upper())), None)
            if env_name and not keychain_read(keychain_by_env[env_name], account):
                keychain_write(keychain_by_env[env_name], account, value)
                print(f"stored {env_name} in keychain service {keychain_by_env[env_name]}")

        # Managed entries never carry secrets, so removing unmanaged plaintext is
        # limited to the servers the registry now owns.
        preserved = {}
        for name, entry in servers.items():
            if is_managed(name):
                preserved[name] = entry
                continue
            if find_plaintext_secrets(entry):
                print(f"removed {host} server {name!r} (superseded by the shared registry)")
                continue
            preserved[name] = entry
        document["mcpServers"] = preserved
        shutil.copyfile(path, path.with_suffix(path.suffix + ".subrat-backup"))
        path.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
        print(f"scrubbed {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("status", "apply", "audit", "scrub"))
    parser.add_argument("--approved", action="store_true")
    parser.add_argument("--home", default=os.path.expanduser("~"))
    parser.add_argument("--node", default=shutil.which("node") or "node")
    parser.add_argument("--registry", default=str(REGISTRY_PATH))
    args = parser.parse_args(argv)

    registry = load_registry(Path(args.registry))
    home = Path(args.home)
    if args.action == "status":
        return command_status(registry, home, args.node, os.environ)
    if args.action == "audit":
        return command_audit(home)
    if args.action == "scrub":
        return command_scrub(registry, home, args.approved, os.environ)
    return command_apply(registry, home, args.node, args.approved)


if __name__ == "__main__":
    raise SystemExit(main())
