#!/usr/bin/env python3
"""Validate project-tracker schema-v2 snapshots and rendered HTML artifacts."""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, urlparse


SOURCE_TYPES = {"github", "slack", "jira", "confluence", "office"}
RENDERABLE_COLLECTIONS = (
    "tickets", "prs", "open_items", "decisions", "risks", "meetings", "memory",
    "changelog", "config_entries",
)
PAGE_COLLECTIONS = {
    "tasks.html": ("tickets", "prs"),
    "open-items.html": ("open_items",),
    "memory.html": ("memory",),
    "meetings.html": ("meetings",),
    "config.html": ("config_entries",),
}
REQUIRED_SHARED_ASSETS = ("style.css", "app.js", "theme.js")
ALLOWED_REMOTE_CSS_ASSETS = {
    "https://www.google.com/s2/favicons?sz=32&domain=github.com",
    "https://www.google.com/s2/favicons?sz=32&domain=slack.com",
}
REQUIRED_ICONS = (
    "nav-status.svg", "nav-tasks.svg", "nav-open-items.svg", "nav-memory.svg",
    "nav-meetings.svg", "nav-config.svg", "source-github.svg", "source-slack.svg",
    "source-jira.svg", "source-confluence.svg", "source-microsoft.svg",
)
SOURCE_FILTER_PAGES = {"status.html", "tasks.html", "open-items.html"}
NAV_ICON_BY_PAGE = {
    "status.html": "nav-icon-status", "tasks.html": "nav-icon-tasks",
    "open-items.html": "nav-icon-open-items", "memory.html": "nav-icon-memory",
    "meetings.html": "nav-icon-meetings", "config.html": "nav-icon-config",
}
MONTH_ABBREVIATIONS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def _is_rfc3339(value: object) -> bool:
    if not isinstance(value, str) or not value.strip() or "T" not in value:
        return False
    candidate = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        return False
    return parsed.tzinfo is not None


def _display_date(timestamp: str) -> str:
    """Format the calendar date encoded in an RFC 3339 timestamp as DD-Mmm."""
    return f"{timestamp[8:10]}-{MONTH_ABBREVIATIONS[int(timestamp[5:7]) - 1]}"


