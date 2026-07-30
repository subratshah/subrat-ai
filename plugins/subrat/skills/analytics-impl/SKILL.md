---
name: analytics-impl
description: Map an analytics specification to code and implement selected events after approval.
---

# Analytics implementation

Map an analytics specification to exact implementation locations before changing code.

## Workflow

1. Accept a local specification or Confluence page plus an optional iOS reference path.
2. If Confluence access is unavailable, ask for an exported or pasted copy. Continue only with clearly identified source material; never invent events or properties.
3. Parse event names, properties, values, and trigger conditions.
4. Inspect current implementation conventions and map every event to its event type, interface, implementation, no-op implementation, wiring, and tests.
5. Optionally compare names and values with the iOS implementation.
6. Present a table mapping each specification item to exact files and intended changes.
7. Ask whether to implement all items, selected items, keep the map only, or abort.
8. Write only the approved items, verify compilation and focused tests, and report remaining gaps.

## Rules

- The mapping phase is read-only.
- Never write before explicit approval.
- Follow existing project conventions and never commit or push.
- If code search or build execution is unavailable, report the limitation and return the best verified partial map.
