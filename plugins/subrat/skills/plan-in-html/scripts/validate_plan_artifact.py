#!/usr/bin/env python3
"""Validate generated plan-review HTML without executing it."""

from __future__ import annotations

import argparse
import base64
import json
import re
from pathlib import Path


PAYLOAD = re.compile(
    r'<script\s+id="plan-data"\s+type="application/octet-stream">([^<]*)</script>',
    re.IGNORECASE,
)
SCRIPT = re.compile(r"<script(?:\s[^>]*)?>(.*?)</script>", re.IGNORECASE | re.DOTALL)


def validate_html(html: str) -> list[str]:
    errors: list[str] = []
    lower = html.lower()
    if "content-security-policy" not in lower:
        errors.append("Content Security Policy is missing")
    if re.search(r"<iframe\b", lower):
        errors.append("iframe is forbidden")
    if re.search(r"(?:src|href)\s*=\s*['\"]\s*https?://", html, re.IGNORECASE) or re.search(
        r"url\(\s*['\"]?https?://", html, re.IGNORECASE
    ):
        errors.append("external resource URL is forbidden")
    if re.search(r"<[^>]+\son[a-z]+\s*=", html, re.IGNORECASE):
        errors.append("inline event handler is forbidden")
    if any(token in html for token in ("__CSP__", "__STYLE__", "__DATA__", "__SCRIPT__")):
        errors.append("unresolved template token remains")
    payloads = PAYLOAD.findall(html)
    if len(payloads) != 1:
        errors.append("artifact must contain exactly one encoded plan-data payload")
    else:
        try:
            decoded = base64.b64decode(payloads[0], validate=True)
            data = json.loads(decoded.decode("utf-8"))
            if data.get("schema_version") != 2:
                errors.append("plan-data schema_version must be 2")
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            errors.append("plan-data payload is not valid base64 JSON")
    executable = "\n".join(
        body for body in SCRIPT.findall(html) if "application/octet-stream" not in body[:120]
    )
    if re.search(r"\.(?:innerHTML|outerHTML)\b|insertAdjacentHTML|document\.write|\beval\s*\(|new\s+Function", executable):
        errors.append("unsafe DOM API is forbidden")
    if re.search(r"\b(?:fetch|XMLHttpRequest|WebSocket|EventSource)\s*\(?", executable):
        errors.append("network API is forbidden")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    args = parser.parse_args(argv)
    try:
        html = args.artifact.read_text(encoding="utf-8")
    except OSError as exc:
        print(exc)
        return 1
    errors = validate_html(html)
    for error in errors:
        print(f"[plan-artifact] {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
