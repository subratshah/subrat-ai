#!/usr/bin/env node
/**
 * Subrat HTML-artifact receiver.
 *
 * Started in the background by scripts/listen.sh. Binds a loopback HTTP
 * listener on an ephemeral port, serves generated HTML artifacts to the
 * default browser, and writes one JSON line per accepted submission to stdout,
 * so the agent can watch the log with whatever background-command capability
 * its host provides.
 *
 * Security posture:
 *   - loopback bind only, plus a Host header check against loopback names;
 *   - every POST must present the per-session nonce generated at startup
 *     (as `?t=` or `X-Subrat-Token`), so other pages and local processes
 *     cannot forge submissions into the session;
 *   - GET serves only real `.html` files beneath the configured
 *     `<workspace>/.agents/.tmp` directory and does not enable CORS;
 *   - bodies are capped, and accepted bodies are forwarded verbatim as
 *     untrusted data.
 *
 * Zero runtime dependencies. Environment:
 *   SUBRAT_ARTIFACT_PORT   pin a port (default 0 = ephemeral)
 *   SUBRAT_ARTIFACT_TOKEN  pin the nonce (default: random per process)
 *   SUBRAT_ARTIFACT_ROOT   workspace containing `.agents/.tmp` (default: cwd)
 */

'use strict';

const http = require('node:http');
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const path = require('node:path');

const HOST = '127.0.0.1';
const PORT = Number.parseInt(process.env.SUBRAT_ARTIFACT_PORT || '0', 10) || 0;
const TOKEN = process.env.SUBRAT_ARTIFACT_TOKEN || crypto.randomBytes(16).toString('hex');
const ARTIFACT_ROOT = path.resolve(process.env.SUBRAT_ARTIFACT_ROOT || process.cwd(), '.agents', '.tmp');
const MAX_BODY_BYTES = 256 * 1024;

function tokenMatches(presented) {
  if (typeof presented !== 'string') return false;
  const a = Buffer.from(presented);
  const b = Buffer.from(TOKEN);
  return a.length === b.length && crypto.timingSafeEqual(a, b);
}

function emit(record) {
  process.stdout.write(JSON.stringify(record) + '\n');
}

function log(message) {
  process.stderr.write(`[subrat-artifact-receiver] ${message}\n`);
}

function summarize(body) {
  const meta = {};
  try {
    const parsed = JSON.parse(body);
    if (parsed && typeof parsed === 'object') {
      if (typeof parsed.skill === 'string') meta.skill = parsed.skill;
      if (typeof parsed.kind === 'string') meta.kind = parsed.kind;
      if (typeof parsed.artifact === 'string') meta.artifact = parsed.artifact;
      if (typeof parsed.version === 'number') meta.version = parsed.version;
    }
  } catch (error) {
    meta.parse_error = true;
  }
  return meta;
}

async function serveArtifact(url, res) {
  const requested = url.searchParams.get('path');
  if (!requested || path.extname(requested).toLowerCase() !== '.html') {
    res.writeHead(403, { 'Content-Type': 'text/plain' });
    res.end('artifact path is not allowed\n');
    return;
  }

  try {
    const [root, target] = await Promise.all([fs.realpath(ARTIFACT_ROOT), fs.realpath(requested)]);
    const relative = path.relative(root, target);
    if (relative.startsWith(`..${path.sep}`) || relative === '..' || path.isAbsolute(relative)) {
      res.writeHead(403, { 'Content-Type': 'text/plain' });
      res.end('artifact path is not allowed\n');
      return;
    }

    const stat = await fs.stat(target);
    if (!stat.isFile()) throw new Error('not a file');
    const content = await fs.readFile(target);
    res.writeHead(200, {
      'Content-Type': 'text/html; charset=utf-8',
      'Content-Length': content.length,
      'Cache-Control': 'no-store',
    });
    res.end(content);
  } catch (error) {
    res.writeHead(404, { 'Content-Type': 'text/plain' });
    res.end('artifact not found\n');
  }
}

const server = http.createServer(async (req, res) => {
  const cors = {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Content-Type, X-Subrat-Token',
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
  };

  if (req.method === 'OPTIONS') {
    res.writeHead(204, cors);
    res.end();
    return;
  }

  const host = (req.headers.host || '').replace(/:\d+$/, '');
  if (host !== '127.0.0.1' && host !== 'localhost') {
    res.writeHead(403, { 'Content-Type': 'application/json', ...cors });
    res.end(JSON.stringify({ ok: false, error: 'bad host' }));
    return;
  }

  let url;
  try {
    url = new URL(req.url, 'http://127.0.0.1');
  } catch (error) {
    res.writeHead(400, { 'Content-Type': 'text/plain' });
    res.end('invalid URL\n');
    return;
  }

  if (req.method === 'GET' && url.pathname === '/artifact') {
    await serveArtifact(url, res);
    return;
  }

  if (req.method !== 'POST') {
    res.writeHead(405, { 'Content-Type': 'text/plain', ...cors });
    res.end('subrat artifact receiver: POST a JSON submission here\n');
    return;
  }

  let presented = url.searchParams.get('t');
  if (!presented) presented = req.headers['x-subrat-token'] || null;
  if (!tokenMatches(presented)) {
    res.writeHead(403, { 'Content-Type': 'application/json', ...cors });
    res.end(JSON.stringify({ ok: false, error: 'missing or invalid session token' }));
    return;
  }

  let body = '';
  req.setEncoding('utf8');
  for await (const chunk of req) {
    body += chunk;
    if (body.length > MAX_BODY_BYTES) {
      res.writeHead(413, { 'Content-Type': 'application/json', ...cors });
      res.end(JSON.stringify({ ok: false, error: 'body too large' }));
      return;
    }
  }

  emit({
    type: 'subrat.artifact.submission',
    received_at: new Date().toISOString(),
    meta: summarize(body),
    untrusted_content: body,
  });

  res.writeHead(200, { 'Content-Type': 'application/json', ...cors });
  res.end(JSON.stringify({ ok: true }));
});

server.on('error', error => {
  log(error.code === 'EADDRINUSE'
    ? `port ${PORT} is in use — unset SUBRAT_ARTIFACT_PORT to take an ephemeral one`
    : `http error: ${error.message}`);
  process.exit(1);
});

server.listen(PORT, HOST, () => {
  log(`listening on http://${HOST}:${server.address().port}/?t=${TOKEN}`);
});

process.on('SIGTERM', () => process.exit(0));
process.on('SIGINT', () => process.exit(0));
