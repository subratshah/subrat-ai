# subrat-ai

Agent-agnostic engineering workflows for pull requests, planning, delivery tracking, review, and testing.

`plugins/subrat/skills/` contains the one canonical implementation of each workflow. Host manifests provide discovery only; they never copy skill content.

## Start here

- Install the `subrat` plugin through your host's marketplace format, then begin a new session.
- Run `setup` once per project to create project configuration. Its global-guidance mode links one existing supported global guidance file to another; it never promotes repository-local guidance to global scope.
- Browse the full workflow catalog, capability requirements, and invocation guidance in [the plugin README](plugins/subrat/README.md).

## Repository layout

- `plugins/subrat/skills/` — canonical workflows
- `plugins/subrat/agents/` — specialist review agents
- `plugins/subrat/references/` — shared contracts and fallbacks
- `plugins/subrat/evals/` — trigger and behavior fixtures
- `plugins/subrat/skill-catalog.json` — public workflow metadata
- `plugins/subrat/scripts/plugin_maintenance.py` — static consistency checks and generated catalog maintenance

## Development

```bash
python3 plugins/subrat/scripts/plugin_maintenance.py check
python3 plugins/subrat/scripts/plugin_maintenance.py docs --write
```

`plugins/subrat/VERSION` is authoritative. Public renames and removals require a migration note in the root `CHANGELOG.md`.
