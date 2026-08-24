---
name: plugin-force-update
description: Refresh Subrat plugin installations or preview and apply the central cross-host skill catalog, only when the user explicitly requests an update.
---

# Plugin force update

This changes local host state only after a mode-specific preview and explicit approval. Read [the
host refresh contract](references/host-refresh.md) before inspection or any host command.

The user-facing modes are `remote plugin`, `local repo`, `symlink directory`, and `skill catalog`.
Honor a mode explicitly named in the request. Otherwise ask the user to choose one before preflight
or preview. Internal script commands are implementation details, not additional user-facing modes.

For `skill catalog`, automatically inspect the current topology and preview exactly one of
`bootstrap`, `reconcile`, `repair`, or a user-requested `rollback`. Never ask the user to choose among
those internal operations. Show the complete deterministic plan and its fingerprint, then require the
exact approval response specified in the contract before applying that fingerprinted plan. If the
inventory or filesystem changes before apply, discard the plan, preview a new fingerprint, and ask
again.

For `remote plugin`, `local repo`, or `symlink directory`, resolve host scope after mode selection. If
the request targets Claude or does not name hosts, ask: `Also sync every compatible Claude-installed
plugin—including Subrat—to Codex and Copilot?` A yes enables the cross-host plugin sync defined in the
contract; a no keeps the requested Subrat-only refresh. When the request already asks for all
compatible Claude plugins in Codex and Copilot, treat that as yes without asking again. Never mutate
an unselected host.

If the user asks only what would change, provide the selected-mode preview and stop.
