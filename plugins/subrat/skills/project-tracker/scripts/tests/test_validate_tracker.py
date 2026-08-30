import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "validate_tracker.py"
SPEC = importlib.util.spec_from_file_location("validate_tracker", SCRIPT)
validate_tracker = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = validate_tracker
SPEC.loader.exec_module(validate_tracker)


def record(record_id, source="github", **extra):
    value = {
        "id": record_id,
        "title": f"Title for {record_id}",
        "source": source,
        "source_ref": f"Reference for {record_id}",
        "source_url": f"https://example.com/{record_id}",
        "source_timestamp": "2026-08-03T09:15:00Z",
        "summary": f"Evidence-backed summary for {record_id}",
        "author": "Example Author",
    }
    value.update(extra)
    return value


def snapshot():
    return {
        "schema_version": 2,
        "generated_at": "2026-08-03T10:00:00Z",
        "counts_by_status": {
            "blocked": 1,
            "open": 2,
            "at_risk": 3,
            "fyi": 4,
            "in_progress": 5,
            "done": 6,
            "resolved": 7,
        },
        "tickets": [],
        "prs": [record("T2.1")],
        "open_items": [record("O1.1", source="slack")],
        "decisions": [],
        "risks": [],
        "meetings": [record("section-1", source="slack")],
        "memory": [record("M1", source="slack")],
        "changelog": [record("cl-1")],
        "config_entries": [record("G1")],
        "config_entry_ids": {"github:owner/repo": "G1"},
    }


def row(value, dom_id=None, config=False):
    timestamp_label = "Timestamp (last verified):" if config else "Timestamp:"
    source_label = validate_tracker._source_label(value)
    return f"""
    <div class="entry-row" data-source="{value['source']}" id="{dom_id or value['id']}">
      <button class="chevron" type="button" aria-label="Expand {value['id']}"></button>
      <span class="entry-id">{value['id']}</span>
      <span class="entry-title">{value['title']}</span>
      <a class="entry-src" data-source-icon="{value['source']}" href="{value['source_url']}">{source_label}</a>
    </div>
    <div class="entry-body">
      <div class="bullet">Summary: {value['summary']}</div>
      {f'<div class="bullet">Author: {value["author"]}</div>' if value.get('author') else ''}
      <div class="bullet">{timestamp_label} <time datetime="{value['source_timestamp']}">{validate_tracker._display_date(value['source_timestamp'])}</time></div>
    </div>
    """


def page(page_name, section_id, *rows):
    nav = []
    icons = {
        "status.html": "status",
        "tasks.html": "tasks",
        "open-items.html": "open-items",
        "memory.html": "memory",
        "meetings.html": "meetings",
        "config.html": "config",
    }
    for target, icon in icons.items():
        active = " active" if target == page_name else ""
        nav.append(
            f'<a class="nav-link{active}" href="{target}">'
            f'<span class="nav-icon nav-icon-{icon}" aria-hidden="true"></span>{icon}</a>'
        )
    source_filter = ""
    if page_name in validate_tracker.SOURCE_FILTER_PAGES:
        source_filter = """
        <div data-facet="source">
          <button class="filter-tab" data-filter="github">GitHub</button>
          <button class="filter-tab" data-filter="slack">Slack</button>
          <button class="filter-tab" data-filter="jira">Jira</button>
          <button class="filter-tab" data-filter="confluence">Confluence</button>
        </div>
        """
    status_tiles = ""
    if page_name == "status.html":
        status_tiles = """
        <div class="tilegrid">
          <a class="tile blocked" data-status-filter="blocked" href="tasks.html?status=blocked" aria-label="View Blocked items in Tasks (1)"><span class="tile-count">1</span><span class="tile-label">Blocked</span></a>
          <a class="tile open" data-status-filter="open,at_risk,fyi" href="tasks.html?status=open%2Cat_risk%2Cfyi" aria-label="View Open items in Tasks (9)"><span class="tile-count">9</span><span class="tile-label">Open</span></a>
          <a class="tile in_progress" data-status-filter="in_progress" href="tasks.html?status=in_progress" aria-label="View In Progress items in Tasks (5)"><span class="tile-count">5</span><span class="tile-label">In Progress</span></a>
          <a class="tile done" data-status-filter="done,resolved" href="tasks.html?status=done%2Cresolved" aria-label="View Done items in Tasks (13)"><span class="tile-count">13</span><span class="tile-label">Done</span></a>
        </div>
        """
    return f"""<!doctype html><html><body>
      <nav class="sidebar">{''.join(nav)}</nav>
      {source_filter}
      <div data-facet="status"><button class="filter-tab" data-filter="open">Open</button></div>
      <div class="filter-results">Showing <span data-visible-count>0</span> of <span data-total-count>0</span> items</div>
      <div class="filter-empty" hidden><button class="clear-filters" type="button">Clear filters</button></div>
      <main>{status_tiles}<h2 class="sechead" id="{section_id}">Section</h2><div class="entries-grid">{''.join(rows)}</div></main>
      <nav class="outline-rail"><a href="#{section_id}">Section</a></nav>
    </body></html>"""


