# subrat-ai agent guidance

## Purpose

Distribute the subrat plugin — reusable engineering workflows for planning, PRs, delivery, review, and testing — across Claude, Codex, Copilot, Cursor, and filesystem-based hosts.

## Layout and canonical ownership

- `plugins/subrat/skills/<name>/SKILL.md` — one canonical implementation per skill; adjacent `references/`, `scripts/`, `assets/` support a skill.
- `plugins/subrat/references/` — shared contracts.
- Host manifests: `plugins/subrat/{.claude-plugin,.codex-plugin,.cursor-plugin,.plugin}/plugin.json`.
- Marketplace manifests (repository root): `.claude-plugin/marketplace.json`, `.cursor-plugin/marketplace.json`.
- `plugins/subrat/scripts/tests/test_*.py` — shared script tests (two unittest modules plus SQL fixtures).

## Prerequisites

Python 3, Node.js, and a POSIX shell; individual skills may add prerequisites.

## Editing conventions

- Host-agnostic: one canonical implementation per skill with shared hooks, references, utilities, and MCP configuration.
- Keep skill changes with their canonical skill and adjacent resources.
- Update `plugins/subrat/references/` and host manifests when structure changes.
- Preserve host-agnostic behavior across all hosts.

## Validation

- Script tests: `python3 -m unittest discover -s plugins/subrat/scripts/tests -p "test_*.py"` from the repository root. Windows alternative: `py -m unittest discover -s plugins/subrat/scripts/tests -p "test_*.py"`.
- JSON manifests: parse after editing, e.g. `python3 -m json.tool plugins/subrat/.claude-plugin/plugin.json`.
- Scripts: focused tests or smoke checks only; no repository-wide build/lint command exists.