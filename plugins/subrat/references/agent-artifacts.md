# Durable agent artifacts

Use these local, agent-readable artifacts only when their content can be reused
after the current session. Keep every artifact concise, evidence-based, and
free of credentials.

## Live plan

Location: `.agents/plans/MM-DD_<slug>.md`

```md
# <task>

State: active | blocked | complete

## Context
#### Goal:
#### Scope:
#### Decisions:

## Work
#### Planned paths:
#### Todo:
- [ ] ...

## Handoff
#### Current state:
#### Changed paths:
#### Validation:
#### Conflicts:
#### Next action:
```

## Analysis

Location: `.agents/analysis/MM-DD_<slug>.md`

```md
# <topic>

State: active | blocked | complete

## Context
#### Question:
#### Scope:
#### Inputs:

## Analysis
#### Facts:
#### Options:
#### Recommendation:

## Handoff
#### Evidence:
#### Gaps:
#### Next action:
```

An analysis ends with a recommendation. When evidence is insufficient, the
recommendation names the smallest next investigation.

## Review

Create a review artifact only for reusable findings about a fixed subject such
as a diff, plan, PR, design, or test result. Define its template before first
use; do not invent a second plan or analysis format.
