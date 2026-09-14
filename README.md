# subrat-ai

Agent-agnostic engineering workflows for planning, pull requests, delivery, review, and testing.

## Overview

This repository contains the **subrat** plugin, a collection of reusable skills that provide structured, outcome-based workflows for software engineering tasks. Each skill encapsulates a canonical implementation (body) along with its references, scripts, and assets, allowing agents (like Claude, Codex, Copilot, Cursor) to perform complex operations consistently across different hosts.

The plugin follows a skills-based architecture where each capability (like `fact-check`, `research`, `code-review`, etc.) is self-contained and can be invoked directly or through intelligent routing.

## Key Capabilities

### Core Workflows
- **Planning**: `plan-spec`, `plan-lld`, `plan-ticket`, `plan-execution`, `plan-handoff`, `plan-platform-parity`
- **Development**: `agent-init`, `feature-dev`, `prototype`, `brainstorming`, `domain-modeling`, `codebase-design`
- **Review**: `code-review`, `design-review`, `receiving-code-review`, `requesting-code-review`, `second-opinion`
- **Testing**: `tdd`, `test-driven-development`, `test-improve`, `analytics-impl`
- **Delivery**: `ship`, `finishing-a-development-branch`, `release` (via related skills)
- **Collaboration**: `daily-standup`, `fleet`, `project-status`, `project-tracker`

### Specialized Functions
- **MCP (Model Context Protocol)**: Shared registry for discovering and configuring tool connections (Slack, GitHub, Atlassian, Datadog, memory) across hosts
- **Fact Checking**: `fact-check` skill to audit output for material factual claims
- **PR Management**: Suite of skills for PR lifecycle (`pr-review`, `pr-status`, `pr-comments-fix`, `pr-ci-check`, etc.)
- **Documentation**: `html-artifact`, `md-artifact`, `writing-for-agents`, `writing-plans`, `writing-skills`
- **DevOps**: `setup`, `setup-pre-commit`, `plugin-force-update`, `migrate-to-shoehorn`
- **Intelligence**: `research`, `grilling`, `verification-before-completion`, `systematic-debugging`, `diagnosing-bugs`
- **Workflow Orchestration**: `captain` (outcome-based routing), `parallel-agents`, `dispatching-parallel-agents`, `subagent-driven-development`, `ralph`, `workflow`, `goal` tools
- **Git & Repo Management**: `commit-strategy`, `using-git-worktrees`, `treehouse`, `resolving-merge-conflicts`, `git-guardrails-claude-code`

## Features

- **Outcome‑based routing** – Use `captain` to automatically select the smallest safe workflow for a given goal.
- **Canonical skills** – Each skill lives under `skills/<name>/` with a `SKILL.md` that defines the exact steps.
- **Host agnostic** – Skills are not wrapped or copied by host adapters; they are invoked directly.
- **MCP integration** – Shared Machine‑Configurable Protocol registry for tool discovery and fallback handling.
- **Setup scripts** – Guidance for installing the plugin on various hosts and linking skills.
- **Extensive skill catalog** – Over 50 skills covering the full software engineering lifecycle.

## Installation

Install the `subrat` plugin through your host’s marketplace, or from a local checkout:

```sh
# From the repository root:
plugins/subrat/skills/setup/scripts/setup-guidance.sh host-status plugins/subrat
plugins/subrat/skills/setup/scripts/setup-guidance.sh local-hosts plugins/subrat YYYY-MM-DD --approved
```

After installation, start a fresh host session.

### Host‑specific launch

| Host | Manifest | Local use |
|------|----------|-----------|
| Claude | `plugins/subrat/.claude-plugin/plugin.json` | `claude --plugin-dir plugins/subrat` |
| Codex | `plugins/subrat/.codex-plugin/plugin.json` | Run `local-hosts` after source changes |
| Copilot | `plugins/subrat/.plugin/plugin.json` | `copilot --plugin-dir plugins/subrat` |
| Cursor | `plugins/subrat/.cursor-plugin/plugin.json` | Run `local-hosts` |
| Zed | Skills discovered via `~/.agents/skills` (maintained by `local-hosts`) | — |

## Runtime structure

- `plugins/subrat/skills/` – Canonical workflows and their runtime assets  
- `plugins/subrat/references/` – Shared workflow contracts  
- `plugins/subrat/hooks/` – Network‑write consent and response‑style hooks  
- `plugins/subrat/mcp/` – Shared MCP registry and bridge (see [MCP README](plugins/subrat/mcp/README.md))  
- `plugins/subrat/scripts/mcp_sync.py` – Host MCP configuration utility  
- `plugins/subrat/VERSION` – Plugin version  

See the [subrat plugin README](plugins/subrat/README.md) for detailed runtime information.

## Usage

Once the plugin is installed, you can:

- Invoke `captain <goal>` to let the system choose the appropriate skill based on your desired outcome.
- Call a skill directly, e.g. `skill fact-check` followed by content to audit, or `skill research` for a topic investigation.
- Use any of the available skills listed in `plugins/subrat/skills/`.
- Configure MCP connections using `python3 plugins/subrat/scripts/mcp_sync.py status` and `apply`.

## Development

Individual skills declare their own prerequisites. The plugin runtime requires:
- Python 3 (for hooks and utilities)
- Node.js (for JavaScript‑backed workflows and the MCP bridge)
- A POSIX shell (for setup and artifact scripts)
