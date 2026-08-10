"""Tests for the shared MCP registry projection."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

import mcp_sync


def registry() -> dict:
    return {
        "defaults": {"hosts": ["claude", "codex", "copilot", "cursor"]},
        "servers": {
            "atlassian": {
                "enabled": True,
                "transport": "http",
                "url": "https://example.invalid/mcp",
                "headers": {"Authorization": "Bearer ${EXAMPLE_TOKEN}"},
                "tools": ["Atlassian_*"],
            },
            "github": {
                "enabled": True,
                "transport": "http",
                "url": "https://example.invalid/gh",
                "tools": ["*"],
                "hosts": ["claude"],
            },
            "off": {"enabled": False, "transport": "stdio", "command": "true"},
        },
    }


def test_disabled_servers_are_not_projected():
    assert set(mcp_sync.enabled_servers(registry())) == {"atlassian", "github"}


def test_host_scoping_is_respected():
    assert set(mcp_sync.servers_for_host(registry(), "cursor")) == {"atlassian"}
    assert set(mcp_sync.servers_for_host(registry(), "claude")) == {"atlassian", "github"}


def test_required_env_lists_placeholders():
    assert mcp_sync.required_env(registry()["servers"]["atlassian"]) == ["EXAMPLE_TOKEN"]


def test_rendered_host_entries_point_at_the_bridge_and_hide_secrets():
    entries = mcp_sync.render_json_host("cursor", registry(), "/usr/bin/node")
    assert list(entries) == ["subrat-atlassian"]
    entry = entries["subrat-atlassian"]
    assert entry["command"] == "/usr/bin/node"
    assert entry["args"] == [str(mcp_sync.BRIDGE_PATH), "--server", "atlassian"]
    assert "Bearer" not in json.dumps(entry)


def test_copilot_entries_declare_stdio_transport():
    entry = mcp_sync.render_json_host("copilot", registry(), "node")["subrat-atlassian"]
    assert entry["type"] == "stdio"
    assert entry["tools"] == ["*"]


def test_apply_preserves_unmanaged_servers(tmp_path: Path):
    path = tmp_path / "mcp.json"
    path.write_text(json.dumps({"mcpServers": {"mine": {"command": "keep"}}}), encoding="utf-8")
    entries = mcp_sync.render_json_host("cursor", registry(), "node")

    assert mcp_sync.write_json_config(path, "mcpServers", entries, apply=False) == "stale"
    assert mcp_sync.write_json_config(path, "mcpServers", entries, apply=True) == "written"

    written = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
    assert written["mine"] == {"command": "keep"}
    assert "subrat-atlassian" in written
    assert mcp_sync.write_json_config(path, "mcpServers", entries, apply=True) == "current"


def test_apply_removes_managed_servers_that_left_the_registry(tmp_path: Path):
    path = tmp_path / "mcp.json"
    stale = {"mcpServers": {"subrat-gone": {"command": "old"}, "keep": {"command": "x"}}}
    path.write_text(json.dumps(stale), encoding="utf-8")

    entries = mcp_sync.render_json_host("cursor", registry(), "node")
    mcp_sync.write_json_config(path, "mcpServers", entries, apply=True)

    written = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
    assert "subrat-gone" not in written
    assert "keep" in written


def test_codex_block_is_idempotent(tmp_path: Path):
    path = tmp_path / "config.toml"
    path.write_text('model = "gpt-5"\n', encoding="utf-8")
    block = mcp_sync.render_codex_block(registry(), "node", env={})

    assert mcp_sync.write_codex_config(path, block, apply=True) == "written"
    first = path.read_text(encoding="utf-8")
    assert 'model = "gpt-5"' in first
    assert '[mcp_servers."subrat-atlassian"]' in first

    assert mcp_sync.write_codex_config(path, block, apply=True) == "current"
    assert path.read_text(encoding="utf-8") == first


def test_codex_block_stays_parseable_and_unique_after_marker_loss(tmp_path: Path):
    tomllib = pytest.importorskip("tomllib")
    path = tmp_path / "config.toml"
    block = mcp_sync.render_codex_block(registry(), "node", env={})
    path.write_text('model = "gpt-5"\n', encoding="utf-8")
    mcp_sync.write_codex_config(path, block, apply=True)

    # Simulate a hand edit that deletes the opening marker but leaves the tables.
    damaged = path.read_text(encoding="utf-8").replace(mcp_sync.MANAGED_BEGIN + "\n", "")
    path.write_text(damaged, encoding="utf-8")

    assert mcp_sync.write_codex_config(path, block, apply=True) == "written"
    final = path.read_text(encoding="utf-8")
    assert final.count('[mcp_servers."subrat-atlassian"]') == 1
    parsed = tomllib.loads(final)
    assert parsed["model"] == "gpt-5"
    assert set(parsed["mcp_servers"]) == {"subrat-atlassian"}


def test_codex_apply_preserves_unmanaged_servers(tmp_path: Path):
    tomllib = pytest.importorskip("tomllib")
    path = tmp_path / "config.toml"
    path.write_text(
        'model = "gpt-5"\n\n[mcp_servers.figma]\nurl = "https://figma.invalid/mcp"\n',
        encoding="utf-8",
    )
    block = mcp_sync.render_codex_block(registry(), "node", env={})
    mcp_sync.write_codex_config(path, block, apply=True)

    parsed = tomllib.loads(path.read_text(encoding="utf-8"))
    assert parsed["mcp_servers"]["figma"]["url"] == "https://figma.invalid/mcp"
    assert "subrat-atlassian" in parsed["mcp_servers"]


def test_codex_runtime_env_is_rendered(tmp_path: Path):
    tomllib = pytest.importorskip("tomllib")
    reg = registry()
    reg["settings"] = {"NODE_EXTRA_CA_CERTS": "/tmp/ca.pem"}
    reg["runtime"] = {"env": ["NODE_EXTRA_CA_CERTS"]}
    path = tmp_path / "config.toml"
    mcp_sync.write_codex_config(path, mcp_sync.render_codex_block(reg, "node", env={}), apply=True)

    parsed = tomllib.loads(path.read_text(encoding="utf-8"))
    assert parsed["mcp_servers"]["subrat-atlassian"]["env"] == {"NODE_EXTRA_CA_CERTS": "/tmp/ca.pem"}


def test_runtime_env_skips_unset_values():
    reg = registry()
    reg["runtime"] = {"env": ["NODE_EXTRA_CA_CERTS"]}
    reg["settings"] = {"NODE_EXTRA_CA_CERTS": None}
    assert mcp_sync.runtime_env(reg, env={}) == {}
    assert mcp_sync.runtime_env(reg, env={"NODE_EXTRA_CA_CERTS": "/x.pem"}) == {
        "NODE_EXTRA_CA_CERTS": "/x.pem"
    }


def test_apply_requires_explicit_approval(tmp_path: Path):
    assert mcp_sync.command_apply(registry(), tmp_path, "node", approved=False) == 64
    assert not (tmp_path / ".cursor" / "mcp.json").exists()


def test_shipped_registry_is_valid():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    assert shipped["servers"]
    for name, entry in shipped["servers"].items():
        assert entry["transport"] in {"http", "stdio", "oauth"}, name
        for host in entry.get("hosts", []):
            assert host in mcp_sync.HOSTS, name


def test_shipped_registry_contains_no_plaintext_credentials():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    assert mcp_sync.find_plaintext_secrets(shipped["servers"]) == []


def test_every_placeholder_in_the_registry_has_a_declared_source():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    declared = set(shipped.get("secrets", {})) | set(shipped.get("settings", {}))
    for name, entry in shipped["servers"].items():
        assert set(mcp_sync.required_env(entry)) <= declared, name


def test_shipped_registry_declares_no_personal_or_org_identifiers():
    text = mcp_sync.REGISTRY_PATH.read_text(encoding="utf-8")
    for marker in ("<company>", "<company-inc>", "@<company>", "<user>", "<brand>"):
        assert marker not in text.lower(), marker


def test_settings_placeholders_are_empty_in_the_committed_registry():
    shipped = json.loads(mcp_sync.REGISTRY_PATH.read_text(encoding="utf-8"))
    assert all(value is None for value in shipped.get("settings", {}).values())


def test_local_overlay_supplies_machine_specific_values(tmp_path: Path):
    base = tmp_path / "servers.json"
    base.write_text(
        json.dumps({"settings": {"_MCP_URL": None}, "servers": {"a": {"url": "${_MCP_URL}"}}}),
        encoding="utf-8",
    )
    (tmp_path / "servers.local.json").write_text(
        json.dumps({"settings": {"_MCP_URL": "https://hub.invalid/mcp"}}), encoding="utf-8"
    )
    merged = mcp_sync.load_registry(base)
    assert merged["settings"]["_MCP_URL"] == "https://hub.invalid/mcp"
    assert merged["servers"]["a"]["url"] == "${_MCP_URL}"


def test_bridge_env_injects_non_secret_settings_into_host_entries():
    registry = {
        "settings": {
            "NODE_EXTRA_CA_CERTS": "/tmp/ca.pem",
        },
        "secrets": {},
        "runtime": {"env": ["NODE_EXTRA_CA_CERTS"]},
        "servers": {
            "": {
                "transport": "oauth",
                "url": "${_MCP_URL}",
                "mcpRemotePackage": "${_MCP_REMOTE}",
                "mcpRemoteStore": True,
            }
        },
        "defaults": {"hosts": ["cursor"]},
    }
    env = mcp_sync.bridge_env(registry, registry["servers"][""], {})
    assert env["_MCP_URL"] == "https://hub.invalid/mcp"
    assert env["_MCP_REMOTE"] == "@example/mcp-remote@latest"
    assert env["NODE_EXTRA_CA_CERTS"] == "/tmp/ca.pem"

    entries = mcp_sync.render_json_host("cursor", registry, "node", {})
    assert entries["subrat-"]["env"]["_MCP_URL"] == "https://hub.invalid/mcp"
    assert entries["subrat-"]["env"]["_MCP_REMOTE"] == "@example/mcp-remote@latest"


def test__hub_uses_oauth_not_user_key_headers():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    = shipped["servers"][""]
    assert ["transport"] == "oauth"
    assert "headers" not in 
    assert ["mcpRemotePackage"] == "${_MCP_REMOTE}"
    assert ["mcpRemoteStore"] is True
    assert "MCP_HUB_TOKEN" not in shipped.get("secrets", {})


def test_settings_satisfy_resolvability():
    assert mcp_sync.resolvable("X", {}, {}, None, {"X": "value"}) is True
    assert mcp_sync.resolvable("X", {}, {}, None, {"X": None}) is False


def test_shipped_registry_covers_the_core_connections():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    assert {"slack", "github", "atlassian", "datadog", "memory"} <= set(
        shipped["servers"]
    )


def test_memory_is_cursor_only_stdio_bridge():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    entry = shipped["servers"]["memory"]
    assert entry["transport"] == "stdio"
    assert entry["hosts"] == ["cursor"]
    assert entry["args"] == ["./memory-launch.mjs"]
    assert "memory" in mcp_sync.servers_for_host(shipped, "cursor")
    assert "memory" not in mcp_sync.servers_for_host(shipped, "claude")
    assert mcp_sync.managed_name("memory") == "subrat-memory"


def test_official_vendor_servers_are_delivered_natively():
    """Slack, Atlassian, and Datadog pin OAuth redirect URIs to registered clients, so a
    localhost bridge cannot complete their flows. Each host must own the session."""
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    for name in ("slack", "atlassian", "datadog"):
        entry = shipped["servers"][name]
        assert entry["delivery"] == "native", name
        assert entry["url"].startswith("https://mcp."), name
        assert entry["tools"] == ["*"], name
        assert "headers" not in entry, name


def test_native_servers_are_rendered_as_direct_urls():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    entries = mcp_sync.render_json_host("claude", shipped, "node")
    assert entries["subrat-slack"] == {
        "type": "http",
        "url": "https://mcp.slack.com/mcp",
    }
    assert entries["subrat-datadog"] == {
        "type": "http",
        "url": "https://mcp.datadoghq.com/api/unstable/mcp-server/mcp",
    }
    assert "command" not in entries["subrat-slack"]
    assert entries["subrat-"]["command"] == "node"

    codex = mcp_sync.render_codex_block(shipped, "node")
    parsed = tomllib.loads(codex.replace(mcp_sync.MANAGED_BEGIN, "").replace(mcp_sync.MANAGED_END, ""))
    assert parsed["mcp_servers"]["subrat-atlassian"] == {
        "url": "https://mcp.atlassian.com/v1/mcp",
    }
    assert parsed["mcp_servers"]["subrat-datadog"] == {
        "url": "https://mcp.datadoghq.com/api/unstable/mcp-server/mcp",
    }
    assert parsed["mcp_servers"]["subrat-"]["command"] == "node"


def test_hosts_without_native_remote_oauth_still_get_slack_and_jira():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    names = set(mcp_sync.servers_for_host(shipped, "copilot"))
    assert "slack" not in names
    assert "" in names


def test_removed_integrations_stay_out_of_the_registry():
    shipped = mcp_sync.load_registry(mcp_sync.REGISTRY_PATH)
    assert {"harness", "sonarqube", "hub-all"} & set(shipped["servers"]) == set()
    text = mcp_sync.REGISTRY_PATH.read_text(encoding="utf-8").lower()
    assert "harness" not in text
    assert "sonarqube" not in text


def test_plaintext_detection_flags_values_but_ignores_placeholders():
    document = {
        "good": {"env": {"API_TOKEN": "${API_TOKEN}"}},
        "bad": {"env": {"API_TOKEN": "literal-value"}},
        "masked": {"headers": {"Authorization": "******"}},
    }
    assert mcp_sync.find_plaintext_secrets(document) == ["bad.env.API_TOKEN"]


def test_audit_reports_hosts_holding_plaintext_credentials(tmp_path: Path):
    cursor = tmp_path / ".cursor"
    cursor.mkdir()
    (cursor / "mcp.json").write_text(
        json.dumps({"mcpServers": {"x": {"env": {"SOME_TOKEN": "leaked"}}}}), encoding="utf-8"
    )
    findings = mcp_sync.audit_hosts(tmp_path)
    assert findings == {"cursor": ["x.env.SOME_TOKEN"]}
    assert mcp_sync.command_audit(tmp_path) == 1


def test_audit_is_clean_when_only_placeholders_remain(tmp_path: Path):
    cursor = tmp_path / ".cursor"
    cursor.mkdir()
    (cursor / "mcp.json").write_text(
        json.dumps({"mcpServers": {"x": {"env": {"SOME_TOKEN": "${SOME_TOKEN}"}}}}), encoding="utf-8"
    )
    assert mcp_sync.audit_hosts(tmp_path) == {}
    assert mcp_sync.command_audit(tmp_path) == 0


def test_scrub_requires_approval_and_leaves_the_file_untouched(tmp_path: Path):
    cursor = tmp_path / ".cursor"
    cursor.mkdir()
    path = cursor / "mcp.json"
    original = json.dumps({"mcpServers": {"x": {"env": {"SOME_TOKEN": "leaked"}}}})
    path.write_text(original, encoding="utf-8")

    assert mcp_sync.command_scrub(registry(), tmp_path, approved=False, env={}) == 1
    assert path.read_text(encoding="utf-8") == original


def test_scrub_removes_plaintext_servers_and_keeps_clean_ones(tmp_path: Path):
    cursor = tmp_path / ".cursor"
    cursor.mkdir()
    path = cursor / "mcp.json"
    path.write_text(
        json.dumps(
            {
                "mcpServers": {
                    "leaky": {"env": {"SOME_TOKEN": "leaked"}},
                    "clean": {"command": "node"},
                    "subrat-atlassian": {"command": "node"},
                }
            }
        ),
        encoding="utf-8",
    )

    assert mcp_sync.command_scrub(registry(), tmp_path, approved=True, env={"USER": "t"}) == 0
    servers = json.loads(path.read_text(encoding="utf-8"))["mcpServers"]
    assert set(servers) == {"clean", "subrat-atlassian"}
    assert mcp_sync.audit_hosts(tmp_path) == {}


def test_resolvable_prefers_the_environment(tmp_path: Path):
    assert mcp_sync.resolvable("TOK", {"TOK": "v"}, {}) is True
    assert mcp_sync.resolvable("TOK", {}, {}) is False
    assert mcp_sync.resolvable("TOK", {}, {"TOK": {"command": ["definitely-not-a-binary"]}}) is False
    assert mcp_sync.resolvable("TOK", {}, {"TOK": {"command": ["sh"]}}) is True
