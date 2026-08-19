# Pull-request review conversation

Use this composition for a PR review draft. It is a digest, not a GitHub write.

## Required reading order

1. `What matters`: review thesis, quality gate, mergeability, and decision needed.
2. `Findings`: every finding visible, with severity, file, line, evidence, consequence, and recommendation.
3. `Changed files`: compact file list with additions/deletions and why each matters.
4. `Questions before posting`: radios for fix/accept/clarify and text feedback where needed.

## Interaction contract

- Give each finding `data-feedback-section="finding-<stable-id>"` and a feedback textarea.
- Give each finding a decision fieldset with `data-question` and `data-answer` inputs.
- Keep one general-feedback textarea and one Send control at the bottom of the left sidebar.
- Send a compact draft payload; never post to GitHub from the artifact.
- The next explicit approval may convert selected findings into GitHub inline comments or a review body.

## Visual thesis

Use the bounded `--workbench` warm workbench. Put the quality gate in an embedded window, use red only for
blocking/risk findings, olive for verified strengths, terracotta for the review action, and dark
panels only for minimal code/diff excerpts. Keep every finding visible; collapse only supporting logs.