def validate_snapshot(snapshot: dict) -> list[str]:
    errors: list[str] = []
    if snapshot.get("schema_version") != 2:
        errors.append("snapshot.schema_version must equal 2")
    seen: dict[str, str] = {}
    for collection in RENDERABLE_COLLECTIONS:
        records = snapshot.get(collection, [])
        if not isinstance(records, list):
            errors.append(f"snapshot.{collection} must be an array")
            continue
        for index, record in enumerate(records):
            path = f"{collection}[{index}]"
            if not isinstance(record, dict):
                errors.append(f"{path} must be an object")
                continue
            record_id = record.get("id")
            if not isinstance(record_id, str) or not record_id.strip():
                errors.append(f"{path}.id must be non-empty")
            elif record_id in seen:
                errors.append(f"{path}.id duplicates {seen[record_id]}: {record_id}")
            else:
                seen[record_id] = path
            if record.get("source") not in SOURCE_TYPES:
                errors.append(f"{path}.source must be one of {sorted(SOURCE_TYPES)}")
            for key in ("source_ref", "summary"):
                if not isinstance(record.get(key), str) or not record[key].strip():
                    errors.append(f"{path}.{key} must be non-empty")
            if "author" in record and (
                not isinstance(record.get("author"), str) or not record["author"].strip()
            ):
                errors.append(f"{path}.author must be non-empty when present")
            if not _is_rfc3339(record.get("source_timestamp")):
                errors.append(f"{path}.source_timestamp must be RFC 3339 with timezone")
            source_url = record.get("source_url")
            if source_url is not None:
                parsed = urlparse(source_url) if isinstance(source_url, str) else None
                if not parsed or parsed.scheme != "https" or not parsed.netloc:
                    errors.append(f"{path}.source_url must be a safe HTTPS URL when present")
            if isinstance(record.get("title"), str) and isinstance(record.get("summary"), str):
                if record["title"].strip().casefold() == record["summary"].strip().casefold():
                    errors.append(f"{path}.summary must be distinct from title")
    config_ids = snapshot.get("config_entry_ids", {})
    if not isinstance(config_ids, dict):
        errors.append("snapshot.config_entry_ids must be an object")
    else:
        expected = set(config_ids.values())
        actual = {r.get("id") for r in snapshot.get("config_entries", []) if isinstance(r, dict)}
        if expected != actual:
            errors.append(
                "config_entries IDs must match config_entry_ids values exactly "
                f"(expected {sorted(expected)}, got {sorted(actual)})"
            )
    task_entry_ids = snapshot.get("task_entry_ids")
    if task_entry_ids is not None:
        if not isinstance(task_entry_ids, dict):
            errors.append("snapshot.task_entry_ids must be an object when present")
        else:
            mapped_ids = list(task_entry_ids.values())
            if any(not isinstance(key, str) or not key.strip() for key in task_entry_ids):
                errors.append("snapshot.task_entry_ids keys must be non-empty canonical identities")
            if any(
                not isinstance(value, str) or not re.fullmatch(r"T[0-3]\.\d+", value)
                for value in mapped_ids
            ):
                errors.append("snapshot.task_entry_ids values must be T<group>.<n> identifiers")
            if len(set(mapped_ids)) != len(mapped_ids):
                errors.append("snapshot.task_entry_ids values must be unique")
            task_ids = {
                record.get("id")
                for collection in ("tickets", "prs")
                for record in snapshot.get(collection, [])
                if isinstance(record, dict)
            }
            if not task_ids.issubset(set(mapped_ids)):
                errors.append("snapshot.task_entry_ids must retain every canonical task record ID")

            statuses = ("blocked", "open", "at_risk", "fyi", "in_progress", "done", "resolved")
            actual = {
                status: sum(
                    1
                    for collection in ("tickets", "prs")
                    for record in snapshot.get(collection, [])
                    if isinstance(record, dict) and record.get("status") == status
                )
                for status in statuses
            }
            counts = snapshot.get("counts_by_status", {})
            expected_groups = {
                "Blocked": counts.get("blocked", 0),
                "Open": sum(counts.get(status, 0) for status in ("open", "at_risk", "fyi")),
                "In Progress": counts.get("in_progress", 0),
                "Done": sum(counts.get(status, 0) for status in ("done", "resolved")),
            }
            actual_groups = {
                "Blocked": actual["blocked"],
                "Open": sum(actual[status] for status in ("open", "at_risk", "fyi")),
                "In Progress": actual["in_progress"],
                "Done": sum(actual[status] for status in ("done", "resolved")),
            }
            for label, expected_count in expected_groups.items():
                if expected_count != actual_groups[label]:
                    errors.append(
                        f"snapshot {label} count ({expected_count}) must equal retained "
                        f"task records ({actual_groups[label]})"
                    )
    return errors


