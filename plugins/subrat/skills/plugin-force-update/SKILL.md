---
name: plugin-force-update
description: Refresh the installed Subrat plugin across hosts so newly added skills are discoverable, only when the user explicitly requests an update.
---

# Plugin force update

This changes local host state only after a method-specific preview and explicit approval. Read [the
host refresh contract](references/host-refresh.md) before inspection or any host command.

When the request explicitly names `remote plugin`, `local repo`, or `symlink directory`, use that
method. Otherwise, ask the user to choose one of those three methods before preflight or preview.
If the user asks only what would change, provide the selected-method preview and stop.