class TrackerValidatorTests(unittest.TestCase):
    def test_source_label_uses_first_item_number_or_channel(self):
        self.assertEqual(
            "#264",
            validate_tracker._source_label(
                record("O2.1", source_ref="ExampleOrg/mobile-app PRs #264, #263, and #260")
            ),
        )
        self.assertEqual(
            "#first-channel",
            validate_tracker._source_label(
                record(
                    "cl-2",
                    source="slack",
                    source_ref="#first-channel and #second-channel",
                )
            ),
        )

    def render(self, root, data):
        pages = {
            "tasks.html": page("tasks.html", "tasks-section", row(data["prs"][0])),
            "open-items.html": page("open-items.html", "open-section", row(data["open_items"][0])),
            "memory.html": page("memory.html", "memory-section", row(data["memory"][0])),
            "meetings.html": page("meetings.html", "meetings-section", row(data["meetings"][0])),
            "config.html": page("config.html", "config-section", row(data["config_entries"][0], config=True)),
            "status.html": page(
                "status.html",
                "status-section",
                row(data["prs"][0], dom_id="s-T2.1"),
                row(data["changelog"][0]),
            ),
        }
        for name, contents in pages.items():
            (root / name).write_text(contents, encoding="utf-8")
        assets = SCRIPT.parents[1] / "assets"
        for filename in validate_tracker.REQUIRED_SHARED_ASSETS:
            shutil.copy2(assets / filename, root / filename)
        shutil.copytree(assets / "icons", root / "icons")

    def test_accepts_complete_snapshot_and_rendered_pages(self):
        data = snapshot()
        self.assertEqual([], validate_tracker.validate_snapshot(data))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            self.assertEqual([], validate_tracker.validate_tracker(data, root))

    def test_cli_validates_a_rendered_tracker_directory(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tracker_dir = root / "tracker"
            tracker_dir.mkdir()
            self.render(tracker_dir, data)
            snapshot_path = root / "snapshot.json"
            snapshot_path.write_text(json.dumps(data), encoding="utf-8")
            config_path = tracker_dir / "config.md"
            config_path.write_text("# Canonical config\n", encoding="utf-8")

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    "--snapshot",
                    str(snapshot_path),
                    "--tracker",
                    str(tracker_dir),
                    "--config",
                    str(config_path),
                ],
                capture_output=True,
                text=True,
            )

            self.assertEqual(0, result.returncode, result.stderr)

    def test_rejects_missing_or_blank_required_metadata(self):
        for key in ("source", "source_ref", "source_timestamp", "summary"):
            with self.subTest(key=key):
                data = snapshot()
                data["prs"][0][key] = ""
                errors = validate_tracker.validate_snapshot(data)
                self.assertTrue(any(f"prs[0].{key}" in error for error in errors), errors)

    def test_rejects_invalid_timestamp_and_source_url(self):
        data = snapshot()
        data["prs"][0]["source_timestamp"] = "2026-08-03"
        data["prs"][0]["source_url"] = "http://example.com/item"
        errors = validate_tracker.validate_snapshot(data)
        self.assertTrue(any("RFC 3339" in error for error in errors), errors)
        self.assertTrue(any("safe HTTPS" in error for error in errors), errors)

    def test_rejects_blank_optional_author(self):
        data = snapshot()
        data["prs"][0]["author"] = ""
        errors = validate_tracker.validate_snapshot(data)
        self.assertTrue(any("author must be non-empty" in error for error in errors), errors)

    def test_rejects_config_entry_id_mismatch(self):
        data = snapshot()
        data["config_entries"][0]["id"] = "G2"
        errors = validate_tracker.validate_snapshot(data)
        self.assertTrue(any("config_entries IDs" in error for error in errors), errors)

    def test_rejects_divergent_status_metadata(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            status = (root / "status.html").read_text(encoding="utf-8")
            status = status.replace(
                data["prs"][0]["summary"], "A copied summary that drifted from canonical data", 1
            )
            (root / "status.html").write_text(status, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("canonical summary" in error for error in errors), errors)

    def test_rejects_divergent_status_title(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            status = (root / "status.html").read_text(encoding="utf-8")
            status = status.replace(data["prs"][0]["title"], "Drifted copied title", 1)
            (root / "status.html").write_text(status, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("canonical title" in error for error in errors), errors)

    def test_rejects_shared_asset_drift(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            (root / "app.js").write_text("// drifted", encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("shared asset drifted" in error for error in errors), errors)

    def test_rejects_missing_tracker_config(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            errors = validate_tracker.validate_tracker(data, root, root / "config.md")
            self.assertTrue(any("missing tracker config" in error for error in errors), errors)

    def test_rejects_config_outside_tracker_directory(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            (root / "config.md").write_text("# Canonical config\n", encoding="utf-8")
            config_path = root / "_external-config.md"
            config_path.write_text("# Different config\n", encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root, config_path)
            self.assertTrue(any("config must be tracker/config.md" in error for error in errors), errors)

    def test_rejects_unapproved_remote_css_asset(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            style = (root / "style.css").read_text(encoding="utf-8")
            style = style.replace(
                "https://www.google.com/s2/favicons?sz=32&domain=github.com",
                "https://unapproved.example/icon.svg",
            )
            (root / "style.css").write_text(style, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("must not load remote asset" in error for error in errors), errors)

    def test_rejects_source_filter_on_memory(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            memory = (root / "memory.html").read_text(encoding="utf-8")
            memory = memory.replace(
                '<div data-facet="status">',
                '<div data-facet="source"></div><div data-facet="status">',
            )
            (root / "memory.html").write_text(memory, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("0 Source filter" in error for error in errors), errors)

    def test_rejects_row_level_outline_link(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            tasks = (root / "tasks.html").read_text(encoding="utf-8")
            tasks = tasks.replace('href="#tasks-section"', 'href="#T2.1"')
            (root / "tasks.html").write_text(tasks, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("outline links" in error for error in errors), errors)

    def test_allows_omitted_author_and_rejects_source_in_details(self):
        data = snapshot()
        data["prs"][0].pop("author")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            self.assertEqual([], validate_tracker.validate_tracker(data, root))
            tasks = (root / "tasks.html").read_text(encoding="utf-8")
            tasks = tasks.replace(
                "<div class=\"bullet\">Timestamp:",
                "<div class=\"bullet\">Source: duplicate</div><div class=\"bullet\">Timestamp:",
                1,
            )
            (root / "tasks.html").write_text(tasks, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("must not repeat Source" in error for error in errors), errors)

    def test_rejects_iso_date_as_visible_text(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            tasks = (root / "tasks.html").read_text(encoding="utf-8")
            tasks = tasks.replace(
                ">03-Aug</time>",
                ">2026-08-03T09:15:00Z</time>",
                1,
            )
            (root / "tasks.html").write_text(tasks, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("visible timestamp must be DD-Mmm" in error for error in errors), errors)

    def test_rejects_non_link_status_callout(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            status = (root / "status.html").read_text(encoding="utf-8")
            status = status.replace(
                '<a class="tile blocked" data-status-filter="blocked" href="tasks.html?status=blocked" aria-label="View Blocked items in Tasks (1)"><span class="tile-count">1</span><span class="tile-label">Blocked</span></a>',
                '<div class="tile blocked"><span class="tile-count">1</span><span class="tile-label">Blocked</span></div>',
                1,
            )
            (root / "status.html").write_text(status, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("Blocked tile must be a link" in error for error in errors), errors)
            self.assertTrue(any("data-status-filter=blocked" in error for error in errors), errors)

    def test_rejects_wrong_status_callout_filter_mapping(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            status = (root / "status.html").read_text(encoding="utf-8")
            status = status.replace(
                'data-status-filter="open,at_risk,fyi"',
                'data-status-filter="open"',
                1,
            )
            (root / "status.html").write_text(status, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("Open tile must use data-status-filter" in error for error in errors), errors)

    def test_rejects_status_callout_that_carries_another_filter(self):
        data = snapshot()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.render(root, data)
            status = (root / "status.html").read_text(encoding="utf-8")
            status = status.replace(
                "tasks.html?status=blocked",
                "tasks.html?status=blocked&amp;source=github",
                1,
            )
            (root / "status.html").write_text(status, encoding="utf-8")
            errors = validate_tracker.validate_tracker(data, root)
            self.assertTrue(any("Blocked tile must link only" in error for error in errors), errors)

    def test_rejects_task_identity_map_missing_a_canonical_record(self):
        data = snapshot()
        data["task_entry_ids"] = {}
        errors = validate_tracker.validate_snapshot(data)
        self.assertTrue(any("must retain every canonical task record ID" in error for error in errors), errors)

    def test_rejects_callout_counts_without_retained_task_records(self):
        data = snapshot()
        data["task_entry_ids"] = {"github:example/repo:issue:1": "T2.1"}
        errors = validate_tracker.validate_snapshot(data)
        self.assertTrue(any("snapshot Done count" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
