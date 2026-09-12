# Durable agent artifacts

Use these local, untracked artifacts only when their content can be reused after
the current session. Use lowercase kebab-case initiative names. Directories use
their creation date as `MM-DD_<initiative>`; files use
`MM-DD_<type>_<slug>.<extension>`. Keep artifacts concise, evidence-based, and
free of credentials. Lowercase and kebab-case names, then strip the `MM-DD_`
directory prefix before matching. Resolve one exact normalized initiative slug
to an existing directory automatically. For similar names (one slug contains
the other, or they share two whole hyphen-separated tokens), present candidates
and require a choice before reuse; never merge separate initiatives automatically.

- Agent-facing Markdown: `.agents/MM-DD_<initiative>/`
- Long-form user-facing HTML: `.agents/.tmp/MM-DD_<initiative>/`
- Temporary/session output: the OS temporary directory

## Plan

Location: `.agents/MM-DD_<initiative>/MM-DD_plan_<slug>.md`

```md
# <task>

State: active | blocked | complete

## Context
#### Goal:
#### Scope:
#### Decisions:

## Work
#### Planned paths:
#### Tasks:
- [ ] ...

## Handoff
#### Current state:
#### Changed paths:
#### Validation:
#### Conflicts:
#### Next action:
```

Keep decisions and tasks in the plan. Do not create separate decision or task
documents.

The tasks checklist token is `#### Tasks:` with `- [ ]` items. The legacy
`#### Todo:` token is deprecated; a plan that says `Todo` should be repaired to
`Tasks`. The `State: active | blocked | complete` enum applies to the Plan,
Analysis, and Review templates alike.

## Supporting agent document

Location: `.agents/MM-DD_<initiative>/MM-DD_<type>_<slug>.md`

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

## Long-form user communication

Location: `.agents/.tmp/MM-DD_<initiative>/MM-DD_<type>_<slug>.html`

Use self-contained HTML for long-form plans, specs, reviews, investigations,
comparisons, timelines, status, and questionnaires. An HTML artifact may
synthesize multiple Markdown documents or repository evidence; it does not need
an exact Markdown source. When feedback changes agent work, record the lasting
decision or task in the initiative plan.
