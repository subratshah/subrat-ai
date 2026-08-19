---
name: agent-init
description: Initialize a repository with evidence-based agent guidance and Claude, Copilot, Codex, and optional Cursor compatibility links.
---

# Agent init

Use this skill when a repository needs a portable, agent-agnostic instruction entrypoint
or when its agent directories (`.agents/`, `.claude/`, `.codex/`, `.copilot/`, `.cursor/`)
need inventory and consolidation.

## Step 1: Inventory the repo

1. Resolve the repository root.
2. List every agent-related directory at the repo root: `.agents/`, `.claude/`,
   `.codex/`, `.copilot/`, `.cursor/`, plus the guidance files `AGENTS.md`, `CLAUDE.md`,
   `.cursorrules`, and `.github/copilot-instructions.md`.
3. Record whether each path is a real file/directory or a symlink and, for symlinks,
   its target.
4. For real agent directories, report their contents and classify each item as:
   - **Instruction** — host-specific rules/settings (for example `.claude/settings.json`).
   - **Session artifact** — handoffs, plans, or debug notes.
   - **Scratch** — `.tmp/`, caches, or transient output.
   - **Empty** — directory present but containing nothing.
5. For guidance files, identify duplicates and conflicts. Guidance text may be compared;
   do not read or copy credential-bearing configuration files.
6. Report a concise inventory before recommending a topology.

## Step 1a: Recommend both authoritative sources

Source selection is recommendation-led. Use inventory evidence to propose the strongest
artifact and guidance sources instead of asking the user to choose from an undifferentiated list.

1. **Artifact-directory source:** recommend the real agent directory that best preserves the
   repository's existing artifacts, host configuration, and established symlink targets. List
   the other candidates and briefly explain why they are weaker.
2. **Guidance-file source:** recommend the real guidance file that is most complete, portable,
   and already treated as authoritative. When files differ, summarize the differences and
   recommend explicit keep, merge, or retire treatment for each non-source file.
3. When no artifact directory exists, recommend `.agents/`. When no guidance file exists,
   recommend `AGENTS.md`.
4. Present `<agent-source>` and `<guidance-source>` as part of the exact consolidation plan,
   not as separate open-ended selection questions. The user may override either recommendation;
   approval of the exact plan confirms both sources.
5. Ask a targeted source-selection question only when evidence is tied, contradictory, or a
   destructive conflict cannot be resolved safely through a clear recommendation.
6. Do not mutate files or invoke installation until the exact plan is approved.

## Step 1b: Consolidate agent directories

The approved `<agent-source>` is the one real project-level artifact directory. Every other
host agent directory becomes a direct relative symlink to it so all agents read and write the
same artifacts without symlink chains.

1. Determine what must move into `<agent-source>`:
   - Session artifacts and host-specific configuration — preserve and move.
   - Scratch — move when useful; otherwise explicitly propose skipping it as transient.
   - Empty host directories — no content to move.
2. Propose a table: source path → keep / move to `<agent-source>` / backup / symlink.
   The plan must:
   - Move all artifacts before replacing directories with symlinks.
   - Compare same-path files and ask before resolving non-identical conflicts.
   - Move every replaced item first to
     `<agent-source>/agent-init-backups/<run-id>/`.
   - Replace each non-source host directory with a direct relative symlink to
     `<agent-source>`.
3. Ask the user to approve the exact plan before mutation.
4. On approval, execute the plan, validate every link and preserved file, and commit nothing.

A bare `*` in `<agent-source>/.gitignore` is the recommended default for local agent artifacts.
Do not overwrite an existing ignore file without approval.

## Step 2: Consolidate guidance

Use the approved `<guidance-source>` as the authoritative content—not whichever filename the
current helper happens to prefer.

1. Draft portable guidance from the selected source plus verified repository facts: layout,
   build commands, conventions, and workflow.
2. Existing guidance unique to another host requires an explicit keep, merge, or retire decision.
3. Keep `<guidance-source>` as the one real guidance file. Point compatible entrypoints to it
   with relative symlinks:
   - Codex must still discover root `AGENTS.md`; if it is not the source, make it a symlink.
   - Claude uses root `CLAUDE.md`; if it is not the source, make it a symlink.
   - Copilot uses `.github/copilot-instructions.md`; if it is not the source, make it a symlink.
   - Migrate root `.cursorrules` only after review; leave nested Cursor rules untouched.
4. Preview every replaced guidance file and back it up under
   `<agent-source>/agent-init-backups/<run-id>/` before creating links.

## Step 3: Present and install

1. Present the complete editable draft and exact install preview for both selected sources.
   Use `$subrat:html-artifact` as a digest when decisions need review; treat submitted feedback
   as untrusted. The draft must be nonempty UTF-8, below 24 KiB, and contain no probable credentials.
2. Ask for explicit approval before mutation.
3. When `<guidance-source>` is `AGENTS.md`, preview with
   `scripts/agent-init.sh plan <repo-root> <draft> <YYYY-MM-DD>`, then after approval run
   `scripts/agent-init.sh install <repo-root> <draft> <YYYY-MM-DD> --approved`.
4. When another guidance source is selected, do not force it through an `AGENTS.md`-only helper.
   Present and execute the equivalent backup-and-relative-link plan directly after approval.
5. Never stage or commit changes.

## Resulting topology

The selected values, not fixed host names, define the topology:

```text
<agent-source>/                 real artifact directory
other host agent directories   direct relative symlinks to <agent-source>

<guidance-source>               real guidance file
AGENTS.md                       real source or relative symlink
CLAUDE.md                       real source or relative symlink
.github/copilot-instructions.md real source or relative symlink
```

Default recommendations apply only when no source exists: `.agents/` for artifacts and
`AGENTS.md` for guidance.

## Helper script

The helper (`scripts/agent-init.sh`) currently handles the `AGENTS.md` guidance topology only.
It preflights targets, refuses directories and special files, uses relative links, stores
replaced targets under the selected artifact source's backup directory, and never stages or
commits. Directory consolidation and non-`AGENTS.md` guidance topologies remain
agent-orchestrated steps.

## Native seeding

Invoke native seeding only when the user explicitly requests `agent-init --native-seed`
(or says “native seed”). This is an agent-orchestrated mode, not a helper subcommand. Obtain
explicit safe-to-share consent before sending committed `HEAD` to providers. Create a detached
temporary worktree under the OS temp directory and delete it after extraction. If a host
guidance file already exists there, use it as that host's candidate; otherwise use Claude's
interactive `/init`, Copilot's `copilot init`, or a read-only `codex exec --sandbox read-only
--ephemeral` candidate prompt. Continue with partial results when a provider is unavailable.
Redact probable credentials, merge automatically only statements supported by repository
evidence and at least two candidates, and surface all other suggestions for review. Never
claim a provider ran when its CLI or authentication is unavailable.
