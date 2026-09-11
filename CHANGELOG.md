# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [1.0.0] - 2026-05-20

### Added
- Add multi-plugin harness marketplace with initial agents and skills
- Add handoff skill *(planning)*
- Add comprehensive frontmatter for marketplace discoverability
- Add parallelize command and skill

### Fixed
- Audit frontmatter against official docs, optimize for discoverability

### Changed
- Convert 7 agents to skills that don't need isolated context
- Convert 9 commands to skills, remove thin wrappers
- Rename 4 agents for clarity, update help and README

## [2.0.0] - 2026-07-13

### Added
- Add Workflow/PushNotification/Monitor/TodoWrite tools, improve skill discoverability, fix allowed-tools and add guardrail rules *(plugins)*
- Add evals and trigger-optimized descriptions for all 14 subrat skills *(evals)*
- Add step to confirm share format before posting *(dd-dashboard-check)*
- Make pr-review/pr-raise stack-adaptive across any language *(pr-review)*
- Add qa-staff and analytics-staff as additive concern lenses *(pr-review)*
- Add portfolio EM concierge skill; rename daily-status to project-status *(engg-manager)*
- Add worktree pool manager reference *(worktree-pool)*
- Add plan-artifact skill for interactive HTML planning *(plan-artifact)*
- Add fleet orchestrator skill with gate levels *(fleet)*
- Pr-review depth defaults to med, drop interactive prompt *(pr-review)*
- Promote worktree-pool reference doc to invocable skill *(treehouse)*

### Fixed
- Full codebase consistency pass — guardrails, tool lists, phantom fields, merged test workflow *(audit)*

### Changed
- Consolidate 5 plugins into single subrat plugin
- Rename skill, simplify orchestration, add .gitignore *(parallel-agents)*
- Collapse coordinator agents into commands, extract shared references

## [3.0.0] - 2026-07-30

### Added
- Absorb daily-status, add persistent status + plan files *(project-status)*
- Add and harden dashboard skill *(project-tracker)*
- Add btw and fact-check workflows *(skills)*
- Add agent-agnostic discovery and setup plumbing *(plugin)*

### Changed
- Convert commands into canonical skills *(skills)*

## [3.0.1] - 2026-07-31

### Added
- Add dynamic Captain capability routing *(captain)*
- Add force-update workflow and host guidance *(plugin-force-update)*

### Fixed
- Harden contracts, catalog, evals, and agent guidance *(skills)*

### Changed
- Add reusable specialist contracts *(agents)*
- Consolidate context in project tracker *(projects)*

## [3.1.0] - 2026-08-10

### Added
- Add verification skill *(second-opinion)*
- Redesign and validate dashboard *(project-tracker)*
- Support multi-mode browser plan review *(plan-in-html)*
- Add delivery orchestration *(captain)*
- Make agent-agnostic discovery and host setup *(discovery)*

### Changed
- Make shared state host-neutral *(agent-guidance)*
- Remove routing graph and consolidate discovery metadata *(catalog)*

## [3.1.1] - 2026-08-10

### Changed
- Add specialist review lenses, skill reference contracts, and agent handoff guidance *(agents)*

## [3.1.2] - 2026-08-10

### Added
- Share unrestricted MCP hub across agent hosts *(mcp)*

## [3.2.0] - 2026-09-12

### Added
- Add one-shot network write approval *(hooks)*
- Open generated artifacts in browser *(html-artifact)*
- Add claude-mem diagnostics *(session-insights)*

### Fixed
- Validate tracker render output *(project-tracker)*

### Changed
- Share agent state across pooled worktrees *(treehouse)*
- Remove company-specific repository details *(sanitize)*
- Prune development-only files *(distribution)*
- Improve agent invocation *(parallel-agents)*
