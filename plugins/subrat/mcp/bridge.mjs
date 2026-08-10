#!/usr/bin/env node
// Subrat MCP bridge: exposes one registry entry as a stdio MCP server for any host.
// Upstream may be streamable HTTP or stdio. The complete MCP surface is forwarded;
// secrets stay in the environment and are never written into host configuration files.

import { execFileSync, spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { existsSync, readFileSync } from "node:fs";
import { userInfo } from "node:os";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const DEFAULT_REGISTRY = resolve(HERE, "servers.json");

// Machine-specific values (endpoints, account and org identifiers) live beside the
// shared registry in a gitignored overlay so the committed file stays impersonal.
export function localOverlayPath(registryPath) {
  return registryPath.replace(/\.json$/, ".local.json");
}

export function deepMerge(base, overlay) {
  if (!overlay || typeof overlay !== "object" || Array.isArray(overlay)) return overlay ?? base;
  if (!base || typeof base !== "object" || Array.isArray(base)) return overlay;
  const merged = { ...base };
  for (const [key, value] of Object.entries(overlay)) {
    merged[key] = key in base ? deepMerge(base[key], value) : value;
  }
  return merged;
}

function parseArgs(argv) {
  const out = { registry: DEFAULT_REGISTRY, server: null };
  for (let i = 0; i < argv.length; i += 1) {
    if (argv[i] === "--server") out.server = argv[++i];
    else if (argv[i] === "--registry") out.registry = resolve(argv[++i]);
    else if (!out.server) out.server = argv[i];
  }
  return out;
}

function die(message) {
  process.stderr.write(`subrat-mcp-bridge: ${message}\n`);
  process.exit(2);
}

export function loadRegistry(registryPath) {
  const base = JSON.parse(readFileSync(registryPath, "utf8"));
  const overlayPath = localOverlayPath(registryPath);
  if (!existsSync(overlayPath)) return base;
  return deepMerge(base, JSON.parse(readFileSync(overlayPath, "utf8")));
}

// Secrets resolve from the environment first, then from an optional resolver spec
// (a keychain lookup or a command such as `gh auth token`) so credentials never
// have to be exported or written into host configuration files.
export function toCommand(spec) {
  if (Array.isArray(spec)) return spec;
  if (spec && typeof spec === "object" && spec.keychain) {
    const account = spec.account || process.env.USER || userInfo().username;
    return ["security", "find-generic-password", "-a", account, "-s", spec.keychain, "-w"];
  }
  if (spec && typeof spec === "object" && Array.isArray(spec.command)) return spec.command;
  return null;
}

export function makeResolver(env, secretSources = {}, run = defaultRun, settings = {}) {
  const cache = new Map();
  return (name) => {
    if (env[name]) return env[name];
    if (settings[name]) return settings[name];
    if (cache.has(name)) return cache.get(name);
    const command = toCommand(secretSources[name]);
    if (!command) {
      throw new Error(
        `missing value for ${name}: set $${name}, add it to servers.local.json, or declare a secret source`,
      );
    }
    let value;
    try {
      value = run(command).trim();
    } catch (error) {
      throw new Error(`secret source for ${name} failed: ${error.message.split("\n")[0]}`);
    }
    if (!value) throw new Error(`secret source for ${name} produced no output`);
    cache.set(name, value);
    return value;
  };
}

function defaultRun(command) {
  const [binary, ...rest] = command;
  return execFileSync(binary, rest, { encoding: "utf8" });
}

export function expandSecrets(value, resolve_) {
  const resolver = typeof resolve_ === "function" ? resolve_ : makeResolver(resolve_);
  if (typeof value === "string") {
    return value.replace(/\$\{([A-Z0-9_]+)\}/g, (whole, name) => resolver(name));
  }
  if (Array.isArray(value)) return value.map((item) => expandSecrets(item, resolver));
  if (value && typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value).map(([key, item]) => [key, expandSecrets(item, resolver)]),
    );
  }
  return value;
}

// Upstream transports ---------------------------------------------------------

function parseBody(contentType, text) {
  if (!text) return null;
  if (contentType.includes("text/event-stream")) {
    const payloads = text
      .split(/\r?\n/)
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trim())
      .filter(Boolean);
    if (!payloads.length) return null;
    return JSON.parse(payloads[payloads.length - 1]);
  }
  return JSON.parse(text);
}

