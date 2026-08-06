CREATE TABLE schema_versions(version INTEGER UNIQUE NOT NULL, applied_at TEXT NOT NULL);
CREATE TABLE sdk_sessions(
  id INTEGER PRIMARY KEY,
  content_session_id TEXT NOT NULL,
  memory_session_id TEXT UNIQUE,
  project TEXT NOT NULL,
  platform_source TEXT NOT NULL,
  status TEXT NOT NULL
);
CREATE TABLE user_prompts(id INTEGER PRIMARY KEY, session_db_id INTEGER, prompt_text TEXT NOT NULL);
CREATE TABLE observations(id INTEGER PRIMARY KEY, memory_session_id TEXT NOT NULL, text TEXT);
CREATE TABLE session_summaries(id INTEGER PRIMARY KEY, memory_session_id TEXT NOT NULL, learned TEXT);
INSERT INTO schema_versions VALUES (40, '2026-08-06T00:00:00Z');
INSERT INTO sdk_sessions VALUES (1, 'claude-ready', 'memory-1', '/repo/a', 'claude', 'completed');
INSERT INTO sdk_sessions VALUES (2, 'codex-ready', 'memory-2', '/repo/b', 'codex', 'completed');
INSERT INTO sdk_sessions VALUES (3, 'claude-empty', 'memory-3', '/repo/c', 'claude', 'completed');
INSERT INTO user_prompts VALUES (1, 1, 'fixture text is never selected by the adapter');
INSERT INTO observations VALUES (1, 'memory-1', 'bounded observation');
INSERT INTO session_summaries VALUES (1, 'memory-2', 'bounded summary');
