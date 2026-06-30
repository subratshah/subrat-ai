---
name: restore-backup
description: >
  Restore ~/.claude commands, agents, or skills from a backup archive. This skill should
  be used when the user says "restore my claude setup", "recover my commands", "my skills
  are missing", "symlinks are broken", "restore from backup", or after a bad migration,
  symlink breakage, or accidental deletion of .claude/ files.
allowed-tools: [Bash, Read, AskUserQuestion]
argument-hint: "[--list]"
---

# Restore Claude Backup

Restores `~/.claude` commands, agents, and/or skills from a timestamped backup archive in `~/.claude/backup/`.

## Steps

### 1. List available backups

```bash
ls -1 ~/.claude/backup/
```

Present the dates to the user and ask which backup to restore from (use `AskUserQuestion`).

### 2. Ask what to restore

Ask which directories to restore (multi-select):
- `commands`
- `agents`
- `skills`

Default: all three.

### 3. Verify the archives exist

For each selected directory, confirm the `.tar.gz` exists in the chosen backup:

```bash
ls ~/.claude/backup/<date>/
# expect: commands.tar.gz, agents.tar.gz, skills.tar.gz
```

If an archive is missing, warn the user and skip that directory.

### 4. Handle existing dirs / symlinks

Before extracting, check each target:

```bash
ls -la ~/.claude/commands ~/.claude/agents ~/.claude/skills 2>/dev/null
```

- If it's a **symlink** → `rm` the symlink (not `rm -rf`, just `rm`)
- If it's a **real directory** → warn the user it will be overwritten, confirm before proceeding
- If it doesn't exist → proceed directly

### 5. Extract archives

```bash
tar -xzf ~/.claude/backup/<date>/commands.tar.gz -C ~/.claude
tar -xzf ~/.claude/backup/<date>/agents.tar.gz   -C ~/.claude
tar -xzf ~/.claude/backup/<date>/skills.tar.gz   -C ~/.claude
```

Only run the commands for the selected directories.

### 6. Verify

```bash
ls ~/.claude/commands | wc -l
ls ~/.claude/agents   | wc -l
ls ~/.claude/skills   | wc -l
```

Report the file counts to confirm the restore succeeded.

## Notes

- Archives were created with `tar -czf ... -C ~/.claude <dir>/` so they extract back into `~/.claude/<dir>/` correctly
- After restoring, `~/.claude/commands` etc. will be **real directories**, not symlinks — if you want to re-symlink to a plugin repo, do that separately
- To re-symlink after restore: `rm -rf ~/.claude/commands && ln -s <plugin-repo>/commands ~/.claude/commands`

## Rules

- Never restore files without first showing the user exactly which files will be overwritten.
- Never delete the backup archive after restoring.
- If the target path already has content, ask for confirmation before overwriting.
