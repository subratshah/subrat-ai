#!/usr/bin/env node
// Locate the installed Claude Mem MCP server and run it on stdio.
// Cursor (and other hosts) reach this through bridge.mjs --server memory.

import { spawn } from "node:child_process";
import { existsSync, readdirSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";

function versionDirs(root) {
  try {
    return readdirSync(root)
      .filter((name) => /^\d/.test(name))
      .map((name) => join(root, name))
      .filter((path) => {
        try {
          return (
            statSync(path).isDirectory() &&
            !existsSync(join(path, ".orphaned_at")) &&
            existsSync(join(path, "scripts", "mcp-server.cjs"))
          );
        } catch {
          return false;
        }
      })
      .sort((a, b) => statSync(b).mtimeMs - statSync(a).mtimeMs);
  } catch {
    return [];
  }
}

function resolveServer() {
  const home = homedir();
  const claudeConfig = process.env.CLAUDE_CONFIG_DIR || join(home, ".claude");
  const candidates = [
    process.env.CLAUDE_MEM_MCP_SERVER,
    process.env.CLAUDE_PLUGIN_ROOT,
    process.env.PLUGIN_ROOT,
    // Upstream install paths still use thedotmack/claude-mem.
    ...versionDirs(join(claudeConfig, "plugins", "cache", "thedotmack", "claude-mem")),
    ...versionDirs(join(home, ".codex", "plugins", "cache", "claude-mem-local", "claude-mem")),
    ...versionDirs(join(home, ".codex", "plugins", "cache", "thedotmack", "claude-mem")),
    join(claudeConfig, "plugins", "marketplaces", "thedotmack", "plugin"),
  ].filter(Boolean);

  for (const root of candidates) {
    const direct = existsSync(root) && root.endsWith("mcp-server.cjs") ? root : null;
    if (direct) return direct;
    const nested = join(root, "plugin", "scripts", "mcp-server.cjs");
    if (existsSync(nested)) return nested;
    const flat = join(root, "scripts", "mcp-server.cjs");
    if (existsSync(flat)) return flat;
  }
  return null;
}

const script = resolveServer();
if (!script) {
  process.stderr.write(
    "memory: mcp-server.cjs not found. Install the Claude Mem plugin (thedotmack/claude-mem) and ensure its worker is available.\n",
  );
  process.exit(1);
}

const child = spawn(process.execPath, [script], {
  stdio: "inherit",
  windowsHide: true,
});
for (const signal of ["SIGTERM", "SIGINT", "SIGHUP"]) {
  process.on(signal, () => {
    try {
      child.kill(signal);
    } catch {
      /* ignore */
    }
  });
}
child.on("exit", (code, signal) => {
  if (signal) process.exit(1);
  process.exit(code == null ? 0 : code);
});
