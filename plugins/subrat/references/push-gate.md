# Mandatory confirmation gate before push

Shared push-confirmation gate. Referenced by `pr-raise`, `pr-comments-fix`, `pr-ci-fix`, and
`pr-rebase` (and any future flow that pushes/submits a branch) — run this immediately before
any `gt submit`, `gt stack submit`, `git push`, or `gh pr create` call.

**Before submitting/pushing:** Present to the user:
- Full stack: run `gt log --oneline 2>/dev/null || git log --oneline origin/main..HEAD`
- PR title and description that will be submitted
- Destination base branch

Then use AskUserQuestion to ask: 'Ready to push and submit? Choose an option.' with options:
`['Yes, push and submit', 'Show full diff first (git diff origin/main..HEAD)', 'Abort — do not push']`.

- Only proceed if the user selects **'Yes, push and submit'**.
- If they choose **'Show full diff first'**, show the diff (`git diff origin/main..HEAD`) and ask again.
- If they choose **'Abort'**, stop immediately — do not push.

Never skip this gate and never infer a "yes" from prior conversation context — it must be
asked fresh, every time, right before the push/submit call.
