---
name: help
description: List the plugin skills by workflow family and explain how to invoke them.
---

# Skill help

Start with `captain` when you can describe the outcome but do not know which workflow to invoke. It
discovers the smallest safe route dynamically from the canonical filesystem skill tree. Invoke a
skill name directly when you already know the workflow you need; native discovery may also select a
skill from the intent described in its frontmatter.

Invoke `fleet` directly for complex delivery that requires multiple isolated `ship` and `scout`
workstreams under one approved gate. Fleet remains the multi-workstream coordinator; Captain is the
recommended default for a single outcome.

For the human-readable skill catalogue, see the plugin README. Discoverable skills remain the
filesystem directories under `../*/SKILL.md`; do not copy the catalogue into a prompt unless the
user explicitly asks for it.
