# Routed result contract

Every routed capability returns one result:

```yaml
status: completed | partial | blocked | approval-required
artifacts: {}
evidence: []
limitations: []
suggestedNext: []
```

- `completed`: requested read-only outcome or explicitly approved mutation was verified.
- `partial`: useful verified output exists, but named evidence or capability is unavailable.
- `blocked`: no defensible result can be produced without new input, capability, or authority.
- `approval-required`: an exact mutation is ready for user review; nothing was applied.

Evidence names its source and observation. Limitations identify missing or stale evidence. Suggested
next capabilities are never invoked automatically.

Never use completion status for a dispatched, queued, drafted, or proposed action.

## Canonical presentation

Render exactly one matching result label:

- `✅ Completed`
- `⚠️ Partial`
- `⛔ Blocked`
- `⏸ Approval required`

Prefix each uninvoked `suggestedNext` item with `💡`. The label summarizes the structured result; it
does not replace the evidence, limitations, or exact approval scope.
