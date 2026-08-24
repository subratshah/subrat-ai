---
name: setup
description: Perform initial Subrat plugin, guidance, or project configuration without owning skill catalog reconciliation.
---

# Setup

| Request | Action |
| --- | --- |
| `--global-guidance` | Install approved single-file native guidance links. |
| `--local-hosts` | Bootstrap Subrat-only local plugin discovery after explicit approval. |
| Setup or reconfigure a project | Collect and write validated non-sensitive project identifiers once. |
| Skill catalog or cross-host skill fan-out | Route to `plugin-force-update` mode `skill catalog`; setup does not preview, dispatch, or apply it. |
| Neither | Explain the setup modes and ask which is needed. |

Read [the applicable setup mode](references/setup-modes.md) before acting. Never overwrite existing
project configuration without explicit confirmation (unless `--reset` was passed). `--local-hosts`
must not create, remove, or reconcile per-skill links in any host directory.
