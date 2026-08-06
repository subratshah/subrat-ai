---
name: ship
description: Deliver one approved, cohesive repository change from root-cause inspection through focused verification, one repair pass, and a local commit. Use when Captain selects a single implementation task or the user explicitly asks for a scoped local delivery without parallel work or publication.
metadata: '{"subratRouting":{"family":"delivery","evalPath":"evals/ship","status":"stable","modes":[{"name":"deliver","intents":["ship-task","deliver-change"],"operation":"implement","accepts":["request","repository"],"produces":["code-change"],"requiresArtifacts":[],"requiredCapabilities":["vcs.read","vcs.write","workspace.write","build.run"],"mutation":"approval-gated","cost":"high","outputContract":"result-envelope","entrypoint":"public","domains":["delivery"],"concerns":["correctness","mutation-safety","tests"]}],"catalogDescription":"Deliver one approved cohesive repository change through verification, one repair pass, and a local commit."}}'
---

# Ship

Execute one approved delivery packet. Read `../../references/delivery-contract.md` and
`../../references/result-contract.md` first.

## Workflow

1. Verify the packet's goal, acceptance criteria, owned paths, exclusions, checks, repair budget,
   commit intent, and exact local approval. Return `approval-required` when any mutation authority is
   absent or changed.
2. Inspect the target, relevant guidance, and every caller needed to find the root cause. Stop when
   the required evidence is unavailable.
3. Check workspace ownership. Use Treehouse only when the packet requires isolation; otherwise keep
   the current workspace and preserve unrelated changes.
4. Apply the smallest in-scope change. Add the smallest runnable regression check for non-trivial
   behavior.
5. Run the packet's focused checks and the selected read-only review capability. Record direct
   output; do not treat a review assertion as evidence without checking it.
6. When an accepted in-scope finding remains, make one repair pass and rerun affected checks and
   review. On another failure, scope change, or unavailable required capability, return `partial` or
   `blocked` without staging.
7. Show the final scoped diff. Stage only packet-owned files, create the approved new local commit,
   and verify its identity.
8. Return one result envelope with changed paths, checks, review outcome, commit identity,
   limitations, and suggested next actions.

## Rules

- Do not dispatch parallel mutating workers; Captain selects Fleet when real parallelism exists.
- Do not amend, push, open pull requests, publish, or update external systems.
- Do not add paths or behavior outside the packet. Return control to Captain for a revised route.
- Do not commit when unrelated edits cannot be separated safely.
