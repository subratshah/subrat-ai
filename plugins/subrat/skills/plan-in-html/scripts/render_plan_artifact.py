#!/usr/bin/env python3
"""Render Markdown planning documents as self-contained review artifacts."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any


SKILL_ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = SKILL_ROOT / "assets"
ID = re.compile(r"[A-Za-z0-9]+(?:\.[A-Za-z0-9]+)+")
CHECKBOX = re.compile(r"^\s*[-*]\s+\[([ xX])\]\s+(.+)$")
HEADING = re.compile(r"^(#{1,6})\s+(.+)$")
REVISION = re.compile(
    r"^\s*<!--\s*revision-state:\s*(previously-approved|changed|new)\s*-->\s*$"
)
SAFE_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")


def _clean_inline(value: str) -> str:
    value = re.sub(r"`([^`]+)`", r"\1", value)
    value = re.sub(r"\*\*([^*]+)\*\*", r"\1", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    return value.strip()


def _slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not slug or not SAFE_SLUG.fullmatch(slug):
        raise ValueError("artifact slug must contain lowercase letters, digits, and hyphens")
    return slug[:80].rstrip("-")


def _stats(markdown: str) -> dict[str, int]:
    return {
        "headings": len(re.findall(r"^#{1,4}\s+", markdown, re.MULTILINE)),
        "checks": len(re.findall(r"^\s*[-*]\s+\[[ xX]\]", markdown, re.MULTILINE)),
        "table_rows": len(re.findall(r"^\|", markdown, re.MULTILINE)),
        "fences": len(re.findall(r"^```", markdown, re.MULTILINE)),
    }


def _detect_mode(title: str, markdown: str, stats: dict[str, int]) -> str:
    lower = f"{title}\n{markdown}".lower()
    title_lower = title.lower()
    if stats["checks"]:
        return "checklist"
    if "meeting" in title_lower or "minutes" in title_lower:
        return "meeting"
    if re.search(r"\bstatus\b", title_lower) or ("## timeline" in lower and "## open items" in lower):
        return "status"
    if any(token in lower for token in ("## root cause", "## runtime evidence", "failure analysis", "rejection occurs")):
        return "diagnosis"
    if "hld" in title_lower and ("change" in title_lower or "update" in title_lower):
        return "hld-change"
    option_headings = re.findall(r"^#{2,3}\s+.*\boption\b", lower, re.MULTILINE)
    if len(option_headings) >= 2:
        return "options"
    return "section-review"


def _excerpt(lines: list[str], start: int, end: int) -> str:
    chosen: list[str] = []
    fenced = False
    for line in lines[start:end]:
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not line.strip() or HEADING.match(line):
            continue
        if re.match(r"^\|[- :|]+\|$", line):
            continue
        chosen.append(_clean_inline(re.sub(r"^[-*]\s+", "", line)))
        if len(chosen) == 3:
            break
    return " ".join(chosen)[:280]


def _table_rows(lines: list[str], start: int, end: int) -> list[dict[str, str]]:
    rows: list[list[str]] = []
    for line in lines[start:end]:
        if not line.startswith("|"):
            continue
        cells = [_clean_inline(cell) for cell in line.strip().strip("|").split("|")]
        if cells and not all(re.fullmatch(r"[-: ]+", cell or "-") for cell in cells):
            rows.append(cells)
    if len(rows) < 2:
        return []
    headers = [header.lower() for header in rows[0]]
    values: list[dict[str, str]] = []
    for cells in rows[1:]:
        padded = cells + [""] * (len(headers) - len(cells))
        record = dict(zip(headers, padded))
        title = next(
            (record[key] for key in ("item", "action", "decision", "question", "title", "scope") if record.get(key)),
            next((cell for cell in padded if cell), "Table row"),
        )
        detail = " · ".join(
            f"{headers[index]}: {cell}"
            for index, cell in enumerate(padded)
            if cell and cell != title and index < len(headers)
        )
        values.append({"title": title[:240], "detail": detail[:280]})
    return values


def _explicit_item_id(text: str) -> tuple[str | None, str]:
    match = re.match(r"^`([^`]+)`\s+(.+)$", text)
    if match and ID.fullmatch(match.group(1)):
        return match.group(1), match.group(2)
    match = re.match(r"^\[([^\]]+)]\s+(.+)$", text)
    if match and ID.fullmatch(match.group(1)):
        return match.group(1), match.group(2)
    return None, text


def _heading_title(title: str, group_id: str) -> str:
    return re.sub(rf"^{re.escape(group_id)}[.)]?\s+", "", title).strip()


def _authored_section_items(lines: list[str], start: int, end: int) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    fenced = False
    previous_item: dict[str, Any] | None = None
    for line in lines[start:end]:
        if line.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        revision = REVISION.match(line)
        if revision and previous_item is not None:
            previous_item["revision_state"] = revision.group(1)
            continue
        candidate = re.sub(r"^\s*[-*]\s+", "", line.strip())
        authored_id, title = _explicit_item_id(candidate)
        if authored_id is None:
            continue
        previous_item = {
            "id": authored_id,
            "title": _clean_inline(title),
            "detail": "",
            "source_status": None,
            "revision_state": None,
        }
        items.append(previous_item)
    return items


def _validate_ids(groups: list[dict[str, Any]]) -> None:
    observed: set[str] = set()
    for group in groups:
        for item in group["items"]:
            item_id = item["id"]
            if item_id in observed:
                raise ValueError(f"duplicate stable item ID {item_id}")
            observed.add(item_id)


def _parse_checklist(lines: list[str]) -> tuple[list[dict[str, Any]], bool]:
    groups: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    previous_item: dict[str, Any] | None = None
    all_authored = True
    for line in lines:
        heading = HEADING.match(line)
        if heading and len(heading.group(1)) == 3:
            group_id = str(len(groups) + 1)
            current = {
                "id": group_id,
                "title": _heading_title(_clean_inline(heading.group(2)), group_id),
                "items": [],
            }
            groups.append(current)
            previous_item = None
            continue
        revision = REVISION.match(line)
        if revision and previous_item is not None:
            previous_item["revision_state"] = revision.group(1)
            continue
        checkbox = CHECKBOX.match(line)
        if not checkbox:
            continue
        if current is None:
            current = {"id": str(len(groups) + 1), "title": "Execution items", "items": []}
            groups.append(current)
        authored_id, title = _explicit_item_id(checkbox.group(2))
        if authored_id is None:
            all_authored = False
            authored_id = f"{current['id']}.{len(current['items']) + 1}"
        previous_item = {
            "id": authored_id,
            "title": _clean_inline(title),
            "detail": "",
            "source_status": "complete" if checkbox.group(1).lower() == "x" else "open",
            "revision_state": None,
        }
        current["items"].append(previous_item)
    return [group for group in groups if group["items"]], all_authored


def _parse_sections(lines: list[str], mode: str) -> tuple[list[dict[str, Any]], bool]:
    headings: list[dict[str, Any]] = []
    for index, line in enumerate(lines):
        match = HEADING.match(line)
        if match and len(match.group(1)) in (2, 3):
            headings.append({"level": len(match.group(1)), "title": _clean_inline(match.group(2)), "line": index})
    groups: list[dict[str, Any]] = []
    all_authored = True
    for index, heading in enumerate(headings):
        if heading["level"] != 2:
            continue
        group_end = next((candidate["line"] for candidate in headings[index + 1 :] if candidate["level"] == 2), len(lines))
        children = [candidate for candidate in headings[index + 1 :] if candidate["level"] == 3 and candidate["line"] < group_end]
        group_id = str(len(groups) + 1)
        group = {"id": group_id, "title": _heading_title(heading["title"], group_id), "items": []}
        table_items = _table_rows(lines, heading["line"] + 1, group_end) if mode in {"status", "meeting"} else []
        authored_items = _authored_section_items(lines, heading["line"] + 1, group_end)
        if authored_items:
            group["items"].extend(authored_items)
        elif children:
            all_authored = False
            for child_index, child in enumerate(children):
                child_end = children[child_index + 1]["line"] if child_index + 1 < len(children) else group_end
                group["items"].append(
                    {
                        "id": f"{group['id']}.{len(group['items']) + 1}",
                        "title": child["title"],
                        "detail": _excerpt(lines, child["line"] + 1, child_end),
                        "source_status": None,
                        "revision_state": None,
                    }
                )
        elif not table_items:
            all_authored = False
            group["items"].append(
                {
                    "id": f"{group['id']}.1",
                    "title": heading["title"],
                    "detail": _excerpt(lines, heading["line"] + 1, group_end),
                    "source_status": None,
                    "revision_state": None,
                }
            )
        if table_items:
            all_authored = False
            existing_titles = {item["title"] for item in group["items"]}
            for table_item in table_items:
                if table_item["title"] in existing_titles:
                    continue
                table_item.update(
                    {
                        "id": f"{group['id']}.{len(group['items']) + 1}",
                        "source_status": None,
                        "revision_state": None,
                    }
                )
                group["items"].append(table_item)
        groups.append(group)
    if not groups:
        all_authored = False
        groups = [
            {
                "id": "1",
                "title": "Document",
                "items": [
                    {
                        "id": "1.1",
                        "title": "Review document",
                        "detail": _excerpt(lines, 0, len(lines)),
                        "source_status": None,
                        "revision_state": None,
                    }
                ],
            }
        ]
    return groups, all_authored


def parse_markdown(markdown: str, *, source_name: str) -> dict[str, Any]:
    lines = markdown.splitlines()
    title_line = next((line for line in lines if line.startswith("# ")), f"# {Path(source_name).stem}")
    title = _clean_inline(title_line[2:])
    stats = _stats(markdown)
    mode = _detect_mode(title, markdown, stats)
    if mode == "checklist":
        groups, authored = _parse_checklist(lines)
    else:
        groups, authored = _parse_sections(lines, mode)
    if not groups:
        raise ValueError("source document contains no reviewable plan items or sections")
    _validate_ids(groups)
    return {
        "schema_version": 2,
        "source_name": Path(source_name).name,
        "title": title,
        "mode": mode,
        "mode_label": mode.replace("-", " ").title(),
        "ids_are_source_authored": authored,
        "id_provenance": "Source-authored stable IDs" if authored else "Generated artifact review IDs",
        "stats": stats,
        "groups": groups,
        "origin": {"project": "", "thread_title": "", "agent": ""},
        "revision": "",
        "previous_revision": "",
    }


def _asset(name: str) -> str:
    return (ASSET_ROOT / name).read_text(encoding="utf-8")


def _csp_hash(value: str) -> str:
    digest = hashlib.sha256(value.encode("utf-8")).digest()
    return base64.b64encode(digest).decode("ascii")


def render_artifact(document: dict[str, Any]) -> str:
    shell = _asset("page-shell.html")
    style = _asset("style.css")
    script = _asset("app.js")
    payload = base64.b64encode(
        json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).decode("ascii")
    csp = (
        "default-src 'none'; "
        f"style-src 'sha256-{_csp_hash(style)}'; "
        f"script-src 'sha256-{_csp_hash(script)}'; "
        "img-src data:; connect-src 'none'; frame-src 'none'; object-src 'none'; "
        "base-uri 'none'; form-action 'none'"
    )
    values = {"__CSP__": csp, "__STYLE__": style, "__DATA__": payload, "__SCRIPT__": script}
    for token, value in values.items():
        shell = shell.replace(token, value)
    return shell


def artifact_path(root: Path, slug: str) -> Path:
    if not SAFE_SLUG.fullmatch(slug):
        raise ValueError("artifact slug must contain lowercase letters, digits, and hyphens")
    root.mkdir(parents=True, exist_ok=True)
    if root.is_symlink():
        raise ValueError("artifact root must not be a symlink")
    return root / f"{slug}.html"


DEFAULT_OUTPUT_ROOT = Path(".agents/plan-artifacts")


def write_artifact(
    source: Path,
    output_root: Path,
    *,
    project: str = "",
    thread_title: str = "",
    agent: str = "",
    revision: str = "",
    previous_revision: str = "",
    slug: str | None = None,
) -> Path:
    markdown = source.read_text(encoding="utf-8")
    document = parse_markdown(markdown, source_name=source.name)
    document["origin"] = {"project": project, "thread_title": thread_title, "agent": agent}
    document["revision"] = revision
    document["previous_revision"] = previous_revision
    html = render_artifact(document)
    from validate_plan_artifact import validate_html

    errors = validate_html(html)
    if errors:
        raise ValueError("rendered artifact failed validation: " + "; ".join(errors))
    artifact_slug = slug or _slug(source.stem)
    candidate = artifact_path(output_root, artifact_slug)
    temporary: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output_root, prefix=".plan-artifact-", suffix=".tmp", delete=False
        ) as handle:
            handle.write(html)
            handle.flush()
            os.fsync(handle.fileno())
            temporary = handle.name
        os.replace(temporary, candidate)
        return candidate
    finally:
        if temporary:
            Path(temporary).unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--project", default="")
    parser.add_argument("--thread-title", default="")
    parser.add_argument("--agent", default="")
    parser.add_argument("--revision", default="")
    parser.add_argument("--previous-revision", default="")
    parser.add_argument("--slug")
    args = parser.parse_args(argv)
    try:
        result = write_artifact(
            args.source,
            args.output_root,
            project=args.project,
            thread_title=args.thread_title,
            agent=args.agent,
            revision=args.revision,
            previous_revision=args.previous_revision,
            slug=args.slug,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