@dataclass
class Node:
    tag: str
    attrs: dict[str, str]
    parent: "Node | None" = None
    children: list["Node | str"] = field(default_factory=list)

    def classes(self) -> set[str]:
        return set(self.attrs.get("class", "").split())

    def text(self) -> str:
        parts: list[str] = []
        def visit(value: Node | str) -> None:
            if isinstance(value, str):
                parts.append(value)
            else:
                for child in value.children:
                    visit(child)
        visit(self)
        return " ".join(" ".join(parts).split())

    def walk(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.walk()


class TreeParser(HTMLParser):
    VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("document", {})
        self.stack = [self.root]
    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k: v or "" for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag not in self.VOID_TAGS:
            self.stack.append(node)
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID_TAGS:
            self.stack.pop()
    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                return
    def handle_data(self, data):
        self.stack[-1].children.append(data)


def _parse_html(path: Path) -> Node:
    parser = TreeParser()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser.root


def _nodes_with_class(root: Node, name: str) -> list[Node]:
    return [node for node in root.walk() if name in node.classes()]


def _rows(root: Node) -> list[Node]:
    return _nodes_with_class(root, "entry-row")


def _child_nodes(node: Node) -> list[Node]:
    return [child for child in node.children if isinstance(child, Node)]


def _first_with_class(root: Node, name: str) -> Node | None:
    return next((node for node in root.walk() if name in node.classes()), None)


def _body_after(row: Node) -> Node | None:
    if row.parent is None:
        return None
    siblings = _child_nodes(row.parent)
    try:
        following = siblings[siblings.index(row) + 1]
    except (ValueError, IndexError):
        return None
    return following if "entry-body" in following.classes() else None


def _records(snapshot: dict, collections: tuple[str, ...]) -> list[dict]:
    return [record for collection in collections for record in snapshot.get(collection, [])]


def _source_label(record: dict) -> str:
    reference = " ".join(str(record.get("source_ref", "")).split())
    if record.get("source") == "github":
        number = re.search(r"#(\d+)", reference)
        if not number:
            number = re.search(
                r"/(?:issues|pull|projects)/(\d+)(?:$|[/?#])",
                str(record.get("source_url", "")),
            )
        if number:
            return f"#{number.group(1)}"
    if record.get("source") == "slack":
        channel = re.search(r"#[A-Za-z0-9_-]+", reference)
        if channel:
            return channel.group(0)
    if " — " in reference:
        reference = reference.split(" — ", 1)[0]
    return re.sub(r"^(?:github|slack):", "", reference, flags=re.IGNORECASE)


def _validate_row(page: str, row: Node, record: dict) -> list[str]:
    errors: list[str] = []
    row_id = row.attrs.get("id", "<missing-id>")
    for name in ("chevron", "entry-id", "entry-title"):
        matches = _nodes_with_class(row, name)
        if len(matches) != 1 or (name != "chevron" and not matches[0].text().strip()):
            errors.append(f"{page}#{row_id} must contain exactly one non-empty .{name}")
    sources = _nodes_with_class(row, "entry-src")
    if len(sources) != 1:
        errors.append(f"{page}#{row_id} must contain exactly one header .entry-src")
    else:
        node = sources[0]
        label = _source_label(record)
        if node.attrs.get("data-source-icon") != record.get("source"):
            errors.append(f"{page}#{row_id} entry source icon must match canonical source")
        if node.text() != label:
            errors.append(f"{page}#{row_id} header source label differs from canonical source")
        if node.attrs.get("aria-label") and label not in node.attrs["aria-label"]:
            errors.append(f"{page}#{row_id} source aria-label must include its repository/channel")
        source_url = record.get("source_url")
        if source_url and (node.tag != "a" or node.attrs.get("href") != source_url):
            errors.append(f"{page}#{row_id} header source link differs from canonical source_url")
        if not source_url and node.tag == "a":
            errors.append(f"{page}#{row_id} source without a URL must render as text")
    body = _body_after(row)
    if body is None:
        return errors + [f"{page}#{row_id} must be immediately followed by .entry-body"]
    body_text = body.text()
    normalized = " ".join(body_text.split())
    timestamp_label = "Timestamp (last verified):" if page == "config.html" else "Timestamp:"
    labels = ["Summary:"] + (["Author:"] if record.get("author") else []) + [timestamp_label]
    positions = [body_text.find(label) for label in labels]
    if any(position < 0 for position in positions):
        errors.append(f"{page}#{row_id} is missing labelled Summary/Author/Timestamp metadata")
    elif positions != sorted(positions):
        errors.append(f"{page}#{row_id} metadata must render Summary, optional Author, Timestamp in order")
    if "Source:" in body_text:
        errors.append(f"{page}#{row_id} must not repeat Source in card details")
    if not record.get("author") and "Author:" in body_text:
        errors.append(f"{page}#{row_id} must omit Author when canonical author is absent")
    for key in ("summary", "author"):
        value = record.get(key)
        if isinstance(value, str) and " ".join(value.split()) not in normalized:
            errors.append(f"{page}#{row_id} does not render canonical {key}")
    times = [node for node in body.walk() if node.tag == "time"]
    if len(times) != 1 or times[0].attrs.get("datetime") != record.get("source_timestamp"):
        errors.append(f"{page}#{row_id} time datetime differs from canonical source_timestamp")
    elif times[0].text().strip() != _display_date(record["source_timestamp"]):
        errors.append(f"{page}#{row_id} visible timestamp must be DD-Mmm")
    if row.attrs.get("data-source") != record.get("source"):
        errors.append(f"{page}#{row_id} data-source differs from canonical source")
    title = _first_with_class(row, "entry-title")
    if isinstance(record.get("title"), str) and (title.text() if title else "") != " ".join(record["title"].split()):
        errors.append(f"{page}#{row_id} title differs from canonical title")
    if isinstance(record.get("status"), str) and row.attrs.get("data-status") != record["status"]:
        errors.append(f"{page}#{row_id} data-status differs from canonical status")
    return errors


def _validate_tracker_config(tracker_dir: Path, config_path: Path) -> list[str]:
    expected = tracker_dir / "config.md"
    if config_path != expected:
        return ["config must be tracker/config.md"]
    if not config_path.is_file():
        return [f"missing tracker config: {config_path}"]
    return []


def _validate_shared_assets(tracker_dir: Path) -> list[str]:
    errors: list[str] = []
    authoritative = Path(__file__).resolve().parents[1] / "assets"
    for name in REQUIRED_SHARED_ASSETS:
        expected, rendered = authoritative / name, tracker_dir / name
        if not rendered.is_file():
            errors.append(f"missing shared asset: {rendered}")
        elif rendered.read_bytes() != expected.read_bytes():
            errors.append(f"shared asset drifted from project-tracker skill: {name}")
    for name in REQUIRED_ICONS:
        expected, rendered = authoritative / "icons" / name, tracker_dir / "icons" / name
        if not rendered.is_file():
            errors.append(f"missing local icon: {rendered}")
            continue
        if rendered.read_bytes() != expected.read_bytes():
            errors.append(f"local icon drifted from project-tracker skill: icons/{name}")
        try:
            root = ET.fromstring(rendered.read_text(encoding="utf-8"))
        except (OSError, ET.ParseError) as exc:
            errors.append(f"icons/{name} is not valid SVG XML: {exc}")
            continue
        if root.tag.rsplit("}", 1)[-1] != "svg":
            errors.append(f"icons/{name} must have an svg root element")
        for element in root.iter():
            if element.tag.rsplit("}", 1)[-1] == "script":
                errors.append(f"icons/{name} must not contain scripts")
            for attribute, value in element.attrib.items():
                if attribute.rsplit("}", 1)[-1] == "href" and urlparse(value).scheme:
                    errors.append(f"icons/{name} must not load external resources")
    style_path = tracker_dir / "style.css"
    if style_path.is_file():
        style = style_path.read_text(encoding="utf-8")
        for _, reference in re.findall(r"url\(\s*(['\"]?)([^)'\"]+)\1\s*\)", style):
            reference = reference.strip()
            parsed = urlparse(reference)
            if parsed.scheme or reference.startswith("//"):
                if reference not in ALLOWED_REMOTE_CSS_ASSETS:
                    errors.append(f"style.css must not load remote asset: {reference}")
                continue
            path = PurePosixPath(parsed.path)
            if path.is_absolute() or ".." in path.parts:
                errors.append(f"style.css contains unsafe local asset path: {reference}")
            elif parsed.path and not (tracker_dir / Path(*path.parts)).is_file():
                errors.append(f"style.css references missing local asset: {reference}")
    return errors


def _validate_page_ui(page: str, root: Node) -> list[str]:
    errors: list[str] = []
    for name in ("filter-results", "filter-empty", "clear-filters"):
        if len(_nodes_with_class(root, name)) != 1:
            errors.append(f"{page} must contain exactly one .{name}")
    facets = [node for node in root.walk() if node.attrs.get("data-facet")]
    source_count = sum(node.attrs.get("data-facet") == "source" for node in facets)
    expected = 1 if page in SOURCE_FILTER_PAGES else 0
    if source_count != expected:
        errors.append(f"{page} must contain {expected} Source filter group(s)")
    if sum(node.attrs.get("data-facet") == "status" for node in facets) != 1:
        errors.append(f"{page} must contain exactly one Status filter group")
    for facet in facets:
        for control in facet.walk():
            if control.tag == "button" and ("disabled" in control.attrs or control.attrs.get("aria-disabled") == "true"):
                errors.append(f"{page} filter controls must not be disabled")
    sidebars = _nodes_with_class(root, "sidebar")
    if len(sidebars) != 1:
        errors.append(f"{page} must contain exactly one .sidebar")
    nav_root = sidebars[0] if len(sidebars) == 1 else root
    active = []
    for target, icon in NAV_ICON_BY_PAGE.items():
        links = [n for n in nav_root.walk() if n.tag == "a" and urlparse(n.attrs.get("href", "")).path == target]
        if len(links) != 1:
            errors.append(f"{page} must contain exactly one navigation link to {target}")
            continue
        link = links[0]
        if "active" in link.classes():
            active.append(target)
        icons = [n for n in link.walk() if "nav-icon" in n.classes() and icon in n.classes()]
        if len(icons) != 1 or icons[0].attrs.get("aria-hidden") != "true":
            errors.append(f"{page} navigation link to {target} must use .{icon}")
    if active != [page]:
        errors.append(f"{page} must mark only its own navigation link active")
    outlines = _nodes_with_class(root, "outline-rail")
    if len(outlines) != 1:
        errors.append(f"{page} must contain exactly one .outline-rail")
    else:
        for link in (n for n in outlines[0].walk() if n.tag == "a"):
            fragment = urlparse(link.attrs.get("href", "")).fragment
            targets = [n for n in root.walk() if n.attrs.get("id") == fragment]
            if not fragment or len(targets) != 1 or "sechead" not in targets[0].classes():
                errors.append(f"{page} outline links must target unique .sechead[id] sections")
    for grid in _nodes_with_class(root, "entries-grid"):
        if not any("entry-row" in child.classes() for child in _child_nodes(grid)):
            continue
        siblings = _child_nodes(grid.parent) if grid.parent else []
        try:
            previous = siblings[siblings.index(grid) - 1]
        except (ValueError, IndexError):
            previous = None
        if previous is None or "sechead" not in previous.classes() or not previous.attrs.get("id"):
            errors.append(f"{page} each populated .entries-grid must follow a .sechead[id]")
    return errors


def _validate_status_tiles(snapshot: dict, root: Node) -> list[str]:
    counts = snapshot.get("counts_by_status", {})
    if not isinstance(counts, dict):
        return ["snapshot.counts_by_status must be an object"]
    expected = (
        ("blocked", "blocked", "Blocked", counts.get("blocked", 0)),
        ("open", "open,at_risk,fyi", "Open", sum(counts.get(key, 0) for key in ("open", "at_risk", "fyi"))),
        ("in_progress", "in_progress", "In Progress", counts.get("in_progress", 0)),
        ("done", "done,resolved", "Done", sum(counts.get(key, 0) for key in ("done", "resolved"))),
    )
    errors: list[str] = []
    tilegrids = _nodes_with_class(root, "tilegrid")
    if len(tilegrids) != 1:
        return [f"status.html must contain exactly one .tilegrid (got {len(tilegrids)})"]
    tiles = [node for node in _child_nodes(tilegrids[0]) if "tile" in node.classes()]
    if len(tiles) != 4:
        return [f"status.html must contain exactly four filter-aligned .tile callouts (got {len(tiles)})"]
    if len(_nodes_with_class(root, "tile")) != 4:
        errors.append("status.html .tile callouts must all be direct children of its single .tilegrid")
    for tile, (status_class, filter_value, label, count) in zip(tiles, expected):
        count_node = _first_with_class(tile, "tile-count")
        label_node = _first_with_class(tile, "tile-label")
        if tile.tag != "a":
            errors.append(f"status.html {label} tile must be a link to filtered Tasks")
        if tile.attrs.get("data-status-filter") != filter_value:
            errors.append(f"status.html {label} tile must use data-status-filter={filter_value}")
        href = urlparse(tile.attrs.get("href", ""))
        query = parse_qs(href.query, keep_blank_values=True)
        if (
            href.scheme or href.netloc or href.path != "tasks.html" or href.fragment
            or query != {"status": [filter_value]}
        ):
            errors.append(f"status.html {label} tile must link only to tasks.html?status={filter_value}")
        if "aria-pressed" in tile.attrs:
            errors.append(f"status.html {label} link must not use aria-pressed")
        if tile.attrs.get("aria-label") != f"View {label} items in Tasks ({count})":
            errors.append(f"status.html {label} tile must expose its action and count")
        if status_class not in tile.classes():
            errors.append(f"status.html {label} tile must use .{status_class}")
        if not count_node or count_node.text() != str(count):
            errors.append(f"status.html {label} tile count must equal {count}")
        if not label_node or label_node.text() != label:
            errors.append(f"status.html tile order must be Blocked, Open, In Progress, Done")
    return errors


def validate_tracker(
    snapshot: dict, tracker_dir: Path, config_path: Path | None = None
) -> list[str]:
    errors = _validate_shared_assets(tracker_dir)
    if config_path is not None:
        errors.extend(_validate_tracker_config(tracker_dir, config_path))
    roots: dict[str, Node] = {}
    for page in (*PAGE_COLLECTIONS, "status.html"):
        path = tracker_dir / page
        if not path.is_file():
            errors.append(f"missing rendered page: {path}")
            continue
        text = path.read_text(encoding="utf-8")
        if re.search(r"{{[^{}]+}}", text):
            errors.append(f"{page} contains unresolved template tokens")
        roots[page] = _parse_html(path)
        errors.extend(_validate_page_ui(page, roots[page]))
        if page == "status.html":
            errors.extend(_validate_status_tiles(snapshot, roots[page]))
    canonical: dict[str, dict] = {}
    for page, collections in PAGE_COLLECTIONS.items():
        if page not in roots:
            continue
        records = _records(snapshot, collections)
        expected = {record["id"]: record for record in records if isinstance(record.get("id"), str)}
        rows = _rows(roots[page])
        rendered = [row.attrs.get("id", "") for row in rows]
        if set(rendered) != set(expected) or len(rendered) != len(expected):
            errors.append(f"{page} canonical IDs differ (expected {sorted(expected)}, got {sorted(rendered)})")
        for row in rows:
            record = expected.get(row.attrs.get("id", ""))
            if record:
                errors.extend(_validate_row(page, row, record))
                canonical[record["id"]] = record
    if "status.html" in roots:
        changelog = {r["id"]: r for r in snapshot.get("changelog", []) if isinstance(r.get("id"), str)}
        for row in _rows(roots["status.html"]):
            row_id = row.attrs.get("id", "")
            canonical_id = row_id[2:] if row_id.startswith("s-") else row_id
            record = canonical.get(canonical_id) or changelog.get(canonical_id)
            if record is None:
                errors.append(f"status.html#{row_id} has no canonical snapshot record")
            else:
                errors.extend(_validate_row("status.html", row, record))
    fragments = {page: {n.attrs["id"] for n in root.walk() if n.attrs.get("id")} for page, root in roots.items()}
    for page, root in roots.items():
        for node in root.walk():
            if node.tag != "a" or not (href := node.attrs.get("href")):
                continue
            parsed = urlparse(href)
            if parsed.scheme and parsed.scheme != "https":
                errors.append(f"{page} contains non-HTTPS external link: {href}")
            if parsed.scheme:
                continue
            target = parsed.path or page
            if target.endswith(".html") and target not in roots:
                errors.append(f"{page} links to missing page: {target}")
            elif parsed.fragment and parsed.fragment not in fragments.get(target, set()):
                errors.append(f"{page} links to missing fragment: {target}#{parsed.fragment}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--tracker", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    try:
        snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: unable to read snapshot: {exc}", file=sys.stderr)
        return 2
    errors = validate_snapshot(snapshot) + validate_tracker(
        snapshot, args.tracker, args.config
    )
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print("project-tracker snapshot and rendered pages are valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
