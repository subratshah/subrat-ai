"""Behavioural tests for the shared MCP bridge (executed through node)."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

import mcp_sync

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")


def run_node(script: str) -> dict:
    result = subprocess.run(
        [NODE, "--input-type=module", "-e", script],
        capture_output=True,
        text=True,
        check=False,
        cwd=mcp_sync.PLUGIN_ROOT,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


HEADER = (
    f'import {{ expandSecrets, makeResolver, oauthLaunch, toCommand }} '
    f'from "{mcp_sync.BRIDGE_PATH}";'
)


def test_keychain_lookup_uses_the_os_account_when_user_is_missing():
    out = run_node(
        HEADER
        + """
const oldUser = process.env.USER;
process.env.USER = "";
const command = toCommand({ keychain: "example" });
process.env.USER = oldUser;
console.log(JSON.stringify({ account: command[3] }));
"""
    )
    assert out["account"]


def test_secrets_expand_from_environment():
    out = run_node(
        HEADER
        + """
const config = expandSecrets(
  { headers: { Authorization: "Bearer ${TOK}" }, args: ["--x", "${TOK}"] },
  makeResolver({ TOK: "s3cret" }),
);
console.log(JSON.stringify(config));
"""
    )
    assert out["headers"]["Authorization"] == "Bearer s3cret"
    assert out["args"] == ["--x", "s3cret"]


def test_secrets_fall_back_to_a_command_and_are_cached():
    out = run_node(
        HEADER
        + """
let calls = 0;
const resolver = makeResolver({}, { TOK: ["echo", "from-command"] }, () => {
  calls += 1;
  return "from-command\\n";
});
const first = expandSecrets("${TOK}", resolver);
const second = expandSecrets("${TOK}", resolver);
console.log(JSON.stringify({ first, second, calls }));
"""
    )
    assert out["first"] == "from-command"
    assert out["second"] == "from-command"
    assert out["calls"] == 1


def test_missing_secret_without_command_fails_loudly():
    out = run_node(
        HEADER
        + """
let message = null;
try {
  expandSecrets("${NOPE}", makeResolver({}));
} catch (error) {
  message = error.message;
}
console.log(JSON.stringify({ message }));
"""
    )
    assert "NOPE" in out["message"]


def test_bridge_rejects_an_unknown_server(tmp_path: Path):
    result = subprocess.run(
        [NODE, str(mcp_sync.BRIDGE_PATH), "--server", "does-not-exist"],
        capture_output=True,
        text=True,
        check=False,
        input="",
    )
    assert result.returncode == 2
    assert "unknown server" in result.stderr


def test_oauth_launch_uses_corp_package_and_store_flag():
    out = run_node(
        HEADER
        + """
const launch = oauthLaunch({
  url: "https://hub.invalid/mcp",
  mcpRemotePackage: "@example/mcp-remote@1.2.3",
  mcpRemoteStore: true,
});
console.log(JSON.stringify(launch));
"""
    )
    assert out["command"] == "npx"
    assert out["args"] == [
        "-y",
        "@example/mcp-remote@1.2.3",
        "https://hub.invalid/mcp",
        "--store",
    ]


def test_oauth_launch_defaults_to_public_mcp_remote():
    out = run_node(
        HEADER
        + """
console.log(JSON.stringify(oauthLaunch({ url: "https://hub.invalid/mcp" })));
"""
    )
    assert out["args"] == ["-y", "mcp-remote@latest", "https://hub.invalid/mcp"]
