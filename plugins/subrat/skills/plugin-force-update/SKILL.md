---
name: plugin-force-update
description: Refresh the installed Subrat plugin across hosts so newly added skills are discoverable, only when the user explicitly requests an update.
---

# Plugin force update

This changes local host state only after a preview and explicit approval. Read [the host refresh
contract](references/host-refresh.md) before inspection or any host command. If the user asks only
what would change, provide the preview and stop.