function httpUpstream(config) {
  let sessionId = null;
  return {
    async send(message) {
      const headers = {
        "Content-Type": "application/json",
        Accept: "application/json, text/event-stream",
        ...(config.headers || {}),
      };
      if (sessionId) headers["mcp-session-id"] = sessionId;
      const response = await fetch(config.url, {
        method: "POST",
        headers,
        body: JSON.stringify(message),
      });
      const returned = response.headers.get("mcp-session-id");
      if (returned) sessionId = returned;
      const text = await response.text();
      if (!response.ok) {
        throw new Error(`upstream HTTP ${response.status}: ${text.slice(0, 300)}`);
      }
      return parseBody(response.headers.get("content-type") || "", text);
    },
    close() {},
  };
}

function stdioUpstream(config) {
  const child = spawn(config.command, config.args || [], {
    stdio: ["pipe", "pipe", "inherit"],
    env: { ...process.env, ...(config.env || {}) },
  });
  child.on("error", (error) => die(`failed to start upstream: ${error.message}`));
  const pending = new Map();
  createInterface({ input: child.stdout }).on("line", (line) => {
    if (!line.trim()) return;
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      return;
    }
    const resolver = pending.get(message.id);
    if (resolver) {
      pending.delete(message.id);
      resolver(message);
    }
  });
  return {
    send(message) {
      child.stdin.write(`${JSON.stringify(message)}\n`);
      if (message.id === undefined || message.id === null) return Promise.resolve(null);
      return new Promise((resolvePending) => pending.set(message.id, resolvePending));
    },
    close() {
      child.kill();
    },
  };
}

// requires its corp package plus --store; set mcpRemotePackage / mcpRemoteStore
// on the registry entry (package name lives in servers.local.json so the committed
// registry stays free of org identifiers).
export function oauthLaunch(config) {
  const pkg =
    config.mcpRemotePackage || `mcp-remote@${config.mcpRemoteVersion || "latest"}`;
  return {
    command: config.command || "npx",
    args:
      config.args ||
      ["-y", pkg, config.url, ...(config.mcpRemoteStore ? ["--store"] : [])],
    env: config.env,
  };
}

function oauthUpstream(config) {
  return stdioUpstream(oauthLaunch(config));
}

function makeUpstream(config) {
  if (config.transport === "stdio") return stdioUpstream(config);
  if (config.transport === "oauth") return oauthUpstream(config);
  return httpUpstream(config);
}

function write(message) {
  process.stdout.write(`${JSON.stringify(message)}\n`);
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args.server) die("usage: bridge.mjs --server <name> [--registry <path>]");

  const registry = loadRegistry(args.registry);
  const entry = registry.servers?.[args.server];
  if (!entry) die(`unknown server "${args.server}" in ${args.registry}`);

  let config;
  try {
    config = expandSecrets(
      entry,
      makeResolver(process.env, registry.secrets || {}, defaultRun, registry.settings || {}),
    );
  } catch (error) {
    die(`${args.server}: ${error.message}`);
  }

  // Resolve ./ paths in stdio args against this bridge directory so hosts can
  // spawn the bridge from any cwd without absolute paths in servers.json.
  if (config.transport === "stdio" && Array.isArray(config.args)) {
    config = {
      ...config,
      args: config.args.map((argument) =>
        typeof argument === "string" && argument.startsWith("./")
          ? resolve(HERE, argument)
          : argument,
      ),
    };
  }

  const upstream = makeUpstream(config);
  process.on("exit", () => upstream.close());

  createInterface({ input: process.stdin }).on("line", async (line) => {
    if (!line.trim()) return;
    let request;
    try {
      request = JSON.parse(line);
    } catch {
      return;
    }
    try {
      const response = await upstream.send(request);
      if (request.id === undefined || request.id === null || !response) return;
      write(response);
    } catch (error) {
      if (request.id === undefined || request.id === null) return;
      write({
        jsonrpc: "2.0",
        id: request.id,
        error: { code: -32000, message: `subrat bridge: ${error.message}` },
      });
    }
  });
}

if (process.argv[1] && fileURLToPath(import.meta.url) === resolve(process.argv[1])) {
  main();
}
