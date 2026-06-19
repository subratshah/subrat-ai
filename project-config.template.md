---
title: Project Configuration Template
description: Template for .claude/project-config.md with all available configuration fields for the subrat plugin suite
type: template
category: configuration
tags: [config, template, jira, slack, github, figma]
usage: Copy to .claude/project-config.md in your project
auto_configured: true
fields: [jira_project_key, jira_cloud_id, jira_epic, slack_standup_channel_id, github_org, github_repo, github_reviewer, branch_prefix, android_gradle_path, figma_file_key, ios_path, android_path]
---

### Copy to .claude/project-config.md — all fields optional, filled in automatically on first use

### jira_project_key: YOUR-PROJECT-KEY
Hint: prefix before the dash in ticket numbers (e.g. PROJ-123 → PROJ)
Used by:
- /subrat:daily-standup
- /subrat:pr-sync-desc
- /subrat:plan-ticket

### jira_cloud_id: your-org.atlassian.net
Hint: your Atlassian site host; defaults to your-org.atlassian.net if unset
Used by:
- anything calling Jira or Confluence (plan-*, daily-*, pr-raise, pr-sync-desc)

### jira_epic: PROJ-123
Hint: the parent epic key for your current sprint
Used by:
- /subrat:daily-standup
- /subrat:daily-status

### slack_standup_channel_id: CXXXXXXXXXX
Hint: right-click channel in Slack → View channel details → scroll to bottom
Used by:
- /subrat:daily-standup

### github_org: YourOrg
### github_repo: your-repo
Hint: auto-detected from git remote — only needed if detection fails
Used by:
- all pr-* commands

### github_reviewer: your-github-username
Used by:
- /subrat:pr-raise

### branch_prefix: feature/
Hint: e.g. app-redesign-android/, feature/, fix/
Used by:
- /subrat:pr-raise
- /subrat:pr-branch-size

### android_gradle_path: platforms/android
Hint: directory to run ./gradlew from; defaults to the repo root if unset
Used by:
- /subrat:pr-ci-check
- /subrat:pr-ci-fix
- /subrat:pr-rebase
- /subrat:pr-branch-size

### figma_file_key: XXXXXXXXXXXXXXX
Hint: from Figma URL — figma.com/design/<KEY>/...
Used by:
- /subrat:plan-parity

### ios_path: /path/to/ios/packages/
Used by:
- /subrat:plan-parity

### android_path: path/to/android/views/
Used by:
- /subrat:plan-parity
