#!/usr/bin/env python3
"""Re-assert the response-style contract on every user turn.

Guidance in `AGENTS.user.md` is read once at session start and then competes
with everything else in a growing context. Long sessions are exactly where
replies drift back into headings, recaps and narration, because the rules are
thousands of tokens behind the current turn.

This hook answers `UserPromptSubmit` with a distilled version of the contract
as `additionalContext`, so the rules arrive next to the prompt they apply to
rather than decaying with distance.

The distilled text is derived from `AGENTS.user.md` at run time. That file
stays the single source of truth: editing the `## Response style` section
changes what this hook injects, with no second copy to drift. If the file
cannot be read or parsed, a built-in fallback keeps the hook useful rather
than silently contributing nothing.

This hook never blocks. `UserPromptSubmit` treats a non-zero exit as "discard
the prompt", so a bug here would eat the user's message. Every failure path
returns 0.
"""

import json
import os
import sys
from pathlib import Path

SECTION = "## Response style"

# Bullets whose leading marker matches one of these is dropped from the
# injection. They govern artifacts and subagent prompts rather than the reply
# being composed now, so paying for them on every turn buys nothing.
SKIP_PREFIXES = ("**Exempt**", "**Maintenance**")

# The injection is paid for on every single turn, so it carries imperatives
# only. Each bullet in the guidance leads with its rule and then justifies or
# qualifies it; the lead sentence is the part that changes behaviour. A long
# reminder also competes with itself - a wall of text is exactly what this
# hook exists to discourage.
MAX_CHARS = 900

FALLBACK = (
    "Bullets, not prose. Lead with the answer. No ## headings in chat. "
    "No small tables. Cut preamble, recaps and tool narration. "
    "Keep every fact needed to act - under-reporting is worse than length. "
    "State conclusions, not options. Say failures first. Never guess a decision."
)

PREAMBLE = (
    "Response style contract for the reply you are about to write "
    "(from AGENTS.user.md, repeated here because it is easy to lose in a long "
    "context). This governs form only - it never licenses dropping a fact:"
)


def guidance_path():
    """Locate AGENTS.user.md relative to this script.

    Layout is plugins/subrat/hooks/scripts/<this file>, so the guidance sits
    three directories up. An env override exists for tests and for anyone
    relocating the plugin.
    """
    override = os.environ.get("SUBRAT_GUIDANCE_PATH")
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[2] / "AGENTS.user.md"


def lead_sentence(bullet):
    """Return the imperative that opens a rule, without its justification.

    "Bullets always. One fact per bullet. A single-fact answer may be..."
    becomes "Bullets always." The trailing sentences explain and qualify; the
    first one is what the model has to act on.
    """
    for separator in (". ", " - ", " — "):
        head, found, _ = bullet.partition(separator)
        if found and len(head) >= 12:
            bullet = head
    bullet = bullet.strip().rstrip(".,;:")
    return bullet + "." if bullet else bullet


def extract_rules(text):
    """Return the rule bullets from the Response style section.

    Reads until the next `## ` heading. Sub-headings such as `**Form**` are
    kept as separators but their bullets are what matter.
    """
    lines = text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == SECTION)
    except StopIteration:
        return []

    rules = []
    for line in lines[start + 1:]:
        stripped = line.strip()
        if stripped.startswith("## "):
            break
        if not stripped.startswith("- "):
            continue
        body = stripped[2:].strip()
        if body.startswith(SKIP_PREFIXES):
            continue
        rule = lead_sentence(body)
        if rule:
            rules.append(rule)
    return rules


def build_context():
    try:
        text = guidance_path().read_text(encoding="utf-8")
    except OSError:
        return PREAMBLE + "\n- " + FALLBACK

    rules = extract_rules(text)
    if not rules:
        return PREAMBLE + "\n- " + FALLBACK

    body, used = [], 0
    for rule in rules:
        if used + len(rule) > MAX_CHARS:
            break
        body.append("- " + rule)
        used += len(rule)
    return PREAMBLE + "\n" + "\n".join(body)


def emit(context):
    """Print the reminder in the shape each supported host understands.

    Claude and Codex read `hookSpecificOutput.additionalContext` from a valid
    JSON object on stdout. Copilot reads a flat `additionalContext`. Emitting
    both keys in one object satisfies every host; a host that does not
    recognise a key ignores it.
    """
    print(
        json.dumps(
            {
                "additionalContext": context,
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": context,
                },
            }
        )
    )


def main():
    if os.environ.get("SUBRAT_DISABLE_STYLE_REMINDER") == "1":
        return 0
    emit(build_context())
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # a reminder must never discard the user's prompt
        sys.exit(0)
