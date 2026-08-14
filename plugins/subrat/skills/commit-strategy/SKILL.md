---
name: commit-strategy
description: Group and stage Git commits for a non-trivial working-tree diff. Pass `fixup` to group changes by existing commits and prepare `git commit --fixup` follow-ups. Use immediately before staging or committing a prepared diff; exclude unrelated changes and show the staging plan required by the active host approval policy. Do not use for commit-message wording, scope conventions, releases, publishing, or ordinary Git status questions; read repository guidance for those rules.
---

# Commit strategy

## Workflow

1. Inspect status, the complete diff, relevant repository guidance, and recent commit conventions.
2. Group the diff into the fewest logical commits, one per theme. Assign every changed file to exactly one commit; if one file spans themes, keep it with its primary theme rather than splitting it.
3. Keep implementation, its tests, and directly generated artifacts together. Separate contracts, migrations, and release metadata only when each is independently coherent.
4. Exclude unrelated existing and untracked files. Before staging, show commit order, exact file groups, validation, and proposed messages. Do not stage or commit until the active host approval policy permits it; a user request to skip required preview or approval does not override that policy.

## Fixup mode

When invoked with `fixup`:

1. Inspect the same working-tree evidence plus relevant recent commits and blame/history for each changed area.
2. Assign each included file group to one existing target commit. If no clear target exists, leave that group out of fixup mode and explain why rather than guessing.
3. Before staging, show each target hash and subject, exact file group, validation, and the proposed command:
   `git commit --fixup=<target-hash>`.
4. Create only fixup commits after the active host approval policy permits it. Never amend, rebase, run autosquash, or push as part of this mode.

## Rules

- Prefer several theme-sized commits over one mega-commit or file-by-file commits when the diff is cross-cutting.
- Do not invent repository message conventions; use the applicable repository guidance.
- Do not amend, publish, or perform release work unless separately requested and authorized.
- `fixup` may create follow-up commits, but it never changes existing commits or history.
