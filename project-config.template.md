---
title: Project Configuration Template
description: Template for .claude/project-config.md with all available configuration fields for the subrat plugin suite
type: template
category: configuration
tags: [config, template, jira, slack, github, figma]
usage: Copy to .claude/project-config.md in your project
auto_configured: true
fields: [jira_project_key, jira_epic, slack_standup_channel_id, github_org, github_repo, github_reviewer, branch_prefix, figma_file_key, ios_path, android_path]
---

### Copy to .claude/project-config.md — all fields optional, filled in automatically on first use

### jira_project_key: YOUR-PROJECT-KEY
Hint: prefix before the dash in ticket numbers (e.g. PROJ-123 → PROJ)
Used by:
- daily:standup
- pr:jira-to-pr

### jira_epic: PROJ-123
Hint: the parent epic key for your current sprint
Used by:
- daily:standup
- daily:project-status

### slack_standup_channel_id: CXXXXXXXXXX
Hint: right-click channel in Slack → View channel details → scroll to bottom
Used by:
- daily:standup

### github_org: YourOrg
### github_repo: your-repo
Hint: auto-detected from git remote — only needed if detection fails
Used by:
- all PR commands

### github_reviewer: your-github-username
Used by:
- pr:pr-raise

### branch_prefix: feature/
Hint: e.g. app-redesign-android/, feature/, fix/
Used by:
- pr:pr-raise
- android:branch-size

### figma_file_key: XXXXXXXXXXXXXXX
Hint: from Figma URL — figma.com/design/<KEY>/...
Used by:
- planning:cross-check-req

### ios_path: /path/to/ios/packages/
Used by:
- planning:cross-check-req

### android_path: path/to/android/views/
Used by:
- planning:cross-check-req
